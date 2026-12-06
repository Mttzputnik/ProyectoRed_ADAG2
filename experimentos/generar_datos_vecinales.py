"""Genera un conjunto reproducible de instancias V3 vecinales.

Uso: python -m experimentos.generar_datos_vecinales
Los JSON generados son sintéticos y se guardan en datos/sinteticos/vecinales.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def make_instance(n: int, density: float, seed: int, budget_fraction: float = 0.35) -> dict:
    if n < 2 or not 0 <= density <= 1 or not 0 < budget_fraction <= 1:
        raise ValueError("n>=2, densidad en [0,1] y fracción de presupuesto en (0,1]")
    rng = random.Random(seed)
    nodes = [
        {"id": f"N{i + 1:03d}", "coeficiente": round(rng.uniform(0.5, 3.0), 5),
         "capacidad": rng.randint(2, 8)}
        for i in range(n)
    ]
    edges = []
    # Cadena base para evitar instancias desconectadas; las aristas extra son aleatorias.
    pairs = {(i, i + 1) for i in range(n - 1)}
    for i in range(n):
        for j in range(i + 2, n):
            if rng.random() < density:
                pairs.add((i, j))
    for i, j in sorted(pairs):
        edges.append({"u": nodes[i]["id"], "v": nodes[j]["id"],
                      "peso": round(rng.uniform(0.1, 1.0), 5)})
    total_capacity = sum(node["capacidad"] for node in nodes)
    budget = max(1, min(total_capacity, round(total_capacity * budget_fraction)))
    return {
        "caso": "variante_3_vecinal",
        "descripcion": f"Instancia sintética reproducible n={n}, densidad objetivo={density}, semilla={seed}.",
        "metadatos_datos": {"origen": "sintetico", "seed": seed, "n": n,
                            "density_parameter": density, "budget_fraction": budget_fraction},
        "parametros": {"numero_nodos": n, "presupuesto": budget, "alpha": 0.3},
        "nodos": nodes, "grafo": edges,
    }


def generate(output_dir: Path, sizes=(8, 16, 32, 64), densities=(0.05, 0.2, 0.5),
             seed: int = 2026) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for n in sizes:
        for density in densities:
            instance_seed = seed + n * 101 + round(density * 1000)
            name = f"vecinal_n{n}_d{int(density * 100):02d}.json"
            path = output_dir / name
            path.write_text(json.dumps(make_instance(n, density, instance_seed),
                                       ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            paths.append(path)
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "datos/sinteticos/vecinales")
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    paths = generate(args.output_dir, seed=args.seed)
    print(f"{len(paths)} instancias generadas en {args.output_dir}")


if __name__ == "__main__":
    main()
