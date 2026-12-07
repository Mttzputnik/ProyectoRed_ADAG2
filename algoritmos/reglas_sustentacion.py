"""Reglas de sustentación individual G2 (V2 y V3), separadas de los solucionadores base.

V2: regla 1 intercambio local de participantes; regla 2 compara los dos planes
de gasto; regla 3 divide los nodos en dos grupos con medio presupuesto.
V3: regla 1 transfiere una unidad a un vecino; regla 2 conserva dos estados
(beam width=2); regla 3 resuelve cada mitad del grafo y elige la mejor.
"""
from __future__ import annotations

import argparse
import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping

from .optimizacion_rondas_fallas import validate_g2_variant2
from .politicas_gasto_rondas import solve_round_policy
from .optimizacion_interacciones_grafo import (
    _objective, _prepare, _solve_greedy, validate_g2_v3_competition_control,
)


@dataclass(frozen=True)
class StrategyResult:
    variant: int
    rule: int
    method: str
    selected_result: dict[str, Any]
    alternatives: tuple[dict[str, Any], ...]
    trace: tuple[dict[str, Any], ...]


def _validate_choice(variant: int, rule: int) -> None:
    if variant not in (2, 3):
        raise ValueError("variant debe ser 2 o 3")
    if rule not in (1, 2, 3):
        raise ValueError("rule debe ser 1, 2 o 3")


def _v3_context(scenario: Mapping[str, Any]):
    ids, utilities, capacities, edges, _ = _prepare(scenario)
    params = scenario["parametros"]
    kind = "aditivo" if params.get("variante") == "grafo_aditivo" else "competencia"
    h = tuple(scenario["h"]) if kind == "aditivo" else None
    return ids, utilities, capacities, edges, int(params["presupuesto_ruido_B"]), float(params["gamma"]), kind, h


def solve_v3_rule1(scenario: Mapping[str, Any]) -> StrategyResult:
    """Mejora local por transferencia de exactamente una unidad a un vecino."""
    ids, utilities, capacities, edges, budget, gamma, kind, h = _v3_context(scenario)
    initial = _solve_greedy(scenario, kind)
    allocation = list(initial.allocation)
    current = initial.total_utility
    trace: list[dict[str, Any]] = []
    iteration = 0
    while True:
        best = None
        for u, v in edges:
            for source, target in ((u, v), (v, u)):
                if allocation[source] <= 0 or allocation[target] >= capacities[target]:
                    continue
                candidate = allocation.copy()
                candidate[source] -= 1
                candidate[target] += 1
                value = _objective(tuple(candidate), utilities, edges, gamma, kind, h)
                gain = value - current
                key = (gain, -source, -target)
                if gain > 1e-12 and (best is None or key > best[0]):
                    best = (key, source, target, candidate, value)
        if best is None:
            break
        _, source, target, allocation, value = best
        iteration += 1
        trace.append({
            "iteracion": iteration, "origen": ids[source], "destino": ids[target],
            "unidades_transferidas": 1, "utilidad_anterior": current,
            "utilidad_nueva": value, "asignacion": dict(zip(ids, allocation)),
        })
        current = value
    result = {"allocation": allocation, "total_utility": current,
              "budget_used": sum(allocation), "budget_remaining": budget - sum(allocation)}
    return StrategyResult(3, 1, "transferencia_local_una_unidad_a_vecino", result, (asdict(initial),), tuple(trace))


def solve_v3_rule2(scenario: Mapping[str, Any]) -> StrategyResult:
    """Búsqueda beam: expande y conserva las dos mejores asignaciones por nivel."""
    ids, utilities, capacities, edges, budget, gamma, kind, h = _v3_context(scenario)
    initial = tuple(0 for _ in ids)
    initial_value = _objective(initial, utilities, edges, gamma, kind, h)
    beam: list[tuple[tuple[int, ...], float, tuple[dict[str, Any], ...]]] = [(initial, initial_value, ())]
    for step in range(budget):
        expanded: dict[tuple[int, ...], tuple[float, tuple[dict[str, Any], ...]]] = {}
        for allocation, value, path in beam:
            for i, node_id in enumerate(ids):
                if allocation[i] >= capacities[i]:
                    continue
                candidate = list(allocation)
                candidate[i] += 1
                state = tuple(candidate)
                candidate_value = _objective(state, utilities, edges, gamma, kind, h)
                if candidate_value <= value + 1e-12:
                    continue
                row = {"paso": step + 1, "nodo": node_id,
                       "ganancia": candidate_value - value,
                       "utilidad": candidate_value, "asignacion": dict(zip(ids, state))}
                candidate_path = path + (row,)
                old = expanded.get(state)
                if old is None or candidate_value > old[0]:
                    expanded[state] = (candidate_value, candidate_path)
        if not expanded:
            break
        ranked = sorted(expanded.items(), key=lambda item: (-item[1][0], sum(item[0]), item[0]))
        beam = [(state, val, path) for state, (val, path) in ranked[:2]]
    ranked_final = sorted(beam, key=lambda row: (-row[1], sum(row[0]), row[0]))
    allocation, value, path = ranked_final[0]
    alternatives = tuple({"allocation": list(state), "total_utility": val}
                         for state, val, _ in ranked_final)
    result = {"allocation": list(allocation), "total_utility": value,
              "budget_used": sum(allocation), "budget_remaining": budget - sum(allocation)}
    return StrategyResult(3, 2, "busqueda_dos_mejores_alternativas", result, alternatives, path)


def _subgraph(scenario: Mapping[str, Any], indices: list[int], budget: int) -> dict[str, Any]:
    nodes = [scenario["nodos"][i] for i in indices]
    ids = {node["id"] for node in nodes}
    result = {
        "parametros": {**scenario["parametros"], "numero_nodos": len(nodes),
                       "presupuesto_ruido_B": budget},
        "nodos": nodes,
        "grafo": [edge for edge in scenario["grafo"] if edge["u"] in ids and edge["v"] in ids],
    }
    if "h" in scenario:
        result["h"] = scenario["h"]
    return result


def solve_v3_rule3(scenario: Mapping[str, Any]) -> StrategyResult:
    """Divide los nodos en dos mitades, resuelve cada subgrafo con el mismo B y compara."""
    ids, _, _, _, budget, _, kind, _ = _v3_context(scenario)
    midpoint = (len(ids) + 1) // 2
    groups = [list(range(0, midpoint)), list(range(midpoint, len(ids)))]
    candidates = []
    for group_number, indices in enumerate(groups, start=1):
        if not indices:
            continue
        sub = _subgraph(scenario, indices, budget)
        solved = _solve_greedy(sub, kind)
        full_allocation = [0] * len(ids)
        for local_index, global_index in enumerate(indices):
            full_allocation[global_index] = solved.allocation[local_index]
        candidates.append({
            "grupo": group_number, "nodos": [ids[i] for i in indices],
            "allocation": full_allocation, "total_utility": solved.total_utility,
            "budget_used": solved.budget_used, "budget_remaining": budget - solved.budget_used,
            "trace": list(solved.trace),
        })
    winner = max(candidates, key=lambda row: (row["total_utility"], -row["budget_used"], tuple(-x for x in row["allocation"])))
    return StrategyResult(3, 3, "division_en_dos_subgrafos", winner, tuple(candidates), tuple(winner["trace"]))


def _subset_v2(data: Mapping[str, Any], indices: list[int], budget: int) -> dict[str, Any]:
    nodes = [data["nodos"][i] for i in indices]
    ids = {node["id"] for node in nodes}
    return {
        "caso": "variante_2",
        "parametros": {**data["parametros"], "numero_nodos": len(nodes),
                       "presupuesto_ruido_B": budget},
        "fallas": {"modo": "fijadas", "por_ronda": [
            [node_id for node_id in failed if node_id in ids]
            for failed in data["fallas"]["por_ronda"]
        ]},
        "nodos": nodes,
    }


def _run_v2(data: Mapping[str, Any], selected: list[list[str]], *, policy: str,
            failure_probability: float, seed: int) -> dict[str, Any]:
    """Recalcula asignaciones desde cero para un calendario fijo de participantes."""
    params, nodes = data["parametros"], data["nodos"]
    ids = [node["id"] for node in nodes]
    index = {node_id: i for i, node_id in enumerate(ids)}
    capacities = [node["presupuesto_total_nodo"] for node in nodes]
    utilities = [node["utilidad"] for node in nodes]
    rounds, total_budget = params["numero_rondas"], params["presupuesto_ruido_B"]
    from .politicas_gasto_rondas import budget_schedule
    scheduled = budget_schedule(total_budget, rounds, policy)
    rng = random.Random(seed)
    cumulative = [0] * len(nodes)
    carry = 0
    trace, allocations = [], []
    for r in range(rounds):
        failed = {node_id for node_id in ids if rng.random() < failure_probability}
        allowed = [node_id for node_id in selected[r] if node_id not in failed]
        available = scheduled[r] + carry
        # Respeta el cupo y las capacidades residuales; reparte por mayor utilidad marginal.
        chosen = allowed[:params["cupo_participantes_por_ronda_k"]]
        marginal = []
        for node_id in chosen:
            i = index[node_id]
            marginal.append([utilities[i][x + 1] - utilities[i][x]
                             for x in range(cumulative[i], capacities[i])])
        from .asignacion_presupuesto import greedy_allocate
        capacity_left = sum(map(len, marginal))
        allocation_local = greedy_allocate(marginal, min(available, capacity_left)) if marginal and available else None
        row = [0] * len(nodes)
        if allocation_local is not None:
            for position, node_id in enumerate(chosen):
                i = index[node_id]
                amount = allocation_local.allocation[position]
                row[i] = amount
                cumulative[i] += amount
        spent = sum(row)
        carry = available - spent
        allocations.append(row)
        trace.append({"ronda": r + 1, "fallidos": sorted(failed), "seleccionados": chosen,
                      "presupuesto_disponible": available, "asignacion": row,
                      "presupuesto_gastado": spent, "remanente_trasladado": carry})
    utility = sum(utilities[i][cumulative[i]] for i in range(len(nodes)))
    return {"policy": policy, "seed": seed, "selected_by_round": selected,
            "allocation_by_round": allocations, "cumulative_allocation": cumulative,
            "total_utility": utility, "budget_spent": sum(map(sum, allocations)),
            "budget_remaining": total_budget - sum(map(sum, allocations)), "trace": trace}


def solve_v2_rule1(data: Mapping[str, Any], *, failure_probability: float = 0.2,
                   seed: int = 2026, policy: str = "uniform") -> StrategyResult:
    """Parte del calendario voraz y acepta intercambios que mejoren utilidad total."""
    validate_g2_variant2(data)
    baseline = solve_round_policy(data, policy=policy, failure_probability=failure_probability, seed=seed)
    selected = [list(row) for row in baseline.selected_by_round]
    current = _run_v2(data, selected, policy=policy, failure_probability=failure_probability, seed=seed)
    ids = [node["id"] for node in data["nodos"]]
    for r, trace_row in enumerate(baseline.trace):
        failed = set(trace_row["fallidos"])
        available = [node_id for node_id in ids if node_id not in failed and node_id not in selected[r]]
        improved = True
        while improved:
            improved = False
            best = None
            for old in selected[r]:
                for new in available:
                    candidate = [row[:] for row in selected]
                    candidate[r].remove(old)
                    candidate[r].append(new)
                    report = _run_v2(data, candidate, policy=policy,
                                     failure_probability=failure_probability, seed=seed)
                    if report["total_utility"] > current["total_utility"]:
                        key = (report["total_utility"], new, old)
                        if best is None or key > best[0]:
                            best = (key, candidate, report, old, new)
            if best:
                _, selected, current, old, new = best
                available.remove(new)
                available.append(old)
                current["trace"][r]["intercambio"] = {"sale": old, "entra": new}
                improved = True
    return StrategyResult(2, 1, "intercambio_local_de_participantes", current, (asdict(baseline),), tuple(current["trace"]))


def solve_v2_rule2(data: Mapping[str, Any], *, failure_probability: float = 0.2,
                   seed: int = 2026) -> StrategyResult:
    """Ejecuta ambos planes de gasto con la misma semilla y conserva el de mayor utilidad."""
    validate_g2_variant2(data)
    uniform = solve_round_policy(data, policy="uniform", failure_probability=failure_probability, seed=seed)
    front = solve_round_policy(data, policy="front_loaded", failure_probability=failure_probability, seed=seed)
    winner = uniform if uniform.total_utility >= front.total_utility else front
    return StrategyResult(2, 2, "comparacion_dos_planes_de_gasto", asdict(winner),
                          (asdict(uniform), asdict(front)), tuple(winner.trace))


def solve_v2_rule3(data: Mapping[str, Any], *, failure_probability: float = 0.2,
                   seed: int = 2026, policy: str = "uniform") -> StrategyResult:
    """Divide candidatos en dos grupos; cada grupo dispone de floor(B/2)."""
    validate_g2_variant2(data)
    count = len(data["nodos"])
    midpoint = (count + 1) // 2
    budget = data["parametros"]["presupuesto_ruido_B"] // 2
    reports = []
    for group_number, indices in enumerate((list(range(midpoint)), list(range(midpoint, count))), start=1):
        if not indices:
            continue
        subset = _subset_v2(data, indices, budget)
        result = solve_round_policy(subset, policy=policy,
                                    failure_probability=failure_probability, seed=seed)
        reports.append({"grupo": group_number, "nodos": [node["id"] for node in subset["nodos"]],
                        **asdict(result)})
    winner = max(reports, key=lambda row: (row["total_utility"], -row["budget_spent"], -row["grupo"]))
    return StrategyResult(2, 3, "division_de_nodos_en_dos_grupos", winner, tuple(reports), tuple(winner["trace"]))


def run_strategy(data: Mapping[str, Any], *, variant: int, rule: int,
                 failure_probability: float = 0.2, seed: int = 2026) -> StrategyResult:
    _validate_choice(variant, rule)
    if variant == 2:
        if rule == 1:
            return solve_v2_rule1(data, failure_probability=failure_probability, seed=seed)
        if rule == 2:
            return solve_v2_rule2(data, failure_probability=failure_probability, seed=seed)
        return solve_v2_rule3(data, failure_probability=failure_probability, seed=seed)
    if data.get("caso") == "control_g2_v3_competencia":
        validate_g2_v3_competition_control(data)
        scenario = data
    elif data.get("caso") == "variante_3":
        scenario = data["competencia"]
    else:
        raise ValueError("V3 requiere variante_3 o control_g2_v3_competencia")
    if rule == 1:
        return solve_v3_rule1(scenario)
    if rule == 2:
        return solve_v3_rule2(scenario)
    return solve_v3_rule3(scenario)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ejecutar reglas individuales de sustentación G2")
    parser.add_argument("input", type=Path)
    parser.add_argument("--variant", type=int, choices=(2, 3), required=True)
    parser.add_argument("--rule", type=int, choices=(1, 2, 3), required=True)
    parser.add_argument("--failure-probability", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    result = run_strategy(data, variant=args.variant, rule=args.rule,
                          failure_probability=args.failure_probability, seed=args.seed)
    print(json.dumps(asdict(result), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
