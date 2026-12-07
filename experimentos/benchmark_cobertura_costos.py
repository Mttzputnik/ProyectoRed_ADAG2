"""Compara el voraz por razón, los algoritmos A/B y el óptimo exacto de G2-V1.

Uso:
    python -m experimentos.benchmark_cobertura_costos --repetitions 5
"""
from __future__ import annotations

import argparse
import csv
import platform
import statistics
import time
from pathlib import Path

from algoritmos.cobertura_con_costos import exact_budgeted_coverage
from algoritmos.generador_instancias import generate_coverage_instance
from algoritmos.seleccion_cobertura import greedy_budgeted_coverage
from algoritmos.variantes_cobertura_costos import (
    budgeted_coverage_algorithm_a,
    budgeted_coverage_algorithm_b,
)


def run(repetitions: int = 5, seed: int = 2026) -> list[dict]:
    if repetitions < 1:
        raise ValueError("repetitions debe ser positivo")

    output = Path("resultados")
    output.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []

    for n in (8, 10, 12, 14, 16):
        universe_size = n * 6
        sets = generate_coverage_instance(
            n, universe_size, density=0.16, seed=seed + n
        )
        costs = {node: 1 + ((node * 7 + seed) % 6) for node in sets}
        budget = max(1, int(sum(costs.values()) * 0.45))
        algorithms = {
            "greedy_ratio": lambda: greedy_budgeted_coverage(sets, costs, budget),
            "algorithm_a": lambda: budgeted_coverage_algorithm_a(sets, costs, budget),
            "algorithm_b": lambda: budgeted_coverage_algorithm_b(
                sets, costs, budget, max_seed_combinations=100_000
            ),
            "exact_reference": lambda: exact_budgeted_coverage(sets, costs, budget),
        }
        theoretical_bounds = {
            "greedy_ratio": ("O(N^2*tau)", n**2),
            "algorithm_a": ("O(N^2*tau)", n**2),
            "algorithm_b": ("O(N^5*tau)", n**5),
            "exact_reference": ("O(2^N*N*tau)", (2**n) * n),
        }

        results = {}
        medians = {}
        for name, algorithm in algorithms.items():
            samples = []
            result = None
            for _ in range(repetitions):
                start = time.perf_counter()
                result = algorithm()
                samples.append(time.perf_counter() - start)
            assert result is not None
            results[name] = result
            medians[name] = statistics.median(samples)

        exact_coverage = results["exact_reference"].utility
        for name, result in results.items():
            spent = sum(costs[node] for node in result.selected)
            theoretical_bound, theoretical_scale = theoretical_bounds[name]
            rows.append({
                "seed": seed + n,
                "n": n,
                "universe_size": universe_size,
                "budget": budget,
                "algorithm": name,
                "selected_count": len(result.selected),
                "cost_spent": spent,
                "coverage": result.utility,
                "exact_coverage": exact_coverage,
                "approximation_ratio": (
                    result.utility / exact_coverage if exact_coverage else 1.0
                ),
                "median_seconds": medians[name],
                "repetitions": repetitions,
                "theoretical_bound": theoretical_bound,
                "theoretical_scale_tau_1": theoretical_scale,
                "python_version": platform.python_version(),
                "platform": platform.platform(),
            })

    destination = output / "benchmark_cobertura_costos.csv"
    with destination.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Benchmark guardado en {destination}")
    print(f"Filas: {len(rows)} | repeticiones por algoritmo: {repetitions}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark reproducible de G2-V1")
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    run(args.repetitions, args.seed)


if __name__ == "__main__":
    main()
