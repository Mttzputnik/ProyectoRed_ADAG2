"""Presentación de resultados de la variante 2"""
import streamlit as st

def render(result: dict, heuristic: dict | None = None) -> None:
    st.subheader("Variante 2 — rondas con fallas")
    if heuristic is not None:
        exact_col, greedy_col = st.columns(2)
        exact_col.metric("Óptimo exacto conjunto", result["total_utility"])
        greedy_col.metric("Voraz secuencial", heuristic["total_utility"])
        st.caption("El exacto optimiza conjuntamente todas las rondas; el voraz decide ronda por ronda.")
    else:
        st.metric("Utilidad total", result["total_utility"])
    left, right = st.columns(2)
    left.metric("Presupuesto utilizado", result["budget_spent"])
    right.metric("Presupuesto restante", result["budget_remaining"])
    rows = []
    for round_index, (selected, allocation) in enumerate(zip(result["selected_by_round"], result["allocation_by_round"]), start=1):
        rows.append({"Ronda": round_index, "Participantes": ", ".join(selected) if selected else "Ninguno", "Asignación": list(allocation), "Unidades": sum(allocation)})
    st.dataframe(rows, use_container_width=True)
    st.markdown("**Asignación acumulada por nodo**")
    st.bar_chart({"Unidades acumuladas (exacto)": list(result["cumulative_allocation"])})
    if heuristic is not None:
        st.markdown("**Estrategia secuencial de referencia**")
        st.dataframe([{"Ronda": i, "Seleccionados": ", ".join(selected) if selected else "Ninguno",
                       "Unidades asignadas": sum(heuristic["allocation_by_round"][i - 1]),
                       "Cobertura": heuristic["trace"][i - 1]["ganancia_cobertura"]}
                      for i, selected in enumerate(heuristic["selected_by_round"], start=1)], use_container_width=True)
        with st.expander("Traza completa de la heurística"):
            st.dataframe(heuristic["trace"], use_container_width=True)
