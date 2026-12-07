"""Heurística secuencial de referencia para G2-V2.

En cada ronda:
1. elimina nodos fallidos y nodos sin capacidad restante;
2. selecciona hasta k nodos por cobertura máxima voraz;
3. reparte el presupuesto global aún disponible entre esos nodos mediante heap;
4. conserva el presupuesto no usado para rondas posteriores.

La solución exacta conjunta de optimizacion_rondas_fallas.py se mantiene como referencia óptima
para instancias pequeñas. Esta heurística facilita comparar la estrategia voraz
por rondas con el óptimo global.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping

from .asignacion_presupuesto import greedy_allocate
from .seleccion_cobertura import greedy_max_coverage


@dataclass(frozen=True)
class G2Variant2GreedyResult:
    selected_by_round: tuple[tuple[str, ...], ...]
    allocation_by_round: tuple[tuple[int, ...], ...]
    cumulative_allocation: tuple[int, ...]
    budget_spent: int
    budget_remaining: int
    total_utility: int
    utility_by_node: tuple[int, ...]
    trace: tuple[dict[str, Any], ...]

    @property
    def asignacion_presupuesto_by_round(self) -> tuple[tuple[int, ...], ...]:
        """Alias de compatibilidad para el verificador independiente."""
        return self.allocation_by_round


def solve_g2_variant2_greedy(data: Mapping[str, Any]) -> G2Variant2GreedyResult:
    """Resuelve V2 con selección de cobertura y reparto voraz por rondas."""
    from .optimizacion_rondas_fallas import validate_g2_variant2

    validate_g2_variant2(data)
    params = data["parametros"]
    nodes = data["nodos"]
    ids = tuple(node["id"] for node in nodes)
    index = {node_id: i for i, node_id in enumerate(ids)}
    capacities = [node["presupuesto_total_nodo"] for node in nodes]
    utilities = [node["utilidad"] for node in nodes]
    covers = {node["id"]: set(node["cubre"]) for node in nodes}
    failures = data["fallas"]["por_ronda"]
    k = params["cupo_participantes_por_ronda_k"]
    total_budget = params["presupuesto_ruido_B"]

    cumulative = [0] * len(nodes)
    budget_left = total_budget
    selected_by_round = []
    allocations_by_round = []
    trace = []

    for round_number, failed_ids in enumerate(failures, start=1):
        failed = set(failed_ids)
        candidates = {
            node_id: covers[node_id]
            for i, node_id in enumerate(ids)
            if node_id not in failed and cumulative[i] < capacities[i]
        }
        selected_result = greedy_max_coverage(candidates, min(k, len(candidates)))
        selected = tuple(selected_result.selected)

        marginal_rows = []
        selected_indices = []
        for node_id in selected:
            i = index[node_id]
            selected_indices.append(i)
            current = cumulative[i]
            marginal = [
                utilities[i][amount + 1] - utilities[i][amount]
                for amount in range(current, capacities[i])
            ]
            # La utilidad es cóncava y no decreciente; los incrementos cero
            # no deben consumir el presupuesto si no mejoran el objetivo.
            while marginal and marginal[-1] <= 0:
                marginal.pop()
            marginal_rows.append(marginal)

        available_capacity = sum(len(row) for row in marginal_rows)
        amount_to_allocate = min(budget_left, available_capacity)
        if amount_to_allocate > 0 and selected:
            local = greedy_allocate(marginal_rows, amount_to_allocate)
            local_allocation = local.asignacion_presupuesto
        else:
            local_allocation = tuple(0 for _ in selected)

        round_allocation = [0] * len(nodes)
        for local_position, node_index in enumerate(selected_indices):
            amount = local_allocation[local_position]
            round_allocation[node_index] = amount
            cumulative[node_index] += amount

        spent_round = sum(round_allocation)
        budget_left -= spent_round
        selected_by_round.append(selected)
        allocations_by_round.append(tuple(round_allocation))
        trace.append({
            "ronda": round_number,
            "nodos_fallidos": sorted(failed),
            "nodos_disponibles": [node_id for node_id in ids if node_id not in failed],
            "seleccionados": list(selected),
            "ganancia_cobertura": selected_result.utility,
            "cobertura_marginal": list(selected_result.marginal_gains),
            "asignacion": list(round_allocation),
            "presupuesto_usado": spent_round,
            "presupuesto_restante": budget_left,
            "asignacion_acumulada": list(cumulative),
        })

    utility_by_node = tuple(
        utilities[i][cumulative[i]] for i in range(len(nodes))
    )
    return G2Variant2GreedyResult(
        selected_by_round=tuple(selected_by_round),
        allocation_by_round=tuple(allocations_by_round),
        cumulative_allocation=tuple(cumulative),
        budget_spent=total_budget - budget_left,
        budget_remaining=budget_left,
        total_utility=sum(utility_by_node),
        utility_by_node=utility_by_node,
        trace=tuple(trace),
    )


def result_to_dict(result: G2Variant2GreedyResult) -> dict[str, Any]:
    """Convierte el resultado inmutable a una estructura JSON serializable."""
    return asdict(result)


# ---------------------------------------------------------------------------
# Sustentación individual - Variante 2 ("Rondas con fallas")
# La función que se modifica es la que ELIGE LOS PARTICIPANTES de la ronda.
# Se implementan las tres reglas del enunciado sin alterar el comportamiento
# por defecto de solve_g2_variant2_greedy (los tests existentes siguen igual).
# ---------------------------------------------------------------------------


def _round_allocation(selected, cumulative, capacities, utilities, index, available):
    """Reparte `available` entre los nodos seleccionados.

    Devuelve (indices_de_nodos, asignacion_local, utilidad_de_la_ronda).
    """
    rows = []
    indices = []
    for node_id in selected:
        i = index[node_id]
        indices.append(i)
        row = [
            utilities[i][amount + 1] - utilities[i][amount]
            for amount in range(cumulative[i], capacities[i])
        ]
        while row and row[-1] <= 0:
            row.pop()
        rows.append(row)
    capacity_available = sum(len(row) for row in rows)
    amount = min(available, capacity_available)
    if amount > 0 and selected:
        local = greedy_allocate(rows, amount)
        return tuple(indices), local.allocation, local.utility
    return tuple(indices), tuple(0 for _ in selected), 0.0


def _coverage_marginals(selected, covers):
    covered: set = set()
    gains = []
    for node_id in selected:
        gain = len(covers[node_id] - covered)
        gains.append(gain)
        covered.update(covers[node_id])
    return gains, len(covered)


def _select_with_swap(candidates, k, cumulative, capacities, utilities, index, available):
    """Regla 1: voraz + intercambio dentro de la ronda.

    Se prueba sacar un nodo no fallido y meter otro no fallido; se acepta si la
    utilidad de la ronda sube; se repite hasta que ningun cambio mejore.
    """
    base = greedy_max_coverage(candidates, min(k, len(candidates)))
    selected = list(base.selected)

    def round_utility(selection):
        _, _, value = _round_allocation(
            tuple(selection), cumulative, capacities, utilities, index, available
        )
        return value

    current = round_utility(selected)
    improved = True
    while improved:
        improved = False
        selected_set = set(selected)
        outside = [node_id for node_id in candidates if node_id not in selected_set]
        best_value = current
        best_selection = None
        for out_node in selected:
            for in_node in outside:
                trial = [node_id for node_id in selected if node_id != out_node] + [in_node]
                value = round_utility(trial)
                if value > best_value + 1e-9:
                    best_value = value
                    best_selection = trial
        if best_selection is not None:
            selected = best_selection
            current = best_value
            improved = True
    return tuple(selected)


def _simulate_v2(data, *, schedule, selection, group_ids=None, budget_cap=None):
    """Bucle de rondas parametrizable (política de gasto + forma de elegir participantes)."""
    from .optimizacion_rondas_fallas import validate_g2_variant2

    validate_g2_variant2(data)
    params = data["parametros"]
    nodes = data["nodos"]
    ids = tuple(node["id"] for node in nodes)
    index = {node_id: i for i, node_id in enumerate(ids)}
    capacities = [node["presupuesto_total_nodo"] for node in nodes]
    utilities = [node["utilidad"] for node in nodes]
    covers = {node["id"]: set(node["cubre"]) for node in nodes}
    failures = data["fallas"]["por_ronda"]
    k = params["cupo_participantes_por_ronda_k"]
    total_budget = params["presupuesto_ruido_B"]
    rounds = params["numero_rondas"]
    start_budget = total_budget if budget_cap is None else budget_cap

    if schedule == "global":
        scheduled = None
    else:
        from .politicas_gasto_rondas import budget_schedule
        scheduled = budget_schedule(total_budget, rounds, schedule)

    cumulative = [0] * len(nodes)
    budget_left = start_budget
    carry = 0
    selected_by_round = []
    allocations_by_round = []
    trace = []

    for round_index, failed_ids in enumerate(failures):
        failed = set(failed_ids)
        candidates = {}
        for i, node_id in enumerate(ids):
            if node_id in failed or cumulative[i] >= capacities[i]:
                continue
            if group_ids is not None and node_id not in group_ids:
                continue
            candidates[node_id] = covers[node_id]

        if schedule == "global":
            available = budget_left
        else:
            available = scheduled[round_index] + carry

        if selection == "swap":
            selected = _select_with_swap(
                candidates, k, cumulative, capacities, utilities, index, available
            )
        else:
            selected = tuple(greedy_max_coverage(candidates, min(k, len(candidates))).selected)

        indices, local_allocation, _ = _round_allocation(
            selected, cumulative, capacities, utilities, index, available
        )
        round_allocation = [0] * len(nodes)
        for position, node_index in enumerate(indices):
            amount = local_allocation[position]
            round_allocation[node_index] = amount
            cumulative[node_index] += amount

        spent_round = sum(round_allocation)
        if schedule == "global":
            budget_left -= spent_round
        else:
            carry = available - spent_round

        marginal_gains, coverage = _coverage_marginals(selected, covers)
        selected_by_round.append(selected)
        allocations_by_round.append(tuple(round_allocation))
        trace.append({
            "ronda": round_index + 1,
            "nodos_fallidos": sorted(failed),
            "nodos_disponibles": [node_id for node_id in ids if node_id not in failed],
            "seleccionados": list(selected),
            "ganancia_cobertura": coverage,
            "cobertura_marginal": marginal_gains,
            "asignacion": list(round_allocation),
            "presupuesto_usado": spent_round,
            "presupuesto_restante": budget_left if schedule == "global" else carry,
            "asignacion_acumulada": list(cumulative),
        })

    utility_by_node = tuple(utilities[i][cumulative[i]] for i in range(len(nodes)))
    total_spent = sum(sum(row) for row in allocations_by_round)
    return G2Variant2GreedyResult(
        selected_by_round=tuple(selected_by_round),
        allocation_by_round=tuple(allocations_by_round),
        cumulative_allocation=tuple(cumulative),
        budget_spent=total_spent,
        budget_remaining=total_budget - total_spent,
        total_utility=sum(utility_by_node),
        utility_by_node=utility_by_node,
        trace=tuple(trace),
    )


def solve_g2_variant2_regla1(data):
    """Regla 1: el voraz de la ronda se mejora por intercambios entre nodos no fallidos."""
    return _simulate_v2(data, schedule="global", selection="swap")


def solve_g2_variant2_regla2(data):
    """Regla 2: dos planes por ronda (gasto uniforme y concentrado al inicio); gana el mejor."""
    from .optimizacion_rondas_fallas import validate_g2_variant2

    validate_g2_variant2(data)
    uniform = _simulate_v2(data, schedule="uniform", selection="greedy")
    front_loaded = _simulate_v2(data, schedule="front_loaded", selection="greedy")
    return uniform if uniform.total_utility >= front_loaded.total_utility else front_loaded


def solve_g2_variant2_regla3(data):
    """Regla 3: se parte el conjunto de nodos en dos; cada grupo corre con la mitad del presupuesto."""
    from .optimizacion_rondas_fallas import validate_g2_variant2

    validate_g2_variant2(data)
    ids = [node["id"] for node in data["nodos"]]
    half = len(ids) // 2
    group_a = set(ids[:half]) if half > 0 else set()
    group_b = set(ids[half:])
    budget_cap = data["parametros"]["presupuesto_ruido_B"] // 2
    results = []
    if group_a:
        results.append(_simulate_v2(data, schedule="global", selection="greedy",
                                     group_ids=group_a, budget_cap=budget_cap))
    if group_b:
        results.append(_simulate_v2(data, schedule="global", selection="greedy",
                                     group_ids=group_b, budget_cap=budget_cap))
    return max(results, key=lambda result: result.total_utility)


_REGLA_SOLVERS = {
    1: solve_g2_variant2_regla1,
    2: solve_g2_variant2_regla2,
    3: solve_g2_variant2_regla3,
}


def main(argv=None):
    import argparse
    import json
    from pathlib import Path

    from .verificacion_independiente import _verify_v2_greedy

    parser = argparse.ArgumentParser(
        description="Sustentación individual V2: ejecuta una regla sobre rondas con fallas."
    )
    parser.add_argument("input", help="JSON de entrada (p.ej. datos/suministrados/rondas_con_fallas.json)")
    parser.add_argument("--regla", type=int, choices=[1, 2, 3], required=True)
    parser.add_argument("--output", type=Path, help="Ruta para guardar el informe JSON")
    args = parser.parse_args(argv)

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    result = _REGLA_SOLVERS[args.regla](data)
    verification = _verify_v2_greedy(data, result)
    report = {"regla": args.regla, "verificacion": verification, "resultado": asdict(result)}
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {
        "regla": args.regla,
        "valido": verification["valido"],
        "utilidad_total": result.total_utility,
        "presupuesto_gastado": result.budget_spent,
        "presupuesto_restante": result.budget_remaining,
        "participantes_por_ronda": [list(selection) for selection in result.selected_by_round],
        "utilidad_por_nodo": list(result.utility_by_node),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    main()
