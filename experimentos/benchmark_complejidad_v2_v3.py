"""Campaña de complejidad para G2-V2 y G2-V3.

V2: varía cantidad de nodos, rondas y proporción de fallas.
V3: varía cantidad de nodos, densidad del grafo y presupuesto.
Incluye tiempos medianos, proxies de crecimiento combinatorio y calidad frente
al óptimo exacto cuando la referencia cabe en el límite configurado.
Las instancias son sintéticas y reproducibles.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import math
import random
import statistics
import time
from pathlib import Path
from typing import Any, Callable

from algoritmos.optimizacion_interacciones_grafo import (
    _count_feasible_states, _solve_exact, _solve_greedy,
)
from algoritmos.optimizacion_rondas_fallas import solve_g2_variant2
from algoritmos.heuristica_secuencial_rondas import solve_g2_variant2_greedy


def _utility_table(rng: random.Random, capacity: int) -> list[int]:
    marginal = sorted((rng.randint(1, 12) for _ in range(capacity)), reverse=True)
    values = [0]
    for value in marginal:
        values.append(values[-1] + value)
    return values


def make_v2(n: int, rounds: int, failure_rate: float, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    capacity = 2
    nodes = [{"id": f"N{i + 1:02d}", "presupuesto_total_nodo": capacity,
              "utilidad": _utility_table(rng, capacity),
              "cubre": [f"e{i + 1}_{j}" for j in range(3)]} for i in range(n)]
    failure_count = min(n, int(round(n * failure_rate)))
    failures = []
    for _ in range(rounds):
        failures.append(sorted(rng.sample([node["id"] for node in nodes], failure_count))
                        if failure_count else [])
    return {
        "caso": "variante_2",
        "parametros": {"variante": "rondas_con_fallas", "numero_nodos": n,
                       "numero_rondas": rounds, "cupo_participantes_por_ronda_k": max(1, n // 2),
                       "presupuesto_ruido_B": max(1, n)},
        "fallas": {"modo": "fijadas", "por_ronda": failures},
        "nodos": nodes,
    }


def make_v3(n: int, density: float, budget_fraction: float, seed: int,
            scenario_name: str) -> dict[str, Any]:
    rng = random.Random(seed)
    capacity = 3
    nodes = [{"id": f"N{i + 1:02d}", "presupuesto_total_nodo": capacity,
              "utilidad": _utility_table(rng, capacity)} for i in range(n)]
    possible = list(itertools.combinations(range(n), 2))
    rng.shuffle(possible)
    edge_count = min(len(possible), max(0, int(round(density * len(possible)))))
    edges = [{"u": f"N{i + 1:02d}", "v": f"N{j + 1:02d}"}
             for i, j in possible[:edge_count]]
    budget = min(n * capacity, max(0, int(round(n * capacity * budget_fraction))))
    scenario = {
        "parametros": {"variante": "grafo_aditivo" if scenario_name == "aditivo" else "grafo_competencia",
                       "numero_nodos": n, "presupuesto_ruido_B": budget, "gamma": 0.5},
        "nodos": nodes, "grafo": edges,
    }
    if scenario_name == "aditivo":
        scenario["h"] = [0, 2, 3, 3]
    return scenario


def _timed(fn: Callable[[], Any], repetitions: int) -> tuple[Any, float]:
    values, result = [], None
    for _ in range(repetitions):
        start = time.perf_counter()
        result = fn()
        values.append(time.perf_counter() - start)
    return result, statistics.median(values)


def run_campaign(
    output_dir: str | Path = "resultados",
    repetitions: int = 3,
    seed: int = 2026,
    v2_sizes: tuple[int, ...] = (4, 6, 8),
    v2_rounds: tuple[int, ...] = (2, 3, 4),
    failure_rates: tuple[float, ...] = (0.0, 0.25, 0.5),
    v3_sizes: tuple[int, ...] = (4, 6, 8),
    densities: tuple[float, ...] = (0.25, 0.5, 1.0),
    budget_fractions: tuple[float, ...] = (0.25, 0.5, 0.75),
    exact_limit: int = 100_000,
) -> list[dict[str, Any]]:
    if repetitions < 1 or exact_limit < 1:
        raise ValueError("repetitions y exact_limit deben ser positivos")
    if any(not 0 <= value <= 1 for value in (*failure_rates, *densities, *budget_fractions)):
        raise ValueError("Las tasas, densidades y fracciones deben estar entre 0 y 1")
    rows: list[dict[str, Any]] = []
    for n, rounds, failure_rate in itertools.product(v2_sizes, v2_rounds, failure_rates):
        case_seed = seed + n * 101 + rounds * 17 + int(failure_rate * 1000)
        data = make_v2(n, rounds, failure_rate, case_seed)
        state_proxy = math.prod(node["presupuesto_total_nodo"] + 1 for node in data["nodos"]) * rounds
        for name, fn in (
            ("optimizacion_exacta_conjunta",
             lambda: solve_g2_variant2(data, max_states=exact_limit, max_transitions=exact_limit * 20)),
            ("heuristica_secuencial", lambda: solve_g2_variant2_greedy(data)),
        ):
            try:
                result, seconds = _timed(fn, repetitions)
                utility = result.total_utility
                exact_available = name == "optimizacion_exacta_conjunta"
                rows.append({"variant": "V2", "scenario": "rondas_fallas", "n": n,
                             "rounds": rounds, "failure_rate": failure_rate,
                             "density": "", "budget_fraction": "", "edges": "",
                             "algorithm": name, "utility": utility,
                             "seconds_median": seconds, "exact_available": exact_available,
                             "ratio_to_exact": 1.0 if exact_available else "",
                             "theoretical_state_proxy": state_proxy, "seed": case_seed,
                             "repetitions": repetitions})
            except ValueError:
                rows.append({"variant": "V2", "scenario": "rondas_fallas", "n": n,
                             "rounds": rounds, "failure_rate": failure_rate,
                             "density": "", "budget_fraction": "", "edges": "",
                             "algorithm": name, "utility": "", "seconds_median": "",
                             "exact_available": False, "ratio_to_exact": "",
                             "theoretical_state_proxy": state_proxy, "seed": case_seed,
                             "repetitions": repetitions})
        exact_rows = [row for row in rows[-2:] if row["algorithm"] == "optimizacion_exacta_conjunta"
                      and row["exact_available"]]
        if exact_rows:
            exact_value = exact_rows[0]["utility"]
            for row in rows[-2:]:
                if row["algorithm"] == "heuristica_secuencial" and row["utility"] != "":
                    row["exact_available"] = True
                    row["ratio_to_exact"] = row["utility"] / exact_value if exact_value else ""

    for n, density, fraction, scenario_name in itertools.product(
        v3_sizes, densities, budget_fractions, ("aditivo", "competencia")
    ):
        case_seed = seed + n * 1009 + int(density * 100) * 31 + int(fraction * 1000)
        scenario = make_v3(n, density, fraction, case_seed, scenario_name)
        capacities = [node["presupuesto_total_nodo"] for node in scenario["nodos"]]
        budget = scenario["parametros"]["presupuesto_ruido_B"]
        feasible_states = _count_feasible_states(capacities, budget, exact_limit)
        greedy, greedy_time = _timed(lambda: _solve_greedy(scenario, scenario_name), repetitions)
        exact, exact_time = None, ""
        if feasible_states <= exact_limit:
            exact, exact_time = _timed(lambda: _solve_exact(scenario, scenario_name), repetitions)
        exact_value = exact.total_utility if exact is not None else None
        rows.append({"variant": "V3", "scenario": scenario_name, "n": n,
                     "rounds": "", "failure_rate": "", "density": density,
                     "budget_fraction": fraction, "edges": len(scenario["grafo"]),
                     "algorithm": "voraz_marginal", "utility": greedy.total_utility,
                     "seconds_median": greedy_time, "exact_available": exact is not None,
                     "ratio_to_exact": greedy.total_utility / exact_value if exact_value else "",
                     "theoretical_state_proxy": feasible_states, "seed": case_seed,
                     "repetitions": repetitions})
        if exact is not None:
            rows.append({"variant": "V3", "scenario": scenario_name, "n": n,
                         "rounds": "", "failure_rate": "", "density": density,
                         "budget_fraction": fraction, "edges": len(scenario["grafo"]),
                         "algorithm": "referencia_exacta", "utility": exact_value,
                         "seconds_median": exact_time, "exact_available": True,
                         "ratio_to_exact": 1.0, "theoretical_state_proxy": feasible_states,
                         "seed": case_seed, "repetitions": repetitions})

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / "benchmark_complejidad_v2_v3.csv"
    fields = list(rows[0]) if rows else []
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--output-dir", type=Path, default=Path("resultados"))
    parser.add_argument("--exact-limit", type=int, default=100_000)
    args = parser.parse_args()
    rows = run_campaign(args.output_dir, args.repetitions, args.seed, exact_limit=args.exact_limit)
    print(f"Campaña guardada: {len(rows)} mediciones en {args.output_dir / 'benchmark_complejidad_v2_v3.csv'}")


if __name__ == "__main__":
    main()
