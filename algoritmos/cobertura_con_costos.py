"""Adaptador y resolución de G2 variante 1 (costos de participación).

Modelo: Maximum Coverage con costos positivos y presupuesto total W.
La solución voraz es una heurística por ganancia marginal/costo; para los
casos pequeños se calcula además el óptimo exacto como referencia.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from itertools import combinations
from pathlib import Path
from typing import Any, Mapping

from .seleccion_cobertura import SelectionResult, greedy_budgeted_coverage
from .variantes_cobertura_costos import (
    budgeted_coverage_algorithm_a,
    budgeted_coverage_algorithm_b,
)


@dataclass(frozen=True)
class G2Variant1Result:
    selected: tuple[str, ...]
    selected_cost: int
    covered_elements: tuple[str, ...]
    coverage: int
    marginal_gains: tuple[int, ...]
    budget: int
    remaining_budget: int
    greedy_trace: tuple[dict[str, Any], ...]
    exact_selected: tuple[str, ...] | None
    exact_cost: int | None
    exact_coverage: int | None
    algorithm_a_selected: tuple[str, ...]
    algorithm_a_cost: int
    algorithm_a_coverage: int
    algorithm_b_selected: tuple[str, ...]
    algorithm_b_cost: int
    algorithm_b_coverage: int
    algorithm_b_marginal_gains: tuple[int, ...]


def load_g2_variant1(path: str | Path) -> dict[str, Any]:
    """Lee y valida el JSON de G2 variante 1."""
    try:
        with Path(path).open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"No fue posible leer el archivo JSON: {exc}") from exc
    validate_g2_variant1(data)
    return data


def validate_g2_variant1(data: Mapping[str, Any]) -> None:
    """Valida el contrato de datos documentado en datos/administrados/README.md."""
    if not isinstance(data, Mapping):
        raise ValueError("La raíz del JSON debe ser un objeto")
    if data.get("caso") != "variante_1":
        raise ValueError("El campo caso debe ser 'variante_1'")
    params = data.get("parametros")
    if not isinstance(params, Mapping) or params.get("variante") != "costos_participacion":
        raise ValueError("La variante debe ser 'costos_participacion'")
    budget = params.get("presupuesto_participacion_W")
    if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
        raise ValueError("presupuesto_participacion_W debe ser un entero no negativo")
    nodes = data.get("nodos")
    if not isinstance(nodes, list):
        raise ValueError("nodos debe ser una lista")
    declared_n = params.get("numero_nodos")
    if isinstance(declared_n, bool) or not isinstance(declared_n, int) or declared_n != len(nodes):
        raise ValueError("numero_nodos debe coincidir con la cantidad de nodos")
    seen: set[str] = set()
    for index, node in enumerate(nodes):
        if not isinstance(node, Mapping):
            raise ValueError(f"El nodo en posición {index} debe ser un objeto")
        node_id = node.get("id")
        if not isinstance(node_id, str) or not node_id.strip():
            raise ValueError(f"El nodo en posición {index} requiere un id no vacío")
        if node_id in seen:
            raise ValueError(f"Identificador de nodo duplicado: {node_id}")
        seen.add(node_id)
        cost = node.get("costo_participacion")
        if isinstance(cost, bool) or not isinstance(cost, int) or cost <= 0:
            raise ValueError(f"El costo de {node_id} debe ser un entero positivo")
        covered = node.get("cubre")
        if not isinstance(covered, list) or any(not isinstance(item, str) or not item for item in covered):
            raise ValueError(f"cubre de {node_id} debe ser una lista de identificadores no vacíos")
        if len(set(covered)) != len(covered):
            raise ValueError(f"cubre de {node_id} contiene elementos duplicados")


def exact_budgeted_coverage(
    sets_by_node: Mapping[str, set[str]],
    costs: Mapping[str, int],
    budget: int,
) -> SelectionResult:
    """Óptimo exacto por enumeración de subconjuntos; solo para instancias pequeñas."""
    best_nodes: tuple[str, ...] = ()
    best_covered: set[str] = set()
    nodes = list(sets_by_node)
    for size in range(len(nodes) + 1):
        for candidate in combinations(nodes, size):
            if sum(costs[node] for node in candidate) > budget:
                continue
            covered: set[str] = set()
            for node in candidate:
                covered.update(sets_by_node[node])
            if len(covered) > len(best_covered):
                best_nodes, best_covered = candidate, covered
    return SelectionResult(best_nodes, float(len(best_covered)), ())


def solve_g2_variant1(
    data: Mapping[str, Any], *, exact_max_nodes: int = 18,
    max_seed_combinations: int = 100_000,
) -> G2Variant1Result:
    """Resuelve G2-V1; omite la enumeración exacta si N supera el umbral.

    El voraz se ejecuta para cualquier tamaño admitido por memoria. La referencia
    exacta enumera subconjuntos y por eso se limita por defecto a 18 nodos.
    Usa exact_max_nodes=None para solicitarla explícitamente sin límite.
    """
    validate_g2_variant1(data)
    if exact_max_nodes is not None and (
        isinstance(exact_max_nodes, bool)
        or not isinstance(exact_max_nodes, int)
        or exact_max_nodes < 0
    ):
        raise ValueError("exact_max_nodes debe ser un entero no negativo o None")
    nodes = data["nodos"]
    budget = data["parametros"]["presupuesto_participacion_W"]
    sets_by_node = {node["id"]: set(node["cubre"]) for node in nodes}
    costs = {node["id"]: node["costo_participacion"] for node in nodes}

    selection = greedy_budgeted_coverage(sets_by_node, costs, budget)
    algorithm_a = budgeted_coverage_algorithm_a(sets_by_node, costs, budget)
    algorithm_b = budgeted_coverage_algorithm_b(
        sets_by_node, costs, budget,
        max_seed_combinations=max_seed_combinations,
    )
    covered: set[str] = set()
    trace: list[dict[str, Any]] = []
    for step, (node_id, gain) in enumerate(zip(selection.selected, selection.marginal_gains), start=1):
        new_elements = sorted(sets_by_node[node_id] - covered)
        covered.update(new_elements)
        spent = sum(costs[item] for item in selection.selected[:step])
        trace.append({
            "paso": step,
            "nodo": node_id,
            "ganancia_marginal": int(gain),
            "costo": costs[node_id],
            "relacion_ganancia_costo": gain / costs[node_id],
            "elementos_nuevos": new_elements,
            "cobertura_acumulada": len(covered),
            "presupuesto_consumido": spent,
            "presupuesto_restante": budget - spent,
        })

    exact = (
        exact_budgeted_coverage(sets_by_node, costs, budget)
        if exact_max_nodes is None or len(nodes) <= exact_max_nodes
        else None
    )

    return G2Variant1Result(
        selected=selection.selected,
        selected_cost=sum(costs[node_id] for node_id in selection.selected),
        covered_elements=tuple(sorted(covered)),
        coverage=len(covered),
        marginal_gains=tuple(int(value) for value in selection.marginal_gains),
        budget=budget,
        remaining_budget=budget - sum(costs[node_id] for node_id in selection.selected),
        greedy_trace=tuple(trace),
        exact_selected=exact.selected if exact is not None else None,
        exact_cost=(sum(costs[node_id] for node_id in exact.selected) if exact is not None else None),
        exact_coverage=(int(exact.utility) if exact is not None else None),
        algorithm_a_selected=tuple(algorithm_a.selected),
        algorithm_a_cost=sum(costs[node_id] for node_id in algorithm_a.selected),
        algorithm_a_coverage=int(algorithm_a.utility),
        algorithm_b_selected=tuple(algorithm_b.selected),
        algorithm_b_cost=sum(costs[node_id] for node_id in algorithm_b.selected),
        algorithm_b_coverage=int(algorithm_b.utility),
        algorithm_b_marginal_gains=tuple(int(value) for value in algorithm_b.marginal_gains),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Resolver G2 variante 1")
    parser.add_argument(
        "input",
        nargs="?",
        default="datos/administrados/costos_participacion.json",
        help="Ruta al JSON de G2 variante 1",
    )
    parser.add_argument(
        "--max-seed-combinations", type=int, default=100_000,
        help="Máximo de semillas triples para el algoritmo B",
    )
    parser.add_argument(
        "--exact-max-nodes", type=int, default=18,
        help="Máximo de nodos para calcular referencia exacta (0 la omite; -1 no es válido)",
    )
    args = parser.parse_args()
    result = solve_g2_variant1(load_g2_variant1(args.input), exact_max_nodes=args.exact_max_nodes, max_seed_combinations=args.max_seed_combinations)
    print(json.dumps(asdict(result), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
