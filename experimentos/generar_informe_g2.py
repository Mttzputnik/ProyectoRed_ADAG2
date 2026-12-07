"""Construye el informe único G2 a partir de los CSV de benchmark."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _read_rows(path: Path) -> list[dict[str, str]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))
    except OSError as exc:
        raise ValueError(f"No se pudo leer el benchmark {path}: {exc}") from exc
    if not rows:
        raise ValueError(f"El benchmark no contiene filas: {path}")
    return rows


def _format_number(value: Any, decimals: int = 3) -> str:
    if value in (None, ""):
        return "—"
    number = float(value)
    if number.is_integer():
        return f"{number:,.0f}"
    return f"{number:,.{decimals}f}"


def _format_time(seconds: Any) -> str:
    if seconds in (None, ""):
        return "—"
    return f"{float(seconds) * 1000:.3f}"


def _normalized_time(seconds: Any, scale: Any) -> str:
    if seconds in (None, "") or scale in (None, "", 0):
        return "—"
    return f"{float(seconds) * 1000 / float(scale):.3g}"


def _table(headers: tuple[str, ...], rows: list[tuple[Any, ...]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend("| " + " | ".join(str(value) for value in row) + " |" for row in rows)
    return "\n".join(lines)


def _check_campaigns(
    v1: list[dict[str, str]],
    v2v3: list[dict[str, str]],
) -> tuple[list[int], list[int], list[int]]:
    v1_sizes = sorted({int(row["n"]) for row in v1})
    v2_sizes = sorted({
        int(row["n"]) for row in v2v3 if row["variant"] == "G2-V2"
    })
    v3_sizes = sorted({
        int(row["n"]) for row in v2v3 if row["variant"].startswith("G2-V3-")
    })
    if len(v1_sizes) < 5 or len(v2_sizes) < 5 or len(v3_sizes) < 5:
        raise ValueError("Cada variante G2 debe tener mediciones de al menos cinco tamaños")
    for model in ("aditivo", "competencia"):
        model_sizes = {
            int(row["n"]) for row in v2v3 if row.get("model") == model
        }
        if len(model_sizes) < 5:
            raise ValueError(f"G2-V3 {model} requiere mediciones de cinco tamaños")
    if not {"greedy_ratio", "algorithm_a", "algorithm_b", "exact_reference"}.issubset(
        {row["algorithm"] for row in v1}
    ):
        raise ValueError("El benchmark V1 debe incluir los algoritmos A, B y la referencia exacta")
    if not {"uniform", "front_loaded"}.issubset({
        row["algorithm"] for row in v2v3 if row["variant"] == "G2-V2"
    }):
        raise ValueError("El benchmark V2 debe incluir ambas políticas de gasto")
    if not {"aditivo", "competencia"}.issubset({
        row.get("model", "") for row in v2v3
    }):
        raise ValueError("El benchmark V3 debe incluir los modelos aditivo y competencia")
    return v1_sizes, v2_sizes, v3_sizes


def _v1_table(rows: list[dict[str, str]]) -> str:
    names = {
        "greedy_ratio": "Voraz por razón",
        "algorithm_a": "Algoritmo A",
        "algorithm_b": "Algoritmo B",
        "exact_reference": "Referencia exacta",
    }
    data = []
    for row in sorted(rows, key=lambda item: (int(item["n"]), item["algorithm"])):
        data.append((
            row["n"],
            row["universe_size"],
            names[row["algorithm"]],
            _format_time(row["median_seconds"]),
            _format_number(row["theoretical_scale_tau_1"]),
            _normalized_time(row["median_seconds"], row["theoretical_scale_tau_1"]),
            row["theoretical_bound"],
            _format_number(row["coverage"]),
            _format_number(row["approximation_ratio"], 4),
        ))
    return _table(
        ("N", "|U|", "Algoritmo", "Mediana (ms)", "Escala T(N), τ=1",
         "ms/T-proxy", "Cota", "Cobertura", "Cobertura/exacto"),
        data,
    )


def _v2_table(rows: list[dict[str, str]]) -> str:
    names = {"uniform": "Uniforme", "front_loaded": "Concentrado al inicio"}
    data = []
    for row in sorted(rows, key=lambda item: (int(item["n"]), item["algorithm"])):
        data.append((
            row["n"],
            row["rounds"],
            row["participants_per_round"],
            row["budget"],
            names[row["algorithm"]],
            _format_time(row["seconds_median"]),
            _format_number(row["theoretical_scale_tau_1"]),
            _normalized_time(row["seconds_median"], row["theoretical_scale_tau_1"]),
            _format_number(row["utility"]),
        ))
    return _table(
        ("N", "T", "k", "B", "Política", "Mediana (ms)",
         "Escala T(N), τ=1", "ms/T-proxy", "Utilidad"),
        data,
    )


def _v3_table(rows: list[dict[str, str]]) -> str:
    names = {
        "greedy": "Voraz",
        "transfer_local_search": "Búsqueda local",
        "exact_reference": "Referencia exacta",
    }
    data = []
    for row in sorted(
        rows,
        key=lambda item: (
            int(item["n"]),
            item.get("model", ""),
            item["algorithm"],
        ),
    ):
        data.append((
            row.get("model", ""),
            row["n"],
            row["edges"],
            names[row["algorithm"]],
            _format_time(row["seconds_median"]),
            _format_number(row.get("theoretical_scale", "")),
            _normalized_time(
                row["seconds_median"], row.get("theoretical_scale", "")
            ),
            row["theoretical_bound"],
            _format_number(row["utility"]),
            _format_number(row.get("ratio_to_exact", ""), 4),
            "sí" if row["exact_available"].lower() == "true" else "no",
        ))
    return _table(
        ("Modelo", "N", "M", "Método", "Mediana (ms)", "Escala T(N)",
         "ms/T-proxy", "Cota", "Utilidad", "Razón/exacto", "Exacto"),
        data,
    )


def build_report(
    results_dir: str | Path = ROOT / "resultados",
    output_path: str | Path = ROOT / "documentacion" / "informe_segunda_entrega_g2.md",
) -> Path:
    results_path = Path(results_dir)
    v1 = _read_rows(results_path / "benchmark_cobertura_costos.csv")
    v2v3 = _read_rows(results_path / "benchmark_segunda_entrega_g2.csv")
    v1_sizes, v2_sizes, v3_sizes = _check_campaigns(v1, v2v3)

    sample = v1[0]
    python_version = sample.get("python_version", "no registrado")
    environment = sample.get("platform", "no registrado")
    repetitions = sorted({row.get("repetitions", "") for row in v1 + v2v3})
    seeds = sorted({row.get("seed", "") for row in v1 + v2v3})
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    report = f"""    # Informe de segunda entrega — G2 · ADAG 2026-B

    ## Equipo

    | Integrante | Código |
    |---|---:|
    | Mateo Andrés Fracica Calderón | 11419 |
    | Andrés Felipe Ríos Castaño | 31381 |

## Alcance

Este informe reúne implementación, análisis teórico, garantías o contraejemplos y mediciones de G2-V1, G2-V2 y G2-V3. Las entradas y evidencias reproducibles se mantienen en el repositorio. La formalización y reducción de NP-dureza de la primera entrega no se modifican.

## Protocolo experimental

- Versión de Python registrada: {python_version}.
- Plataforma registrada: {environment}.
- Repeticiones por punto: {", ".join(repetitions)}.
- Semillas registradas: {", ".join(seeds)}.
- Las tablas muestran medianas en milisegundos. «Escala T(N)» es un proxy del término de mayor orden evaluado con los parámetros de cada instancia; en V1 y V2 se fija τ=1. «ms/T-proxy» divide el tiempo observado por esa escala para facilitar la comparación entre tamaños dentro del mismo algoritmo. Ninguna columna predice segundos ni demuestra una cota asintótica.
- Las cifras son específicas de esta ejecución y del equipo indicado; se regeneran con los comandos al final.

## G2-V1 — Cobertura con costos de participación

### Formulación, algoritmo y garantía

Con N candidatos, universo U, conjuntos Sᵢ y costos positivos cᵢ, se maximiza f(A)=|⋃ᵢ∈A Sᵢ| sujeto a Σᵢ∈A cᵢ≤C. La función es monótona y submodular. El algoritmo A devuelve lo mejor entre greedy por ganancia marginal/costo y el mejor nodo individual factible. Bajo las hipótesis de Budgeted Maximum Coverage, la garantía es ½(1−1/e), según Khuller, Moss y Naor (1999). No se atribuye esa garantía al greedy por razón aislado ni al algoritmo B.

El algoritmo A cuesta O(N²τ). El algoritmo B enumera hasta O(N³) semillas y completa cada una con greedy, con cota conservadora O(N⁵τ), limitada por `max_seed_combinations`. La referencia exacta enumera subconjuntos, O(2ᴺNτ). Aquí τ representa el costo de evaluar una ganancia marginal de cobertura.

### Tamaño de entrada y medición

Se midieron N={", ".join(map(str, v1_sizes))} candidatos, |U|=6N, densidad 0.16, presupuesto igual al 45 % del costo agregado y cinco repeticiones por algoritmo. La escala T(N) tabulada corresponde al término principal de cada cota.

{_v1_table(v1)}

### Interpretación

La columna cobertura/exacto compara cada salida con la referencia exacta de la misma instancia; no reemplaza la garantía teórica. La referencia exacta también se midió en cada tamaño.

## G2-V2 — Rondas con fallas

### Formulación y complejidad

Se realizan T rondas; en cada ronda los nodos fallan independientemente con probabilidad q. Se eligen como máximo k nodos activos y se asigna el presupuesto usando marginales cóncavas. Se comparan cuotas uniformes ⌊B/T⌋ con cuotas concentradas proporcionalmente a T−t+1. El presupuesto programado no consumido pasa a la siguiente ronda.

Sea τ el costo de evaluar una ganancia marginal. La selección voraz por ronda cuesta O(Nkτ), el filtrado/preparación O(N) y el heap de asignación O(b′ₜ log(N+1)). Sumando rondas se obtiene O(T(Nkτ+N)+B log(N+1)), que satisface la cota solicitada O(T(Nkτ+N+B log N)).

### Tamaño de entrada y medición

Se midieron N={", ".join(map(str, v2_sizes))}, T=4, q=0.2, k=max(1,⌊N/2⌋), B=2N y ambas políticas, con cinco repeticiones por punto. La escala numérica usa τ=1 y log₂(N+1).

{_v2_table([row for row in v2v3 if row["variant"] == "G2-V2"])}

### Residuo uniforme

Para gasto uniforme, R=B−T⌊B/T⌋ queda inicialmente sin programar. Se distingue del remanente de las cuotas que sí se traslada. Para B=16 y T=3 se programan (5,5,5) y R=1; el residuo no programado no se incorpora al presupuesto de otra ronda. Esta es la interpretación explícita del código y debe confirmarse con el docente porque la frase «lo no gastado pasa a la ronda siguiente» también podría interpretarse como traslado de todo saldo. La evidencia del caso está en `resultados/controles_g2/`.

## G2-V3 — Interacciones en grafos

### Modelo aditivo: optimalidad

El objetivo implementado es F(x)=Σᵢuᵢ(xᵢ)+γΣ_(i,j)∈E(h(xᵢ)+h(xⱼ)). Reordenando la suma de aristas, F(x)=Σᵢ[uᵢ(xᵢ)+γ·grado(i)·h(xᵢ)], que es separable. Si las utilidades y h son discretamente cóncavas y no decrecientes, las marginales combinadas no crecen; por intercambio, el greedy de mayor marginal es óptimo.

### Modelo de competencia: control y complejidad

En el control oficial, A y B están unidos, γ=1, presupuesto 2, uA=(0,6,7) y uB=(0,5,9). El greedy produce (2,0), utilidad 7; el óptimo es (0,2), utilidad 9. La búsqueda local por transferencias debe llegar a 9; no se afirma garantía universal para competencia.

Para N nodos, M aristas y presupuesto B, el greedy medido usa O(BN(N+M)); la búsqueda local se acota conservadoramente por O(B²N⁴(N+M)). La referencia exacta se acota por O(S(N+M)), donde S=∏ᵢ(capacidadᵢ+1), antes de considerar podas.

### Tamaño de entrada y medición

Se midieron ambos modelos en N={", ".join(map(str, v3_sizes))}, capacidad 2 por nodo, B=N, γ=0.5 y densidad aproximada 0.35. Las instancias se generan con semillas registradas. El exacto se omite si S supera 500 000 estados; en esos casos no se informa razón respecto al óptimo.

{_v3_table([row for row in v2v3 if row["variant"].startswith("G2-V3-")])}

### Interpretación

En el aditivo, la igualdad greedy/exacto en los tamaños medidos es consistente con la demostración, pero no la sustituye. En competencia, la razón greedy/exacto es evidencia empírica solo para las instancias donde el exacto terminó.

## Casos de control, pruebas y reproducibilidad

Los cinco expedientes incluyen entrada, informe, resultado, trazas, verificación independiente y metadatos:

- V1: `resultados/controles_g2/` — control de costos.
- V2: misma ruta — políticas uniforme y concentrada, semilla 2026, y el caso adicional B=16, T=3.
- V3: misma ruta — JSON oficial de competencia, voraz, óptimo y transferencias.

Las pruebas se ejecutan con:

```bash
python -m compileall -q algoritmos pruebas interfaz experimentos
python -m unittest discover -s pruebas -v
python -m pytest -q
```

Para regenerar mediciones, expedientes y este informe desde la raíz:

```bash
python -m experimentos.benchmark_cobertura_costos --repetitions 5 --seed 2026
python -m experimentos.benchmark_segunda_entrega --repetitions 5 --seed 2026
python -m experimentos.generar_evidencias_controles
python -m experimentos.generar_informe_g2
```

Los CSV completos están en `resultados/benchmark_cobertura_costos.csv` y `resultados/benchmark_segunda_entrega_g2.csv`. El reporte y los expedientes deben entregarse junto con la misma versión del código que los generó.

## Referencia

Khuller, S., Moss, A. y Naor, J. S. (1999). “The Budgeted Maximum Coverage Problem”. *Information Processing Letters*, 70(1), 39–45.
"""
    destination.write_text(report, encoding="utf-8")
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=ROOT / "resultados")
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "documentacion" / "informe_segunda_entrega_g2.md",
    )
    args = parser.parse_args()
    destination = build_report(args.results_dir, args.output)
    print(f"Informe G2 generado: {destination}")


if __name__ == "__main__":
    main()
