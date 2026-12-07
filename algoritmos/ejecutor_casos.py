"""Punto de entrada unificado para ejecutar y verificar casos G2."""
from __future__ import annotations

import argparse
import copy
import json
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Mapping

from .cobertura_con_costos import solve_g2_variant1
from .optimizacion_rondas_fallas import solve_g2_variant2
from .heuristica_secuencial_rondas import solve_g2_variant2_greedy
from .optimizacion_interacciones_grafo import solve_g2_variant3, solve_g2_v3_competition_control
from .heuristica_competencia import solve_competition_local_search
from .asignacion_influencia_vecinal import build_neighbors, effective_inputs, greedy_neighbor_allocate, exact_neighbor_allocate, local_search_neighbor_allocate, concave_tangent_upper_bound
from .verificacion_influencia_vecinal import verify_neighbor_case
from .verificacion_independiente import (
    _verify_v1, _verify_v2, _verify_v2_greedy, _verify_v3,
    _verify_v3_competition_control,
)
from .simulacion_vecinal_multirronda import simulate_neighbor_rounds
from .cotas_continuas_vecinales import frank_wolfe_neighbor_relaxation
from .vecinos_tabla import solve_table_neighbor_case
from .evidencias import save_execution_evidence
from .configuracion_modelo import merge_model_config


def _solve_v3_neighbor(data: Mapping[str, Any], max_allocations: int, default_alpha: float) -> dict[str, Any]:
    params, nodes = data["parametros"], data["nodos"]
    if not nodes:
        raise ValueError("El modelo de influencia vecinal requiere al menos un nodo")
    ids = [node["id"] for node in nodes]
    if len(ids) != len(set(ids)):
        raise ValueError("Los identificadores de nodos deben ser únicos")
    index = {node_id: i for i, node_id in enumerate(ids)}
    edges = []
    for edge in data["grafo"]:
        if edge.get("u") not in index or edge.get("v") not in index:
            raise ValueError("Una arista referencia un nodo inexistente")
        edges.append((index[edge["u"]], index[edge["v"]], edge["peso"]))
    neighbors = build_neighbors(len(nodes), edges)
    coefficients = [node["coeficiente"] for node in nodes]
    capacities = [node["capacidad"] for node in nodes]
    budget, alpha = params["presupuesto"], params.get("alpha", default_alpha)
    greedy = greedy_neighbor_allocate(coefficients, neighbors, capacities, budget, alpha=alpha)
    local = local_search_neighbor_allocate(coefficients, neighbors, capacities, budget, alpha=alpha)
    upper_bound = concave_tangent_upper_bound(greedy.allocation, coefficients, neighbors,
                                               capacities, budget, alpha=alpha)
    frank_wolfe = frank_wolfe_neighbor_relaxation(
        coefficients, neighbors, capacities, budget, alpha=alpha,
        initial=greedy.allocation,
    )
    exact, exact_error = None, None
    try:
        exact = exact_neighbor_allocate(coefficients, neighbors, capacities, budget,
                                        alpha=alpha, max_allocations=max_allocations)
    except ValueError as exc:
        if "max_allocations" not in str(exc):
            raise
        exact_error = str(exc)
    greedy_data = asdict(greedy)
    greedy_data["effective_inputs"] = effective_inputs(greedy.allocation, neighbors, alpha)
    result = {"greedy": greedy_data, "local_search": asdict(local),
              "exact": asdict(exact) if exact else None,
              "continuous_upper_bound": upper_bound, "frank_wolfe_relaxation": frank_wolfe,
              "exact_unavailable_reason": exact_error, "node_order": ids, "alpha": alpha}
    return {"caso": "variante_3_vecinal", "verificacion": verify_neighbor_case(data, result),
            "resultado": result}


def solve_case(data: Mapping[str, Any], *, exact_max_nodes: int = 18,
               max_seed_combinations: int = 100_000,
               max_states: int = 1_000_000, max_transitions: int = 10_000_000,
               exact_max_states: int = 250_000, neighbor_max_allocations: int = 200_000,
               neighbor_alpha: float = 0.3) -> dict[str, Any]:
    """Detecta el contrato G2, ejecuta el algoritmo y verifica su resultado."""
    if not isinstance(data, Mapping):
        raise ValueError("La raíz del JSON debe ser un objeto")
    case = data.get("caso")
    heuristic_report = None
    if case == "variante_1":
        result = solve_g2_variant1(data, exact_max_nodes=exact_max_nodes,
                                   max_seed_combinations=max_seed_combinations)
        verification = _verify_v1(data, result)
    elif case == "variante_2":
        result = solve_g2_variant2(data, max_states=max_states, max_transitions=max_transitions)
        verification = _verify_v2(data, result)
        heuristic = solve_g2_variant2_greedy(data)
        heuristic_report = {"verificacion": _verify_v2_greedy(data, heuristic, result),
                            "resultado": asdict(heuristic)}
    elif case == "variante_3":
        result = solve_g2_variant3(data, exact_max_states=exact_max_states)
        verification = _verify_v3(data, result)
    elif case == "control_g2_v3_competencia":
        solved = solve_g2_v3_competition_control(data, exact_max_states=exact_max_states)
        heuristic = solve_competition_local_search(data)
        result = {
            **asdict(solved),
            "local_search": asdict(heuristic),
        }
        verification = _verify_v3_competition_control(
            data, solved.greedy, solved.exact, heuristic.improved
        )
        return {"caso": case, "verificacion": verification, "resultado": result}
    elif case == "variante_3_vecinal":
        return _solve_v3_neighbor(data, neighbor_max_allocations, neighbor_alpha)
    elif case == "variante_3_vecinal_tabla":
        return solve_table_neighbor_case(data, max_allocations=neighbor_max_allocations)
    elif case == "variante_3_vecinal_multirronda":
        params = data["parametros"]
        result = simulate_neighbor_rounds(
            data["nodos"], data["grafo"],
            rounds=params["rondas"], budget_per_round=params["presupuesto_por_ronda"],
            alpha=params.get("alpha", neighbor_alpha),
            failure_probability=params.get("probabilidad_falla", 0.0),
            seed=params.get("semilla", 2026),
        )
        checks = []
        node_ids = {node["id"] for node in data["nodos"]}
        for node in data["nodos"]:
            allocated = result["cumulative_allocation"][node["id"]]
            checks.append(allocated <= node["capacidad"])
        for round_result in result["rounds"]:
            allocation = round_result["allocation"]
            checks.append(sum(allocation.values()) <= params["presupuesto_por_ronda"])
            checks.append(set(allocation).issubset(node_ids))
            checks.extend(
                isinstance(amount, int) and not isinstance(amount, bool) and amount >= 0
                for amount in allocation.values()
            )
            checks.append(all(node_id in node_ids for node_id in round_result["active_nodes"]))
        verification = {"valido": all(checks), "restricciones": [
            "capacidades acumuladas respetadas", "fallas reproducibles por semilla",
            "presupuesto por ronda", "asignaciones enteras no negativas",
            "nodos activos y asignaciones pertenecen al conjunto de entrada"
        ]}
        return {"caso": case, "verificacion": verification, "resultado": result}
    else:
        raise ValueError("No se reconoce 'caso'. Valores admitidos: variante_1, variante_2, variante_3, control_g2_v3_competencia, variante_3_vecinal, variante_3_vecinal_tabla, variante_3_vecinal_multirronda")
    report = {"caso": case, "verificacion": verification, "resultado": asdict(result)}
    if heuristic_report is not None:
        report["heuristica_secuencial"] = heuristic_report
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Ejecutor unificado de las variantes G2")
    parser.add_argument("input", help="Ruta al archivo JSON de entrada")
    parser.add_argument("--exact-max-nodes", type=int)
    parser.add_argument("--max-seed-combinations", type=int)
    parser.add_argument("--max-states", type=int)
    parser.add_argument("--max-transitions", type=int)
    parser.add_argument("--exact-max-states", type=int)
    parser.add_argument("--neighbor-max-allocations", type=int)
    parser.add_argument("--model-config", type=Path, help="JSON opcional con sobreescrituras de configuración del modelo")
    parser.add_argument("--output", type=Path, help="Ruta para guardar una copia del informe JSON")
    parser.add_argument("--evidence-dir", type=Path, default=Path("resultados/ejecuciones"))
    parser.add_argument("--no-evidence", action="store_true")
    args = parser.parse_args()

    try:
        original_data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        data = copy.deepcopy(original_data)
        overrides = json.loads(args.model_config.read_text(encoding="utf-8")) if args.model_config else None
        config = merge_model_config(overrides)
        if (isinstance(overrides, Mapping) and isinstance(overrides.get("v3"), Mapping)
                and "gamma" in overrides["v3"] and data.get("caso") == "variante_3"):
            for scenario_name in ("aditivo", "competencia"):
                data[scenario_name]["parametros"]["gamma"] = config["v3"]["gamma"]
        if (isinstance(overrides, Mapping) and isinstance(overrides.get("v3"), Mapping)
                and isinstance(overrides["v3"].get("influence"), Mapping)
                and "alpha" in overrides["v3"]["influence"]
                and data.get("caso") == "variante_3_vecinal"):
            data["parametros"]["alpha"] = config["v3"]["influence"]["alpha"]
        parameters = {
            "exact_max_nodes": args.exact_max_nodes if args.exact_max_nodes is not None else config["v1"]["exact_max_nodes"],
            "max_seed_combinations": args.max_seed_combinations if args.max_seed_combinations is not None else config["v1"]["max_seed_combinations"],
            "max_states": args.max_states if args.max_states is not None else config["v2"]["max_states"],
            "max_transitions": args.max_transitions if args.max_transitions is not None else config["v2"]["max_transitions"],
            "exact_max_states": args.exact_max_states if args.exact_max_states is not None else config["v3"]["exact_max_states"],
            "neighbor_max_allocations": args.neighbor_max_allocations if args.neighbor_max_allocations is not None else config["v3"]["influence"]["max_allocations"],
            "neighbor_alpha": config["v3"]["influence"]["alpha"],
        }
        start = time.perf_counter()
        report = solve_case(data, **parameters)
        elapsed = time.perf_counter() - start
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        parser.error(str(exc))

    evidence_path = None
    if not args.no_evidence:
        evidence_path = save_execution_evidence(
            report, source_name=args.input, output_root=args.evidence_dir,
            input_data=original_data, execution_parameters=parameters, elapsed_seconds=elapsed,
            model_config=config,
        )
        report["evidencias"] = str(evidence_path)
    serialized = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized + "\n", encoding="utf-8")
    print(serialized)
    if evidence_path:
        print(f"\nEvidencias guardadas en: {evidence_path}")


if __name__ == "__main__":
    main()
