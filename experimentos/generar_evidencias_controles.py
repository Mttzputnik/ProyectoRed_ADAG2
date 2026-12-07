"""Genera expedientes reproducibles de sustentación para los controles G2."""
from __future__ import annotations

import argparse
import copy
import json
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

from algoritmos.configuracion_modelo import merge_model_config
from algoritmos.evidencias import save_execution_evidence
from algoritmos.ejecutor_casos import solve_case
from algoritmos.politicas_gasto_rondas import solve_round_policy
from algoritmos.verificacion_independiente import verify_round_policy_result

ROOT = Path(__file__).resolve().parents[1]
SUPPLIED = ROOT / "datos" / "suministrados"
SEED = 2026
FAILURE_PROBABILITY = 0.2


def _read_fixture(name: str) -> dict[str, Any]:
    return json.loads((SUPPLIED / name).read_text(encoding="utf-8"))


def _save(
    report: dict[str, Any],
    *,
    source_name: str,
    input_data: dict[str, Any],
    output_dir: Path,
    execution_parameters: dict[str, Any],
    elapsed: float,
    algorithm: str,
) -> Path:
    if not report["verificacion"]["valido"]:
        raise RuntimeError(f"La verificación falló para {source_name}")
    return save_execution_evidence(
        report,
        source_name=source_name,
        output_root=output_dir,
        input_data=input_data,
        execution_parameters=execution_parameters,
        elapsed_seconds=elapsed,
        algorithm=algorithm,
        model_config=merge_model_config(),
    )


def generate_control_evidence(output_dir: str | Path) -> list[Path]:
    """Ejecuta V1, V2 con ambas políticas y el control oficial V3."""
    destination = Path(output_dir)
    evidence: list[Path] = []

    for filename, algorithm in (
        ("costos_participacion.json", "G2-V1: algoritmos A/B y referencia exacta"),
        ("control_competencia_dos_nodos.json", "G2-V3: control de competencia"),
    ):
        data = _read_fixture(filename)
        start = time.perf_counter()
        report = solve_case(data)
        elapsed = time.perf_counter() - start
        evidence.append(
            _save(
                report,
                source_name=filename,
                input_data=data,
                output_dir=destination,
                execution_parameters={"exact_max_states": 250_000},
                elapsed=elapsed,
                algorithm=algorithm,
            )
        )

    v2_fixture = _read_fixture("rondas_con_fallas.json")
    for policy, residual_case in (
        ("uniform", False),
        ("front_loaded", False),
        ("uniform", True),
    ):
        data = copy.deepcopy(v2_fixture)
        if residual_case:
            data["parametros"]["presupuesto_ruido_B"] += 1
        start = time.perf_counter()
        result = solve_round_policy(
            data,
            policy=policy,
            failure_probability=FAILURE_PROBABILITY,
            seed=SEED,
        )
        elapsed = time.perf_counter() - start
        input_data = copy.deepcopy(data)
        input_data["fallas"] = {
            "modo": "fijadas",
            "por_ronda": [row["fallidos"] for row in result.trace],
        }
        input_data["parametros"]["politica_gasto"] = policy
        input_data["parametros"]["probabilidad_falla"] = FAILURE_PROBABILITY
        input_data["parametros"]["semilla"] = SEED
        report = {
            "caso": "variante_2",
            "verificacion": verify_round_policy_result(input_data, result),
            "resultado": asdict(result),
        }
        suffix = "_residuo" if residual_case else ""
        evidence.append(
            _save(
                report,
                source_name=f"rondas_con_fallas_{policy}{suffix}.json",
                input_data=input_data,
                output_dir=destination,
                execution_parameters={
                    "policy": policy,
                    "failure_probability": FAILURE_PROBABILITY,
                    "seed": SEED,
                    "unprogrammed_budget": result.unprogrammed_budget,
                },
                elapsed=elapsed,
                algorithm=f"G2-V2: política {policy}, semilla {SEED}",
            )
        )
    return evidence


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "resultados" / "controles_g2",
        help="Directorio que contendrá los expedientes individuales",
    )
    args = parser.parse_args()
    folders = generate_control_evidence(args.output_dir)
    for folder in folders:
        print(folder)
    print(f"\n{len(folders)} expedientes verificados guardados en {args.output_dir}")


if __name__ == "__main__":
    main()
