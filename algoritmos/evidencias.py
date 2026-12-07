"""Persistencia de expedientes reproducibles y resumen consolidado de ejecuciones."""
from __future__ import annotations

import csv
import json
import platform
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from .configuracion_modelo import describe_model


def _jsonable(value: Any) -> Any:
    if hasattr(value, "__dataclass_fields__"):
        from dataclasses import asdict
        return _jsonable(asdict(value))
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (tuple, list, set)):
        return [_jsonable(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    return value


def _flatten(value: Any, prefix: str = "") -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    if isinstance(value, Mapping):
        for key, item in value.items():
            name = f"{prefix}.{key}" if prefix else str(key)
            rows.extend(_flatten(item, name))
    else:
        rows.append({"campo": prefix, "valor": json.dumps(value, ensure_ascii=False)})
    return rows


def _collect_traces(value: Any, path: str = "") -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if isinstance(value, Mapping):
        for key, item in value.items():
            current = f"{path}.{key}" if path else str(key)
            if isinstance(item, list) and item and all(isinstance(entry, Mapping) for entry in item):
                if re.search(r"trace|traza", str(key), re.IGNORECASE):
                    for index, entry in enumerate(item, start=1):
                        rows.append({"seccion": current, "indice": index,
                                     **{str(k): json.dumps(v, ensure_ascii=False)
                                        if isinstance(v, (dict, list, tuple)) else v
                                        for k, v in entry.items()}})
                    continue
            rows.extend(_collect_traces(item, current))
    elif isinstance(value, list):
        for index, item in enumerate(value, start=1):
            rows.extend(_collect_traces(item, f"{path}[{index}]"))
    return rows


def _write_csv(path: Path, rows: list[dict[str, Any]], fallback_fields: list[str]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row)) or fallback_fields
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _append_summary(path: Path, row: dict[str, Any]) -> None:
    fields = ["id_ejecucion", "fecha_utc", "caso", "algoritmo", "archivo_entrada",
              "duracion_segundos", "valido", "utilidad_total", "directorio_evidencias"]
    path.parent.mkdir(parents=True, exist_ok=True)
    exists = path.exists() and path.stat().st_size > 0
    with path.open("a", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        if not exists:
            writer.writeheader()
        writer.writerow(row)


def save_execution_evidence(
    report: Mapping[str, Any],
    *,
    source_name: str = "entrada_en_memoria",
    output_root: str | Path = "resultados/ejecuciones",
    input_data: Mapping[str, Any] | None = None,
    execution_parameters: Mapping[str, Any] | None = None,
    elapsed_seconds: float | None = None,
    algorithm: str | None = None,
    model_config: Mapping[str, Any] | None = None,
) -> Path:
    """Guarda entrada, salida, configuración, entorno, trazas y resumen global."""
    payload = _jsonable(report)
    if not isinstance(payload, dict):
        raise TypeError("report debe ser un objeto")
    case = str(payload.get("caso", "caso_desconocido"))
    stamp = datetime.now(timezone.utc)
    safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", Path(source_name).stem).strip("_") or "caso"
    root = Path(output_root)
    folder = root / f"{stamp.strftime('%Y%m%dT%H%M%S_%fZ')}_{safe_name}_{uuid.uuid4().hex[:8]}"
    folder.mkdir(parents=True, exist_ok=False)

    result = payload.get("resultado", {})
    verification = {"principal": payload.get("verificacion", {}),
                    "heuristica_secuencial": payload.get("heuristica_secuencial", {}).get("verificacion", {})}
    traces = _collect_traces(payload)
    summary_rows = _flatten({"caso": case, "resultado": result})
    verification_rows = _flatten(verification)
    if input_data is None:
        candidate = Path(source_name)
        if candidate.is_file():
            try:
                input_data = json.loads(candidate.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                input_data = None

    if algorithm is None:
        algorithm = {"variante_1": "v1_algoritmos_a_b_y_referencia",
                     "variante_2": "v2_optimizacion_conjunta_y_heuristica",
                     "variante_3": "v3_voraz_y_referencia_exacta",
                     "control_g2_v3_competencia": "v3_control_competencia_voraz_busqueda_local_y_exacta",
                     "variante_3_vecinal": "v3_influencia_vecinal_lazy_greedy_y_exacta"}.get(case, "desconocido")
    model_description = dict(model_config) if model_config is not None else describe_model(case)
    duration = round(float(elapsed_seconds), 9) if elapsed_seconds is not None else ""
    valid = payload.get("verificacion", {}).get("valido", "")
    utility = result.get("total_utility", result.get("utilidad_total", ""))
    if utility == "" and isinstance(result, Mapping):
        def find_utility(value: Any) -> Any:
            if isinstance(value, Mapping):
                if "total_utility" in value:
                    return value["total_utility"]
                for nested in value.values():
                    found = find_utility(nested)
                    if found != "":
                        return found
            return ""
        utility = find_utility(result)

    metadata = {
        "id_ejecucion": folder.name,
        "caso": case,
        "archivo_entrada": source_name,
        "fecha_utc": stamp.isoformat(),
        "formato": "evidencias-g2-v2",
        "algoritmo": algorithm,
        "parametros_ejecucion": _jsonable(execution_parameters or {}),
        "duracion_segundos": duration,
        "entorno": {"python_version": sys.version, "python_implementation": platform.python_implementation(),
                    "platform": platform.platform()},
        "python_version": platform.python_version(),
        "configuracion_modelo": _jsonable(model_description),
    }
    files = {
        "informe.json": payload,
        "resultado.json": {"caso": case, "resultado": result},
        "trazas.json": traces,
        "verificacion.json": verification,
        "metadatos.json": metadata,
    }
    if input_data is not None:
        files["entrada.json"] = _jsonable(input_data)
    for filename, content in files.items():
        (folder / filename).write_text(json.dumps(content, ensure_ascii=False, indent=2, default=str) + "\n",
                                       encoding="utf-8")
    _write_csv(folder / "resultado.csv", summary_rows, ["campo", "valor"])
    _write_csv(folder / "trazas.csv", traces, ["seccion", "indice"])
    _write_csv(folder / "verificacion.csv", verification_rows, ["campo", "valor"])

    summary_path = root.parent / "resumen.csv" if root.name == "ejecuciones" else root / "resumen.csv"
    _append_summary(summary_path, {
        "id_ejecucion": folder.name, "fecha_utc": stamp.isoformat(), "caso": case,
        "algoritmo": algorithm, "archivo_entrada": source_name, "duracion_segundos": duration,
        "valido": valid, "utilidad_total": utility,
        "directorio_evidencias": str(folder),
    })
    return folder
