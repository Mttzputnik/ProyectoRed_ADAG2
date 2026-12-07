"""Punto de entrada Streamlit con navegación entre ejecución e historial."""
from __future__ import annotations
import io
import json
import sys
import time
import copy
import zipfile
from dataclasses import asdict
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from algoritmos.evidencias import save_execution_evidence
from algoritmos.ejecutor_casos import solve_case
from algoritmos.configuracion_modelo import merge_model_config
from algoritmos.reglas_sustentacion import run_strategy
from interfaz.componentes.entrada import load_input
from interfaz.componentes.graficas import render_graph
from interfaz.paginas.variante1 import render as render_v1
from interfaz.paginas.variante2 import render as render_v2
from interfaz.paginas.variante3 import (
    render as render_v3,
    render_competition_control,
    render_neighbor,
    render_neighbor_rounds,
    render_table_neighbor,
)
from interfaz.paginas.experimentos import render as render_experiments
from interfaz.paginas.lote import render as render_batch


def _archive_evidence(folder: Path) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(folder.iterdir()):
            if path.is_file():
                archive.write(path, arcname=path.name)
    return buffer.getvalue()


def _render_execution() -> None:
    st.title("Proyecto Red · ADAG2")
    st.caption("Explora la instancia, ejecuta una variante y revisa sus resultados verificados.")
    data, source_name = load_input()
    original_data = copy.deepcopy(data)

    case_names = {
        "variante_1": "Cobertura con costos de participación",
        "variante_2": "Asignación por rondas con fallas",
        "variante_3": "Interacciones en grafo",
        "control_g2_v3_competencia": "Control oficial V3 — competencia",
        "variante_3_vecinal": "Influencia vecinal ponderada",
        "variante_3_vecinal_multirronda": "Influencia vecinal multirronda",
        "variante_3_vecinal_tabla": "Influencia vecinal con tablas",
    }
    graph_scenarios = []
    if isinstance(data.get("nodos"), list) and isinstance(data.get("grafo"), list):
        graph_scenarios.append(("Red del caso", data))
    else:
        for key, label in (("aditivo", "Modelo aditivo"), ("competencia", "Modelo de competencia")):
            scenario = data.get(key)
            if isinstance(scenario, dict) and isinstance(scenario.get("nodos"), list) and isinstance(scenario.get("grafo"), list):
                graph_scenarios.append((label, scenario))

    st.subheader(case_names.get(data.get("caso"), "Caso seleccionado"))
    description = data.get("descripcion")
    if description:
        st.write(description)
    st.caption(f"Archivo de entrada: {source_name}")

    first_scenario = graph_scenarios[0][1] if graph_scenarios else None
    columns = st.columns(3)
    columns[0].metric("Nodos", len(first_scenario["nodos"]) if first_scenario else len(data.get("nodos", [])))
    if graph_scenarios:
        edge_counts = [len(scenario["grafo"]) for _, scenario in graph_scenarios]
        edge_label = str(edge_counts[0]) if len(set(edge_counts)) == 1 else " / ".join(map(str, edge_counts))
        columns[1].metric("Aristas", edge_label, help="En modelos dobles, se muestra una cuenta por cada red.")
    else:
        columns[1].metric("Estructura", "Sin grafo")
    params = data.get("parametros", {})
    budget = params.get("presupuesto", params.get("presupuesto_ruido_B"))
    columns[2].metric("Presupuesto", budget if budget is not None else "Según el caso")

    with st.container(border=True):
        st.markdown("#### Vista previa de la red")
        if graph_scenarios:
            if len(graph_scenarios) == 1:
                try:
                    render_graph(graph_scenarios[0][1], title=graph_scenarios[0][0])
                except (KeyError, TypeError, ValueError) as exc:
                    st.warning(f"No se pudo visualizar la red: {exc}")
            else:
                graph_columns = st.columns(len(graph_scenarios))
                for column, (title, scenario) in zip(graph_columns, graph_scenarios):
                    with column:
                        try:
                            render_graph(scenario, title=title)
                        except (KeyError, TypeError, ValueError) as exc:
                            st.warning(f"No se pudo visualizar {title.lower()}: {exc}")
        else:
            st.info("Este tipo de caso no define aristas entre nodos; la entrada se muestra como un conjunto de participantes.")

    with st.sidebar:
        with st.expander("Límites avanzados de cálculo", expanded=False):
            exact_nodes = st.number_input("Máximo de nodos para óptimo exacto V1", 1, 30, 18)
            max_seeds = st.number_input("Máximo de semillas triples V1-B", 1, 1_000_000, 100_000)
            max_states = st.number_input("Máximo de estados V2", 1, 10_000_000, 1_000_000)
            max_transitions = st.number_input("Máximo de transiciones V2", 1, 100_000_000, 10_000_000)
            exact_states = st.number_input("Máximo de estados exactos V3", 1, 5_000_000, 250_000)
            neighbor_states = st.number_input("Máximo de asignaciones exactas V3 vecinal", 1, 2_000_000, 200_000)
            alpha_value = params.get("alpha", 0.3)
            if not isinstance(alpha_value, (int, float)) or not 0 <= alpha_value <= 10:
                if "alpha" in params:
                    st.warning("El alpha de entrada está fuera del rango ajustable (0–10); se iniciará en 0.3.")
                alpha_value = 0.3
            neighbor_alpha = st.number_input(
                "Intensidad de influencia vecinal (alpha)",
                min_value=0.0,
                max_value=10.0,
                value=float(alpha_value),
                step=0.05,
            )
    with st.expander("Sustentación individual — reglas G2", expanded=False):
        case = data.get("caso")
        if case == "variante_2":
            available_variants = [2]
        elif case in ("variante_3", "control_g2_v3_competencia"):
            available_variants = [3]
        else:
            available_variants = []
        if not available_variants:
            st.info("Carga un JSON de G2-V2 o G2-V3 para ejecutar una regla individual.")
        else:
            selected_variant = st.selectbox(
                "Variante individual",
                available_variants,
                format_func=lambda value: "Variante 2 — Rondas con fallas" if value == 2 else "Variante 3 — Grafo de competencia",
                key="defense_variant",
            )
            selected_rule = st.selectbox(
                "Regla asignada",
                (1, 2, 3),
                format_func=lambda value: {
                    1: "Regla 1 — Mejora local",
                    2: "Regla 2 — Dos alternativas",
                    3: "Regla 3 — División en dos grupos",
                }[value],
                key="defense_rule",
            )
            defense_seed = st.number_input("Semilla", min_value=0, max_value=2_147_483_647,
                                           value=2026, step=1, key="defense_seed")
            defense_failure = 0.2
            if selected_variant == 2:
                defense_failure = st.number_input(
                    "Probabilidad de falla", min_value=0.0, max_value=1.0,
                    value=0.2, step=0.05, key="defense_failure_probability",
                )
            if st.button("Ejecutar regla individual", type="secondary", use_container_width=True):
                try:
                    defense_start = time.perf_counter()
                    defense_result = run_strategy(
                        data, variant=selected_variant, rule=selected_rule,
                        failure_probability=float(defense_failure), seed=int(defense_seed),
                    )
                    defense_elapsed = time.perf_counter() - defense_start
                    st.success("Regla individual ejecutada.")
                    st.metric("Utilidad de la solución", defense_result.selected_result.get("total_utility", "—"))
                    st.caption(f"Variante {selected_variant} · Regla {selected_rule} · {defense_elapsed:.6f} s")
                    st.json(asdict(defense_result))
                except (KeyError, TypeError, ValueError, OSError) as exc:
                    st.error(f"No fue posible ejecutar la regla individual: {exc}")

    run = st.button("Ejecutar y verificar", type="primary", use_container_width=True)
    input_signature = json.dumps(original_data, sort_keys=True, ensure_ascii=False)
    if run:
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
        st.session_state["execution_signature"] = input_signature
        st.session_state["execution_report"] = report
        st.session_state["execution_elapsed"] = elapsed
        st.session_state["execution_evidence_path"] = str(evidence_path)
    elif st.session_state.get("execution_signature") == input_signature:
        report = st.session_state["execution_report"]
        elapsed = st.session_state["execution_elapsed"]
        evidence_path = Path(st.session_state["execution_evidence_path"])
    else:
        st.info("Cuando estés listo, ejecuta el caso. Los límites de cálculo se pueden ajustar en la barra lateral.")
        with st.expander("Consultar JSON de entrada"):
            st.json(data)
        return
    if report["verificacion"]["valido"]:
        st.success("La solución superó las verificaciones independientes.")
    else:
        st.error("La verificación principal no fue satisfactoria.")
    st.caption(f"Duración: {elapsed:.6f} s · Evidencias: {evidence_path}")
    st.write("**Restricciones verificadas:**", ", ".join(report["verificacion"]["restricciones"]))
    try:
        archive = _archive_evidence(evidence_path)
    except OSError as exc:
        st.error(f"No fue posible preparar la descarga de evidencias: {exc}")
    else:
        st.download_button(
            "Descargar expediente de evidencias (.zip)",
            data=archive,
            file_name=f"{evidence_path.name}.zip",
            mime="application/zip",
            use_container_width=True,
        )
    result = report["resultado"]
    if report["caso"] == "variante_1":
        render_v1(result)
    elif report["caso"] == "variante_2":
        render_v2(result, report.get("heuristica_secuencial", {}).get("resultado"))
    elif report["caso"] == "control_g2_v3_competencia":
        render_competition_control(data, result)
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
