"""Funciones de visualización reutilizables."""
from __future__ import annotations
import math
import matplotlib.pyplot as plt
import streamlit as st

def render_graph(scenario: dict) -> None:
    edges = scenario["grafo"]
    nodes = [node["id"] for node in scenario["nodos"]]
    figure, axis = plt.subplots(figsize=(8, 5))
    positions = {
        node: (math.cos(2 * math.pi * i / max(1, len(nodes))),
               math.sin(2 * math.pi * i / max(1, len(nodes))))
        for i, node in enumerate(nodes)
    }
    for edge in edges:
        x1, y1 = positions[edge["u"]]
        x2, y2 = positions[edge["v"]]
        axis.plot((x1, x2), (y1, y2), linewidth=1.2, alpha=0.65)
    axis.scatter([positions[node][0] for node in nodes],
                 [positions[node][1] for node in nodes], s=420)
    for node in nodes:
        x, y = positions[node]
        axis.text(x, y, node, ha="center", va="center", fontsize=8)
    axis.set_aspect("equal")
    axis.axis("off")
    st.pyplot(figure, use_container_width=True)
    plt.close(figure)
