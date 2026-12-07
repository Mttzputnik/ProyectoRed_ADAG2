"""Políticas de gasto para G2-V2 según la guía de segunda entrega 2026-B.

Se comparan gasto uniforme floor(B/T) y gasto concentrado al inicio,
proporcional a T-t+1. El remanente de cada ronda se acumula y pasa a la
siguiente. Las fallas son independientes por nodo/ronda y reproducibles.
"""
from __future__ import annotations

import math
import random
from dataclasses import asdict, dataclass
from typing import Any, Mapping

from .optimizacion_rondas_fallas import validate_g2_variant2
from .seleccion_cobertura import greedy_max_coverage
from .asignacion_presupuesto import greedy_allocate


@dataclass(frozen=True)
class RoundPolicyResult:
    policy: str
    seed: int
    failure_probability: float
    scheduled_budgets: tuple[int, ...]
    unprogrammed_budget: int
    selected_by_round: tuple[tuple[str, ...], ...]
    allocation_by_round: tuple[tuple[int, ...], ...]
    cumulative_allocation: tuple[int, ...]
    total_utility: int
    budget_spent: int
    budget_remaining: int
    trace: tuple[dict[str, Any], ...]


def budget_schedule(total_budget: int, rounds: int, policy: str) -> tuple[int, ...]:
    """Devuelve el presupuesto programado; el no gastado se transfiere aparte."""
    if isinstance(total_budget, bool) or not isinstance(total_budget, int) or total_budget < 0:
        raise ValueError("total_budget debe ser entero no negativo")
    if isinstance(rounds, bool) or not isinstance(rounds, int) or rounds < 1:
        raise ValueError("rounds debe ser entero positivo")
    if policy == "uniform":
        amount = total_budget // rounds
        return tuple(amount for _ in range(rounds))
    if policy != "front_loaded":
        raise ValueError("policy debe ser 'uniform' o 'front_loaded'")
    weights = list(range(rounds, 0, -1))
    weight_sum = sum(weights)
    raw = [total_budget * weight / weight_sum for weight in weights]
    allocated = [math.floor(value) for value in raw]
    remainder = total_budget - sum(allocated)
    order = sorted(range(rounds), key=lambda i: (-(raw[i] - allocated[i]), i))
    for index in order[:remainder]:
        allocated[index] += 1
    return tuple(allocated)


def solve_round_policy(
    data: Mapping[str, Any],
    *,
    policy: str,
    failure_probability: float,
    seed: int = 2026,
) -> RoundPolicyResult:
    """Ejecuta una política de gasto con selección por cobertura y asignación heap."""
    validate_g2_variant2(data)
    if isinstance(failure_probability, bool) or not isinstance(failure_probability, (int, float)):
        raise ValueError("failure_probability debe estar en [0,1]")
    if not math.isfinite(float(failure_probability)) or not 0 <= failure_probability <= 1:
        raise ValueError("failure_probability debe estar en [0,1]")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed debe ser entero")

    params = data["parametros"]
    nodes = data["nodos"]
    ids = tuple(node["id"] for node in nodes)
    index = {node_id: i for i, node_id in enumerate(ids)}
    capacities = tuple(node["presupuesto_total_nodo"] for node in nodes)
    utilities = tuple(tuple(node["utilidad"]) for node in nodes)
    covers = {node["id"]: set(node["cubre"]) for node in nodes}
    rounds = params["numero_rondas"]
    k = params["cupo_participantes_por_ronda_k"]
    total_budget = params["presupuesto_ruido_B"]
    scheduled = budget_schedule(total_budget, rounds, policy)
    unprogrammed = total_budget - sum(scheduled)

    rng = random.Random(seed)
    cumulative = [0] * len(nodes)
    carry = 0
    selected_by_round: list[tuple[str, ...]] = []
    allocation_by_round: list[tuple[int, ...]] = []
    trace: list[dict[str, Any]] = []

    for round_index in range(rounds):
        failed = {node_id for node_id in ids if rng.random() < failure_probability}
        candidates = {
            node_id: covers[node_id]
            for i, node_id in enumerate(ids)
            if node_id not in failed and cumulative[i] < capacities[i]
        }
        selection = greedy_max_coverage(candidates, min(k, len(candidates)))
        selected = tuple(selection.selected)
        carry_in = carry
        available = scheduled[round_index] + carry_in
        selected_indices = [index[node_id] for node_id in selected]
        marginal_rows = []
        for i in selected_indices:
            marginal_rows.append([
                utilities[i][amount + 1] - utilities[i][amount]
                for amount in range(cumulative[i], capacities[i])
            ])
        capacity_available = sum(len(row) for row in marginal_rows)
        amount = min(available, capacity_available)
        local = greedy_allocate(marginal_rows, amount) if amount else None
        round_allocation = [0] * len(nodes)
        if local is not None:
            for position, node_index in enumerate(selected_indices):
                value = local.allocation[position]
                round_allocation[node_index] = value
                cumulative[node_index] += value
        spent = sum(round_allocation)
        carry = available - spent
        selected_by_round.append(selected)
        allocation_by_round.append(tuple(round_allocation))
        trace.append({
            "ronda": round_index + 1,
            "fallidos": sorted(failed),
            "activos": [node_id for node_id in ids if node_id not in failed],
            "seleccionados": list(selected),
            "ganancia_cobertura": selection.utility,
            "presupuesto_programado": scheduled[round_index],
            "presupuesto_no_programado": unprogrammed,
            "remanente_heredado": carry_in,
            "presupuesto_disponible": available,
            "capacidad_seleccionada": capacity_available,
            "asignacion": round_allocation,
            "presupuesto_gastado": spent,
            "remanente_trasladado": carry,
            "asignacion_acumulada": list(cumulative),
        })

    total_spent = sum(sum(row) for row in allocation_by_round)
    total_utility = sum(utilities[i][cumulative[i]] for i in range(len(nodes)))
    return RoundPolicyResult(
        policy=policy,
        seed=seed,
        failure_probability=float(failure_probability),
        scheduled_budgets=scheduled,
        unprogrammed_budget=unprogrammed,
        selected_by_round=tuple(selected_by_round),
        allocation_by_round=tuple(allocation_by_round),
        cumulative_allocation=tuple(cumulative),
        total_utility=total_utility,
        budget_spent=total_spent,
        budget_remaining=total_budget - total_spent,
        trace=tuple(trace),
    )


def result_to_dict(result: RoundPolicyResult) -> dict[str, Any]:
    return asdict(result)
