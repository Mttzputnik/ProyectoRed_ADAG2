"""Interfaz Streamlit para ejecutar y explorar los casos G2."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from algoritmos.ejecutor_casos import solve_case  # noqa: E402

SAMPLES = {
    "Variante 1 — costos de participación": ROOT / "datos/administrados/costos_participacion.json",
    "Variante 2 — rondas con fallas": ROOT / "datos/administrados/rondas_con_fallas.json",
    "Variante 3 — interacciones en grafo": ROOT / "datos/administrados/interacciones_grafo.json",
}


def _load_input() -> tuple[dict, str]:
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
    return json.loads(path.read_text(encoding="utf-8")), path.name


def _show_v1(result: dict) -> None:
    st.subheader("G2 · Variante 1 — costos de participación")
    labels = ["Voraz por razón", "Algoritmo A", "Algoritmo B"]
    values = [
        result["coverage"],
        result["algorithm_a_coverage"],
        result["algorithm_b_coverage"],
    ]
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
        {"Algoritmo": "Voraz por razón", "Nodos": ", ".join(result["selected"]),
         "Costo": result["selected_cost"], "Cobertura": result["coverage"]},
        {"Algoritmo": "A", "Nodos": ", ".join(result["algorithm_a_selected"]),
         "Costo": result["algorithm_a_cost"], "Cobertura": result["algorithm_a_coverage"]},
        {"Algoritmo": "B", "Nodos": ", ".join(result["algorithm_b_selected"]),
         "Costo": result["algorithm_b_cost"], "Cobertura": result["algorithm_b_coverage"]},
    ], use_container_width=True)
    st.caption(f"Presupuesto restante del voraz por razón: {result['remaining_budget']}")
    with st.expander("Traza del voraz por razón"):
        st.dataframe(result["greedy_trace"], use_container_width=True)
    with st.expander("Elementos cubiertos"):
        st.write(result["covered_elements"])


def _show_v2(result: dict, heuristic: dict | None = None) -> None:
    st.subheader("G2 · Variante 2 — rondas con fallas")
    if heuristic is not None:
        exact_col, greedy_col = st.columns(2)
        exact_col.metric("Óptimo exacto conjunto", result["total_utility"])
        greedy_col.metric("Voraz secuencial", heuristic["total_utility"])
        st.caption("El exacto optimiza conjuntamente todas las rondas; el voraz decide ronda por ronda.")
    else:
        st.metric("Utilidad total", result["total_utility"])
    st.metric("Presupuesto utilizado (exacto)", result["budget_spent"])
    st.metric("Presupuesto restante (exacto)", result["budget_remaining"])
    rows = []
    for round_index, (selected, allocation) in enumerate(
        zip(result["selected_by_round"], result["allocation_by_round"]), start=1
    ):
        rows.append({
            "Ronda": round_index,
            "Participantes": ", ".join(selected) if selected else "Ninguno",
            "Asignación": list(allocation),
            "Unidades": sum(allocation),
        })
    st.dataframe(rows, use_container_width=True)
    st.bar_chart({
        f"Ronda {i + 1}": list(row)
        for i, row in enumerate(result["allocation_by_round"])
    })
    st.markdown("**Asignación acumulada por nodo**")
    st.bar_chart({
        "Unidades acumuladas (exacto)": list(result["cumulative_allocation"])
    })
    if heuristic is not None:
        st.markdown("**Estrategia secuencial de referencia**")
        st.dataframe([
            {
                "Ronda": i,
                "Seleccionados": ", ".join(selected) if selected else "Ninguno",
                "Unidades asignadas": sum(heuristic["allocation_by_round"][i - 1]),
                "Cobertura": heuristic["trace"][i - 1]["ganancia_cobertura"],
            }
            for i, selected in enumerate(heuristic["selected_by_round"], start=1)
        ], use_container_width=True)
        st.write({
            "Utilidad voraz": heuristic["total_utility"],
            "Presupuesto usado": heuristic["budget_spent"],
            "Presupuesto restante": heuristic["budget_remaining"],
            "Asignación acumulada": heuristic["cumulative_allocation"],
        })


def _show_v3(data: dict, result: dict) -> None:
    st.subheader("G2 · Variante 3 — interacciones en grafo")
    scenarios = (("Aditivo", "aditivo"), ("Competencia", "competencia"))
    for title, key in scenarios:
        scenario = data[key]
        solved = result[key]
        st.markdown(f"**Modelo {title.lower()}**")
        left, right = st.columns(2)
        left.metric("Voraz", round(solved["greedy"]["total_utility"], 4))
        if solved["exact"] is not None:
            right.metric("Óptimo exacto", round(solved["exact"]["total_utility"], 4))
        else:
            right.metric("Óptimo exacto", "No calculado")
        st.write({
            "Asignación voraz": solved["greedy"]["allocation"],
            "Presupuesto usado": solved["greedy"]["budget_used"],
            "Presupuesto restante": solved["greedy"]["budget_remaining"],
        })
        edges = scenario["grafo"]
        nodes = [node["id"] for node in scenario["nodos"]]
        import matplotlib.pyplot as plt

        figure, axis = plt.subplots(figsize=(8, 5))
        positions = {
            node: (
                math.cos(2 * math.pi * i / max(1, len(nodes))),
                math.sin(2 * math.pi * i / max(1, len(nodes))),
            )
            for i, node in enumerate(nodes)
        }
        for edge in edges:
            x1, y1 = positions[edge["u"]]
            x2, y2 = positions[edge["v"]]
            axis.plot((x1, x2), (y1, y2), linewidth=1.2, alpha=0.65)
        axis.scatter(
            [positions[node][0] for node in nodes],
            [positions[node][1] for node in nodes],
            s=420,
        )
        for node in nodes:
            x, y = positions[node]
            axis.text(x, y, node, ha="center", va="center", fontsize=8)
        axis.set_aspect("equal")
        axis.axis("off")
        st.pyplot(figure, use_container_width=True)
        plt.close(figure)


def main() -> None:
    st.set_page_config(page_title="Proyecto Red ADAG2", page_icon="🕸️", layout="wide")
    st.title("Proyecto Red · ADAG2")
    st.write("Ejecución, comparación y verificación de las variantes G2.")
    data, source_name = _load_input()
    st.caption(f"Entrada: {source_name}")

    with st.sidebar:
        st.header("Parámetros de ejecución")
        exact_nodes = st.number_input("Máximo de nodos para óptimo exacto V1", 0, 30, 18)
        max_seeds = st.number_input("Máximo de semillas triples V1-B", 1, 1_000_000, 100_000)
        max_states = st.number_input("Máximo de estados V2", 1, 10_000_000, 1_000_000)
        max_transitions = st.number_input("Máximo de transiciones V2", 1, 100_000_000, 10_000_000)
        exact_states = st.number_input("Máximo de estados exactos V3", 1, 5_000_000, 250_000)
        run = st.button("Ejecutar y verificar", type="primary", use_container_width=True)

    if not run:
        st.info("Configura los límites y pulsa «Ejecutar y verificar».")
        with st.expander("Ver JSON de entrada"):
            st.json(data)
        return

    try:
        report = solve_case(
            data,
            exact_max_nodes=int(exact_nodes),
            max_seed_combinations=int(max_seeds),
            max_states=int(max_states),
            max_transitions=int(max_transitions),
            exact_max_states=int(exact_states),
        )
    except (KeyError, TypeError, ValueError) as exc:
        st.error(f"No fue posible resolver o verificar el caso: {exc}")
        return

    if report["verificacion"]["valido"]:
        st.success("La solución superó las verificaciones independientes.")
    st.write("**Restricciones verificadas:**", ", ".join(report["verificacion"]["restricciones"]))

    result = report["resultado"]
    if report["caso"] == "variante_1":
        _show_v1(result)
    elif report["caso"] == "variante_2":
        _show_v2(result, report.get("heuristica_secuencial", {}).get("resultado"))
    else:
        _show_v3(data, result)

    with st.expander("Resultado JSON completo"):
        st.json(report)


if __name__ == "__main__":
    main()
