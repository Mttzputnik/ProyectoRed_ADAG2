"""Heurística de mejora por transferencias para G2-V3 competencia.

Parte de la solución voraz y explora transferencias completas de 1..x_i
unidades entre pares de nodos. La transferencia de bloque evita quedar
atrapado en el valle de utilidad del control oficial de dos nodos.
No se presenta como algoritmo exacto ni con garantía universal.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping

from .optimizacion_interacciones_grafo import (
    G2Variant3Solution, _objective, _prepare, _solve_greedy,
)


@dataclass(frozen=True)
class CompetitionHeuristicResult:
    greedy: G2Variant3Solution
    improved: G2Variant3Solution
    transfers: tuple[dict[str, Any], ...]


def solve_competition_local_search(
    scenario: Mapping[str, Any],
    *,
    max_iterations: int | None = None,
) -> CompetitionHeuristicResult:
    """Mejora la asignación voraz mediante el mejor traslado factible entre nodos."""
    ids, utilities, capacities, edges, _ = _prepare(scenario)
    params = scenario["parametros"]
    budget = params["presupuesto_ruido_B"]
    gamma = float(params["gamma"])
    greedy = _solve_greedy(scenario, "competencia")
    allocation = list(greedy.allocation)
    current = float(greedy.total_utility)
    trace: list[dict[str, Any]] = []
    if max_iterations is None:
        max_iterations = max(1, budget * max(1, len(ids)) ** 2)
    if isinstance(max_iterations, bool) or not isinstance(max_iterations, int) or max_iterations < 0:
        raise ValueError("max_iterations debe ser entero no negativo")

    for iteration in range(max_iterations):
        best: tuple[float, int, int, int, tuple[int, ...]] | None = None
        for source in range(len(ids)):
            if allocation[source] <= 0:
                continue
            for target in range(len(ids)):
                if source == target or allocation[target] >= capacities[target]:
                    continue
                max_transfer = min(allocation[source], capacities[target] - allocation[target])
                for amount in range(1, max_transfer + 1):
                    candidate = allocation.copy()
                    candidate[source] -= amount
                    candidate[target] += amount
                    candidate_tuple = tuple(candidate)
                    value = _objective(candidate_tuple, utilities, edges, gamma, "competencia", None)
                    gain = value - current
                    if gain > 1e-12:
                        row = (gain, -source, -target, amount, candidate_tuple)
                        if best is None or row[:4] > best[:4]:
                            best = row
        if best is None:
            break
        gain, neg_source, neg_target, amount, candidate_tuple = best
        source, target = -neg_source, -neg_target
        before = current
        allocation = list(candidate_tuple)
        current += gain
        trace.append({
            "iteracion": iteration + 1,
            "origen": ids[source],
            "destino": ids[target],
            "unidades_transferidas": amount,
            "utilidad_anterior": before,
            "ganancia": gain,
            "utilidad_nueva": current,
            "asignacion": dict(zip(ids, allocation)),
        })

    used = sum(allocation)
    improved = G2Variant3Solution(
        allocation=tuple(allocation),
        total_utility=current,
        budget_used=used,
        budget_remaining=budget - used,
        trace=tuple(trace),
    )
    return CompetitionHeuristicResult(greedy=greedy, improved=improved, transfers=tuple(trace))


def result_to_dict(result: CompetitionHeuristicResult) -> dict[str, Any]:
    return asdict(result)
