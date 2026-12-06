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


def render_neighbor(data: dict, result: dict) -> None:
    """Explorador de asignación con influencia vecinal ponderada."""
    st.subheader("G2 · V3 — influencia vecinal ponderada")
    greedy, exact = result["greedy"], result.get("exact")
    left, middle, right = st.columns(3)
    left.metric("Utilidad voraz", f"{greedy['total_utility']:.5f}")
    middle.metric("Presupuesto usado", greedy["budget_used"])
    right.metric("Presupuesto restante", greedy["budget_remaining"])
    if exact:
        st.metric("Óptimo exacto", f"{exact['total_utility']:.5f}")
        if exact["total_utility"] > 0:
            st.caption(f"Calidad respecto al óptimo: {greedy['total_utility'] / exact['total_utility']:.2%}")
    else:
        st.warning("La referencia exacta no se calculó porque se superó el límite de enumeración.")
        st.caption(result.get("exact_unavailable_reason", ""))
    st.write({"alpha": result["alpha"], "nodos": len(data["nodos"]),
              "aristas": len(data["grafo"]), "presupuesto": data["parametros"]["presupuesto"]})
    st.dataframe([{"nodo": node["id"], "coeficiente": node["coeficiente"],
                   "capacidad": node["capacidad"], "asignación": greedy["allocation"][i],
                   "entrada_efectiva": greedy["effective_inputs"][i]}
                  for i, node in enumerate(data["nodos"])],
                 use_container_width=True, hide_index=True)
    render_graph(data)
    with st.expander("Traza de decisiones del lazy greedy"):
        st.dataframe(greedy["trace"], use_container_width=True, hide_index=True)
    if exact:
        with st.expander("Comparación de asignaciones"):
            st.dataframe([{"nodo": node["id"], "voraz": greedy["allocation"][i],
                           "exacto": exact["allocation"][i]}
                          for i, node in enumerate(data["nodos"])],
                         use_container_width=True, hide_index=True)
