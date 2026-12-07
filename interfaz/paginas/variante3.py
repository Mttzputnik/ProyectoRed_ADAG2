"""Presentación de resultados de la variante 3"""
import streamlit as st
from interfaz.componentes.graficas import render_graph

def render(data: dict, result: dict) -> None:
    st.subheader("Variante 3 — interacciones en grafo")
    for title, scenario_key, result_key in (
        ("Aditivo", "aditivo", "additive"),
        ("Competencia", "competencia", "competition"),
    ):
        scenario, solved = data[scenario_key], result[result_key]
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
        render_graph(
            scenario,
            allocation=solved["greedy"]["allocation"],
            title=f"Modelo {title.lower()} · asignación voraz",
        )
        with st.expander(f"Traza del voraz — {title.lower()}"):
            st.dataframe(solved["greedy"]["trace"], use_container_width=True)


def render_competition_control(data: dict, result: dict) -> None:
    st.subheader("Control oficial G2-V3 — competencia")
    greedy = result["greedy"]
    exact = result["exact"]
    local = result["local_search"]
    columns = st.columns(3)
    columns[0].metric("Voraz", f"{greedy['total_utility']:g}")
    columns[1].metric(
        "Óptimo exacto",
        f"{exact['total_utility']:g}" if exact else "No calculado",
    )
    columns[2].metric("Búsqueda local", f"{local['improved']['total_utility']:g}")
    st.caption(
        "El control reproduce la asignación voraz (2, 0), el óptimo (0, 2) "
        "y la transferencia de dos unidades hacia B."
    )
    st.dataframe(
        [
            {
                "Nodo": node["id"],
                "Voraz": greedy["allocation"][i],
                "Óptimo exacto": exact["allocation"][i] if exact else None,
                "Búsqueda local": local["improved"]["allocation"][i],
                "Capacidad": node["presupuesto_total_nodo"],
            }
            for i, node in enumerate(data["nodos"])
        ],
        use_container_width=True,
        hide_index=True,
    )
    render_graph(
        data,
        allocation=local["improved"]["allocation"],
        title="Control de competencia · resultado de búsqueda local",
    )
    with st.expander("Traza del voraz"):
        st.dataframe(greedy["trace"], use_container_width=True, hide_index=True)
    with st.expander("Traza de transferencias"):
        st.dataframe(local["transfers"], use_container_width=True, hide_index=True)


def render_neighbor(data: dict, result: dict) -> None:
    """Explorador de asignación con influencia vecinal ponderada."""
    st.subheader("influencia vecinal ponderada")
    greedy, local, exact = result["greedy"], result["local_search"], result.get("exact")
    left, middle, right = st.columns(3)
    left.metric("Utilidad lazy greedy", f"{greedy['total_utility']:.5f}")
    middle.metric("Búsqueda local", f"{local['total_utility']:.5f}",
                  delta=f"{local['total_utility'] - greedy['total_utility']:.5f} vs greedy")
    right.metric("Presupuesto usado", greedy["budget_used"])
    st.metric("Cota superior continua (tangente)", f"{result['continuous_upper_bound']:.5f}")
    relaxation = result.get("frank_wolfe_relaxation")
    if relaxation:
        st.metric("Cota superior Frank-Wolfe", f"{relaxation['upper_bound']:.5f}")
        st.caption(
            f"Relajación continua: {relaxation['utility']:.5f} · "
            f"gap dual: {relaxation['duality_gap']:.3e} · "
            f"iteraciones: {relaxation['iterations']}"
        )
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
    render_graph(data, allocation=greedy["allocation"], title="Influencia vecinal · asignación voraz")
    with st.expander("Traza de decisiones del lazy greedy"):
        st.dataframe(greedy["trace"], use_container_width=True, hide_index=True)
    with st.expander("Movimientos de mejora local"):
        st.dataframe(local["trace"], use_container_width=True, hide_index=True)
    if exact:
        with st.expander("Comparación de asignaciones"):
            st.dataframe([{"nodo": node["id"], "voraz": greedy["allocation"][i],
                           "exacto": exact["allocation"][i]}
                          for i, node in enumerate(data["nodos"])],
                         use_container_width=True, hide_index=True)


def render_neighbor_rounds(result: dict) -> None:
    """Visualiza la extensión experimental vecinal con fallas por ronda."""
    st.subheader("influencia vecinal multirronda (experimental)")
    st.caption("Modelo independiente: cada ronda resuelve sobre el subgrafo activo y consume capacidades acumuladas.")
    st.metric("Unidades asignadas", result["total_allocated"])
    st.write({"semilla": result["seed"], "alpha": result["alpha"],
              "probabilidad de falla": result["failure_probability"]})
    rows = []
    for round_data in result["rounds"]:
        rows.append({
            "Ronda": round_data["round"],
            "Nodos activos": len(round_data["active_nodes"]),
            "Utilidad": round_data["round_utility"],
            "Asignación": str(round_data["allocation"]),
        })
    st.dataframe(rows, use_container_width=True, hide_index=True)
    with st.expander("Detalle completo por ronda"):
        st.json(result["rounds"])
    st.write("**Asignación acumulada**")
    st.json(result["cumulative_allocation"])


def render_table_neighbor(data: dict, result: dict) -> None:
    """Presenta los modelos tabulados aditivo/competencia como una variante separada."""
    st.subheader("influencia vecinal con tablas")
    st.caption("Contrato tabulado independiente. Las fórmulas aditiva y competencia son hipótesis de modelado pendientes de confirmación oficial.")
    greedy, exact = result["greedy"], result.get("exact")
    left, middle, right = st.columns(3)
    left.metric("Subcaso", result["subcaso"].capitalize())
    middle.metric("Utilidad voraz", f"{greedy['utility']:.4f}")
    right.metric("Presupuesto usado", result["budget_used"])
    if exact:
        st.metric("Referencia exacta", f"{exact['utility']:.4f}")
        if exact["utility"] > 0:
            st.caption(f"Calidad greedy/exacto: {greedy['utility'] / exact['utility']:.2%}")
    else:
        st.warning(result.get("exact_unavailable_reason", "Óptimo exacto no calculado"))
    st.dataframe([
        {"nodo": data["nodos"][i]["id"], "asignación": greedy["allocation"][i],
         "capacidad": data["nodos"][i]["capacidad"]}
        for i in range(len(data["nodos"]))
    ], use_container_width=True, hide_index=True)
    render_graph(data, allocation=greedy["allocation"], title="Modelo tabulado · asignación voraz")
    with st.expander("Traza de asignaciones"):
        st.dataframe(greedy["trace"], use_container_width=True, hide_index=True)
