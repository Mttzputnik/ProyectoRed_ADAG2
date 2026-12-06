"""Asignación con influencia entre vecinos (modelo V3 de la referencia).

Al asignar unidades al nodo j, también aumenta la entrada efectiva de sus
vecinos. La utilidad es U(x) = sum_i a_i * g(y_i), donde
y_i = x_i + alpha * sum_{j vecino de i} w_ij * x_j.

Con g creciente y cóncava, pesos no negativos y alpha >= 0, las ganancias
marginales presentan rendimientos decrecientes. Se implementan un voraz lazy
greedy y un óptimo exacto de enumeración para instancias pequeñas.
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from numbers import Integral, Real
from typing import Callable, Iterable, Sequence


UtilityFunction = Callable[[float], float]


@dataclass(frozen=True)
class NeighborAllocationResult:
    allocation: tuple[int, ...]
    total_utility: float
    budget_used: int
    budget_remaining: int
    trace: tuple[dict, ...]

    @property
    def asignacion_presupuesto(self) -> tuple[int, ...]:
        """Alias de compatibilidad con consumidores anteriores."""
        return self.allocation


def build_neighbors(
    n_nodes: int,
    edges: Iterable[tuple[int, int, float]],
) -> tuple[tuple[tuple[int, float], ...], ...]:
    """Construye listas de adyacencia simétricas desde aristas no dirigidas."""
    if isinstance(n_nodes, bool) or not isinstance(n_nodes, Integral) or n_nodes < 0:
        raise ValueError("n_nodes debe ser un entero no negativo")
    adjacency: list[list[tuple[int, float]]] = [[] for _ in range(n_nodes)]
    seen: set[frozenset[int]] = set()
    for edge in edges:
        if len(edge) != 3:
            raise ValueError("Cada arista debe ser una tupla (u, v, peso)")
        u, v, weight = edge
        if (isinstance(u, bool) or not isinstance(u, Integral)
                or isinstance(v, bool) or not isinstance(v, Integral)
                or not 0 <= u < n_nodes or not 0 <= v < n_nodes):
            raise ValueError("La arista referencia un nodo inexistente")
        if u == v:
            raise ValueError("No se permiten lazos")
        if (isinstance(weight, bool) or not isinstance(weight, Real)
                or not math.isfinite(float(weight)) or weight <= 0):
            raise ValueError("El peso de cada arista debe ser positivo y finito")
        key = frozenset((int(u), int(v)))
        if key in seen:
            raise ValueError(f"Arista duplicada: {u}-{v}")
        seen.add(key)
        w = float(weight)
        adjacency[int(u)].append((int(v), w))
        adjacency[int(v)].append((int(u), w))
    return tuple(tuple(sorted(row)) for row in adjacency)


def _validate(
    coefficients: Sequence[float],
    neighbors: Sequence[Sequence[tuple[int, float]]],
    capacities: Sequence[int],
    budget: int,
    alpha: float,
) -> None:
    n = len(coefficients)
    if len(neighbors) != n or len(capacities) != n:
        raise ValueError("coefficients, neighbors y capacities deben tener la misma longitud")
    if isinstance(budget, bool) or not isinstance(budget, Integral) or budget < 0:
        raise ValueError("budget debe ser un entero no negativo")
    if (isinstance(alpha, bool) or not isinstance(alpha, Real)
            or not math.isfinite(float(alpha)) or alpha < 0):
        raise ValueError("alpha debe ser finito y no negativo")
    for i, coefficient in enumerate(coefficients):
        if (isinstance(coefficient, bool) or not isinstance(coefficient, Real)
                or not math.isfinite(float(coefficient)) or coefficient <= 0):
            raise ValueError(f"El coeficiente a[{i}] debe ser positivo y finito")
        if (isinstance(capacities[i], bool) or not isinstance(capacities[i], Integral)
                or capacities[i] < 0):
            raise ValueError(f"La capacidad r[{i}] debe ser un entero no negativo")
        for neighbor, weight in neighbors[i]:
            if (isinstance(neighbor, bool) or not isinstance(neighbor, Integral)
                    or not 0 <= neighbor < n or neighbor == i):
                raise ValueError(f"Vecino inválido en la lista del nodo {i}")
            if (isinstance(weight, bool) or not isinstance(weight, Real)
                    or not math.isfinite(float(weight)) or weight <= 0):
                raise ValueError(f"Peso inválido en la lista del nodo {i}")
        neighbor_ids = [neighbor for neighbor, _ in neighbors[i]]
        if len(neighbor_ids) != len(set(neighbor_ids)):
            raise ValueError(f"Vecino duplicado en la lista del nodo {i}")
    for i, row in enumerate(neighbors):
        for j, weight in row:
            reverse = dict(neighbors[j]).get(i)
            if reverse is None or not math.isclose(float(reverse), float(weight), rel_tol=1e-12, abs_tol=1e-12):
                raise ValueError(f"La adyacencia debe ser simétrica: falta {j}->{i}")


def effective_inputs(
    allocation: Sequence[int],
    neighbors: Sequence[Sequence[tuple[int, float]]],
    alpha: float,
) -> tuple[float, ...]:
    """Calcula y_i = x_i + alpha * sum_j w_ij*x_j."""
    effective = [float(value) for value in allocation]
    for source, amount in enumerate(allocation):
        if amount:
            for target, weight in neighbors[source]:
                effective[target] += alpha * weight * amount
    return tuple(effective)


def neighbor_utility(
    allocation: Sequence[int],
    coefficients: Sequence[float],
    neighbors: Sequence[Sequence[tuple[int, float]]],
    alpha: float,
    g: UtilityFunction = math.log1p,
) -> float:
    """Recalcula la función objetivo desde cero."""
    effective = effective_inputs(allocation, neighbors, alpha)
    return math.fsum(
        float(coefficient) * g(value)
        for coefficient, value in zip(coefficients, effective)
    )


def _marginal_gain(
    node: int,
    effective: Sequence[float],
    coefficients: Sequence[float],
    neighbors: Sequence[Sequence[tuple[int, float]]],
    alpha: float,
    g: UtilityFunction,
) -> float:
    gain = coefficients[node] * (
        g(effective[node] + 1.0) - g(effective[node])
    )
    for target, weight in neighbors[node]:
        delta = alpha * weight
        gain += coefficients[target] * (
            g(effective[target] + delta) - g(effective[target])
        )
    return float(gain)


def greedy_neighbor_allocate(
    coefficients: Sequence[float],
    neighbors: Sequence[Sequence[tuple[int, float]]],
    capacities: Sequence[int],
    budget: int,
    *,
    alpha: float = 0.1,
    g: UtilityFunction = math.log1p,
) -> NeighborAllocationResult:
    """Voraz lazy greedy de una unidad por iteración, con efecto de vecinos."""
    _validate(coefficients, neighbors, capacities, budget, alpha)
    if not callable(g):
        raise ValueError("g debe ser una función")
    n = len(coefficients)
    allocation = [0] * n
    effective = [0.0] * n
    heap = [
        (-_marginal_gain(i, effective, coefficients, neighbors, alpha, g), i)
        for i in range(n) if capacities[i] > 0
    ]
    heapq.heapify(heap)
    trace: list[dict] = []
    total = 0.0
    units_limit = min(int(budget), sum(capacities))

    for unit in range(1, units_limit + 1):
        reevaluations = 0
        chosen = None
        chosen_gain = 0.0
        while heap:
            _, node = heapq.heappop(heap)
            gain = _marginal_gain(node, effective, coefficients, neighbors, alpha, g)
            reevaluations += 1
            if not heap or gain >= -heap[0][0] - 1e-12:
                chosen = node
                chosen_gain = gain
                break
            heapq.heappush(heap, (-gain, node))

        if chosen is None or chosen_gain <= 0:
            break

        allocation[chosen] += 1
        total += chosen_gain
        effective[chosen] += 1.0
        neighbor_effects = []
        for target, weight in neighbors[chosen]:
            delta = alpha * weight
            effective[target] += delta
            if delta:
                neighbor_effects.append((target, delta))

        if allocation[chosen] < capacities[chosen]:
            next_gain = _marginal_gain(
                chosen, effective, coefficients, neighbors, alpha, g
            )
            heapq.heappush(heap, (-next_gain, chosen))

        trace.append({
            "unidad": unit,
            "nodo": chosen,
            "ganancia_marginal": chosen_gain,
            "unidades_acumuladas": allocation[chosen],
            "utilidad_acumulada": total,
            "reevaluaciones": reevaluations,
            "efecto_vecinos": neighbor_effects,
        })

    used = sum(allocation)
    return NeighborAllocationResult(
        allocation=tuple(allocation),
        total_utility=neighbor_utility(allocation, coefficients, neighbors, alpha, g),
        budget_used=used,
        budget_remaining=int(budget) - used,
        trace=tuple(trace),
    )


def exact_neighbor_allocate(
    coefficients: Sequence[float],
    neighbors: Sequence[Sequence[tuple[int, float]]],
    capacities: Sequence[int],
    budget: int,
    *,
    alpha: float = 0.1,
    g: UtilityFunction = math.log1p,
    max_allocations: int = 200_000,
) -> NeighborAllocationResult:
    """Óptimo exacto por enumeración; solo para instancias pequeñas."""
    _validate(coefficients, neighbors, capacities, budget, alpha)
    if (isinstance(max_allocations, bool) or not isinstance(max_allocations, Integral)
            or max_allocations < 1):
        raise ValueError("max_allocations debe ser un entero positivo")
    if not callable(g):
        raise ValueError("g debe ser una función")

    n = len(coefficients)
    allocation = [0] * n
    best_allocation: tuple[int, ...] | None = None
    best_value = -math.inf
    explored = 0

    def visit(index: int, remaining: int) -> None:
        nonlocal explored, best_allocation, best_value
        if index == n:
            explored += 1
            if explored > max_allocations:
                raise ValueError(
                    f"La enumeración exacta superó max_allocations={max_allocations}"
                )
            candidate = tuple(allocation)
            value = neighbor_utility(candidate, coefficients, neighbors, alpha, g)
            if value > best_value + 1e-12:
                best_value = value
                best_allocation = candidate
            elif abs(value - best_value) <= 1e-12 and best_allocation is not None:
                if (sum(candidate), candidate) < (sum(best_allocation), best_allocation):
                    best_allocation = candidate
            return

        for amount in range(min(capacities[index], remaining) + 1):
            allocation[index] = amount
            visit(index + 1, remaining - amount)
        allocation[index] = 0

    visit(0, int(budget))
    assert best_allocation is not None
    used = sum(best_allocation)
    return NeighborAllocationResult(
        allocation=best_allocation,
        total_utility=best_value,
        budget_used=used,
        budget_remaining=int(budget) - used,
        trace=(),
    )


def local_search_neighbor_allocate(
    coefficients: Sequence[float],
    neighbors: Sequence[Sequence[tuple[int, float]]],
    capacities: Sequence[int],
    budget: int,
    *,
    alpha: float = 0.1,
    g: UtilityFunction = math.log1p,
    max_iterations: int = 10_000,
) -> NeighborAllocationResult:
    """Mejora una solución greedy mediante intercambios locales de una unidad."""
    _validate(coefficients, neighbors, capacities, budget, alpha)
    if isinstance(max_iterations, bool) or not isinstance(max_iterations, Integral) or max_iterations < 1:
        raise ValueError("max_iterations debe ser un entero positivo")
    if not callable(g):
        raise ValueError("g debe ser una función")
    initial = greedy_neighbor_allocate(coefficients, neighbors, capacities, budget,
                                       alpha=alpha, g=g)
    allocation = list(initial.allocation)
    current = neighbor_utility(allocation, coefficients, neighbors, alpha, g)
    trace: list[dict] = []
    for iteration in range(1, int(max_iterations) + 1):
        best_move = None
        best_value = current
        for donor, amount in enumerate(allocation):
            if amount <= 0:
                continue
            for receiver, capacity in enumerate(capacities):
                if receiver == donor or allocation[receiver] >= capacity:
                    continue
                allocation[donor] -= 1
                allocation[receiver] += 1
                candidate = neighbor_utility(allocation, coefficients, neighbors, alpha, g)
                allocation[receiver] -= 1
                allocation[donor] += 1
                if candidate > best_value + 1e-12:
                    best_value = candidate
                    best_move = (donor, receiver)
        if best_move is None:
            break
        donor, receiver = best_move
        allocation[donor] -= 1
        allocation[receiver] += 1
        previous = current
        current = best_value
        trace.append({"iteracion": iteration, "desde": donor, "hacia": receiver,
                      "utilidad_anterior": previous, "utilidad_nueva": current})
    used = sum(allocation)
    return NeighborAllocationResult(tuple(allocation),
        neighbor_utility(allocation, coefficients, neighbors, alpha, g),
        used, int(budget) - used, tuple(trace))


def concave_tangent_upper_bound(
    allocation: Sequence[int],
    coefficients: Sequence[float],
    neighbors: Sequence[Sequence[tuple[int, float]]],
    capacities: Sequence[int],
    budget: int,
    *,
    alpha: float = 0.1,
    g: UtilityFunction = math.log1p,
    g_prime: UtilityFunction | None = None,
) -> float:
    """Cota superior válida mediante la tangente de la relajación cóncava.

    La tangente de una función cóncava domina globalmente a la función. Se
    maximiza esa aproximación lineal sobre la relajación continua del conjunto
    factible, obteniendo una cota superior del óptimo entero.
    """
    _validate(coefficients, neighbors, capacities, budget, alpha)
    if len(allocation) != len(coefficients):
        raise ValueError("allocation debe tener la misma longitud que coefficients")
    if not callable(g):
        raise ValueError("g debe ser una función")
    if g_prime is None:
        if g is not math.log1p:
            raise ValueError("Para una utilidad distinta de math.log1p debe proporcionarse g_prime")
        g_prime = lambda value: 1.0 / (1.0 + value)
    if not callable(g_prime):
        raise ValueError("g_prime debe ser una función")
    if any(isinstance(x, bool) or not isinstance(x, Integral)
           or x < 0 or x > capacities[i] for i, x in enumerate(allocation)):
        raise ValueError("allocation debe ser entera y respetar capacidades")
    if sum(allocation) > budget:
        raise ValueError("allocation excede el presupuesto")
    effective = effective_inputs(allocation, neighbors, alpha)
    base_value = neighbor_utility(allocation, coefficients, neighbors, alpha, g)
    gradients = []
    for node in range(len(coefficients)):
        derivative = float(g_prime(effective[node]))
        if not math.isfinite(derivative) or derivative < 0:
            raise ValueError("g_prime debe devolver derivadas finitas y no negativas")
        gradient = float(coefficients[node]) * derivative
        for target, weight in neighbors[node]:
            target_derivative = float(g_prime(effective[target]))
            if not math.isfinite(target_derivative) or target_derivative < 0:
                raise ValueError("g_prime debe devolver derivadas finitas y no negativas")
            gradient += alpha * weight * float(coefficients[target]) * target_derivative
        gradients.append(gradient)
    # Maximiza la tangente lineal sobre 0 <= z_i <= c_i, sum(z_i) <= B.
    remaining = float(budget)
    linear_max = 0.0
    for node in sorted(range(len(coefficients)), key=lambda i: (-gradients[i], i)):
        amount = min(float(capacities[node]), remaining)
        linear_max += gradients[node] * amount
        remaining -= amount
        if remaining <= 0:
            break
    tangent_at_allocation = math.fsum(
        gradients[i] * float(allocation[i]) for i in range(len(coefficients))
    )
    return base_value + linear_max - tangent_at_allocation
