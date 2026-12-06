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
from .optimizacion_interacciones_grafo import solve_g2_variant3
from .verificacion_independiente import _verify_v1, _verify_v2, _verify_v2_greedy, _verify_v3
from .evidencias import save_execution_evidence
from .configuracion_modelo import merge_model_config


def solve_case(data: Mapping[str, Any], *, exact_max_nodes: int = 18,
               max_seed_combinations: int = 100_000,
               max_states: int = 1_000_000, max_transitions: int = 10_000_000,
               exact_max_states: int = 250_000) -> dict[str, Any]:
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
    else:
        raise ValueError("No se reconoce 'caso'. Valores admitidos: variante_1, variante_2, variante_3")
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
        parameters = {
            "exact_max_nodes": args.exact_max_nodes if args.exact_max_nodes is not None else config["v1"]["exact_max_nodes"],
            "max_seed_combinations": args.max_seed_combinations if args.max_seed_combinations is not None else config["v1"]["max_seed_combinations"],
            "max_states": args.max_states if args.max_states is not None else config["v2"]["max_states"],
            "max_transitions": args.max_transitions if args.max_transitions is not None else config["v2"]["max_transitions"],
            "exact_max_states": args.exact_max_states if args.exact_max_states is not None else config["v3"]["exact_max_states"],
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
