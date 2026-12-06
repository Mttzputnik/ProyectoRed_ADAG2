"""Presentación de resultados de G2-V3."""
import streamlit as st
from interfaz.componentes.graficas import render_graph

def render(data: dict, result: dict) -> None:
    st.subheader("G2 · Variante 3 — interacciones en grafo")
    for title, key in (("Aditivo", "aditivo"), ("Competencia", "competencia")):
        scenario, solved = data[key], result[key]
        st.markdown(f"**Modelo {title.lower()}**")
        left, right = st.columns(2)
        left.metric("Voraz", round(solved["greedy"]["total_utility"], 4))
        if solved["exact"] is not None:
            right.metric("Óptimo exacto", round(solved["exact"]["total_utility"], 4))
        else:
            right.metric("Óptimo exacto", "No calculado")
        st.write({"Asignación voraz": solved["greedy"]["allocation"],
                  "Presupuesto usado": solved["greedy"]["budget_used"],
                  "Presupuesto restante": solved["greedy"]["budget_remaining"]})
        render_graph(scenario)
        with st.expander(f"Traza del voraz — {title.lower()}"):
            st.dataframe(solved["greedy"]["trace"], use_container_width=True)
