"""Punto de entrada Streamlit con navegación entre ejecución e historial."""
from __future__ import annotations
import sys
import time
import copy
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from algoritmos.evidencias import save_execution_evidence
from algoritmos.ejecutor_casos import solve_case
from algoritmos.configuracion_modelo import merge_model_config
from interfaz.componentes.entrada import load_input
from interfaz.paginas.variante1 import render as render_v1
from interfaz.paginas.variante2 import render as render_v2
from interfaz.paginas.variante3 import render as render_v3, render_neighbor, render_neighbor_rounds, render_table_neighbor
from interfaz.paginas.experimentos import render as render_experiments\nfrom interfaz.paginas.lote import render as render_batch


def _render_execution() -> None:
    st.title("Proyecto Red · ADAG2")
    st.write("Ejecución, comparación y verificación de las variantes G2.")
    data, source_name = load_input()
    original_data = copy.deepcopy(data)
    st.caption(f"Entrada: {source_name}")
    with st.sidebar:
        st.header("Parámetros de ejecución")
        exact_nodes = st.number_input("Máximo de nodos para óptimo exacto V1", 1, 30, 18)
        max_seeds = st.number_input("Máximo de semillas triples V1-B", 1, 1_000_000, 100_000)
        max_states = st.number_input("Máximo de estados V2", 1, 10_000_000, 1_000_000)
        max_transitions = st.number_input("Máximo de transiciones V2", 1, 100_000_000, 10_000_000)
        exact_states = st.number_input("Máximo de estados exactos V3", 1, 5_000_000, 250_000)
        neighbor_states = st.number_input("Máximo de asignaciones exactas V3 vecinal", 1, 2_000_000, 200_000)
        neighbor_alpha = st.number_input("Intensidad de influencia vecinal (alpha)", min_value=0.0, max_value=10.0, value=0.3, step=0.05)
        run = st.button("Ejecutar y verificar", type="primary", use_container_width=True)
    if not run:
        st.info("Configura los límites y pulsa «Ejecutar y verificar».")
        with st.expander("Ver JSON de entrada"):
            st.json(data)
        return
    parameters = {"exact_max_nodes": int(exact_nodes), "max_seed_combinations": int(max_seeds),
                  "max_states": int(max_states), "max_transitions": int(max_transitions),
                  "exact_max_states": int(exact_states), "neighbor_max_allocations": int(neighbor_states)}
    try:
        config = merge_model_config()
        parameters["neighbor_alpha"] = float(neighbor_alpha)
        if data.get("caso") == "variante_3_vecinal":
            data.setdefault("parametros", {})["alpha"] = float(neighbor_alpha)
        start = time.perf_counter()
        report = solve_case(data, **parameters)
        elapsed = time.perf_counter() - start
        evidence_path = save_execution_evidence(
            report, source_name=source_name, input_data=original_data,
            execution_parameters=parameters, elapsed_seconds=elapsed, model_config=config,
        )
    except (KeyError, TypeError, ValueError, OSError) as exc:
        st.error(f"No fue posible resolver, verificar o guardar evidencias: {exc}")
        return
    if report["verificacion"]["valido"]:
        st.success("La solución superó las verificaciones independientes.")
    else:
        st.error("La verificación principal no fue satisfactoria.")
    st.caption(f"Duración: {elapsed:.6f} s · Evidencias: {evidence_path}")
    st.write("**Restricciones verificadas:**", ", ".join(report["verificacion"]["restricciones"]))
    result = report["resultado"]
    if report["caso"] == "variante_1":
        render_v1(result)
    elif report["caso"] == "variante_2":
        render_v2(result, report.get("heuristica_secuencial", {}).get("resultado"))
    elif report["caso"] == "variante_3_vecinal":
        render_neighbor(data, result)
    elif report["caso"] == "variante_3_vecinal_multirronda":
        render_neighbor_rounds(result)
    elif report["caso"] == "variante_3_vecinal_tabla":
        render_table_neighbor(data, result)
    else:
        render_v3(data, result)
    with st.expander("Resultado JSON completo"):
        st.json(report)


def main() -> None:
    st.set_page_config(page_title="Proyecto Red ADAG2", page_icon="🕸️", layout="wide")
    with st.sidebar:
        section = st.radio("Navegación", ("Ejecutar caso", "Lote de JSON", "Historial y experimentos"))
    if section == "Historial y experimentos":
        render_experiments()
    elif section == "Lote de JSON":
        render_batch()
    else:
        _render_execution()


if __name__ == "__main__":
    main()
