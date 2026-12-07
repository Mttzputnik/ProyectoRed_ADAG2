"""Carga y selección de casos para Streamlit."""
from __future__ import annotations
import json
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = {
    "Variante 1 — costos de participación": ROOT / "datos/suministrados/costos_participacion.json",
    "Variante 2 — rondas con fallas": ROOT / "datos/suministrados/rondas_con_fallas.json",
    "Variante 3 — interacciones en grafo": ROOT / "datos/suministrados/interacciones_grafo.json",
    "Control oficial V3 — competencia (2 nodos)": ROOT / "datos/suministrados/control_competencia_dos_nodos.json",
    "Variante 3 — influencia vecinal ponderada": ROOT / "datos/suministrados/influencia_vecinal.json",
    "Variante 3 — multirronda experimental": ROOT / "datos/sinteticos/vecinales/multirronda_demo.json",
    "Variante 3 — tablas (aditivo)": ROOT / "datos/sinteticos/vecinales/tabla_aditivo_demo.json",
    "Variante 3 — tablas (competencia)": ROOT / "datos/sinteticos/vecinales/tabla_competencia_demo.json",
    "Sintético — 8 nodos / densidad 5%": ROOT / "datos/sinteticos/vecinales/vecinal_n8_d05.json",
    "Sintético — 8 nodos / densidad 20%": ROOT / "datos/sinteticos/vecinales/vecinal_n8_d20.json",
    "Sintético — 8 nodos / densidad 50%": ROOT / "datos/sinteticos/vecinales/vecinal_n8_d50.json",
    "Sintético — 16 nodos / densidad 5%": ROOT / "datos/sinteticos/vecinales/vecinal_n16_d05.json",
    "Sintético — 16 nodos / densidad 20%": ROOT / "datos/sinteticos/vecinales/vecinal_n16_d20.json",
    "Sintético — 16 nodos / densidad 50%": ROOT / "datos/sinteticos/vecinales/vecinal_n16_d50.json",
    "Sintético — 32 nodos / densidad 5%": ROOT / "datos/sinteticos/vecinales/vecinal_n32_d05.json",
    "Sintético — 32 nodos / densidad 20%": ROOT / "datos/sinteticos/vecinales/vecinal_n32_d20.json",
    "Sintético — 32 nodos / densidad 50%": ROOT / "datos/sinteticos/vecinales/vecinal_n32_d50.json",
}

def load_input() -> tuple[dict, str]:
    st.sidebar.header("Entrada")
    mode = st.sidebar.radio("Origen del caso", ("Ejemplo del proyecto", "Subir archivo JSON"))
    if mode == "Subir archivo JSON":
        uploaded = st.sidebar.file_uploader("Selecciona un caso", type=("json",))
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
