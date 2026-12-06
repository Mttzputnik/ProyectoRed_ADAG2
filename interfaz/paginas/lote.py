"""Interfaz para cargar y ejecutar varios casos JSON en una sola campaña."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import streamlit as st

from algoritmos.lote_casos import run_batch


def render() -> None:
    st.title("Ejecución por lotes")
    st.caption("Carga varios JSON, ejecuta cada contrato de forma aislada y descarga el resumen auditable.")
    uploads = st.file_uploader(
        "Selecciona uno o varios archivos JSON",
        type=("json",), accept_multiple_files=True,
        help="Cada archivo debe cumplir uno de los contratos documentados del proyecto.",
    )
    recursive = st.checkbox("Incluir subdirectorios (para ejecución desde CLI)", value=True, disabled=True)
    save_evidence = st.checkbox("Guardar expediente individual por caso", value=True)
    if not uploads:
        st.info("Selecciona archivos JSON para iniciar una campaña.")
        st.code("python -m algoritmos.lote_casos carpeta/de/casos --output-dir resultados/sustentacion")
        return
    st.write(f"Archivos seleccionados: **{len(uploads)}**")
    if not st.button("Ejecutar lote", type="primary"):
        return

    with tempfile.TemporaryDirectory(prefix="proyectored_lote_") as temporary:
        source = Path(temporary) / "entrada"
        source.mkdir()
        for index, upload in enumerate(uploads, start=1):
            safe_name = Path(upload.name).name
            target = source / f"{index:04d}_{safe_name}"
            target.write_bytes(upload.getvalue())
        try:
            report = run_batch(
                source, output_dir=Path("resultados/lotes"),
                recursive=recursive, save_evidence=save_evidence,
            )
        except (OSError, ValueError) as exc:
            st.error(f"No fue posible ejecutar el lote: {exc}")
            return

    first, second, third, fourth = st.columns(4)
    first.metric("Archivos", report["total_archivos"])
    second.metric("Correctos", report["correctos"])
    third.metric("Errores", report["errores"])
    fourth.metric("Verificación fallida", report["verificaciones_fallidas"])
    st.dataframe(report["casos"], use_container_width=True, hide_index=True)
    csv_path = Path(report["resumen_csv"])
    if csv_path.exists():
        st.download_button(
            "Descargar resumen CSV", data=csv_path.read_bytes(),
            file_name="resumen_lote.csv", mime="text/csv",
        )
    st.caption(f"Informe completo: {Path('resultados/lotes/informe_lote.json')}")
    with st.expander("Informe JSON del lote"):
        st.json(report)
