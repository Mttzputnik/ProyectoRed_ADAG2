"""Campaña ampliada para V3 vecinal: escalabilidad, calidad y relajación continua."""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import statistics
import time
from pathlib import Path

from algoritmos.asignacion_influencia_vecinal import build_neighbors, greedy_neighbor_allocate, exact_neighbor_allocate
from algoritmos.cotas_continuas_vecinales import frank_wolfe_neighbor_relaxation
from experimentos.generar_datos_vecinales import make_instance


def _median_run(fn, repetitions):
    samples, result = [], None
    for _ in range(repetitions):
        start = time.perf_counter()
        result = fn()
        samples.append(time.perf_counter() - start)
    return result, statistics.median(samples)


def _linear_r2(xs, ys):
    if len(xs) < 2 or len(set(xs)) < 2:
        return None
    mx, my = statistics.mean(xs), statistics.mean(ys)
    denominator = sum((x - mx) ** 2 for x in xs)
    if denominator == 0:
        return None
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denominator
    intercept = my - slope * mx
    total = sum((y - my) ** 2 for y in ys)
    residual = sum((y - (intercept + slope * x)) ** 2 for x, y in zip(xs, ys))
    return 1.0 - residual / total if total else 1.0


def run_campaign(output_dir="resultados", repetitions=3, seed=2026,
                 sizes=(8, 16, 32, 64), densities=(0.05, 0.2, 0.5),
                 exact_limit_n=8):
    if repetitions < 1:
        raise ValueError("repetitions debe ser positivo")
    rows = []
    for n, density in itertools.product(sizes, densities):
        instance = make_instance(n, density, seed + n * 101 + round(density * 1000))
        nodes, edges = instance["nodos"], instance["grafo"]
        ids = [node["id"] for node in nodes]
        index = {node_id: i for i, node_id in enumerate(ids)}
        graph = build_neighbors(n, [(index[e["u"]], index[e["v"]], e["peso"]) for e in edges])
        coefficients = [node["coeficiente"] for node in nodes]
        capacities = [node["capacidad"] for node in nodes]
        budget, alpha = instance["parametros"]["presupuesto"], instance["parametros"]["alpha"]
        greedy, elapsed = _median_run(
            lambda: greedy_neighbor_allocate(coefficients, graph, capacities, budget, alpha=alpha),
            repetitions,
        )
        relaxation, fw_elapsed = _median_run(
            lambda: frank_wolfe_neighbor_relaxation(coefficients, graph, capacities, budget,
                                                    alpha=alpha, initial=greedy.allocation),
            repetitions,
        )
        exact = None
        if n <= exact_limit_n:
            try:
                exact, exact_elapsed = _median_run(
                    lambda: exact_neighbor_allocate(coefficients, graph, capacities, budget,
                                                     alpha=alpha, max_allocations=200_000),
                    repetitions,
                )
            except ValueError:
                exact_elapsed = None
        else:
            exact_elapsed = None
        rows.append({
            "n": n, "edges": len(edges), "density_parameter": density,
            "budget": budget, "alpha": alpha, "seed": instance["metadatos_datos"]["seed"],
            "repetitions": repetitions, "greedy_seconds_median": elapsed,
            "frank_wolfe_seconds_median": fw_elapsed,
            "greedy_utility": greedy.total_utility,
            "continuous_utility": relaxation["utility"],
            "frank_wolfe_upper_bound": relaxation["upper_bound"],
            "duality_gap": relaxation["duality_gap"],
            "frank_wolfe_iterations": relaxation["iterations"],
            "greedy_reevaluations": sum(x["reevaluaciones"] for x in greedy.trace),
            "exact_available": exact is not None,
            "exact_seconds_median": exact_elapsed if exact_elapsed is not None else "",
            "exact_utility": exact.total_utility if exact else "",
            "greedy_over_exact": greedy.total_utility / exact.total_utility
                if exact and exact.total_utility else "",
            "upper_bound_over_exact": relaxation["upper_bound"] / exact.total_utility
                if exact and exact.total_utility else "",
            "state_space_proxy": __import__("math").prod(min(c, budget) + 1 for c in capacities),
        })
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "benchmark_vecinal_ampliado.csv"
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    regression = {
        "n_samples": len(rows),
        "runtime_vs_n_r2": _linear_r2([r["n"] for r in rows], [r["greedy_seconds_median"] for r in rows]),
        "runtime_vs_n_edges_budget_r2": _linear_r2(
            [r["n"] + r["edges"] * r["budget"] for r in rows],
            [r["greedy_seconds_median"] for r in rows],
        ),
        "interpretation": "Ajustes descriptivos de esta campaña; no constituyen prueba de complejidad asintótica.",
    }
    (out / "benchmark_vecinal_regresion.json").write_text(
        json.dumps(regression, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return rows, regression


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--output-dir", type=Path, default=Path("resultados"))
    args = parser.parse_args()
    rows, regression = run_campaign(args.output_dir, args.repetitions, args.seed)
    print(f"{len(rows)} escenarios guardados. Regresión: {regression}")


if __name__ == "__main__":
    main()
