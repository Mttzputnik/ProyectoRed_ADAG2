"""Panel de historial de ejecuciones y resultados experimentales."""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "resultados"
EXECUTIONS = RESULTS / "ejecuciones"


def _execution_rows() -> list[dict]:
    rows = []
    if not EXECUTIONS.exists():
        return rows
    for folder in sorted((p for p in EXECUTIONS.iterdir() if p.is_dir()), reverse=True):
        metadata_path = folder / "metadatos.json"
        if not metadata_path.exists():
            continue
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            rows.append({"fecha_utc": metadata.get("fecha_utc", ""),
                         "caso": metadata.get("caso", ""),
                         "algoritmo": metadata.get("algoritmo", ""),
                         "duracion_segundos": metadata.get("duracion_segundos", ""),
                         "archivo_entrada": metadata.get("archivo_entrada", ""),
                         "directorio": str(folder.relative_to(ROOT)),
                         "ruta": folder})
        except (OSError, json.JSONDecodeError):
            continue
    return rows


def render() -> None:
    st.title("Historial y experimentos")
    st.caption("Consulta ejecuciones auditables y compara mediciones sintéticas.")
    rows = _execution_rows()
    if rows:
        history = pd.DataFrame([{k: v for k, v in row.items() if k != "ruta"} for row in rows])
        variants = sorted(value for value in history["caso"].dropna().unique() if value)
        selected = st.multiselect("Filtrar por variante", variants, default=variants)
        filtered = history[history["caso"].isin(selected)] if selected else history.iloc[0:0]
        st.metric("Ejecuciones registradas", len(filtered))
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        chosen = st.selectbox("Inspeccionar expediente", [r["directorio"] for r in rows])
        selected_row = next(row for row in rows if row["directorio"] == chosen)
        report_path = selected_row["ruta"] / "informe.json"
        if report_path.exists():
            with st.expander("Informe JSON"):
                st.json(json.loads(report_path.read_text(encoding="utf-8")))
        input_path = selected_row["ruta"] / "entrada.json"
        if input_path.exists():
            with st.expander("JSON original de entrada"):
                st.json(json.loads(input_path.read_text(encoding="utf-8")))
    else:
        st.info("Todavía no hay ejecuciones guardadas. Ejecuta un caso para crear el primer expediente.")

    st.divider()
    st.subheader("Comparación de benchmarks")
    candidates = [RESULTS / "benchmark_v2_v3.csv",
                  RESULTS / "benchmark_complejidad_v2_v3.csv",
                  RESULTS / "benchmark_cobertura_costos.csv",
                  RESULTS / "benchmark_influencia_vecinal.csv"]
    available = [path for path in candidates if path.exists()]
    if not available:
        st.info("No hay CSV experimentales todavía. Ejecuta uno de los benchmarks desde la raíz del proyecto.")
        return
    selected_file = st.selectbox("Conjunto experimental", available, format_func=lambda p: p.name)
    try:
        frame = pd.read_csv(selected_file)
    except (OSError, ValueError, pd.errors.ParserError) as exc:
        st.error(f"No se pudo leer el CSV: {exc}")
        return
    if "variant" in frame.columns:
        choices = sorted(frame["variant"].dropna().astype(str).unique())
        chosen_variants = st.multiselect("Variantes del benchmark", choices, default=choices)
        frame = frame[frame["variant"].astype(str).isin(chosen_variants)]
    st.metric("Mediciones visibles", len(frame))
    st.dataframe(frame, use_container_width=True, hide_index=True)
    numeric = [column for column in ("seconds_median", "utility", "ratio_to_exact", "peak_memory_bytes")
               if column in frame.columns and pd.api.types.is_numeric_dtype(frame[column])]
    if numeric:
        metric = st.selectbox("Métrica para visualizar", numeric)
        dimensions = [column for column in ("n", "rounds", "density", "budget_fraction", "alpha")
                      if column in frame.columns and frame[column].notna().any()]
        if dimensions:
            dimension = st.selectbox("Eje de comparación", dimensions)
            chart_data = frame.dropna(subset=[dimension, metric])
            if not chart_data.empty:
                st.line_chart(chart_data, x=dimension, y=metric, color="algorithm" if "algorithm" in chart_data else None)
