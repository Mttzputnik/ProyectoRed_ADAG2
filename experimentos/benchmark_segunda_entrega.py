"""Mide las piezas G2-V2 y G2-V3 en cinco tamaños reproducibles."""
from __future__ import annotations

import argparse
import csv
import math
import platform
import random
import statistics
import time
from pathlib import Path
from typing import Any, Callable

from algoritmos.heuristica_competencia import solve_competition_local_search
from algoritmos.optimizacion_interacciones_grafo import _solve_exact, _solve_greedy
from algoritmos.politicas_gasto_rondas import solve_round_policy


V2_ROUNDS = 4
V2_FAILURE_PROBABILITY = 0.2
V3_EXACT_LIMIT = 500_000


def make_v2(n: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    nodes = []
    capacity = 3
    for i in range(n):
        first = rng.randint(8, 16)
        second = rng.randint(3, first - 1)
        third = rng.randint(1, second)
        nodes.append({
            "id": f"N{i + 1:03d}",
            "presupuesto_total_nodo": capacity,
            "utilidad": [0, first, first + second, first + second + third],
            "cubre": [f"e{i}_{j}" for j in range(4)],
        })
    return {
        "caso": "variante_2",
        "parametros": {
            "variante": "rondas_con_fallas",
            "numero_nodos": n,
            "numero_rondas": V2_ROUNDS,
            "cupo_participantes_por_ronda_k": max(1, n // 2),
            "presupuesto_ruido_B": max(1, n * 2),
        },
        "fallas": {
            "modo": "fijadas",
            "por_ronda": [[] for _ in range(V2_ROUNDS)],
        },
        "nodos": nodes,
    }


def make_v3(n: int, seed: int, model: str) -> dict[str, Any]:
    if model not in {"aditivo", "competencia"}:
        raise ValueError(f"Modelo V3 desconocido: {model}")

    rng = random.Random(seed)
    capacity = 2
    nodes = []
    for i in range(n):
        first = rng.randint(6, 14)
        second = max(1, first - rng.randint(1, 4))
        nodes.append({
            "id": f"N{i + 1:03d}",
            "presupuesto_total_nodo": capacity,
            "utilidad": [0, first, first + second],
        })

    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    rng.shuffle(pairs)
    edges = [
        {"u": f"N{i + 1:03d}", "v": f"N{j + 1:03d}"}
        for i, j in pairs[:round(0.35 * len(pairs))]
    ]
    scenario = {
        "parametros": {
            "variante": f"grafo_{model}",
            "numero_nodos": n,
            "presupuesto_ruido_B": n,
            "gamma": 0.5,
        },
        "nodos": nodes,
        "grafo": edges,
    }
    if model == "aditivo":
        scenario["h"] = [0, 3, 5]
    return scenario


def _measure(function: Callable[[], Any], repetitions: int) -> tuple[Any, float]:
    samples = []
    result = None
    for _ in range(repetitions):
        start = time.perf_counter()
        result = function()
        samples.append(time.perf_counter() - start)
    return result, statistics.median(samples)


def _row_environment(seed: int, repetitions: int) -> dict[str, Any]:
    return {
        "seed": seed,
        "repetitions": repetitions,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
    }


def run(
    output_dir: str | Path = "resultados",
    repetitions: int = 5,
    seed: int = 2026,
    v2_sizes: tuple[int, ...] = (10, 20, 40, 80, 160),
    v3_sizes: tuple[int, ...] = (4, 6, 8, 10, 12),
    exact_limit: int = V3_EXACT_LIMIT,
) -> list[dict[str, Any]]:
    if repetitions < 1 or exact_limit < 1:
        raise ValueError("repetitions y exact_limit deben ser positivos")
    if (
        len(set(v2_sizes)) < 5
        or len(set(v3_sizes)) < 5
        or any(size < 1 for size in (*v2_sizes, *v3_sizes))
    ):
        raise ValueError("Se requieren al menos cinco tamaños positivos y distintos por variante")

    rows: list[dict[str, Any]] = []
    for n in v2_sizes:
        case_seed = seed + n
        data = make_v2(n, case_seed)
        params = data["parametros"]
        k = params["cupo_participantes_por_ronda_k"]
        budget = params["presupuesto_ruido_B"]
        theoretical_scale = (
            V2_ROUNDS * (n * k + n)
            + budget * math.log2(n + 1)
        )
        for policy in ("uniform", "front_loaded"):
            result, seconds = _measure(
                lambda: solve_round_policy(
                    data,
                    policy=policy,
                    failure_probability=V2_FAILURE_PROBABILITY,
                    seed=case_seed,
                ),
                repetitions,
            )
            rows.append({
                "variant": "G2-V2",
                "n": n,
                "rounds": V2_ROUNDS,
                "participants_per_round": k,
                "budget": budget,
                "failure_probability": V2_FAILURE_PROBABILITY,
                "algorithm": policy,
                "utility": result.total_utility,
                "seconds_median": seconds,
                "exact_available": False,
                "theoretical_bound": "O(T*(N*k*tau+N)+B*log(N+1))",
                "theoretical_scale_tau_1": theoretical_scale,
                **_row_environment(case_seed, repetitions),
            })

    for n in v3_sizes:
        for model in ("aditivo", "competencia"):
            case_seed = seed + 1000 + n
            scenario = make_v3(n, case_seed, model)
            edge_count = len(scenario["grafo"])
            budget = scenario["parametros"]["presupuesto_ruido_B"]
            state_bound = math.prod(
                node["presupuesto_total_nodo"] + 1
                for node in scenario["nodos"]
            )
            exact = None
            exact_seconds = None
            if state_bound <= exact_limit:
                exact, exact_seconds = _measure(
                    lambda: _solve_exact(scenario, model),
                    repetitions,
                )

            methods: list[tuple[str, Callable[[], Any], str, float]] = [
                (
                    "greedy",
                    lambda: _solve_greedy(scenario, model),
                    "O(B*N*(N+M))",
                    budget * n * (n + edge_count),
                ),
            ]
            if model == "competencia":
                methods.append((
                    "transfer_local_search",
                    lambda: solve_competition_local_search(scenario),
                    "O(B^2*N^4*(N+M))",
                    budget**2 * n**4 * (n + edge_count),
                ))

            for algorithm, function, bound, scale in methods:
                result, seconds = _measure(function, repetitions)
                solution = result.improved if algorithm == "transfer_local_search" else result
                rows.append({
                    "variant": f"G2-V3-{model}",
                    "model": model,
                    "n": n,
                    "edges": edge_count,
                    "budget": budget,
                    "algorithm": algorithm,
                    "utility": solution.total_utility,
                    "seconds_median": seconds,
                    "ratio_to_exact": (
                        solution.total_utility / exact.total_utility
                        if exact is not None and exact.total_utility
                        else ""
                    ),
                    "exact_available": exact is not None,
                    "state_space_upper_bound": state_bound,
                    "theoretical_bound": bound,
                    "theoretical_scale": scale,
                    **_row_environment(case_seed, repetitions),
                })
            if exact is not None:
                if model == "aditivo":
                    greedy = next(
                        row for row in rows
                        if row["variant"] == f"G2-V3-{model}" and row["n"] == n
                        and row["algorithm"] == "greedy"
                    )
                    if not math.isclose(
                        greedy["utility"], exact.total_utility,
                        rel_tol=1e-9, abs_tol=1e-9,
                    ):
                        raise AssertionError(
                            f"El voraz aditivo no alcanzó el exacto para N={n}"
                        )
                rows.append({
                    "variant": f"G2-V3-{model}",
                    "model": model,
                    "n": n,
                    "edges": edge_count,
                    "budget": budget,
                    "algorithm": "exact_reference",
                    "utility": exact.total_utility,
                    "seconds_median": exact_seconds,
                    "ratio_to_exact": 1.0,
                    "exact_available": True,
                    "state_space_upper_bound": state_bound,
                    "theoretical_bound": "O(S*(N+M))",
                    "theoretical_scale": state_bound * (n + edge_count),
                    **_row_environment(case_seed, repetitions),
                })

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    path = output / "benchmark_segunda_entrega_g2.csv"
    fieldnames = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="resultados")
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    rows = run(args.output_dir, args.repetitions, args.seed)
    path = Path(args.output_dir) / "benchmark_segunda_entrega_g2.csv"
    print(f"Filas generadas: {len(rows)}; CSV: {path}")


if __name__ == "__main__":
    main()
