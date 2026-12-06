"""Punto de entrada unificado para ejecutar y verificar casos G2.

Uso:
    python -m src.g2_runner ruta/al/caso.json
    python -m src.g2_runner ruta/al/caso.json --exact-max-nodes 18
    python -m src.g2_runner ruta/al/caso.json --max-states 1000000
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict
from pathlib import Path
from typing import Any, Mapping

from .g2 import solve_g2_variant1
from .g2_variant2 import solve_g2_variant2
from .g2_variant3 import solve_g2_variant3


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f"Verificación independiente fallida: {message}")


def _verify_v1(data: Mapping[str, Any], result: Any) -> dict[str, Any]:
    nodes = {node["id"]: node for node in data["nodos"]}
    budget = data["parametros"]["presupuesto_participacion_W"]
    _require(len(result.selected) == len(set(result.selected)), "V1 contiene nodos seleccionados repetidos")
    _require(all(node_id in nodes for node_id in result.selected), "V1 seleccionó un nodo inexistente")
    spent = sum(nodes[node_id]["costo_participacion"] for node_id in result.selected)
    covered = set().union(*(set(nodes[node_id]["cubre"]) for node_id in result.selected)) if result.selected else set()
    _require(spent <= budget, "V1 excede el presupuesto de participación")
    _require(spent == result.selected_cost, "V1 reporta un costo seleccionado incorrecto")
    _require(len(covered) == result.coverage, "V1 reporta una cobertura incorrecta")
    _require(tuple(sorted(covered)) == result.covered_elements, "V1 reporta elementos cubiertos incorrectos")
    _require(budget - spent == result.remaining_budget, "V1 reporta un saldo incorrecto")
    _require(sum(result.marginal_gains) == result.coverage, "V1 las ganancias marginales no coinciden con la cobertura")
    if result.exact_selected is not None:
        exact_cost = sum(nodes[node_id]["costo_participacion"] for node_id in result.exact_selected)
        exact_covered = set().union(*(set(nodes[node_id]["cubre"]) for node_id in result.exact_selected)) if result.exact_selected else set()
        _require(exact_cost <= budget, "V1 la referencia exacta excede el presupuesto")
        _require(exact_cost == result.exact_cost, "V1 el costo exacto reportado es incorrecto")
        _require(len(exact_covered) == result.exact_coverage, "V1 la cobertura exacta reportada es incorrecta")
        _require(result.exact_coverage >= result.coverage, "V1 la referencia exacta es peor que la solución voraz")
    return {"valido": True, "restricciones": ["costos positivos", "presupuesto total", "cobertura recalculada", "referencia exacta (si aplica)"]}


def _verify_v2(data: Mapping[str, Any], result: Any) -> dict[str, Any]:
    params = data["parametros"]
    nodes = data["nodos"]
    ids = [node["id"] for node in nodes]
    by_id = {node["id"]: node for node in nodes}
    k = params["cupo_participantes_por_ronda_k"]
    budget = params["presupuesto_ruido_B"]
    _require(len(result.allocation_by_round) == params["numero_rondas"], "V2 cantidad de rondas incorrecta")
    cumulative = [0] * len(ids)
    spent = 0
    for r, (selected, allocation, failed) in enumerate(
        zip(result.selected_by_round, result.allocation_by_round, data["fallas"]["por_ronda"]), start=1
    ):
        _require(len(allocation) == len(ids), f"V2 ronda {r}: vector de asignación con longitud incorrecta")
        _require(len(selected) <= k, f"V2 ronda {r}: supera el cupo de participantes")
        _require(len(selected) == len(set(selected)), f"V2 ronda {r}: participantes repetidos")
        _require(set(selected).isdisjoint(failed), f"V2 ronda {r}: participa un nodo fallido")
        _require(all(node_id in by_id for node_id in selected), f"V2 ronda {r}: participante desconocido")
        positive = {ids[i] for i, amount in enumerate(allocation) if amount > 0}
        _require(positive == set(selected), f"V2 ronda {r}: participantes no coinciden con asignaciones positivas")
        _require(all(isinstance(x, int) and x >= 0 for x in allocation), f"V2 ronda {r}: asignación inválida")
        for i, amount in enumerate(allocation):
            cumulative[i] += amount
        spent += sum(allocation)
    for i, node in enumerate(nodes):
        _require(cumulative[i] <= node["presupuesto_total_nodo"], f"V2 excede capacidad de {node['id']}")
    utility_by_node = tuple(node["utilidad"][cumulative[i]] for i, node in enumerate(nodes))
    _require(tuple(cumulative) == result.cumulative_allocation, "V2 vector acumulado incorrecto")
    _require(spent == result.budget_spent, "V2 presupuesto gastado incorrecto")
    _require(spent <= budget, "V2 excede el presupuesto global")
    _require(budget - spent == result.budget_remaining, "V2 saldo presupuestal incorrecto")
    _require(utility_by_node == result.utility_by_node, "V2 utilidad por nodo incorrecta")
    _require(sum(utility_by_node) == result.total_utility, "V2 utilidad total incorrecta")
    return {"valido": True, "restricciones": ["fallas por ronda", "cupo por ronda", "capacidad por nodo", "presupuesto global", "utilidad recalculada"]}


def _scenario_objective(scenario: Mapping[str, Any], allocation: tuple[int, ...], kind: str) -> float:
    nodes = scenario["nodos"]
    ids = [node["id"] for node in nodes]
    utilities = [node["utilidad"] for node in nodes]
    edges = [(ids.index(edge["u"]), ids.index(edge["v"])) for edge in scenario["grafo"]]
    gamma = float(scenario["parametros"]["gamma"])
    value = sum(utilities[i][amount] for i, amount in enumerate(allocation))
    if kind == "aditivo":
        h = scenario["h"]
        degree = [0] * len(ids)
        for i, j in edges:
            degree[i] += 1
            degree[j] += 1
        value += gamma * sum(degree[i] * h[amount] for i, amount in enumerate(allocation))
    else:
        value -= gamma * sum(
            min(utilities[i][allocation[i]], utilities[j][allocation[j]]) for i, j in edges
        )
    return float(value)


def _verify_v3_scenario(scenario: Mapping[str, Any], solved: Any, kind: str) -> None:
    for label, solution in (("voraz", solved.greedy), ("exacta", solved.exact)):
        if solution is None:
            continue
        allocation = solution.allocation
        capacities = [node["presupuesto_total_nodo"] for node in scenario["nodos"]]
        budget = scenario["parametros"]["presupuesto_ruido_B"]
        _require(len(allocation) == len(capacities), f"V3 {kind} {label}: longitud incorrecta")
        _require(all(isinstance(x, int) and 0 <= x <= capacities[i] for i, x in enumerate(allocation)),
                 f"V3 {kind} {label}: capacidad individual inválida")
        used = sum(allocation)
        _require(used <= budget, f"V3 {kind} {label}: excede presupuesto")
        _require(used == solution.budget_used, f"V3 {kind} {label}: presupuesto usado incorrecto")
        _require(budget - used == solution.budget_remaining, f"V3 {kind} {label}: saldo incorrecto")
        expected = _scenario_objective(scenario, allocation, kind)
        _require(math.isclose(expected, solution.total_utility, rel_tol=1e-9, abs_tol=1e-9),
                 f"V3 {kind} {label}: utilidad no coincide con la función objetivo")


def _verify_v3(data: Mapping[str, Any], result: Any) -> dict[str, Any]:
    _verify_v3_scenario(data["aditivo"], result.additive, "aditivo")
    _verify_v3_scenario(data["competencia"], result.competition, "competencia")
    return {"valido": True, "restricciones": ["capacidad por nodo", "presupuesto máximo", "objetivos aditivo y competencia recalculados"]}


def solve_case(data: Mapping[str, Any], *, exact_max_nodes: int = 18,
               max_states: int = 1_000_000, max_transitions: int = 10_000_000,
               exact_max_states: int = 250_000) -> dict[str, Any]:
    """Detecta el contrato G2, ejecuta el algoritmo y verifica su resultado."""
    if not isinstance(data, Mapping):
        raise ValueError("La raíz del JSON debe ser un objeto")
    case = data.get("caso")
    if case == "variante_1":
        result = solve_g2_variant1(data, exact_max_nodes=exact_max_nodes)
        verification = _verify_v1(data, result)
    elif case == "variante_2":
        result = solve_g2_variant2(data, max_states=max_states, max_transitions=max_transitions)
        verification = _verify_v2(data, result)
    elif case == "variante_3":
        result = solve_g2_variant3(data, exact_max_states=exact_max_states)
        verification = _verify_v3(data, result)
    else:
        raise ValueError("No se reconoce el campo 'caso'. Valores admitidos: variante_1, variante_2, variante_3")
    return {"caso": case, "verificacion": verification, "resultado": asdict(result)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Ejecutor unificado de las variantes G2")
    parser.add_argument("input", help="Ruta al archivo JSON de entrada")
    parser.add_argument("--exact-max-nodes", type=int, default=18,
                        help="Máximo de nodos para referencia exacta de V1")
    parser.add_argument("--max-states", type=int, default=1_000_000,
                        help="Máximo de estados para la búsqueda exacta de V2")
    parser.add_argument("--max-transitions", type=int, default=10_000_000,
                        help="Máximo de transiciones para la búsqueda exacta de V2")
    parser.add_argument("--exact-max-states", type=int, default=250_000,
                        help="Máximo de estados para referencias exactas de V3")
    parser.add_argument("--output", type=Path, help="Ruta opcional para guardar el resultado JSON")
    args = parser.parse_args()

    try:
        with Path(args.input).open("r", encoding="utf-8") as file:
            data = json.load(file)
        report = solve_case(
            data,
            exact_max_nodes=args.exact_max_nodes,
            max_states=args.max_states,
            max_transitions=args.max_transitions,
            exact_max_states=args.exact_max_states,
        )
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))

    serialized = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized + "\n", encoding="utf-8")
    print(serialized)


if __name__ == "__main__":
    main()
