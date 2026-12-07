"""Persistencia de expedientes reproducibles y resumen consolidado de ejecuciones."""
from __future__ import annotations

import csv
import json
import platform
import re
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Mapping

from .configuracion_modelo import describe_model

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SUMMARY_FIELDS = [
    "id_ejecucion",
    "fecha_utc",
    "caso",
    "algoritmo",
    "archivo_entrada",
    "duracion_segundos",
    "valido",
    "utilidad_total",
    "utilidad_voraz",
    "utilidad_mejorada",
    "utilidad_exacta",
    "fuente_utilidad_total",
    "directorio_evidencias",
]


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


def _portable_path(value: str | Path) -> str:
    text = str(value)
    if not text:
        return text

    posix_path = PurePosixPath(text)
    if posix_path.is_absolute():
        parts = posix_path.parts
        root_name = REPOSITORY_ROOT.name.casefold()
        for index in range(len(parts) - 1, -1, -1):
            if parts[index].casefold() == root_name:
                return PurePosixPath(*parts[index + 1:]).as_posix()
        return posix_path.name

    windows_path = PureWindowsPath(text)
    if windows_path.is_absolute():
        parts = windows_path.parts
        root_name = REPOSITORY_ROOT.name.casefold()
        for index in range(len(parts) - 1, -1, -1):
            if parts[index].casefold() == root_name:
                return PureWindowsPath(*parts[index + 1:]).as_posix()
        return windows_path.name

    path = Path(text)
    if path.is_absolute():
        try:
            return path.resolve().relative_to(REPOSITORY_ROOT.resolve()).as_posix()
        except ValueError:
            return path.name
    return path.as_posix()


def _utility_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        utility = value.get("total_utility", "")
        return "" if utility is None else utility
    return ""


def _first_utility(*values: Any) -> Any:
    return next((value for value in values if value != ""), "")


def _find_utility(value: Any) -> Any:
    if isinstance(value, Mapping):
        if "total_utility" in value and value["total_utility"] is not None:
            return value["total_utility"]
        for nested in value.values():
            found = _find_utility(nested)
            if found != "":
                return found
    return ""


def _summary_utilities(result: Any) -> dict[str, Any]:
    result_map = result if isinstance(result, Mapping) else {}
    local_search = result_map.get("local_search", {})
    if not isinstance(local_search, Mapping):
        local_search = {}
    greedy_utility = _first_utility(
        _utility_value(result_map.get("greedy")),
        _utility_value(local_search.get("greedy", {})),
    )
    improved_utility = _first_utility(
        _utility_value(local_search.get("improved", {})),
        _utility_value(result_map.get("improved")),
    )
    exact_utility = _first_utility(
        _utility_value(result_map.get("exact")),
        _utility_value(result_map.get("exact_reference")),
        _utility_value(result_map.get("optimal")),
    )
    primary_utility = _first_utility(
        result_map.get("total_utility", ""),
        result_map.get("utilidad_total", ""),
    )
    if primary_utility != "":
        utility, utility_source = primary_utility, "resultado_principal"
    elif exact_utility != "":
        utility, utility_source = exact_utility, "referencia_exacta"
    elif improved_utility != "":
        utility, utility_source = improved_utility, "busqueda_local"
    elif greedy_utility != "":
        utility, utility_source = greedy_utility, "voraz"
    else:
        utility = _find_utility(result_map)
        utility_source = "resultado_principal" if utility != "" else ""
    return {
        "utilidad_total": utility,
        "utilidad_voraz": greedy_utility,
        "utilidad_mejorada": improved_utility,
        "utilidad_exacta": exact_utility,
        "fuente_utilidad_total": utility_source,
    }


def _migrate_summary(path: Path) -> list[str]:
    if not path.exists() or path.stat().st_size == 0:
        return SUMMARY_FIELDS

    with path.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        old_fields = reader.fieldnames or []
        rows = list(reader)

    fields = list(dict.fromkeys([*SUMMARY_FIELDS, *old_fields]))
    normalized_rows = []
    for row in rows:
        normalized = dict(row)
        for column in ("archivo_entrada", "directorio_evidencias"):
            if normalized.get(column):
                normalized[column] = _portable_path(normalized[column])
        evidence_dir = normalized.get("directorio_evidencias", "")
        if evidence_dir:
            evidence_path = Path(evidence_dir)
            if not evidence_path.is_absolute():
                evidence_path = REPOSITORY_ROOT / evidence_path
            report_path = evidence_path / "informe.json"
            if report_path.is_file():
                evidence_report = json.loads(report_path.read_text(encoding="utf-8"))
                normalized.update(_summary_utilities(evidence_report.get("resultado", {})))
        normalized_rows.append(normalized)
    if old_fields == fields and rows == normalized_rows:
        return fields

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            newline="",
            encoding="utf-8-sig",
            delete=False,
            dir=path.parent,
        ) as file:
            temporary_path = Path(file.name)
            writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(normalized_rows)
        temporary_path.replace(path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
    return fields


def _append_summary(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = _migrate_summary(path)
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
    utility_metrics = _summary_utilities(result)

    metadata = {
        "id_ejecucion": folder.name,
        "caso": case,
        "archivo_entrada": _portable_path(source_name),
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
        "algoritmo": algorithm, "archivo_entrada": _portable_path(source_name),
        "duracion_segundos": duration, "valido": valid,
        **utility_metrics,
        "directorio_evidencias": _portable_path(folder),
    })
    return folder
