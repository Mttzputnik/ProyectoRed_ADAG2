"""Reparto discreto óptimo de presupuesto con utilidades cóncavas.

Cada utilidad se representa mediante sus ganancias marginales discretas.
La concavidad equivale a que estas ganancias sean no crecientes.
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from numbers import Integral, Real
from typing import Sequence


@dataclass(frozen=True)
class AllocationResult:
    allocation: tuple[int, ...]
    utility: float
    marginal_gains: tuple[float, ...]

    @property
    def asignacion_presupuesto(self) -> tuple[int, ...]:
        """Alias de compatibilidad con el contrato histórico del proyecto."""
        return self.allocation


def greedy_allocate(marginal_gains: Sequence[Sequence[float]], budget: int) -> AllocationResult:
    """Asigna exactamente B unidades usando un max-heap.

    Contrato:
    - Hay N filas, una por nodo; la fila i contiene m_i marginales finitas.
    - Cada marginal es real y no negativa.
    - Cada fila es no creciente: g_i(j+1) <= g_i(j) (concavidad discreta).
    - B es un entero no negativo y debe cumplir B <= sum_i m_i.
    - La salida x cumple 0 <= x_i <= m_i y sum_i x_i = B.

    Si B supera la capacidad total, se lanza ValueError antes de iniciar
    el reparto. Con heap binario: O(N + B log N) tiempo y O(N) espacio.
    """
    if isinstance(budget, bool) or not isinstance(budget, Integral) or budget < 0:
        raise ValueError("budget debe ser un entero no negativo")
    if not isinstance(marginal_gains, Sequence):
        raise ValueError("marginal_gains debe ser una secuencia de filas")

    gains: list[tuple[float, ...]] = []
    for i, row in enumerate(marginal_gains):
        if not isinstance(row, Sequence):
            raise ValueError(f"La fila de marginales del nodo {i} debe ser una secuencia")
        converted: list[float] = []
        for j, value in enumerate(row):
            if isinstance(value, bool) or not isinstance(value, Real):
                raise ValueError(f"La marginal ({i}, {j}) debe ser un número real")
            number = float(value)
            if not math.isfinite(number) or number < 0:
                raise ValueError(f"La marginal ({i}, {j}) debe ser finita y no negativa")
            converted.append(number)
        if any(converted[j] < converted[j + 1] for j in range(len(converted) - 1)):
            raise ValueError(f"La utilidad del nodo {i} no es cóncava: marginales crecientes")
        gains.append(tuple(converted))

    capacity = sum(len(row) for row in gains)
    if budget > capacity:
        raise ValueError(
            f"El presupuesto ({budget}) excede la capacidad total disponible ({capacity})"
        )

    allocation = [0] * len(gains)
    # heapify construye el montículo en O(N), evitando N inserciones O(log N).
    heap: list[tuple[float, int]] = [
        (-row[0], i) for i, row in enumerate(gains) if row
    ]
    heapq.heapify(heap)

    selected: list[float] = []
    for _ in range(int(budget)):
        neg_gain, i = heap[0]
        gain = -neg_gain
        selected.append(gain)
        allocation[i] += 1
        next_index = allocation[i]
        if next_index < len(gains[i]):
            # El nodo sigue teniendo marginal disponible: sustituir la raíz
            # requiere un solo ajuste del heap, como heapreplace en la referencia.
            heapq.heapreplace(heap, (-gains[i][next_index], i))
        else:
            heapq.heappop(heap)

    return AllocationResult(tuple(allocation), math.fsum(selected), tuple(selected))


def brute_force_allocate(marginal_gains: Sequence[Sequence[float]], budget: int) -> AllocationResult:
    """Verificador exacto pequeño por enumeración de asignaciones (no usar en producción)."""
    from itertools import product

    greedy_allocate(marginal_gains, 0)  # comparte el contrato de validación del algoritmo principal
    rows = [tuple(map(float, row)) for row in marginal_gains]
    if isinstance(budget, bool) or not isinstance(budget, Integral) or budget < 0:
        raise ValueError("budget debe ser un entero no negativo")
    if budget > sum(map(len, rows)):
        raise ValueError("No existe asignación factible: el presupuesto supera la capacidad")
    best: AllocationResult | None = None
    ranges = [range(len(row) + 1) for row in rows]
    for allocation in product(*ranges):
        if sum(allocation) != budget:
            continue
        chosen = tuple(rows[i][j] for i, amount in enumerate(allocation) for j in range(amount))
        value = math.fsum(chosen)
        if best is None or value > best.utility:
            best = AllocationResult(tuple(allocation), value, chosen)
    if best is None:
        raise ValueError("No existe asignación factible para ese presupuesto")
    return best
