"""Verificación independiente de V3 con influencia vecinal."""
from __future__ import annotations
import math
from collections.abc import Mapping
from typing import Any


def _require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(f"Verificación independiente fallida: {message}")


def verify_neighbor_case(data: Mapping[str, Any], result: Mapping[str, Any]) -> dict[str, Any]:
    params, nodes = data["parametros"], data["nodos"]
    ids = [node["id"] for node in nodes]
    _require(len(ids) == len(set(ids)), "V3 vecinal: identificadores duplicados")
    _require(len(ids) == params["numero_nodos"], "V3 vecinal: numero_nodos no coincide")
    index = {node_id: i for i, node_id in enumerate(ids)}
    capacities = [node["capacidad"] for node in nodes]
    coefficients = [node["coeficiente"] for node in nodes]
    budget, alpha = params["presupuesto"], result["alpha"]
    _require(isinstance(budget, int) and not isinstance(budget, bool) and budget >= 0,
             "V3 vecinal: presupuesto inválido")
    _require(isinstance(alpha, (int, float)) and not isinstance(alpha, bool)
             and math.isfinite(alpha) and alpha >= 0, "V3 vecinal: alpha inválido")
    if "alpha" in params:
        _require(isinstance(params["alpha"], (int, float)) and
                 math.isclose(float(params["alpha"]), float(alpha), rel_tol=0, abs_tol=1e-12),
                 "V3 vecinal: alpha de salida no coincide con la entrada")
    for i in range(len(nodes)):
        _require(isinstance(capacities[i], int) and not isinstance(capacities[i], bool)
                 and capacities[i] >= 0, f"capacidad inválida en {ids[i]}")
        _require(isinstance(coefficients[i], (int, float)) and not isinstance(coefficients[i], bool)
                 and math.isfinite(coefficients[i]) and coefficients[i] > 0,
                 f"coeficiente inválido en {ids[i]}")

    adjacency = [[] for _ in nodes]
    seen = set()
    for edge in data["grafo"]:
        u, v, weight = edge["u"], edge["v"], edge["peso"]
        _require(u in index and v in index, "V3 vecinal: arista con nodo desconocido")
        _require(u != v, "V3 vecinal: no se permiten lazos")
        key = frozenset((u, v))
        _require(key not in seen, "V3 vecinal: arista duplicada")
        seen.add(key)
        _require(isinstance(weight, (int, float)) and not isinstance(weight, bool)
                 and math.isfinite(weight) and weight > 0, "V3 vecinal: peso inválido")
        i, j = index[u], index[v]
        adjacency[i].append((j, float(weight)))
        adjacency[j].append((i, float(weight)))

    def objective(allocation):
        effective = [float(value) for value in allocation]
        for source, amount in enumerate(allocation):
            for target, weight in adjacency[source]:
                effective[target] += alpha * weight * amount
        value = math.fsum(coefficients[i] * math.log1p(effective[i])
                          for i in range(len(nodes)))
        return value, effective

    def verify_solution(label: str, solution: Mapping[str, Any]):
        allocation = solution["allocation"]
        _require(len(allocation) == len(nodes), f"V3 vecinal {label}: longitud incorrecta")
        _require(all(isinstance(value, int) and not isinstance(value, bool)
                     and 0 <= value <= capacities[i]
                     for i, value in enumerate(allocation)),
                 f"V3 vecinal {label}: asignación/capacidad inválida")
        used = sum(allocation)
        _require(used <= budget, f"V3 vecinal {label}: excede presupuesto")
        _require(used == solution["budget_used"], f"V3 vecinal {label}: gasto incorrecto")
        _require(budget - used == solution["budget_remaining"],
                 f"V3 vecinal {label}: saldo incorrecto")
        value, effective = objective(allocation)
        _require(math.isclose(value, solution["total_utility"], rel_tol=1e-9, abs_tol=1e-9),
                 f"V3 vecinal {label}: utilidad recalculada incorrecta")
        return value, effective

    greedy = result["greedy"]
    greedy_value, greedy_effective = verify_solution("greedy", greedy)
    _require(len(greedy["trace"]) == greedy["budget_used"],
             "V3 vecinal: traza greedy incompleta")
    _require(tuple(greedy["effective_inputs"]) == tuple(greedy_effective),
             "V3 vecinal: entradas efectivas incorrectas")

    local = result["local_search"]
    local_value, _ = verify_solution("búsqueda local", local)
    replay = list(greedy["allocation"])
    previous = greedy_value
    for move in local["trace"]:
        donor, receiver = move["desde"], move["hacia"]
        _require(isinstance(donor, int) and isinstance(receiver, int)
                 and 0 <= donor < len(nodes) and 0 <= receiver < len(nodes) and donor != receiver,
                 "V3 vecinal: movimiento local inválido")
        _require(replay[donor] > 0 and replay[receiver] < capacities[receiver],
                 "V3 vecinal: movimiento local no factible")
        replay[donor] -= 1
        replay[receiver] += 1
        current, _ = objective(replay)
        _require(current > previous + 1e-12, "V3 vecinal: movimiento local no mejora utilidad")
        _require(math.isclose(move["utilidad_anterior"], previous, rel_tol=1e-9, abs_tol=1e-9)
                 and math.isclose(move["utilidad_nueva"], current, rel_tol=1e-9, abs_tol=1e-9),
                 "V3 vecinal: utilidad de traza local incorrecta")
        previous = current
    _require(tuple(replay) == tuple(local["allocation"]),
             "V3 vecinal: movimientos locales no reconstruyen la asignación")
    _require(local_value + 1e-9 >= greedy_value,
             "V3 vecinal: búsqueda local empeora el greedy")

    exact = result.get("exact")
    if exact is not None:
        exact_value, _ = verify_solution("exact", exact)
        _require(greedy_value <= exact_value + 1e-9,
                 "V3 vecinal: greedy supera la referencia exacta")
        _require(local_value <= exact_value + 1e-9,
                 "V3 vecinal: búsqueda local supera la referencia exacta")

    # Recalcula la cota tangente sin reutilizar la función del optimizador.
    gradients = []
    for node in range(len(nodes)):
        gradient = coefficients[node] / (1.0 + greedy_effective[node])
        for neighbor, weight in adjacency[node]:
            gradient += alpha * weight * coefficients[neighbor] / (1.0 + greedy_effective[neighbor])
        gradients.append(gradient)
    remaining = float(budget)
    linear_max = 0.0
    for node in sorted(range(len(nodes)), key=lambda i: (-gradients[i], i)):
        amount = min(float(capacities[node]), remaining)
        linear_max += gradients[node] * amount
        remaining -= amount
        if remaining <= 0:
            break
    tangent_at_greedy = math.fsum(gradients[i] * greedy["allocation"][i]
                                  for i in range(len(nodes)))
    expected_bound = greedy_value + linear_max - tangent_at_greedy
    bound = result["continuous_upper_bound"]
    _require(isinstance(bound, (int, float)) and math.isfinite(bound),
             "V3 vecinal: cota continua inválida")
    _require(math.isclose(bound, expected_bound, rel_tol=1e-9, abs_tol=1e-9),
             "V3 vecinal: cota tangente reportada incorrectamente")
    if exact is not None:
        _require(bound + 1e-9 >= exact_value,
                 "V3 vecinal: la cota tangente queda por debajo del óptimo entero")

    return {"valido": True, "restricciones": [
        "identificadores únicos", "grafo simple no dirigido", "coeficientes positivos",
        "pesos positivos", "alpha no negativo", "asignaciones enteras", "capacidades",
        "presupuesto", "objetivo recalculado", "traza greedy y búsqueda local",
        "cota tangente continua",
    ]}
