"""Resolución de G3 variante 1: cobertura ponderada de riesgos con costo mínimo.

El enunciado disponible no define un presupuesto máximo de auditoría. Por ello,
esta implementación documenta como supuesto del equipo el modelo Weighted Set
Cover: seleccionar auditorías de costo mínimo que cubran todos los riesgos.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from itertools import combinations
from math import isfinite
from pathlib import Path
from typing import Any, Mapping


@dataclass(frozen=True)
class G3Variant1Result:
    selected_greedy: tuple[str, ...]
    greedy_cost: float
    greedy_covered_risks: tuple[str, ...]
    greedy_total_importance: float
    greedy_trace: tuple[dict[str, Any], ...]
    selected_exact: tuple[str, ...]
    exact_cost: float
    exact_covered_risks: tuple[str, ...]
    exact_total_importance: float
    greedy_is_optimal: bool


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and isfinite(float(value))
    )


def load_g3_variant1(path: str | Path) -> dict[str, Any]:
    """Carga y valida el JSON de G3 variante 1."""
    try:
        with Path(path).open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"No fue posible leer el archivo JSON: {exc}") from exc
    validate_g3_variant1(data)
    return data


def validate_g3_variant1(data: Mapping[str, Any]) -> None:
    """Valida los campos relevantes para auditoría; flujo y duración se ignoran."""
    if not isinstance(data, Mapping):
        raise ValueError("La raíz del JSON debe ser un objeto")
    if data.get("caso") != "variante_1":
        raise ValueError("El campo caso debe ser 'variante_1'")

    params = data.get("parametros")
    if not isinstance(params, Mapping) or params.get("variante") != "auditoria_ponderada":
        raise ValueError("La variante debe ser 'auditoria_ponderada'")

    declared_stages = params.get("numero_etapas")
    declared_risks = params.get("numero_categorias_riesgo")
    for name, value in (("numero_etapas", declared_stages), ("numero_categorias_riesgo", declared_risks)):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{name} debe ser un entero positivo")

    risks = data.get("categorias_riesgo")
    stages = data.get("etapas")
    if not isinstance(risks, list) or len(risks) != declared_risks:
        raise ValueError("categorias_riesgo debe coincidir con numero_categorias_riesgo")
    if not isinstance(stages, list) or len(stages) != declared_stages:
        raise ValueError("etapas debe coincidir con numero_etapas")

    risk_ids: set[str] = set()
    importance_by_risk: dict[str, float] = {}
    for index, risk in enumerate(risks):
        if not isinstance(risk, Mapping):
            raise ValueError(f"La categoría de riesgo en posición {index} debe ser un objeto")
        risk_id = risk.get("id")
        importance = risk.get("importancia")
        if not isinstance(risk_id, str) or not risk_id.strip() or risk_id in risk_ids:
            raise ValueError(f"Identificador de riesgo inválido o duplicado en posición {index}")
        if not _is_number(importance) or importance <= 0:
            raise ValueError(f"La importancia de {risk_id} debe ser un número finito positivo")
        risk_ids.add(risk_id)
        importance_by_risk[risk_id] = float(importance)

    stage_ids: set[str] = set()
    covered_union: set[str] = set()
    for index, stage in enumerate(stages):
        if not isinstance(stage, Mapping):
            raise ValueError(f"La etapa en posición {index} debe ser un objeto")
        stage_id = stage.get("id")
        cost = stage.get("costo_auditoria")
        covered = stage.get("riesgos_cubiertos_auditoria_completa")
        if not isinstance(stage_id, str) or not stage_id.strip() or stage_id in stage_ids:
            raise ValueError(f"Identificador de etapa inválido o duplicado en posición {index}")
        if isinstance(cost, bool) or not isinstance(cost, int) or cost <= 0:
            raise ValueError(f"El costo_auditoria de {stage_id} debe ser un entero positivo")
        if not isinstance(covered, list) or any(not isinstance(r, str) or not r for r in covered):
            raise ValueError(f"Los riesgos cubiertos por {stage_id} deben ser identificadores no vacíos")
        if len(set(covered)) != len(covered):
            raise ValueError(f"La lista de riesgos de {stage_id} contiene duplicados")
        unknown = set(covered) - risk_ids
        if unknown:
            raise ValueError(f"{stage_id} referencia riesgos desconocidos: {sorted(unknown)}")
        stage_ids.add(stage_id)
        covered_union.update(covered)

    uncovered = risk_ids - covered_union
    if uncovered:
        raise ValueError(f"Hay riesgos que ninguna auditoría puede cubrir: {sorted(uncovered)}")


def _prepare(data: Mapping[str, Any]) -> tuple[list[str], dict[str, int], dict[str, set[str]], dict[str, float]]:
    stages = data["etapas"]
    ids = [stage["id"] for stage in stages]
    costs = {stage["id"]: stage["costo_auditoria"] for stage in stages}
    coverage = {
        stage["id"]: set(stage["riesgos_cubiertos_auditoria_completa"])
        for stage in stages
    }
    weights = {
        risk["id"]: float(risk["importancia"])
        for risk in data["categorias_riesgo"]
    }
    return ids, costs, coverage, weights


def _importance(risks: set[str], weights: Mapping[str, float]) -> float:
    return sum(weights[risk] for risk in risks)


def _solve_greedy(
    ids: list[str],
    costs: Mapping[str, int],
    coverage: Mapping[str, set[str]],
    weights: Mapping[str, float],
    all_risks: set[str],
) -> tuple[tuple[str, ...], float, tuple[dict[str, Any], ...]]:
    selected: list[str] = []
    covered: set[str] = set()
    total_cost = 0
    trace: list[dict[str, Any]] = []

    while covered != all_risks:
        best_id: str | None = None
        best_key: tuple[float, float, int, int] | None = None
        best_new: set[str] = set()

        for index, stage_id in enumerate(ids):
            if stage_id in selected:
                continue
            new_risks = coverage[stage_id] - covered
            gain = _importance(new_risks, weights)
            if gain <= 0:
                continue
            ratio = gain / costs[stage_id]
            # Desempate reproducible: mayor ratio, mayor ganancia, menor costo,
            # y finalmente el orden original de las etapas.
            key = (ratio, gain, -costs[stage_id], -index)
            if best_key is None or key > best_key:
                best_id, best_key, best_new = stage_id, key, new_risks

        if best_id is None:
            raise ValueError("No fue posible cubrir todos los riesgos con las auditorías disponibles")

        selected.append(best_id)
        covered.update(best_new)
        total_cost += costs[best_id]
        trace.append({
            "paso": len(selected),
            "etapa": best_id,
            "riesgos_nuevos": sorted(best_new),
            "importancia_nueva": _importance(best_new, weights),
            "costo": costs[best_id],
            "relacion_importancia_costo": _importance(best_new, weights) / costs[best_id],
            "riesgos_cubiertos": sorted(covered),
            "importancia_acumulada": _importance(covered, weights),
            "costo_acumulado": total_cost,
        })

    return tuple(selected), float(total_cost), tuple(trace)


def _solve_exact(
    ids: list[str],
    costs: Mapping[str, int],
    coverage: Mapping[str, set[str]],
    all_risks: set[str],
    weights: Mapping[str, float],
) -> tuple[tuple[str, ...], float]:
    """Enumeración exacta de subconjuntos; destinada a instancias pequeñas."""
    best_selection: tuple[str, ...] | None = None
    best_cost: int | None = None

    for size in range(len(ids) + 1):
        for candidate in combinations(ids, size):
            candidate_cost = sum(costs[stage_id] for stage_id in candidate)
            if best_cost is not None and candidate_cost > best_cost:
                continue
            covered: set[str] = set()
            for stage_id in candidate:
                covered.update(coverage[stage_id])
            if covered != all_risks:
                continue
            if (
                best_cost is None
                or candidate_cost < best_cost
                or (candidate_cost == best_cost and len(candidate) < len(best_selection or ()))
            ):
                best_selection = candidate
                best_cost = candidate_cost

    if best_selection is None or best_cost is None:
        raise ValueError("No existe una combinación de auditorías que cubra todos los riesgos")
    return best_selection, float(best_cost)


def solve_g3_variant1(data: Mapping[str, Any]) -> G3Variant1Result:
    """Resuelve G3-V1 con heurística voraz y referencia exacta."""
    validate_g3_variant1(data)
    ids, costs, coverage, weights = _prepare(data)
    all_risks = set(weights)

    greedy, greedy_cost, trace = _solve_greedy(ids, costs, coverage, weights, all_risks)
    exact, exact_cost = _solve_exact(ids, costs, coverage, all_risks, weights)

    greedy_covered = set().union(*(coverage[stage_id] for stage_id in greedy))
    exact_covered = set().union(*(coverage[stage_id] for stage_id in exact))

    return G3Variant1Result(
        selected_greedy=greedy,
        greedy_cost=greedy_cost,
        greedy_covered_risks=tuple(sorted(greedy_covered)),
        greedy_total_importance=_importance(greedy_covered, weights),
        greedy_trace=trace,
        selected_exact=exact,
        exact_cost=exact_cost,
        exact_covered_risks=tuple(sorted(exact_covered)),
        exact_total_importance=_importance(exact_covered, weights),
        greedy_is_optimal=greedy_cost == exact_cost,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Resolver G3 variante 1")
    parser.add_argument(
        "input",
        nargs="?",
        default="data/segundaEntrega/g3/variante_1.json",
        help="Ruta al JSON de G3 variante 1",
    )
    args = parser.parse_args()
    result = solve_g3_variant1(load_g3_variant1(args.input))
    print(json.dumps(asdict(result), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
