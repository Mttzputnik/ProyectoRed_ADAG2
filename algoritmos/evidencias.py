"""Persistencia automática y auditable de evidencias de ejecución G2."""
from __future__ import annotations

import csv
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping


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
    elif isinstance(value, list):
        rows.append({"campo": prefix, "valor": json.dumps(value, ensure_ascii=False)})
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
                        rows.append({
                            "seccion": current,
                            "indice": index,
                            **{str(k): json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list, tuple)) else v
                               for k, v in entry.items()},
                        })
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


def save_execution_evidence(
    report: Mapping[str, Any],
    *,
    source_name: str = "entrada_en_memoria",
    output_root: str | Path = "resultados/ejecuciones",
) -> Path:
    """Guarda informe, resultado, trazas y verificaciones en una carpeta única."""
    payload = _jsonable(report)
    if not isinstance(payload, dict):
        raise TypeError("report debe ser un objeto")
    case = str(payload.get("caso", "caso_desconocido"))
    stamp = datetime.now(timezone.utc)
    safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", Path(source_name).stem).strip("_") or "caso"
    folder = Path(output_root) / f"{stamp.strftime('%Y%m%dT%H%M%S_%fZ')}_{safe_name}_{uuid.uuid4().hex[:8]}"
    folder.mkdir(parents=True, exist_ok=False)

    result = payload.get("resultado", {})
    verification = {
        "principal": payload.get("verificacion", {}),
        "heuristica_secuencial": payload.get("heuristica_secuencial", {}).get("verificacion", {}),
    }
    traces = _collect_traces(payload)
    summary_rows = _flatten({"caso": case, "resultado": result})
    verification_rows = _flatten(verification)

    files = {
        "informe.json": payload,
        "resultado.json": {"caso": case, "resultado": result},
        "trazas.json": traces,
        "verificacion.json": verification,
        "metadatos.json": {
            "caso": case,
            "archivo_entrada": source_name,
            "fecha_utc": stamp.isoformat(),
            "formato": "evidencias-g2-v1",
        },
    }
    for filename, content in files.items():
        (folder / filename).write_text(
            json.dumps(content, ensure_ascii=False, indent=2, default=str) + "\n",
            encoding="utf-8",
        )

    _write_csv(folder / "resultado.csv", summary_rows, ["campo", "valor"])
    _write_csv(folder / "trazas.csv", traces, ["seccion", "indice"])
    _write_csv(folder / "verificacion.csv", verification_rows, ["campo", "valor"])
    return folder
