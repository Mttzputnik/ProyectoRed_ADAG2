"""Ejecuta y persiste los controles reproducibles de la segunda entrega G2."""
from __future__ import annotations
import argparse, json, time
from dataclasses import asdict
from pathlib import Path
from typing import Any
from .cobertura_con_costos import load_g2_variant1, solve_g2_variant1
from .heuristica_competencia import solve_competition_local_search
from .optimizacion_rondas_fallas import load_g2_variant2
from .politicas_gasto_rondas import solve_round_policy

def competition_control_case() -> dict[str, Any]:
    path = Path(__file__).resolve().parents[1] / "datos/suministrados/control_competencia_dos_nodos.json"
    return json.loads(path.read_text(encoding="utf-8"))

def exact_competition_control(scenario: dict[str, Any]) -> dict[str, Any]:
    from .optimizacion_interacciones_grafo import _objective
    utilities = tuple(tuple(node["utilidad"]) for node in scenario["nodos"])
    candidates = []
    for a in range(3):
        for b in range(3):
            if a + b <= 2:
                allocation = (a, b)
                value = _objective(allocation, utilities, ((0, 1),), 1.0, "competencia", None)
                candidates.append({"asignacion": allocation, "utilidad": value})
    return max(candidates, key=lambda row: (row["utilidad"], tuple(-x for x in row["asignacion"])))

def run_controls(root: str | Path = ".", output_dir: str | Path = "resultados/controles_segunda_entrega") -> dict[str, Any]:
    root, output = Path(root), Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {"guia": "Segunda entrega ADAG 2026-B", "semilla": 2026, "controles": {}}
    v1_data = load_g2_variant1(root / "datos/suministrados/costos_participacion.json")
    start = time.perf_counter(); v1 = solve_g2_variant1(v1_data, exact_max_nodes=18); elapsed = time.perf_counter() - start
    by_id = {node["id"]: node for node in v1_data["nodos"]}
    covered: set[str] = set(); trace_a = []
    for step, node_id in enumerate(v1.algorithm_a_selected, start=1):
        new = sorted(set(by_id[node_id]["cubre"]) - covered); covered.update(new)
        cost = by_id[node_id]["costo_participacion"]
        trace_a.append({"paso": step, "nodo": node_id, "elementos_nuevos": new,
                        "ganancia_marginal": len(new), "costo": cost,
                        "razon_ganancia_costo": len(new) / cost,
                        "cobertura_acumulada": len(covered)})
    report["controles"]["G2-V1"] = {
        "resultado": asdict(v1), "traza_algoritmo_A": trace_a, "tiempo_segundos": elapsed,
        "semilla": 2026, "garantia": "1/2 * (1 - 1/e), Khuller, Moss y Naor (1999)",
        "ratio_A_sobre_optimo": v1.algorithm_a_coverage / v1.exact_coverage if v1.exact_coverage else None}
    v2_data = load_g2_variant2(root / "datos/suministrados/rondas_con_fallas.json")
    for policy in ("uniform", "front_loaded"):
        start = time.perf_counter()
        result = solve_round_policy(v2_data, policy=policy, failure_probability=0.2, seed=2026)
        elapsed = time.perf_counter() - start
        report["controles"][f"G2-V2-{policy}"] = {"resultado": asdict(result),
            "tiempo_segundos": elapsed, "semilla": 2026, "probabilidad_falla": 0.2}
    scenario = competition_control_case()
    start = time.perf_counter(); heuristic = solve_competition_local_search(scenario)
    exact = exact_competition_control(scenario); elapsed = time.perf_counter() - start
    report["controles"]["G2-V3-competencia-2-nodos"] = {
        "voraz": asdict(heuristic.greedy), "heuristica": asdict(heuristic.improved),
        "transferencias": list(heuristic.transfers), "optimo": exact,
        "tiempo_segundos": elapsed, "semilla": 2026}
    for name, value in report["controles"].items():
        (output / f"{name.lower().replace('/', '-')}.json").write_text(
            json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    (output / "informe_controles.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output-dir", type=Path, default=Path("resultados/controles_segunda_entrega"))
    args = parser.parse_args()
    report = run_controls(args.root, args.output_dir)
    for name, item in report["controles"].items():
        if name.startswith("G2-V3"):
            print(name, "voraz", item["voraz"]["total_utility"],
                  "heuristica", item["heuristica"]["total_utility"], "optimo", item["optimo"]["utilidad"])
        else:
            r = item["resultado"]
            value = r.get("total_utility", r.get("algorithm_a_coverage", r.get("coverage")))
            print(name, "utilidad", value, "tiempo", item["tiempo_segundos"])
    print(f"Evidencias guardadas en {args.output_dir}")

if __name__ == "__main__":
    main()
