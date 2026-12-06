"""Relajación continua y cotas superiores para influencia vecinal.

La cota se obtiene de la tangente de una función objetivo cóncava. El método
Frank-Wolfe maximiza la función cóncava sobre el politopo de presupuesto y
capacidades; en cada iteración se conserva la menor cota tangente encontrada.
"""
from __future__ import annotations

import math
from typing import Sequence

from .asignacion_influencia_vecinal import effective_inputs, neighbor_utility


def _gradient(x, coefficients, neighbors, alpha):
    y = effective_inputs(x, neighbors, alpha)
    result = [float(coefficients[i]) / (1.0 + y[i]) for i in range(len(x))]
    for source, row in enumerate(neighbors):
        for target, weight in row:
            result[source] += alpha * weight * float(coefficients[target]) / (1.0 + y[target])
    return result


def _linear_oracle(gradient, capacities, budget):
    remaining = float(budget)
    point = [0.0] * len(capacities)
    for i in sorted(range(len(capacities)), key=lambda j: (-gradient[j], j)):
        if gradient[i] <= 0 or remaining <= 0:
            continue
        amount = min(float(capacities[i]), remaining)
        point[i] = amount
        remaining -= amount
    return point


def _tangent_bound(x, value, gradient, capacities, budget):
    linear = _linear_oracle(gradient, capacities, budget)
    return value + math.fsum(gradient[i] * (linear[i] - x[i]) for i in range(len(x)))


def frank_wolfe_neighbor_relaxation(
    coefficients: Sequence[float],
    neighbors: Sequence[Sequence[tuple[int, float]]],
    capacities: Sequence[int],
    budget: int,
    *,
    alpha: float = 0.1,
    initial: Sequence[float] | None = None,
    max_iterations: int = 250,
    tolerance: float = 1e-9,
) -> dict:
    """Resuelve aproximadamente la relajación continua y devuelve una cota.

    El objetivo usa g(y)=log(1+y), que es creciente y cóncava. La región factible
    es 0<=x_i<=capacidad_i y sum(x)<=presupuesto. La cota superior es válida
    incluso si Frank-Wolfe no converge: cada plano tangente domina globalmente
    al objetivo cóncavo.
    """
    n = len(coefficients)
    if len(neighbors) != n or len(capacities) != n:
        raise ValueError("Las dimensiones de coefficients, neighbors y capacities deben coincidir")
    if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
        raise ValueError("budget debe ser un entero no negativo")
    if isinstance(max_iterations, bool) or not isinstance(max_iterations, int) or max_iterations < 1:
        raise ValueError("max_iterations debe ser un entero positivo")
    if tolerance <= 0 or not math.isfinite(tolerance):
        raise ValueError("tolerance debe ser positivo y finito")
    if any(not math.isfinite(float(a)) or float(a) <= 0 for a in coefficients):
        raise ValueError("Los coeficientes deben ser positivos y finitos")
    if any(isinstance(c, bool) or not isinstance(c, int) or c < 0 for c in capacities):
        raise ValueError("Las capacidades deben ser enteros no negativos")
    if not math.isfinite(float(alpha)) or alpha < 0:
        raise ValueError("alpha debe ser finito y no negativo")

    if initial is None:
        x = [0.0] * n
    else:
        if len(initial) != n:
            raise ValueError("initial debe tener la misma longitud que coefficients")
        x = [float(v) for v in initial]
        if any(not math.isfinite(v) or v < 0 or v > capacities[i] for i, v in enumerate(x)):
            raise ValueError("initial debe respetar las capacidades")
        if math.fsum(x) > budget + tolerance:
            raise ValueError("initial excede el presupuesto")

    best_bound = math.inf
    history = []
    for iteration in range(max_iterations):
        value = neighbor_utility(x, coefficients, neighbors, alpha)
        gradient = _gradient(x, coefficients, neighbors, alpha)
        bound = _tangent_bound(x, value, gradient, capacities, budget)
        best_bound = min(best_bound, bound)
        s = _linear_oracle(gradient, capacities, budget)
        gap = math.fsum(gradient[i] * (s[i] - x[i]) for i in range(n))
        history.append({"iteration": iteration, "objective": value,
                        "upper_bound": best_bound, "duality_gap": max(0.0, gap)})
        if gap <= tolerance:
            break

        # Búsqueda dorada de gamma en [0,1] para maximizar el objetivo cóncavo.
        lo, hi = 0.0, 1.0
        ratio = (math.sqrt(5.0) - 1.0) / 2.0
        c = hi - ratio * (hi - lo)
        d = lo + ratio * (hi - lo)
        def along(gamma):
            candidate = [(1.0 - gamma) * x[i] + gamma * s[i] for i in range(n)]
            return neighbor_utility(candidate, coefficients, neighbors, alpha)
        fc, fd = along(c), along(d)
        for _ in range(48):
            if fc < fd:
                lo, c, fc = c, d, fd
                d = lo + ratio * (hi - lo)
                fd = along(d)
            else:
                hi, d, fd = d, c, fc
                c = hi - ratio * (hi - lo)
                fc = along(c)
        gamma = (lo + hi) / 2.0
        x = [(1.0 - gamma) * x[i] + gamma * s[i] for i in range(n)]

    final_value = neighbor_utility(x, coefficients, neighbors, alpha)
    final_gradient = _gradient(x, coefficients, neighbors, alpha)
    best_bound = min(best_bound, _tangent_bound(
        x, final_value, final_gradient, capacities, budget
    ))
    return {"allocation_continua": x, "utility": final_value,
            "upper_bound": best_bound, "iterations": len(history),
            "duality_gap": history[-1]["duality_gap"] if history else 0.0,
            "converged": bool(history and history[-1]["duality_gap"] <= tolerance),
            "history": history}
