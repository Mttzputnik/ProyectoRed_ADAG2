"""Presentación de resultados de la variante 1"""
import streamlit as st

def render(result: dict) -> None:
    st.subheader("Variante 1 — costos de participación")
    labels = ["Voraz por razón", "Algoritmo A", "Algoritmo B"]
    values = [result["coverage"], result["algorithm_a_coverage"], result["algorithm_b_coverage"]]
    if result["exact_coverage"] is not None:
        labels.append("Óptimo exacto")
        values.append(result["exact_coverage"])
    st.bar_chart({"Algoritmo": labels, "Cobertura": values}, x="Algoritmo", y="Cobertura")
    columns = st.columns(3)
    columns[0].metric("Voraz por razón", result["coverage"])
    columns[1].metric("Algoritmo A", result["algorithm_a_coverage"])
    columns[2].metric("Algoritmo B", result["algorithm_b_coverage"])
    st.markdown("**Selecciones**")
    st.dataframe([
        {"Algoritmo": "Voraz por razón", "Nodos": ", ".join(result["selected"]), "Costo": result["selected_cost"], "Cobertura": result["coverage"]},
        {"Algoritmo": "A", "Nodos": ", ".join(result["algorithm_a_selected"]), "Costo": result["algorithm_a_cost"], "Cobertura": result["algorithm_a_coverage"]},
        {"Algoritmo": "B", "Nodos": ", ".join(result["algorithm_b_selected"]), "Costo": result["algorithm_b_cost"], "Cobertura": result["algorithm_b_coverage"]},
    ], use_container_width=True)
    st.caption(f"Presupuesto restante del voraz por razón: {result['remaining_budget']}")
    with st.expander("Traza del voraz por razón"):
        st.dataframe(result["greedy_trace"], use_container_width=True)
    with st.expander("Elementos cubiertos"):
        st.write(result["covered_elements"])
