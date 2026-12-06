"""Punto de entrada unificado para ejecutar y verificar casos G2.

Uso:
    python -m algoritmos.ejecutor_casos ruta/al/caso.json
    python -m algoritmos.ejecutor_casos ruta/al/caso.json --exact-max-nodes 18
    python -m algoritmos.ejecutor_casos ruta/al/caso.json --max-states 1000000
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any, Mapping

from .cobertura_con_costos import solve_g2_variant1
from .optimizacion_rondas_fallas import solve_g2_variant2
from .heuristica_secuencial_rondas import solve_g2_variant2_greedy
from .optimizacion_interacciones_grafo import solve_g2_variant3
from .verificacion_independiente import _verify_v1, _verify_v2, _verify_v2_greedy, _verify_v3
from .evidencias import save_execution_evidence\nfrom .evidencias import save_execution_evidence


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
        result = solve_g2_variant1(data, exact_max_nodes=exact_max_nodes, max_seed_combinations=max_seed_combinations)
        verification = _verify_v1(data, result)
    elif case == "variante_2":
        result = solve_g2_variant2(data, max_states=max_states, max_transitions=max_transitions)
        verification = _verify_v2(data, result)
        heuristic = solve_g2_variant2_greedy(data)
        heuristic_verification = _verify_v2_greedy(data, heuristic, result)
        heuristic_report = {
            "verificacion": heuristic_verification,
            "resultado": asdict(heuristic),
        }
    elif case == "variante_3":
        result = solve_g2_variant3(data, exact_max_states=exact_max_states)
        verification = _verify_v3(data, result)
    else:
        raise ValueError("No se reconoce el campo 'caso'. Valores admitidos: variante_1, variante_2, variante_3")
    report = {"caso": case, "verificacion": verification, "resultado": asdict(result)}
    if heuristic_report is not None:
        report["heuristica_secuencial"] = heuristic_report
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Ejecutor unificado de las variantes G2")
    parser.add_argument("input", help="Ruta al archivo JSON de entrada")
    parser.add_argument("--exact-max-nodes", type=int, default=18,
                        help="Máximo de nodos para referencia exacta de V1")
    parser.add_argument("--max-seed-combinations", type=int, default=100_000,
                        help="Máximo de semillas triples que examina el algoritmo B de V1")
    parser.add_argument("--max-states", type=int, default=1_000_000,
                        help="Máximo de estados para la búsqueda exacta de V2")
    parser.add_argument("--max-transitions", type=int, default=10_000_000,
                        help="Máximo de transiciones para la búsqueda exacta de V2")
    parser.add_argument("--exact-max-states", type=int, default=250_000,
                        help="Máximo de estados para referencias exactas de V3")
    parser.add_argument("--output", type=Path, help="Ruta opcional para guardar una copia del informe JSON")
    parser.add_argument("--evidence-dir", type=Path, default=Path("resultados/ejecuciones"),
                        help="Directorio raíz de evidencias automáticas")
    parser.add_argument("--no-evidence", action="store_true",
                        help="Desactiva la generación automática de evidencias")
    args = parser.parse_args()

    try:
        with Path(args.input).open("r", encoding="utf-8") as file:
            data = json.load(file)
        report = solve_case(
            data,
            exact_max_nodes=args.exact_max_nodes,
            max_seed_combinations=args.max_seed_combinations,
            max_states=args.max_states,
            max_transitions=args.max_transitions,
            exact_max_states=args.exact_max_states,
        )
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))

    evidence_path = None
    if not args.no_evidence:
        evidence_path = save_execution_evidence(
            report, source_name=args.input, output_root=args.evidence_dir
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
