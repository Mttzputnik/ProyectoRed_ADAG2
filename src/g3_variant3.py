"""G3 variante 3: aceleración de un proyecto con tres ramas paralelas."""
from __future__ import annotations
import argparse, json
from dataclasses import asdict, dataclass
from itertools import combinations
from pathlib import Path
from typing import Any, Mapping

@dataclass(frozen=True)
class G3Variant3Plan:
    accelerated_stages: tuple[str, ...]
    acceleration_cost: int
    project_duration: int
    duration_reduction: int
    budget_used: int
    budget_remaining: int
    branch_durations: tuple[tuple[str, int], ...]

@dataclass(frozen=True)
class G3Variant3Result:
    budget: int
    baseline_duration: int
    greedy: G3Variant3Plan
    exact: G3Variant3Plan
    greedy_is_optimal: bool

def _positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0

def load_g3_variant3(path: str | Path) -> dict[str, Any]:
    try:
        with Path(path).open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"No fue posible leer el archivo JSON: {exc}") from exc
    validate_g3_variant3(data)
    return data

def validate_g3_variant3(data: Mapping[str, Any]) -> None:
    if not isinstance(data, Mapping) or data.get("caso") != "variante_3":
        raise ValueError("El campo caso debe ser 'variante_3'")
    params = data.get("parametros")
    if not isinstance(params, Mapping) or params.get("variante") != "paralelo_sin_cruce":
        raise ValueError("La variante debe ser 'paralelo_sin_cruce'")
    n, budget, risk_count = params.get("numero_etapas"), params.get("presupuesto_aceleracion_B"), params.get("numero_categorias_riesgo")
    if not _positive_int(n) or not _positive_int(risk_count):
        raise ValueError("Los números de etapas y categorías deben ser enteros positivos")
    if not isinstance(budget, int) or isinstance(budget, bool) or budget < 0:
        raise ValueError("El presupuesto debe ser un entero no negativo")
    stages, flow, risks = data.get("etapas"), data.get("flujo"), data.get("categorias_riesgo")
    if not isinstance(stages, list) or len(stages) != n:
        raise ValueError("etapas debe coincidir con numero_etapas")
    if not isinstance(flow, list) or not flow:
        raise ValueError("flujo debe ser una lista no vacía")
    if not isinstance(risks, list) or len(risks) != risk_count:
        raise ValueError("categorias_riesgo debe coincidir con numero_categorias_riesgo")
    ids = [s.get("id") if isinstance(s, Mapping) else None for s in stages]
    if any(not isinstance(x, str) or not x for x in ids) or len(set(ids)) != n:
        raise ValueError("Los identificadores de etapa deben ser únicos y no vacíos")
    risk_ids = [r.get("id") if isinstance(r, Mapping) else None for r in risks]
    if any(not isinstance(x, str) or not x for x in risk_ids) or len(set(risk_ids)) != risk_count:
        raise ValueError("Los identificadores de riesgo deben ser únicos y no vacíos")
    for stage in stages:
        sid = stage["id"]
        for field in ("duracion_normal", "costo_aceleracion", "reduccion_tiempo_si_acelera"):
            if not _positive_int(stage.get(field)):
                raise ValueError(f"{field} de {sid} debe ser un entero positivo")
        if stage["reduccion_tiempo_si_acelera"] >= stage["duracion_normal"]:
            raise ValueError(f"La reducción de {sid} debe ser menor que su duración normal")
        covered = stage.get("riesgos_cubiertos_auditoria_completa")
        if not isinstance(covered, list) or len(covered) != len(set(covered)) or not set(covered) <= set(risk_ids):
            raise ValueError(f"Referencias de auditoría inválidas para {sid}")
    edges = []
    for edge in flow:
        if not isinstance(edge, Mapping) or edge.get("origen") not in ids or edge.get("destino") not in ids:
            raise ValueError("Cada arista debe referenciar etapas existentes")
        if edge["origen"] == edge["destino"]:
            raise ValueError("El flujo no puede contener auto-aristas")
        edges.append((edge["origen"], edge["destino"]))
    if len(edges) != len(set(edges)):
        raise ValueError("El flujo contiene aristas duplicadas")
    _build_paths(data)

def _build_paths(data: Mapping[str, Any]) -> tuple[tuple[str, ...], ...]:
    ids = [s["id"] for s in data["etapas"]]
    outgoing, incoming = {x: [] for x in ids}, {x: 0 for x in ids}
    for edge in data["flujo"]:
        outgoing[edge["origen"]].append(edge["destino"])
        incoming[edge["destino"]] += 1
    sources = [x for x in ids if incoming[x] == 0]
    sinks = [x for x in ids if not outgoing[x]]
    if len(sources) != 1 or len(sinks) != 1:
        raise ValueError("El flujo debe tener una única etapa inicial y una única etapa final")
    source, sink = sources[0], sinks[0]
    if len(outgoing[source]) != 3 or incoming[sink] != 3:
        raise ValueError("El flujo debe contener exactamente tres ramas paralelas")
    paths, visiting = [], set()
    def visit(node, path):
        if node in visiting:
            raise ValueError("El flujo contiene un ciclo")
        visiting.add(node)
        if not outgoing[node]:
            paths.append(path + (node,))
        else:
            for nxt in outgoing[node]:
                visit(nxt, path + (node,))
        visiting.remove(node)
    visit(sources[0], tuple())
    for sid in ids:
        if sid in {source, sink}:
            continue
        if incoming[sid] != 1 or len(outgoing[sid]) != 1:
            raise ValueError("El flujo paralelo sin cruce exige una sola entrada y salida por etapa intermedia; se detectaron cruces")
    if not paths or set().union(*(set(p) for p in paths)) != set(ids):
        raise ValueError("Todas las etapas deben pertenecer a un camino fuente-destino")
    for i, left in enumerate(paths):
        for right in paths[i + 1:]:
            if (set(left) & set(right)) - {sources[0], sinks[0]}:
                raise ValueError("Las ramas no pueden compartir etapas intermedias: hay cruces")
    return tuple(paths)

def _prepare(data):
    stages = data["etapas"]
    return (
        tuple(s["id"] for s in stages),
        {s["id"]: s["duracion_normal"] for s in stages},
        {s["id"]: s["costo_aceleracion"] for s in stages},
        {s["id"]: s["reduccion_tiempo_si_acelera"] for s in stages},
        _build_paths(data),
        data["parametros"]["presupuesto_aceleracion_B"],
    )

def _branch_durations(ids, durations, reductions, paths, selected):
    adjusted = {sid: durations[sid] - (reductions[sid] if sid in selected else 0) for sid in ids}
    return tuple((f"Rama {i}", sum(adjusted[sid] for sid in path)) for i, path in enumerate(paths, 1))

def _plan(ids, durations, costs, reductions, paths, selected, budget):
    branches = _branch_durations(ids, durations, reductions, paths, selected)
    project_duration = max(v for _, v in branches)
    spent = sum(costs[sid] for sid in selected)
    baseline = max(sum(durations[sid] for sid in p) for p in paths)
    return G3Variant3Plan(tuple(s for s in ids if s in selected), spent, project_duration,
                          baseline - project_duration, spent, budget - spent, branches)

def _greedy(ids, durations, costs, reductions, paths, budget):
    selected, spent = set(), 0
    while True:
        current = max(v for _, v in _branch_durations(ids, durations, reductions, paths, selected))
        candidates = []
        for index, sid in enumerate(ids):
            if sid in selected or spent + costs[sid] > budget:
                continue
            after = max(v for _, v in _branch_durations(ids, durations, reductions, paths, selected | {sid}))
            gain = current - after
            if gain > 0:
                candidates.append((gain / costs[sid], gain, -costs[sid], -index, sid))
        if not candidates:
            break
        sid = max(candidates)[-1]
        selected.add(sid)
        spent += costs[sid]
    return selected

def _exact(ids, durations, costs, reductions, paths, budget):
    best_key, best = None, set()
    for size in range(len(ids) + 1):
        for subset in combinations(ids, size):
            spent = sum(costs[s] for s in subset)
            if spent > budget:
                continue
            duration = max(v for _, v in _branch_durations(ids, durations, reductions, paths, set(subset)))
            key = (duration, spent, len(subset), tuple(ids.index(s) for s in subset))
            if best_key is None or key < best_key:
                best_key, best = key, set(subset)
    return best

def solve_g3_variant3(data: Mapping[str, Any]) -> G3Variant3Result:
    validate_g3_variant3(data)
    ids, durations, costs, reductions, paths, budget = _prepare(data)
    baseline = max(sum(durations[s] for s in p) for p in paths)
    greedy = _plan(ids, durations, costs, reductions, paths,
                   _greedy(ids, durations, costs, reductions, paths, budget), budget)
    exact = _plan(ids, durations, costs, reductions, paths,
                  _exact(ids, durations, costs, reductions, paths, budget), budget)
    return G3Variant3Result(budget, baseline, greedy, exact,
                            greedy.project_duration == exact.project_duration)

def main():
    parser = argparse.ArgumentParser(description="Resolver G3 variante 3")
    parser.add_argument("input", nargs="?", default="data/segundaEntrega/g3/variante_3.json")
    args = parser.parse_args()
    print(json.dumps(asdict(solve_g3_variant3(load_g3_variant3(args.input))), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
