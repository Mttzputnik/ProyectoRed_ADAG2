"""Resolución de G3 variante 2: presupuesto conjunto para auditoría y aceleración.

Supuesto del equipo: cubrir todos los riesgos al menor costo de auditoría y
usar el presupuesto restante en una mochila 0/1 que maximiza la reducción
total de duración. La cadena es secuencial, por lo que las reducciones se suman.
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
class G3Variant2Plan:
    audit_stages: tuple[str, ...]
    audit_cost: int
    accelerated_stages: tuple[str, ...]
    acceleration_cost: int
    time_reduction: int
    total_budget_used: int
    budget_remaining: int
    covered_risks: tuple[str, ...]


@dataclass(frozen=True)
class G3Variant2Result:
    budget: int
    greedy: G3Variant2Plan
    exact: G3Variant2Plan
    greedy_audit_is_minimum: bool
    greedy_total_is_optimal: bool


def _positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def load_g3_variant2(path: str | Path) -> dict[str, Any]:
    try:
        with Path(path).open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"No fue posible leer el archivo JSON: {exc}") from exc
    validate_g3_variant2(data)
    return data


def validate_g3_variant2(data: Mapping[str, Any]) -> None:
    if not isinstance(data, Mapping) or data.get("caso") != "variante_2":
        raise ValueError("El campo caso debe ser 'variante_2'")
    params = data.get("parametros")
    if not isinstance(params, Mapping) or params.get("variante") != "presupuesto_conjunto":
        raise ValueError("La variante debe ser 'presupuesto_conjunto'")
    n, m = params.get("numero_etapas"), params.get("numero_categorias_riesgo")
    budget = params.get("presupuesto_conjunto_aceleracion_y_auditoria")
    if not _positive_int(n) or not _positive_int(m):
        raise ValueError("Los números de etapas y categorías deben ser enteros positivos")
    if not isinstance(budget, int) or isinstance(budget, bool) or budget < 0:
        raise ValueError("El presupuesto conjunto debe ser un entero no negativo")

    risks, stages, flow = data.get("categorias_riesgo"), data.get("etapas"), data.get("flujo")
    if not isinstance(risks, list) or len(risks) != m:
        raise ValueError("categorias_riesgo debe coincidir con numero_categorias_riesgo")
    if not isinstance(stages, list) or len(stages) != n:
        raise ValueError("etapas debe coincidir con numero_etapas")
    risk_ids = [r.get("id") if isinstance(r, Mapping) else None for r in risks]
    if any(not isinstance(r, str) or not r for r in risk_ids) or len(set(risk_ids)) != m:
        raise ValueError("Los identificadores de riesgo deben ser únicos y no vacíos")
    for risk in risks:
        if not isinstance(risk.get("importancia"), (int, float)) or isinstance(risk.get("importancia"), bool) or not isfinite(float(risk["importancia"])) or risk["importancia"] <= 0:
            raise ValueError(f"La importancia de {risk.get('id')} debe ser positiva y finita")

    stage_ids = []
    covered_union = set()
    for stage in stages:
        if not isinstance(stage, Mapping):
            raise ValueError("Cada etapa debe ser un objeto")
        sid = stage.get("id")
        if not isinstance(sid, str) or not sid or sid in stage_ids:
            raise ValueError("Los identificadores de etapa deben ser únicos y no vacíos")
        stage_ids.append(sid)
        for field in ("costo_auditoria", "costo_aceleracion", "duracion_normal", "reduccion_tiempo_si_acelera"):
            if not _positive_int(stage.get(field)):
                raise ValueError(f"{field} de {sid} debe ser un entero positivo")
        covered = stage.get("riesgos_cubiertos_auditoria_completa")
        if not isinstance(covered, list) or len(covered) != len(set(covered)) or not set(covered) <= set(risk_ids):
            raise ValueError(f"Cobertura de riesgos inválida para {sid}")
        covered_union.update(covered)
    if covered_union != set(risk_ids):
        raise ValueError(f"Hay riesgos que ninguna auditoría puede cubrir: {sorted(set(risk_ids)-covered_union)}")

    if not isinstance(flow, list) or len(flow) != n - 1:
        raise ValueError("El flujo debe contener exactamente numero_etapas - 1 aristas")
    expected = [(stage_ids[i], stage_ids[i + 1]) for i in range(n - 1)]
    actual = []
    for edge in flow:
        if not isinstance(edge, Mapping):
            raise ValueError("Cada arista del flujo debe ser un objeto")
        actual.append((edge.get("origen"), edge.get("destino")))
    if actual != expected:
        raise ValueError("El flujo debe ser una cadena E01→E02→…→E(n)")


def _prepare(data: Mapping[str, Any]):
    stages = data["etapas"]
    return (
        [s["id"] for s in stages],
        [s["costo_auditoria"] for s in stages],
        [set(s["riesgos_cubiertos_auditoria_completa"]) for s in stages],
        [s["costo_aceleracion"] for s in stages],
        [s["reduccion_tiempo_si_acelera"] for s in stages],
        set(r["id"] for r in data["categorias_riesgo"]),
    )


def _greedy_cover(ids, costs, coverage, all_risks):
    chosen, covered = [], set()
    while covered != all_risks:
        candidates = []
        for i, sid in enumerate(ids):
            if i in chosen:
                continue
            new = coverage[i] - covered
            if new:
                candidates.append((len(new) / costs[i], len(new), -costs[i], -i, i))
        if not candidates:
            raise ValueError("No existe una auditoría que permita completar la cobertura")
        chosen.append(max(candidates)[-1])
        covered.update(coverage[chosen[-1]])
    return chosen, covered


def _exact_cover(costs, coverage, all_risks):
    best = None
    for size in range(len(costs) + 1):
        for subset in combinations(range(len(costs)), size):
            union = set().union(*(coverage[i] for i in subset)) if subset else set()
            if union != all_risks:
                continue
            cost = sum(costs[i] for i in subset)
            key = (cost, len(subset), subset)
            if best is None or key < best[0]:
                best = (key, list(subset), union)
    if best is None:
        raise ValueError("No existe una combinación de auditorías que cubra todos los riesgos")
    return best[1], best[2]


def _knapsack(ids, costs, reductions, budget):
    # DP 0/1. En empates conserva la solución de menor costo.
    dp = [(0, tuple()) for _ in range(budget + 1)]
    for i, (cost, gain) in enumerate(zip(costs, reductions)):
        for cap in range(budget, cost - 1, -1):
            value, chosen = dp[cap - cost]
            candidate = (value + gain, chosen + (i,))
            if candidate[0] > dp[cap][0] or (
                candidate[0] == dp[cap][0]
                and sum(costs[j] for j in candidate[1]) < sum(costs[j] for j in dp[cap][1])
            ):
                dp[cap] = candidate
    best = max(
        (dp[cap][0], -sum(costs[i] for i in dp[cap][1]), dp[cap][1])
        for cap in range(budget + 1)
    )
    selected = list(best[2])
    return selected, sum(costs[i] for i in selected), best[0]


def _make_plan(ids, audit_costs, coverage, accel_costs, reductions, audit_ids, covered, budget):
    spent_audit = sum(audit_costs[i] for i in audit_ids)
    remaining = budget - spent_audit
    if remaining < 0:
        raise ValueError("El costo de auditoría supera el presupuesto conjunto")
    accelerated, spent_accel, time_gain = _knapsack(ids, accel_costs, reductions, remaining)
    return G3Variant2Plan(
        audit_stages=tuple(ids[i] for i in audit_ids),
        audit_cost=spent_audit,
        accelerated_stages=tuple(ids[i] for i in accelerated),
        acceleration_cost=spent_accel,
        time_reduction=time_gain,
        total_budget_used=spent_audit + spent_accel,
        budget_remaining=budget - spent_audit - spent_accel,
        covered_risks=tuple(sorted(covered)),
    )


def solve_g3_variant2(data: Mapping[str, Any]) -> G3Variant2Result:
    validate_g3_variant2(data)
    ids, audit_costs, coverage, accel_costs, reductions, all_risks = _prepare(data)
    budget = data["parametros"]["presupuesto_conjunto_aceleracion_y_auditoria"]
    greedy_ids, greedy_covered = _greedy_cover(ids, audit_costs, coverage, all_risks)
    exact_ids, exact_covered = _exact_cover(audit_costs, coverage, all_risks)
    greedy = _make_plan(ids, audit_costs, coverage, accel_costs, reductions, greedy_ids, greedy_covered, budget)
    exact = _make_plan(ids, audit_costs, coverage, accel_costs, reductions, exact_ids, exact_covered, budget)
    return G3Variant2Result(
        budget=budget,
        greedy=greedy,
        exact=exact,
        greedy_audit_is_minimum=greedy.audit_cost == exact.audit_cost,
        greedy_total_is_optimal=greedy.time_reduction == exact.time_reduction,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Resolver G3 variante 2")
    parser.add_argument("input", nargs="?", default="data/segundaEntrega/g3/variante_2.json")
    args = parser.parse_args()
    print(json.dumps(asdict(solve_g3_variant2(load_g3_variant2(args.input))), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
