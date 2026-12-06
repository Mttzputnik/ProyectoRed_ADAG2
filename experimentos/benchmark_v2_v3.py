"""Benchmarks reproducibles para G2-V2 y G2-V3.

Compara estrategias voraces/secuenciales con referencias exactas cuando los
límites computacionales lo permiten. Las instancias son sintéticas.
"""
from __future__ import annotations

import argparse
import csv
import random
import statistics
import time
from pathlib import Path
from typing import Any

from algoritmos.heuristica_secuencial_rondas import solve_g2_variant2_greedy
from algoritmos.optimizacion_interacciones_grafo import (
    _count_feasible_states, _solve_exact, _solve_greedy,
)
from algoritmos.optimizacion_rondas_fallas import solve_g2_variant2


def build_v2_instance(n: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    capacities = [2 + (i % 2) for i in range(n)]
    nodes = []
    for i, capacity in enumerate(capacities):
        first = 8 + rng.randint(0, 5) + i
        second = max(1, first - rng.randint(2, 4))
        third = max(0, second - rng.randint(1, 3))
        utility = [0, first, first + second, first + second + third][:capacity + 1]
        nodes.append({
            "id": f"N{i + 1:02d}",
            "presupuesto_total_nodo": capacity,
            "utilidad": utility,
            "cubre": [f"e{i + 1}_{j}" for j in range(1, 4)],
        })
    rounds = 3
    failures = []
    for round_index in range(rounds):
        count = max(0, n // 5)
        failed = rng.sample([node["id"] for node in nodes], count) if count else []
        failures.append(sorted(failed))
    return {
        "caso": "variante_2",
        "parametros": {
            "variante": "rondas_con_fallas",
            "numero_nodos": n,
            "numero_rondas": rounds,
            "cupo_participantes_por_ronda_k": max(1, n // 2),
            "presupuesto_ruido_B": max(1, n * 2),
        },
        "fallas": {"modo": "fijadas", "por_ronda": failures},
        "nodos": nodes,
    }


def _scenario_v3(n: int, seed: int, kind: str) -> dict[str, Any]:
    rng = random.Random(seed + (0 if kind == "aditivo" else 10000))
    capacity = 3
    nodes = []
    for i in range(n):
        first = rng.randint(5, 12)
        second = max(1, first - rng.randint(1, 4))
        third = max(0, second - rng.randint(1, 3))
        nodes.append({
            "id": f"N{i + 1:02d}",
            "presupuesto_total_nodo": capacity,
            "utilidad": [0, first, first + second, first + second + third],
        })
    edges = [(f"N{i + 1:02d}", f"N{(i + 1) % n + 1:02d}") for i in range(n)]
    candidates = [(i, j) for i in range(n) for j in range(i + 2, n)
                  if not (i == 0 and j == n - 1)]
    rng.shuffle(candidates)
    edges.extend((f"N{i + 1:02d}", f"N{j + 1:02d}") for i, j in candidates[:n // 2])
    return {
        "parametros": {
            "variante": "grafo_aditivo" if kind == "aditivo" else "grafo_competencia",
            "numero_nodos": n,
            "presupuesto_ruido_B": max(1, n * 2),
            "gamma": 0.5,
        },
        "nodos": nodes,
        "grafo": [{"u": u, "v": v} for u, v in edges],
        **({"h": [0, 2, 3, 3]} if kind == "aditivo" else {}),
    }


def build_v3_instance(n: int, seed: int) -> dict[str, Any]:
    return {
        "caso": "variante_3",
        "aditivo": _scenario_v3(n, seed, "aditivo"),
        "competencia": _scenario_v3(n, seed, "competencia"),
    }


def _measure(function, repetitions: int) -> tuple[Any, float]:
    samples = []
    result = None
    for _ in range(repetitions):
        start = time.perf_counter()
        result = function()
        samples.append(time.perf_counter() - start)
    return result, statistics.median(samples)


def run(repetitions: int = 3, seed: int = 2026,
        output_dir: str | Path = "resultados",
        sizes: tuple[int, ...] = (4, 6, 8)) -> list[dict[str, Any]]:
    if repetitions < 1:
        raise ValueError("repetitions debe ser positivo")
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []

    if not sizes or any(isinstance(n, bool) or not isinstance(n, int) or n < 1 for n in sizes):
        raise ValueError("sizes debe contener enteros positivos")
    for n in sizes:
        v2 = build_v2_instance(n, seed + n)
        try:
            exact, exact_seconds = _measure(
                lambda: solve_g2_variant2(v2, max_states=120_000, max_transitions=700_000),
                repetitions,
            )
            exact_utility = exact.total_utility
            rows.append({
                "variant": "V2", "scenario": "rondas_fallas", "n": n,
                "algorithm": "exact_joint", "utility": exact_utility,
                "exact_utility": exact_utility, "ratio_to_exact": 1.0,
                "seconds_median": exact_seconds, "repetitions": repetitions,
                "exact_available": True, "seed": seed + n,
            })
        except ValueError:
            exact_utility = None
            rows.append({
                "variant": "V2", "scenario": "rondas_fallas", "n": n,
                "algorithm": "exact_joint", "utility": "", "exact_utility": "",
                "ratio_to_exact": "", "seconds_median": "",
                "repetitions": repetitions, "exact_available": False, "seed": seed + n,
            })
        heuristic, heuristic_seconds = _measure(
            lambda: solve_g2_variant2_greedy(v2), repetitions
        )
        rows.append({
            "variant": "V2", "scenario": "rondas_fallas", "n": n,
            "algorithm": "sequential_greedy", "utility": heuristic.total_utility,
            "exact_utility": exact_utility if exact_utility is not None else "",
            "ratio_to_exact": (
                heuristic.total_utility / exact_utility
                if exact_utility else ""
            ),
            "seconds_median": heuristic_seconds, "repetitions": repetitions,
            "exact_available": exact_utility is not None, "seed": seed + n,
        })

        v3 = build_v3_instance(n, seed + n)
        for scenario_name in ("aditivo", "competencia"):
            scenario = v3[scenario_name]
            greedy, greedy_seconds = _measure(
                lambda: _solve_greedy(scenario, scenario_name), repetitions
            )
            capacities = [node["presupuesto_total_nodo"] for node in scenario["nodos"]]
            budget = scenario["parametros"]["presupuesto_ruido_B"]
            state_count = _count_feasible_states(capacities, budget, 120_000)
            exact = None
            exact_seconds = ""
            if state_count <= 120_000:
                exact, exact_seconds = _measure(
                    lambda: _solve_exact(scenario, scenario_name), repetitions
                )
            exact_value = exact.total_utility if exact is not None else None
            rows.append({
                "variant": "V3", "scenario": scenario_name, "n": n,
                "algorithm": "marginal_greedy", "utility": greedy.total_utility,
                "exact_utility": exact_value if exact_value is not None else "",
                "ratio_to_exact": greedy.total_utility / exact_value if exact_value else "",
                "seconds_median": greedy_seconds, "repetitions": repetitions,
                "exact_available": exact_value is not None, "seed": seed + n,
            })
            if exact is not None:
                rows.append({
                    "variant": "V3", "scenario": scenario_name, "n": n,
                    "algorithm": "exact_reference", "utility": exact_value,
                    "exact_utility": exact_value, "ratio_to_exact": 1.0,
                    "seconds_median": exact_seconds, "repetitions": repetitions,
                    "exact_available": True, "seed": seed + n,
                })

    destination = output / "benchmark_v2_v3.csv"
    with destination.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Benchmark V2/V3 guardado en {destination} ({len(rows)} filas)")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark sintético reproducible de G2-V2 y G2-V3")
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--output-dir", type=Path, default=Path("resultados"))
    args = parser.parse_args()
    run(args.repetitions, args.seed, args.output_dir)


if __name__ == "__main__":
    main()
