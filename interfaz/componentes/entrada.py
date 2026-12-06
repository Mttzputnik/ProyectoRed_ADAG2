"""Carga y selección de casos para Streamlit."""
from __future__ import annotations
import json
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = {
    "Variante 1 — costos de participación": ROOT / "datos/administrados/costos_participacion.json",
    "Variante 2 — rondas con fallas": ROOT / "datos/administrados/rondas_con_fallas.json",
    "Variante 3 — interacciones en grafo": ROOT / "datos/administrados/interacciones_grafo.json",
    "Variante 3 — influencia vecinal ponderada": ROOT / "datos/administrados/influencia_vecinal.json",
}

def load_input() -> tuple[dict, str]:
    st.sidebar.header("Entrada")
    mode = st.sidebar.radio("Origen del caso", ("Ejemplo del proyecto", "Subir archivo JSON"))
    if mode == "Subir archivo JSON":
        uploaded = st.sidebar.file_uploader("Selecciona un caso G2", type=("json",))
        if uploaded is None:
            st.info("Sube un archivo JSON para comenzar.")
            st.stop()
        try:
            return json.loads(uploaded.getvalue().decode("utf-8")), uploaded.name
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            st.error(f"El archivo no contiene JSON válido: {exc}")
            st.stop()
    selected = st.sidebar.selectbox("Caso", tuple(SAMPLES))
    path = SAMPLES[selected]
    try:
        return json.loads(path.read_text(encoding="utf-8")), path.name
    except (OSError, json.JSONDecodeError) as exc:
        st.error(f"No fue posible cargar el caso: {exc}")
        st.stop()
