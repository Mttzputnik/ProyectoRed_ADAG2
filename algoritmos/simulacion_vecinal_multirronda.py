"""Extensión experimental de influencia vecinal a múltiples rondas con fallas.

No reemplaza G2-V2 ni los escenarios aditivo/competencia de G2-V3. En este
contrato, cada ronda resuelve la asignación vecinal sobre el subgrafo activo;
las capacidades se consumen acumulativamente y los fallos se generan con
semilla reproducible.
"""
from __future__ import annotations

import random
from typing import Mapping, Sequence

from .asignacion_influencia_vecinal import (
    build_neighbors, greedy_neighbor_allocate, local_search_neighbor_allocate,
    neighbor_utility,
)


def simulate_neighbor_rounds(
    nodes: Sequence[Mapping],
    edges: Sequence[Mapping],
    *,
    rounds: int,
    budget_per_round: int,
    alpha: float = 0.3,
    failure_probability: float = 0.0,
    seed: int = 2026,
) -> dict:
    if isinstance(rounds, bool) or not isinstance(rounds, int) or rounds < 1:
        raise ValueError("rounds debe ser un entero positivo")
    if isinstance(budget_per_round, bool) or not isinstance(budget_per_round, int) or budget_per_round < 0:
        raise ValueError("budget_per_round debe ser un entero no negativo")
    if not 0 <= failure_probability <= 1:
        raise ValueError("failure_probability debe estar en [0,1]")
    ids = [node["id"] for node in nodes]
    if len(ids) != len(set(ids)) or not ids:
        raise ValueError("Los nodos deben tener identificadores únicos y no vacíos")
    index = {node_id: i for i, node_id in enumerate(ids)}
    all_edges = []
    for edge in edges:
        if edge["u"] not in index or edge["v"] not in index:
            raise ValueError("Una arista referencia un nodo inexistente")
        all_edges.append((index[edge["u"]], index[edge["v"]], edge["peso"]))
    full_graph = build_neighbors(len(nodes), all_edges)
    coefficients = [float(node["coeficiente"]) for node in nodes]
    remaining = [int(node["capacidad"]) for node in nodes]
    rng = random.Random(seed)
    cumulative = [0] * len(nodes)
    records = []

    for round_number in range(1, rounds + 1):
        active = [i for i in range(len(nodes)) if rng.random() >= failure_probability and remaining[i] > 0]
        local_index = {global_i: local_i for local_i, global_i in enumerate(active)}
        local_edges = []
        for i in active:
            for j, weight in full_graph[i]:
                if j in local_index and i < j:
                    local_edges.append((local_index[i], local_index[j], weight))
        local_graph = build_neighbors(len(active), local_edges)
        local_coefficients = [coefficients[i] for i in active]
        local_capacities = [remaining[i] for i in active]
        greedy = greedy_neighbor_allocate(local_coefficients, local_graph, local_capacities,
                                          budget_per_round, alpha=alpha)
        local = local_search_neighbor_allocate(local_coefficients, local_graph, local_capacities,
                                                budget_per_round, alpha=alpha)
        chosen = local if local.total_utility > greedy.total_utility + 1e-12 else greedy
        round_allocation = [0] * len(nodes)
        for local_i, global_i in enumerate(active):
            amount = chosen.allocation[local_i]
            round_allocation[global_i] = amount
            remaining[global_i] -= amount
            cumulative[global_i] += amount
        records.append({
            "round": round_number, "active_nodes": [ids[i] for i in active],
            "allocation": {ids[i]: round_allocation[i] for i in range(len(ids))},
            "round_utility": chosen.total_utility,
            "greedy_utility": greedy.total_utility,
            "local_search_utility": local.total_utility,
            "cumulative_allocation": {ids[i]: cumulative[i] for i in range(len(ids))},
            "remaining_capacity": {ids[i]: remaining[i] for i in range(len(ids))},
        })
    return {"model": "V3_NEIGHBOR_ROUNDS_EXPERIMENTAL", "seed": seed,
            "failure_probability": failure_probability, "alpha": alpha,
            "rounds": records, "total_allocated": sum(cumulative),
            "cumulative_allocation": {ids[i]: cumulative[i] for i in range(len(ids))}}
