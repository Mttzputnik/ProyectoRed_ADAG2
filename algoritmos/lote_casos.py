"""Ejecución por lotes de archivos JSON con perfilado y evidencia reproducible."""
from __future__ import annotations

import argparse
import cProfile
import csv
import json
import math
import pstats
import time
import tracemalloc
from pathlib import Path
from typing import Any, Mapping

from .ejecutor_casos import solve_case
from .evidencias import save_execution_evidence


def _case_summary(report: Mapping[str, Any]) -> tuple[str, Any, Any]:
    case = str(report.get("caso", "desconocido"))
    valid = report.get("verificacion", {}).get("valido", False)
    result = report.get("resultado", {})
    utility = result.get("total_utility", result.get("utilidad_total", ""))
    if utility == "":
        def find(value: Any) -> Any:
            if isinstance(value, Mapping):
                for key, item in value.items():
                    if key in {"total_utility", "coverage", "exact_coverage"} and isinstance(item, (int, float)):
                        return item
                    found = find(item)
                    if found != "":
                        return found
            elif isinstance(value, list):
                for item in value:
                    found = find(item)
                    if found != "":
                        return found
            return ""
        utility = find(result)
    return case, valid, utility


def run_batch(
    input_dir: str | Path,
    *,
    output_dir: str | Path = "resultados/lotes",
    recursive: bool = True,
    max_file_bytes: int = 20 * 1024 * 1024,
    save_evidence: bool = True,
    solver_options: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Procesa todos los JSON; los errores individuales no abortan el lote."""
    source = Path(input_dir).expanduser().resolve()
    destination = Path(output_dir).expanduser().resolve()
    if not source.exists() or not source.is_dir():
        raise ValueError(f"El directorio de entrada no existe o no es directorio: {source}")
    if source == destination or source in destination.parents:
        raise ValueError("El directorio de salida no puede estar dentro del directorio de entrada")
    if isinstance(max_file_bytes, bool) or not isinstance(max_file_bytes, int) or max_file_bytes < 1:
        raise ValueError("max_file_bytes debe ser un entero positivo")

    iterator = source.rglob("*.json") if recursive else source.glob("*.json")
    files = sorted(path for path in iterator if path.is_file())
    destination.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    options = dict(solver_options or {})

    for path in files:
        relative = path.relative_to(source).as_posix()
        started = time.perf_counter()
        row: dict[str, Any] = {
            "archivo": relative, "estado": "error", "caso": "", "valido": False,
            "utilidad": "", "duracion_segundos": "", "tamano_entrada_bytes": "",
            "llamadas_funcion_python": "", "llamadas_primitivas_python": "",
            "memoria_pico_bytes": "", "evidencias": "", "error": "",
        }
        try:
            raw = path.read_bytes()
            row["tamano_entrada_bytes"] = len(raw)
            if len(raw) > max_file_bytes:
                raise ValueError(f"Archivo excede el límite de {max_file_bytes} bytes")
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, Mapping):
                raise ValueError("La raíz del JSON debe ser un objeto")

            profiler = cProfile.Profile()
            tracing_was_active = tracemalloc.is_tracing()
            if not tracing_was_active:
                tracemalloc.start()
            tracemalloc.reset_peak()
            profiler.enable()
            try:
                report = solve_case(data, **options)
            finally:
                profiler.disable()
                _, peak_memory = tracemalloc.get_traced_memory()
                if not tracing_was_active:
                    tracemalloc.stop()

            stats = pstats.Stats(profiler)
            row["llamadas_funcion_python"] = sum(item[1] for item in stats.stats.values())
            row["llamadas_primitivas_python"] = sum(item[0] for item in stats.stats.values())
            row["memoria_pico_bytes"] = peak_memory
            elapsed = time.perf_counter() - started
            case, valid, utility = _case_summary(report)
            row.update({
                "estado": "correcto" if valid else "verificacion_fallida",
                "caso": case, "valido": valid, "utilidad": utility,
                "duracion_segundos": round(elapsed, 9),
            })
            if save_evidence:
                evidence = save_execution_evidence(
                    report, source_name=relative,
                    output_root=destination / "ejecuciones",
                    input_data=data, execution_parameters=options,
                    elapsed_seconds=elapsed,
                )
                row["evidencias"] = str(evidence)
        except Exception as exc:
            row["estado"] = "error"
            row["valido"] = False
            row["error"] = f"{type(exc).__name__}: {exc}"
            row["duracion_segundos"] = round(time.perf_counter() - started, 9)
        rows.append(row)

    summary_path = destination / "resumen_lote.csv"
    fields = [
        "archivo", "estado", "caso", "valido", "utilidad", "duracion_segundos",
        "tamano_entrada_bytes", "llamadas_funcion_python",
        "llamadas_primitivas_python", "memoria_pico_bytes", "evidencias", "error",
    ]
    with summary_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    result = {
        "directorio_entrada": str(source),
        "total_archivos": len(files),
        "correctos": sum(row["estado"] == "correcto" for row in rows),
        "verificaciones_fallidas": sum(row["estado"] == "verificacion_fallida" for row in rows),
        "errores": sum(row["estado"] == "error" for row in rows),
        "resumen_csv": str(summary_path),
        "casos": rows,
    }
    (destination / "informe_lote.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Ejecuta y verifica un directorio de casos JSON.")
    parser.add_argument("input_dir", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("resultados/lotes"))
    parser.add_argument("--flat", action="store_true", help="No buscar en subdirectorios.")
    parser.add_argument("--max-file-mb", type=float, default=20.0)
    parser.add_argument("--no-evidence", action="store_true")
    args = parser.parse_args()
    if not math.isfinite(args.max_file_mb) or args.max_file_mb <= 0:
        parser.error("--max-file-mb debe ser positivo")
    try:
        report = run_batch(
            args.input_dir, output_dir=args.output_dir, recursive=not args.flat,
            max_file_bytes=int(args.max_file_mb * 1024 * 1024),
            save_evidence=not args.no_evidence,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["errores"] or report["verificaciones_fallidas"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
