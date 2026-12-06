"""V3 vecinal con utilidades tabuladas: supuestos aditivo y competencia.

Este módulo conserva un contrato separado del modelo logarítmico ponderado.
Las ecuaciones son hipótesis explícitas de modelado y deben validarse frente a
la especificación oficial antes de atribuirlas al curso.
"""
from __future__ import annotations

import heapq
import itertools
import math
from typing import Sequence


def table_value(table: Sequence[float], value: float) -> float:
    if not table:
        raise ValueError("La tabla no puede estar vacía")
    if value <= 0:
        return float(table[0])
    if value >= len(table) - 1:
        return float(table[-1])
    lower = int(value)
    fraction = value - lower
    return float(table[lower]) + fraction * (float(table[lower + 1]) - float(table[lower]))


def _validate_tables(nodes, edges, budget, gamma, h_table=None):
    if not nodes:
        raise ValueError("Se requiere al menos un nodo")
    if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
        raise ValueError("presupuesto debe ser entero no negativo")
    if isinstance(gamma, bool) or not isinstance(gamma, (int, float)) or not math.isfinite(gamma) or gamma < 0:
        raise ValueError("gamma debe ser finito y no negativo")
    ids = [node["id"] for node in nodes]
    if len(ids) != len(set(ids)):
        raise ValueError("Los identificadores deben ser únicos")
    for node in nodes:
        cap, table = node["capacidad"], node["tabla"]
        if isinstance(cap, bool) or not isinstance(cap, int) or cap < 0:
            raise ValueError("capacidad debe ser entero no negativo")
        if not isinstance(table, list) or len(table) < 2:
            raise ValueError("Cada tabla debe contener al menos dos valores")
        values = [float(value) for value in table]
        if any(not math.isfinite(value) for value in values):
            raise ValueError("Las tablas deben contener valores finitos")
        marginal = [values[i + 1] - values[i] for i in range(len(values) - 1)]
        if any(value < -1e-10 for value in marginal) or any(
            marginal[i + 1] > marginal[i] + 1e-10 for i in range(len(marginal) - 1)
        ):
            raise ValueError("Las tablas de utilidad deben ser crecientes y cóncavas")
    if h_table is not None:
        _validate_table(h_table)
    index = {node_id: i for i, node_id in enumerate(ids)}
    adjacency = [set() for _ in nodes]
    seen = set()
    for edge in edges:
        u, v = edge["u"], edge["v"]
        if u not in index or v not in index or u == v:
            raise ValueError("Arista inválida o nodo inexistente")
        key = frozenset((u, v))
        if key in seen:
            raise ValueError("Arista duplicada")
        seen.add(key)
        adjacency[index[u]].add(index[v])
        adjacency[index[v]].add(index[u])
    return ids, adjacency


def _validate_table(table):
    values = [float(value) for value in table]
    if len(values) < 2 or any(not math.isfinite(value) for value in values):
        raise ValueError("La tabla debe contener al menos dos valores finitos")
    marginal = [values[i + 1] - values[i] for i in range(len(values) - 1)]
    if any(value < -1e-10 for value in marginal) or any(
        marginal[i + 1] > marginal[i] + 1e-10 for i in range(len(marginal) - 1)
    ):
        raise ValueError("La tabla debe ser creciente y cóncava")


def _additive_value(x, nodes, adjacency, gamma, h_table):
    total = 0.0
    for i, node in enumerate(nodes):
        total += table_value(node["tabla"], x[i])
        total += gamma * len(adjacency[i]) * table_value(h_table, x[i])
    return total


def _competition_value(x, nodes, adjacency, gamma):
    total = 0.0
    for i, node in enumerate(nodes):
        effective = max(0.0, x[i] - gamma * sum(x[j] for j in adjacency[i]))
        total += table_value(node["tabla"], effective)
    return total


def _exact(nodes, adjacency, budget, gamma, mode, h_table, limit):
    n = len(nodes)
    capacities = [node["capacidad"] for node in nodes]
    explored, best_value, best_x = 0, -math.inf, None
    current = [0] * n
    objective = _additive_value if mode == "aditivo" else _competition_value

    def visit(i, remaining):
        nonlocal explored, best_value, best_x
        if i == n:
            explored += 1
            if explored > limit:
                raise OverflowError("max_allocations excedido")
            value = objective(current, nodes, adjacency, gamma, h_table) if mode == "aditivo" else objective(current, nodes, adjacency, gamma)
            if value > best_value + 1e-12:
                best_value, best_x = value, tuple(current)
            return
        for amount in range(min(capacities[i], remaining) + 1):
            current[i] = amount
            visit(i + 1, remaining - amount)
        current[i] = 0

    visit(0, budget)
    return {"allocation": best_x, "utility": best_value, "explored": explored}


def solve_table_neighbor_case(data, max_allocations=200_000):
    params = data["parametros"]
    mode = data["subcaso"]
    if mode not in ("aditivo", "competencia"):
        raise ValueError("subcaso debe ser aditivo o competencia")
    h_table = data.get("tabla_h")
    ids, adjacency = _validate_tables(data["nodos"], data["grafo"],
                                      params["presupuesto"], params.get("gamma", 0.0),
                                      h_table if mode == "aditivo" else None)
    if mode == "aditivo" and h_table is None:
        raise ValueError("El subcaso aditivo requiere tabla_h")
    nodes = data["nodos"]
    capacities = [node["capacidad"] for node in nodes]
    budget, gamma = params["presupuesto"], params.get("gamma", 0.0)
    trace = []
    allocation = [0] * len(nodes)
    if mode == "aditivo":
        adjusted = [
            [table_value(node["tabla"], x) + gamma * len(adjacency[i]) * table_value(h_table, x)
             for x in range(node["capacidad"] + 1)]
            for i, node in enumerate(nodes)
        ]
        heap = []
        for i, row in enumerate(adjusted):
            if len(row) > 1:
                heapq.heappush(heap, (-(row[1] - row[0]), i, 1))
        for unit in range(1, min(budget, sum(capacities)) + 1):
            if not heap:
                break
            negative, node_i, next_amount = heapq.heappop(heap)
            gain = -negative
            if gain <= 0:
                break
            allocation[node_i] += 1
            trace.append({"unit": unit, "node": ids[node_i], "marginal_gain": gain})
            if next_amount < capacities[node_i]:
                next_gain = adjusted[node_i][next_amount + 1] - adjusted[node_i][next_amount]
                heapq.heappush(heap, (-next_gain, node_i, next_amount + 1))
        greedy_value = _additive_value(allocation, nodes, adjacency, gamma, h_table)
    else:
        objective = lambda x: _competition_value(x, nodes, adjacency, gamma)
        current_value = objective(allocation)
        for unit in range(1, min(budget, sum(capacities)) + 1):
            best_gain, best_node = 0.0, None
            for i in range(len(nodes)):
                if allocation[i] >= capacities[i]:
                    continue
                candidate = allocation.copy()
                candidate[i] += 1
                gain = objective(candidate) - current_value
                if gain > best_gain + 1e-12:
                    best_gain, best_node = gain, i
            if best_node is None:
                break
            allocation[best_node] += 1
            current_value += best_gain
            trace.append({"unit": unit, "node": ids[best_node], "marginal_gain": best_gain})
        greedy_value = objective(allocation)

    exact, exact_error = None, None
    try:
        exact = _exact(nodes, adjacency, budget, gamma, mode, h_table, max_allocations)
    except OverflowError as exc:
        exact_error = str(exc)
    objective = _additive_value if mode == "aditivo" else _competition_value
    final_value = objective(allocation, nodes, adjacency, gamma, h_table) if mode == "aditivo" else objective(allocation, nodes, adjacency, gamma)
    valid = sum(allocation) <= budget and all(0 <= allocation[i] <= capacities[i] for i in range(len(nodes)))
    return {
        "caso": "variante_3_vecinal_tabla",
        "verificacion": {"valido": valid, "restricciones": [
            "presupuesto respetado", "capacidades individuales respetadas",
            "utilidad recalculada desde las tablas"
        ]},
        "resultado": {
            "subcaso": mode, "node_order": ids, "greedy": {
                "allocation": tuple(allocation), "utility": final_value, "trace": tuple(trace),
            }, "exact": exact, "exact_unavailable_reason": exact_error,
            "budget_used": sum(allocation), "gamma": gamma,
        },
    }
