"""Funciones de visualización reutilizables."""
from __future__ import annotations

import matplotlib.pyplot as plt
import matplotlib.patheffects as path_effects
import networkx as nx
import streamlit as st


def build_graph(scenario: dict) -> nx.Graph:
    """Construye la red respetando los nodos aislados y los pesos de las aristas."""
    nodes = scenario.get("nodos")
    edges = scenario.get("grafo")
    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise ValueError("El escenario debe incluir listas de nodos y aristas.")

    graph = nx.Graph()
    node_ids = [node["id"] for node in nodes]
    graph.add_nodes_from(node_ids)
    if graph.number_of_nodes() != len(node_ids):
        raise ValueError("La red contiene identificadores de nodo duplicados.")

    for edge in edges:
        source, target = edge["u"], edge["v"]
        if source not in graph or target not in graph:
            raise ValueError("Una arista hace referencia a un nodo inexistente.")
        weight = edge.get("peso")
        graph.add_edge(source, target, peso=weight, weight=weight if weight is not None else 1)
    return graph


def render_graph(
    scenario: dict,
    allocation: list[float] | None = None,
    title: str = "Red de interacciones",
) -> None:
    graph = build_graph(scenario)
    nodes = list(graph.nodes)
    if not nodes:
        st.info("Este escenario no contiene nodos para visualizar.")
        return

    positions = nx.spring_layout(graph, seed=42, weight="weight")
    figure, axis = plt.subplots(figsize=(9, 5.5))
    figure.patch.set_facecolor("#f8fafc")
    axis.set_facecolor("#f8fafc")

    nx.draw_networkx_edges(
        graph,
        positions,
        ax=axis,
        edge_color="#94a3b8",
        width=1.4,
        alpha=0.75,
    )

    if allocation is not None and len(allocation) == len(nodes):
        values = [float(value) for value in allocation]
        nodes_plot = nx.draw_networkx_nodes(
            graph,
            positions,
            ax=axis,
            nodelist=nodes,
            node_size=[520 + min(value, 10) * 55 for value in values],
            node_color=values,
            cmap="viridis",
            vmin=0,
            vmax=max(max(values), 1),
            edgecolors="#1e293b",
            linewidths=1.2,
        )
        figure.colorbar(nodes_plot, ax=axis, label="Unidades asignadas", shrink=0.75)
    else:
        nx.draw_networkx_nodes(
            graph,
            positions,
            ax=axis,
            nodelist=nodes,
            node_size=650,
            node_color="#2563eb",
            edgecolors="#1e293b",
            linewidths=1.2,
        )

    labels = nx.draw_networkx_labels(
        graph,
        positions,
        ax=axis,
        font_size=8,
        font_weight="bold",
        font_color="white",
    )
    for label in labels.values():
        label.set_path_effects([path_effects.withStroke(linewidth=2, foreground="#1e293b")])

    weighted_edges = {
        (source, target): f"{attributes['peso']:g}"
        for source, target, attributes in graph.edges(data=True)
        if isinstance(attributes.get("peso"), (int, float))
    }
    if weighted_edges and graph.number_of_edges() <= 40:
        nx.draw_networkx_edge_labels(
            graph,
            positions,
            edge_labels=weighted_edges,
            ax=axis,
            font_size=7,
            font_color="#334155",
            rotate=False,
            label_pos=0.52,
        )

    axis.set_title(title, loc="left", fontsize=13, fontweight="bold", color="#0f172a", pad=14)
    axis.margins(0.15)
    axis.axis("off")
    figure.tight_layout()
    st.pyplot(figure, use_container_width=True)
    plt.close(figure)
    if weighted_edges and graph.number_of_edges() > 40:
        st.caption("Se omitieron las etiquetas de peso para mantener legible la red.")
