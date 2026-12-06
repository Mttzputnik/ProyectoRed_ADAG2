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
