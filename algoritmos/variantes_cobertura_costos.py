"""Variantes A y B para cobertura máxima con presupuesto de participación.

Las dos heurísticas trabajan sobre una función de cobertura monótona y submodular.
A combina el voraz por razón ganancia/costo con el mejor singleton.
B enumera semillas de hasta tres nodos y completa las semillas de tamaño tres
con el voraz por razón. La referencia exacta sigue siendo independiente.
"""
from __future__ import annotations

from itertools import combinations
from math import isfinite
from numbers import Real
from typing import Hashable, Mapping

from .seleccion_cobertura import SelectionResult, coverage_utility


def _validate(
    sets_by_node: Mapping[Hashable, set],
    costs: Mapping[Hashable, Real],
    budget: Real,
) -> None:
    if isinstance(budget, bool) or not isinstance(budget, Real) or not isfinite(float(budget)) or budget < 0:
        raise ValueError("budget debe ser un número real finito no negativo")
    for node in sets_by_node:
        cost = costs.get(node)
        if (isinstance(cost, bool) or not isinstance(cost, Real)
                or not isfinite(float(cost)) or cost <= 0):
            raise ValueError(f"El costo de {node} debe ser positivo y finito")


def _greedy_ratio(
    sets_by_node: Mapping[Hashable, set],
    costs: Mapping[Hashable, Real],
    budget: Real,
    seed: tuple[Hashable, ...] = (),
) -> SelectionResult:
    selected = list(seed)
    covered: set = set()
    spent = 0.0
    gains: list[float] = []
    for node in seed:
        gain = len(sets_by_node[node] - covered)
        gains.append(float(gain))
        covered.update(sets_by_node[node])
        spent += float(costs[node])

    remaining = [node for node in sets_by_node if node not in selected]
    while remaining:
        feasible = [node for node in remaining if spent + costs[node] <= budget]
        if not feasible:
            break
        # Orden estable: en empate se conserva el primer nodo de la entrada.
        # El orden de entrada desempata de forma estable, como en la referencia.
        best = max(
            feasible,
            key=lambda node: len(sets_by_node[node] - covered) / float(costs[node]),
        )
        gain = len(sets_by_node[best] - covered)
        if gain <= 0:
            break
        selected.append(best)
        gains.append(float(gain))
        covered.update(sets_by_node[best])
        spent += float(costs[best])
        remaining.remove(best)
    return SelectionResult(tuple(selected), float(len(covered)), tuple(gains))


def budgeted_coverage_algorithm_a(
    sets_by_node: Mapping[Hashable, set],
    costs: Mapping[Hashable, Real],
    budget: Real,
) -> SelectionResult:
    """Algoritmo A: mejor entre voraz por razón y mejor nodo individual."""
    _validate(sets_by_node, costs, budget)
    feasible = [node for node in sets_by_node if costs[node] <= budget]
    greedy = _greedy_ratio(sets_by_node, costs, budget)
    if not feasible:
        return greedy
    singleton = max(
        feasible,
        key=lambda node: (len(sets_by_node[node]), -list(sets_by_node).index(node)),
    )
    singleton_result = SelectionResult(
        (singleton,), float(len(sets_by_node[singleton])), (float(len(sets_by_node[singleton])),)
    )
    return singleton_result if singleton_result.utility > greedy.utility else greedy


def budgeted_coverage_algorithm_b(
    sets_by_node: Mapping[Hashable, set],
    costs: Mapping[Hashable, Real],
    budget: Real,
    *,
    max_seed_combinations: int = 100_000,
) -> SelectionResult:
    """Algoritmo B: enumeración parcial hasta semillas de tamaño tres.

    Se consideran todas las semillas factibles de tamaño uno y dos. Cada semilla
    factible de tamaño tres se completa con voraz por razón. El límite evita que
    una entrada grande dispare accidentalmente una enumeración cúbica desmedida.
    """
    _validate(sets_by_node, costs, budget)
    if (isinstance(max_seed_combinations, bool)
            or not isinstance(max_seed_combinations, int)
            or max_seed_combinations < 1):
        raise ValueError("max_seed_combinations debe ser un entero positivo")

    nodes = list(sets_by_node)
    triple_count = len(nodes) * (len(nodes) - 1) * (len(nodes) - 2) // 6
    if triple_count > max_seed_combinations:
        raise ValueError(
            f"Algoritmo B requiere revisar {triple_count} semillas de tamaño 3; "
            f"el límite es {max_seed_combinations}"
        )

    best = SelectionResult((), 0.0, ())
    for size in (1, 2):
        for seed in combinations(nodes, size):
            if sum(float(costs[node]) for node in seed) > budget:
                continue
            candidate = _greedy_ratio(sets_by_node, costs, budget, seed)
            if candidate.utility > best.utility:
                best = candidate

    if len(nodes) >= 3:
        for seed in combinations(nodes, 3):
            if sum(float(costs[node]) for node in seed) > budget:
                continue
            candidate = _greedy_ratio(sets_by_node, costs, budget, seed)
            if candidate.utility > best.utility:
                best = candidate
    return best
