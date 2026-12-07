"""Reglas individuales de sustentación para G2-V3 (interacciones en grafo).

Regla 1: búsqueda local por transferencias de una unidad entre vecinos.
Regla 2: búsqueda beam que conserva las dos mejores alternativas.
Regla 3: división del grafo en dos subgrafos y comparación de resultados.
Estas estrategias son extensiones experimentales y no reemplazan el solver base.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping

from .optimizacion_interacciones_grafo import (
    _objective, _prepare, _solve_greedy, validate_g2_variant3,
    validate_g2_v3_competition_control,
)


@dataclass(frozen=True)
class V3StrategyResult:
    variant: int
    rule: int
    method: str
    selected_result: dict[str, Any]
    alternatives: tuple[dict[str, Any], ...]
    trace: tuple[dict[str, Any], ...]


def _v3_context(scenario: Mapping[str, Any]):
    ids, utilities, capacities, edges, _ = _prepare(scenario)
    params = scenario["parametros"]
    kind = "aditivo" if params.get("variante") == "grafo_aditivo" else "competencia"
    h = tuple(scenario["h"]) if kind == "aditivo" else None
    return ids, utilities, capacities, edges, int(params["presupuesto_ruido_B"]), float(params["gamma"]), kind, h


def solve_v3_rule1(scenario: Mapping[str, Any]) -> V3StrategyResult:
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
    return V3StrategyResult(3, 1, "transferencia_local_una_unidad_a_vecino", result, (asdict(initial),), tuple(trace))


def solve_v3_rule2(scenario: Mapping[str, Any]) -> V3StrategyResult:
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
    return V3StrategyResult(3, 2, "busqueda_dos_mejores_alternativas", result, alternatives, path)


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


def solve_v3_rule3(scenario: Mapping[str, Any]) -> V3StrategyResult:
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
    return V3StrategyResult(3, 3, "division_en_dos_subgrafos", winner, tuple(candidates), tuple(winner["trace"]))



def run_v3_strategy(data: Mapping[str, Any], *, rule: int) -> V3StrategyResult:
    """Ejecuta una regla V3 sobre el escenario de competencia."""
    if rule not in (1, 2, 3):
        raise ValueError("rule debe ser 1, 2 o 3")
    if data.get("caso") == "control_g2_v3_competencia":
        validate_g2_v3_competition_control(data)
        scenario = data
    elif data.get("caso") == "variante_3":
        validate_g2_variant3(data)
        scenario = data["competencia"]
    else:
        raise ValueError("V3 requiere variante_3 o control_g2_v3_competencia")
    if rule == 1:
        return solve_v3_rule1(scenario)
    if rule == 2:
        return solve_v3_rule2(scenario)
    return solve_v3_rule3(scenario)


def main() -> None:
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Ejecutar reglas individuales de sustentación G2-V3")
    parser.add_argument("input", type=Path)
    parser.add_argument("--rule", type=int, choices=(1, 2, 3), required=True)
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    result = run_v3_strategy(data, rule=args.rule)
    print(json.dumps(asdict(result), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
