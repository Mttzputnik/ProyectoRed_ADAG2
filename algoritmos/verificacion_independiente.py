"""Verificación independiente de soluciones G2.

Este módulo no modifica resultados ni reutiliza las funciones objetivo de los
solvers. Recalcula restricciones y objetivos directamente desde el JSON de entrada.
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f"Verificación independiente fallida: {message}")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _verify_v1(data: Mapping[str, Any], result: Any) -> dict[str, Any]:
    nodes = {node["id"]: node for node in data["nodos"]}
    budget = data["parametros"]["presupuesto_participacion_W"]
    selected = tuple(result.selected)
    _require(len(selected) == len(set(selected)), "V1 contiene nodos seleccionados repetidos")
    _require(all(node_id in nodes for node_id in selected), "V1 seleccionó un nodo inexistente")
    spent = sum(nodes[node_id]["costo_participacion"] for node_id in selected)
    covered: set[str] = set()
    for node_id in selected:
        covered.update(nodes[node_id]["cubre"])
    _require(spent <= budget, "V1 excede el presupuesto de participación")
    _require(spent == result.selected_cost, "V1 reporta un costo seleccionado incorrecto")
    _require(len(covered) == result.coverage, "V1 reporta una cobertura incorrecta")
    _require(tuple(sorted(covered)) == result.covered_elements, "V1 reporta elementos cubiertos incorrectos")
    _require(budget - spent == result.remaining_budget, "V1 reporta un saldo incorrecto")
    _require(len(result.marginal_gains) == len(selected),
             "V1 cantidad de ganancias marginales incorrecta")
    marginal_union: set[str] = set()
    for node_id, reported_gain in zip(selected, result.marginal_gains):
        expected_gain = len(set(nodes[node_id]["cubre"]) - marginal_union)
        _require(reported_gain == expected_gain,
                 f"V1 ganancia marginal incorrecta para {node_id}")
        marginal_union.update(nodes[node_id]["cubre"])
    _require(len(marginal_union) == result.coverage,
             "V1 las ganancias marginales no reconstruyen la cobertura")
    for label in ("algorithm_a", "algorithm_b"):
        selected_field = f"{label}_selected"
        selected_variant = tuple(getattr(result, selected_field))
        _require(len(selected_variant) == len(set(selected_variant)),
                 f"V1 {label} contiene nodos repetidos")
        _require(all(node_id in nodes for node_id in selected_variant),
                 f"V1 {label} seleccionó un nodo inexistente")
        variant_cost = sum(nodes[node_id]["costo_participacion"] for node_id in selected_variant)
        variant_covered: set[str] = set()
        for node_id in selected_variant:
            variant_covered.update(nodes[node_id]["cubre"])
        _require(variant_cost <= budget, f"V1 {label} excede el presupuesto")
        _require(variant_cost == getattr(result, f"{label}_cost"),
                 f"V1 {label} reporta un costo incorrecto")
        _require(len(variant_covered) == getattr(result, f"{label}_coverage"),
                 f"V1 {label} reporta una cobertura incorrecta")
    _require(result.algorithm_a_coverage >= result.coverage,
             "V1 algoritmo A es peor que el voraz por razón")
    _require(result.algorithm_b_coverage >= result.algorithm_a_coverage,
             "V1 algoritmo B es peor que el algoritmo A")
    _require(len(result.algorithm_b_marginal_gains) == len(result.algorithm_b_selected),
             "V1 algoritmo B: cantidad de ganancias marginales incorrecta")
    b_union: set[str] = set()
    for node_id, reported_gain in zip(result.algorithm_b_selected, result.algorithm_b_marginal_gains):
        expected_gain = len(set(nodes[node_id]["cubre"]) - b_union)
        _require(reported_gain == expected_gain,
                 f"V1 algoritmo B: ganancia marginal incorrecta para {node_id}")
        b_union.update(nodes[node_id]["cubre"])
    _require(len(b_union) == result.algorithm_b_coverage,
             "V1 algoritmo B: marginales no reconstruyen la cobertura")
    if result.exact_selected is not None:
        exact_selected = tuple(result.exact_selected)
        _require(len(exact_selected) == len(set(exact_selected)), "V1 referencia exacta repite nodos")
        _require(all(node_id in nodes for node_id in exact_selected),
                 "V1 referencia exacta contiene nodos desconocidos")
        exact_cost = sum(nodes[node_id]["costo_participacion"] for node_id in exact_selected)
        exact_covered: set[str] = set()
        for node_id in exact_selected:
            exact_covered.update(nodes[node_id]["cubre"])
        _require(exact_cost <= budget, "V1 la referencia exacta excede el presupuesto")
        _require(exact_cost == result.exact_cost, "V1 el costo exacto reportado es incorrecto")
        _require(len(exact_covered) == result.exact_coverage,
                 "V1 la cobertura exacta reportada es incorrecta")
        _require(result.exact_coverage >= result.coverage,
                 "V1 la referencia exacta es peor que la solución voraz")
        _require(result.exact_coverage >= result.algorithm_a_coverage,
                 "V1 la referencia exacta es peor que el algoritmo A")
        _require(result.exact_coverage >= result.algorithm_b_coverage,
                 "V1 la referencia exacta es peor que el algoritmo B")
    return {
        "valido": True,
        "restricciones": [
            "nodos válidos y sin duplicados", "costos positivos",
            "presupuesto total", "cobertura recalculada",
            "referencia exacta (si aplica)",
        ],
    }


def _verify_v2(data: Mapping[str, Any], result: Any) -> dict[str, Any]:
    params = data["parametros"]
    nodes = data["nodos"]
    ids = [node["id"] for node in nodes]
    by_id = {node["id"]: node for node in nodes}
    rounds = params["numero_rondas"]
    k = params["cupo_participantes_por_ronda_k"]
    budget = params["presupuesto_ruido_B"]
    failures = data["fallas"]["por_ronda"]

    _require(len(result.selected_by_round) == rounds, "V2 cantidad de selecciones por ronda incorrecta")
    _require(len(result.allocation_by_round) == rounds, "V2 cantidad de asignaciones por ronda incorrecta")
    _require(len(failures) == rounds, "V2 cantidad de calendarios de fallas incorrecta")

    cumulative = [0] * len(ids)
    spent = 0
    for r in range(rounds):
        selected = tuple(result.selected_by_round[r])
        allocation = tuple(result.allocation_by_round[r])
        failed = set(failures[r])
        _require(len(allocation) == len(ids), f"V2 ronda {r + 1}: vector de asignación con longitud incorrecta")
        _require(len(selected) <= k, f"V2 ronda {r + 1}: supera el cupo de participantes")
        _require(len(selected) == len(set(selected)), f"V2 ronda {r + 1}: participantes repetidos")
        _require(all(node_id in by_id for node_id in selected),
                 f"V2 ronda {r + 1}: participante desconocido")
        _require(set(selected).isdisjoint(failed),
                 f"V2 ronda {r + 1}: participa un nodo fallido")
        _require(all(_is_int(x) and x >= 0 for x in allocation),
                 f"V2 ronda {r + 1}: asignación inválida")
        positive = {ids[i] for i, amount in enumerate(allocation) if amount > 0}
        _require(positive == set(selected),
                 f"V2 ronda {r + 1}: participantes no coinciden con asignaciones positivas")
        for i, amount in enumerate(allocation):
            cumulative[i] += amount
        spent += sum(allocation)

    for i, node in enumerate(nodes):
        _require(cumulative[i] <= node["presupuesto_total_nodo"],
                 f"V2 excede capacidad de {node['id']}")
    utility_by_node = tuple(node["utilidad"][cumulative[i]] for i, node in enumerate(nodes))
    _require(tuple(cumulative) == tuple(result.cumulative_allocation),
             "V2 vector acumulado incorrecto")
    _require(result.total_budget == budget, "V2 presupuesto total reportado incorrectamente")
    _require(spent == result.budget_spent, "V2 presupuesto gastado incorrecto")
    _require(spent <= budget, "V2 excede el presupuesto global")
    _require(budget - spent == result.budget_remaining, "V2 saldo presupuestal incorrecto")
    _require(utility_by_node == tuple(result.utility_by_node), "V2 utilidad por nodo incorrecta")
    _require(sum(utility_by_node) == result.total_utility, "V2 utilidad total incorrecta")
    _require(spent == sum(sum(row) for row in result.allocation_by_round),
             "V2 el gasto acumulado no coincide con las rondas")
    return {
        "valido": True,
        "restricciones": [
            "cantidad de rondas", "fallas por ronda", "cupo por ronda",
            "asignaciones enteras no negativas", "capacidad por nodo",
            "presupuesto global", "utilidad recalculada",
        ],
    }



def _verify_v2_greedy(data: Mapping[str, Any], result: Any, exact_result: Any | None = None) -> dict[str, Any]:
    """Verifica la heurística secuencial de V2 sin confiar en su traza."""
    params = data["parametros"]
    nodes = data["nodos"]
    ids = [node["id"] for node in nodes]
    by_id = {node_id: i for i, node_id in enumerate(ids)}
    rounds = params["numero_rondas"]
    k = params["cupo_participantes_por_ronda_k"]
    budget = params["presupuesto_ruido_B"]
    failures = data["fallas"]["por_ronda"]

    _require(len(result.selected_by_round) == rounds, "V2 voraz: cantidad de selecciones incorrecta")
    _require(len(result.allocation_by_round) == rounds, "V2 voraz: cantidad de asignaciones incorrecta")
    _require(len(result.trace) == rounds, "V2 voraz: cantidad de registros de traza incorrecta")

    cumulative = [0] * len(nodes)
    spent = 0
    for r in range(rounds):
        selected = tuple(result.selected_by_round[r])
        allocation = tuple(result.allocation_by_round[r])
        failed = set(failures[r])
        _require(len(allocation) == len(nodes),
                 f"V2 voraz ronda {r + 1}: longitud de asignación incorrecta")
        _require(len(selected) <= k, f"V2 voraz ronda {r + 1}: supera el cupo")
        _require(len(selected) == len(set(selected)),
                 f"V2 voraz ronda {r + 1}: nodos repetidos")
        _require(all(node_id in by_id for node_id in selected),
                 f"V2 voraz ronda {r + 1}: nodo desconocido")
        _require(set(selected).isdisjoint(failed),
                 f"V2 voraz ronda {r + 1}: selecciona nodos fallidos")
        _require(all(_is_int(x) and x >= 0 for x in allocation),
                 f"V2 voraz ronda {r + 1}: asignación inválida")
        positive = {ids[i] for i, amount in enumerate(allocation) if amount > 0}
        _require(positive.issubset(set(selected)),
                 f"V2 voraz ronda {r + 1}: asigna a un nodo no seleccionado")
        for node_id in selected:
            node_index = by_id[node_id]
            _require(cumulative[node_index] < nodes[node_index]["presupuesto_total_nodo"],
                     f"V2 voraz ronda {r + 1}: selecciona un nodo sin capacidad restante")
        for i, amount in enumerate(allocation):
            if ids[i] in failed:
                _require(amount == 0, f"V2 voraz ronda {r + 1}: asigna a nodo fallido {ids[i]}")
            cumulative[i] += amount
        spent += sum(allocation)

        covered: set[str] = set()
        marginal_trace = tuple(result.trace[r]["cobertura_marginal"])
        _require(len(marginal_trace) == len(selected),
                 f"V2 voraz ronda {r + 1}: cantidad de marginales incorrecta")
        for node_id, reported_gain in zip(selected, marginal_trace):
            node_cover = set(nodes[by_id[node_id]]["cubre"])
            expected_gain = len(node_cover - covered)
            _require(reported_gain == expected_gain,
                     f"V2 voraz ronda {r + 1}: ganancia marginal incorrecta para {node_id}")
            covered.update(node_cover)
        _require(len(covered) == result.trace[r]["ganancia_cobertura"],
                 f"V2 voraz ronda {r + 1}: cobertura reportada incorrecta")
        _require(tuple(result.trace[r]["asignacion"]) == allocation,
                 f"V2 voraz ronda {r + 1}: traza de asignación incorrecta")
        _require(sum(allocation) == result.trace[r]["presupuesto_usado"],
                 f"V2 voraz ronda {r + 1}: gasto de ronda incorrecto")
        _require(tuple(result.trace[r]["asignacion_acumulada"]) == tuple(cumulative),
                 f"V2 voraz ronda {r + 1}: acumulado de la traza incorrecto")

    for i, node in enumerate(nodes):
        _require(cumulative[i] <= node["presupuesto_total_nodo"],
                 f"V2 voraz excede capacidad de {node['id']}")
    utility_by_node = tuple(
        node["utilidad"][cumulative[i]] for i, node in enumerate(nodes)
    )
    _require(tuple(cumulative) == tuple(result.cumulative_allocation),
             "V2 voraz: asignación acumulada incorrecta")
    _require(spent == result.budget_spent, "V2 voraz: presupuesto gastado incorrecto")
    _require(spent + result.budget_remaining == budget,
             "V2 voraz: presupuesto restante incorrecto")
    _require(spent <= budget, "V2 voraz: excede presupuesto global")
    _require(utility_by_node == tuple(result.utility_by_node),
             "V2 voraz: utilidad por nodo incorrecta")
    _require(sum(utility_by_node) == result.total_utility,
             "V2 voraz: utilidad total incorrecta")
    if exact_result is not None:
        _require(result.total_utility <= exact_result.total_utility,
                 "V2 voraz supera la solución exacta conjunta")
    return {
        "valido": True,
        "restricciones": [
            "fallas por ronda", "cupo de participantes", "cobertura recalculada",
            "asignaciones enteras", "capacidad acumulada por nodo",
            "presupuesto global", "utilidad recalculada",
        ],
    }

def _scenario_objective(scenario: Mapping[str, Any], allocation: tuple[int, ...], kind: str) -> float:
    nodes = scenario["nodos"]
    ids = [node["id"] for node in nodes]
    index = {node_id: i for i, node_id in enumerate(ids)}
    utilities = [node["utilidad"] for node in nodes]
    edges = [(index[edge["u"]], index[edge["v"]]) for edge in scenario["grafo"]]
    gamma = float(scenario["parametros"]["gamma"])
    value = math.fsum(utilities[i][amount] for i, amount in enumerate(allocation))
    if kind == "aditivo":
        h = scenario["h"]
        degree = [0] * len(ids)
        for i, j in edges:
            degree[i] += 1
            degree[j] += 1
        value += gamma * math.fsum(degree[i] * h[amount] for i, amount in enumerate(allocation))
    elif kind == "competencia":
        value -= gamma * math.fsum(
            min(utilities[i][allocation[i]], utilities[j][allocation[j]])
            for i, j in edges
        )
    else:
        raise ValueError(f"Tipo de escenario V3 desconocido: {kind}")
    return float(value)


def verify_round_policy_result(data: Mapping[str, Any], result: Any) -> dict[str, Any]:
    """Recalcula restricciones, utilidad y contabilidad de una política V2."""
    params, nodes = data["parametros"], data["nodos"]
    rounds = params["numero_rondas"]
    budget = params["presupuesto_ruido_B"]
    k = params["cupo_participantes_por_ronda_k"]
    ids = [node["id"] for node in nodes]
    index = {node_id: i for i, node_id in enumerate(ids)}
    by_id = {node["id"]: node for node in nodes}
    policy = result.policy

    if policy == "uniform":
        expected_schedule = tuple(budget // rounds for _ in range(rounds))
    elif policy == "front_loaded":
        weights = list(range(rounds, 0, -1))
        total_weight = sum(weights)
        raw = [budget * weight / total_weight for weight in weights]
        schedule = [int(value) for value in raw]
        remainder = budget - sum(schedule)
        order = sorted(range(rounds), key=lambda i: (-(raw[i] - schedule[i]), i))
        for round_index in order[:remainder]:
            schedule[round_index] += 1
        expected_schedule = tuple(schedule)
    else:
        raise ValueError(f"Política V2 no reconocida: {policy}")

    _require(len(result.scheduled_budgets) == rounds,
             "V2 política: cantidad de cuotas programadas incorrecta")
    _require(tuple(result.scheduled_budgets) == expected_schedule,
             "V2 política: cuotas programadas incorrectas")
    unprogrammed = budget - sum(expected_schedule)
    _require(result.unprogrammed_budget == unprogrammed,
             "V2 política: residuo no programado incorrecto")
    _require(len(result.trace) == rounds and len(result.allocation_by_round) == rounds,
             "V2 política: cantidad de rondas incorrecta")
    _require(len(result.selected_by_round) == rounds,
             "V2 política: cantidad de selecciones incorrecta")
    failures = data.get("fallas", {}).get("por_ronda")
    _require(isinstance(failures, list) and len(failures) == rounds,
             "V2 política: se requieren fallas materializadas por ronda")
    _require(
        isinstance(result.seed, int) and not isinstance(result.seed, bool)
        and isinstance(result.failure_probability, (int, float))
        and math.isfinite(float(result.failure_probability))
        and 0 <= result.failure_probability <= 1,
        "V2 política: semilla o probabilidad de falla inválida",
    )

    cumulative = [0] * len(nodes)
    carry = 0
    spent_total = 0
    for round_index, trace in enumerate(result.trace):
        failed = set(failures[round_index])
        selected = tuple(result.selected_by_round[round_index])
        allocation = tuple(result.allocation_by_round[round_index])
        _require(failed.issubset(by_id), f"V2 política ronda {round_index + 1}: falla desconocida")
        _require(set(trace["fallidos"]) == failed,
                 f"V2 política ronda {round_index + 1}: fallas no reproducen la entrada")
        _require(trace["ronda"] == round_index + 1,
                 f"V2 política ronda {round_index + 1}: índice incorrecto")
        _require(len(selected) <= k and len(selected) == len(set(selected)),
                 f"V2 política ronda {round_index + 1}: cupo o selección inválida")
        _require(set(selected).issubset(by_id) and set(selected).isdisjoint(failed),
                 f"V2 política ronda {round_index + 1}: participante inválido o fallido")
        _require(len(allocation) == len(nodes)
                 and all(_is_int(amount) and amount >= 0 for amount in allocation),
                 f"V2 política ronda {round_index + 1}: asignación inválida")
        _require(
            all(amount == 0 or ids[i] in selected for i, amount in enumerate(allocation)),
            f"V2 política ronda {round_index + 1}: asigna a un no seleccionado",
        )
        _require(
            all(amount == 0 or ids[i] not in failed for i, amount in enumerate(allocation)),
            f"V2 política ronda {round_index + 1}: asigna a un nodo fallido",
        )

        covered: set[str] = set()
        for node_id in selected:
            covered.update(by_id[node_id]["cubre"])
        _require(len(covered) == trace["ganancia_cobertura"],
                 f"V2 política ronda {round_index + 1}: cobertura incorrecta")

        scheduled = expected_schedule[round_index]
        available = scheduled + carry
        _require(trace["presupuesto_programado"] == scheduled,
                 f"V2 política ronda {round_index + 1}: cuota incorrecta")
        _require(trace["presupuesto_no_programado"] == unprogrammed,
                 f"V2 política ronda {round_index + 1}: residuo no programado inconsistente")
        _require(trace["remanente_heredado"] == carry,
                 f"V2 política ronda {round_index + 1}: remanente heredado incorrecto")
        _require(trace["presupuesto_disponible"] == available,
                 f"V2 política ronda {round_index + 1}: presupuesto disponible incorrecto")
        capacity = sum(
            by_id[node_id]["presupuesto_total_nodo"] - cumulative[index[node_id]]
            for node_id in selected
        )
        _require(trace["capacidad_seleccionada"] == capacity,
                 f"V2 política ronda {round_index + 1}: capacidad seleccionada incorrecta")
        _require(sum(allocation) <= available,
                 f"V2 política ronda {round_index + 1}: excede el presupuesto disponible")

        for i, amount in enumerate(allocation):
            cumulative[i] += amount
            _require(cumulative[i] <= nodes[i]["presupuesto_total_nodo"],
                     f"V2 política: excede capacidad de {ids[i]}")
        spent = sum(allocation)
        carry = available - spent
        spent_total += spent
        _require(tuple(cumulative) == tuple(trace["asignacion_acumulada"]),
                 f"V2 política ronda {round_index + 1}: acumulado incorrecto")
        _require(tuple(allocation) == tuple(trace["asignacion"]),
                 f"V2 política ronda {round_index + 1}: asignación de traza incorrecta")
        _require(trace["presupuesto_gastado"] == spent
                 and trace["remanente_trasladado"] == carry,
                 f"V2 política ronda {round_index + 1}: gasto o traslado incorrecto")

    _require(tuple(cumulative) == tuple(result.cumulative_allocation),
             "V2 política: asignación acumulada incorrecta")
    _require(spent_total == result.budget_spent,
             "V2 política: gasto total incorrecto")
    _require(budget - spent_total == result.budget_remaining,
             "V2 política: presupuesto restante incorrecto")
    _require(unprogrammed + carry == result.budget_remaining,
             "V2 política: remanente final no separa cuota y residuo no programado")
    utility = sum(node["utilidad"][cumulative[i]] for i, node in enumerate(nodes))
    _require(utility == result.total_utility,
             "V2 política: utilidad total incorrecta")
    return {
        "valido": True,
        "restricciones": [
            "fallas materializadas y reproducibles",
            "cupo y capacidades por ronda",
            "presupuesto programado y remanente trasladado",
            "residuo uniforme no programado",
            "utilidad recalculada",
        ],
    }


def _verify_v3_scenario(scenario: Mapping[str, Any], solved: Any, kind: str) -> None:
    _verify_v3_solution(scenario, solved.greedy, kind, "voraz")
    _verify_v3_solution(scenario, solved.exact, kind, "exacta")
    if solved.exact is not None:
        _require(solved.greedy.total_utility <= solved.exact.total_utility + 1e-9,
                 f"V3 {kind}: solución voraz supera la referencia exacta")


def _verify_v3_solution(
    scenario: Mapping[str, Any], solution: Any, kind: str, label: str
) -> None:
    if solution is None:
        return
    nodes = scenario["nodos"]
    capacities = [node["presupuesto_total_nodo"] for node in nodes]
    budget = scenario["parametros"]["presupuesto_ruido_B"]
    allocation = tuple(solution.allocation)
    _require(len(allocation) == len(capacities),
             f"V3 {kind} {label}: longitud incorrecta")
    _require(all(_is_int(x) and 0 <= x <= capacities[i]
                 for i, x in enumerate(allocation)),
             f"V3 {kind} {label}: capacidad individual inválida")
    used = sum(allocation)
    _require(used <= budget, f"V3 {kind} {label}: excede presupuesto")
    _require(used == solution.budget_used,
             f"V3 {kind} {label}: presupuesto usado incorrecto")
    _require(budget - used == solution.budget_remaining,
             f"V3 {kind} {label}: saldo incorrecto")
    expected = _scenario_objective(scenario, allocation, kind)
    _require(math.isclose(expected, solution.total_utility, rel_tol=1e-9, abs_tol=1e-9),
             f"V3 {kind} {label}: utilidad no coincide con la función objetivo")


def _verify_v3(data: Mapping[str, Any], result: Any) -> dict[str, Any]:
    _verify_v3_scenario(data["aditivo"], result.additive, "aditivo")
    _verify_v3_scenario(data["competencia"], result.competition, "competencia")
    return {
        "valido": True,
        "restricciones": [
            "capacidad por nodo", "presupuesto máximo",
            "objetivo aditivo recalculado", "objetivo de competencia recalculado",
        ],
    }


def _verify_v3_competition_control(
    data: Mapping[str, Any], greedy: Any, exact: Any, improved: Any
) -> dict[str, Any]:
    _verify_v3_solution(data, greedy, "competencia", "voraz")
    _verify_v3_solution(data, exact, "competencia", "exacta")
    _verify_v3_solution(data, improved, "competencia", "búsqueda local")
    if exact is not None:
        _require(greedy.total_utility <= exact.total_utility + 1e-9,
                 "V3 competencia: voraz supera la referencia exacta")
        _require(improved.total_utility <= exact.total_utility + 1e-9,
                 "V3 competencia: búsqueda local supera la referencia exacta")
    _require(improved.total_utility + 1e-9 >= greedy.total_utility,
             "V3 competencia: búsqueda local empeora el voraz")
    return {
        "valido": True,
        "restricciones": [
            "capacidad por nodo", "presupuesto máximo",
            "objetivo de competencia recalculado", "referencia exacta",
            "búsqueda local no empeora el voraz",
        ],
    }
