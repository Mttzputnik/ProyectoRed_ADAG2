"""Vista de controles oficiales de la segunda entrega G2."""
from pathlib import Path
import streamlit as st
from algoritmos.controles_segunda_entrega import run_controls

def render() -> None:
    st.title("Controles de segunda entrega · G2")
    st.caption("Ejecuta V1, las dos políticas V2 y el control oficial V3. Los expedientes se guardan en resultados.")
    root = Path(__file__).resolve().parents[2]
    st.info("Los controles oficiales usan semilla 2026 y probabilidad de falla 0.2 en V2.")
    if not st.button("Ejecutar controles y guardar evidencias", type="primary"):
        return
    try:
        report = run_controls(root=root)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        st.error(f"No fue posible ejecutar los controles: {exc}")
        return
    st.success("Ejecución terminada. Evidencias guardadas en resultados/controles_segunda_entrega.")
    v1 = report["controles"]["G2-V1"]
    st.subheader("G2-V1 · cobertura con costos")
    c1, c2 = st.columns(2)
    c1.metric("Cobertura algoritmo A", v1["resultado"]["algorithm_a_coverage"])
    c2.metric("Razón A / óptimo", f'{v1["ratio_A_sobre_optimo"]:.3f}')
    st.dataframe(v1["traza_algoritmo_A"], use_container_width=True)
    st.subheader("G2-V2 · políticas de gasto")
    c1, c2 = st.columns(2)
    for col, key, label in ((c1, "G2-V2-uniform", "Uniforme"), (c2, "G2-V2-front_loaded", "Concentrado")):
        item = report["controles"][key]["resultado"]
        col.metric(label, item["total_utility"])
        col.caption(f'Gastado {item["budget_spent"]} · restante {item["budget_remaining"]}')
        col.dataframe(item["trace"], use_container_width=True)
    st.subheader("G2-V3 · competencia")
    item = report["controles"]["G2-V3-competencia-2-nodos"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Voraz", item["voraz"]["total_utility"])
    c2.metric("Heurística", item["heuristica"]["total_utility"])
    c3.metric("Óptimo", item["optimo"]["utilidad"])
    st.write({"asignación voraz": item["voraz"]["allocation"],
              "asignación heurística": item["heuristica"]["allocation"],
              "asignación óptima": item["optimo"]["asignacion"]})
    st.json({"traza voraz": item["voraz"]["trace"], "transferencias": item["transferencias"]})
