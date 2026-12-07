"""Resolución de G2 variante 3: asignación discreta con interacción en grafo.

IMPORTANTE: las funciones de interacción son supuestos de modelado del equipo.
El enunciado exige influencia entre vecinos, pero no especifica sus ecuaciones.

Modelo aditivo:
    F(x) = sum_i u_i(x_i) + gamma * sum_{(i,j) in E}(h(x_i) + h(x_j))
La asignación de i influye positivamente en cada vecino; al sumar utilidades
locales, h(x_i) aparece una vez por cada vecino de i.

Modelo de competencia:
    F(x) = sum_i u_i(x_i) - gamma * sum_{(i,j) in E}
           min(u_i(x_i), u_j(x_j))
Se supone que dos nodos adyacentes compiten por una contribución compartida;
la menor de sus utilidades se considera solapada y se descuenta una vez.

En ambos casos el presupuesto es un máximo: sum_i x_i <= B. El voraz agrega
una unidad con mayor incremento positivo de la función objetivo. El exacto
enumera todas las asignaciones factibles y sirve como referencia para N pequeño.
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from numbers import Real
from typing import Any, Mapping


@dataclass(frozen=True)
class G2Variant3Solution:
    allocation: tuple[int, ...]
    total_utility: float
    budget_used: int
    budget_remaining: int
    trace: tuple[dict[str, Any], ...]

    @property
    def asignacion_presupuesto(self) -> tuple[int, ...]:
        """Alias de compatibilidad con el verificador y pruebas existentes."""
        return self.allocation


@dataclass(frozen=True)
class G2Variant3ScenarioResult:
    scenario: str
    model_assumption: str
    greedy: G2Variant3Solution
    exact: G2Variant3Solution | None
    greedy_is_optimal: bool | None


@dataclass(frozen=True)
class G2Variant3Result:
    additive: G2Variant3ScenarioResult
    competition: G2Variant3ScenarioResult


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(float(value))


def load_g2_variant3(path: str | Path) -> dict[str, Any]:
    """Carga y valida el JSON de G2 variante 3."""
    try:
        with Path(path).open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"No fue posible leer el archivo JSON: {exc}") from exc
    validate_g2_variant3(data)
    return data


def _validate_scenario(name: str, scenario: Mapping[str, Any], expected_variant: str) -> None:
    params = scenario.get("parametros")
    if not isinstance(params, Mapping) or params.get("variante") != expected_variant:
        raise ValueError(f"{name}.parametros.variante debe ser '{expected_variant}'")

    n = params.get("numero_nodos")
    budget = params.get("presupuesto_ruido_B")
    gamma = params.get("gamma")
    if not _is_int(n) or n < 1:
        raise ValueError(f"{name}: numero_nodos debe ser entero positivo")
    if not _is_int(budget) or budget < 0:
        raise ValueError(f"{name}: presupuesto_ruido_B debe ser entero no negativo")
    if not _is_number(gamma) or gamma < 0:
        raise ValueError(f"{name}: gamma debe ser un número finito no negativo")

    nodes = scenario.get("nodos")
    if not isinstance(nodes, list) or len(nodes) != n:
        raise ValueError(f"{name}: nodos debe coincidir con numero_nodos")

    ids: list[str] = []
    capacities: list[int] = []
    for index, node in enumerate(nodes):
        if not isinstance(node, Mapping):
            raise ValueError(f"{name}: nodo en posición {index} debe ser un objeto")
        node_id = node.get("id")
        if not isinstance(node_id, str) or not node_id.strip() or node_id in ids:
            raise ValueError(f"{name}: identificador vacío o duplicado en posición {index}")
        ids.append(node_id)

        capacity = node.get("presupuesto_total_nodo")
        utility = node.get("utilidad")
        if not _is_int(capacity) or capacity < 0:
            raise ValueError(f"{name}: capacidad inválida para {node_id}")
        if not isinstance(utility, list) or len(utility) != capacity + 1:
            raise ValueError(f"{name}: utilidad de {node_id} debe tener capacidad + 1 valores")
        if any(not _is_int(value) or value < 0 for value in utility):
            raise ValueError(f"{name}: utilidad de {node_id} debe contener enteros no negativos")
        if utility[0] != 0 or any(utility[i] > utility[i + 1] for i in range(capacity)):
            raise ValueError(f"{name}: utilidad de {node_id} debe iniciar en cero y ser no decreciente")
        marginal = [utility[i + 1] - utility[i] for i in range(capacity)]
        if any(marginal[i] < marginal[i + 1] for i in range(len(marginal) - 1)):
            raise ValueError(f"{name}: utilidad de {node_id} debe ser discretamente cóncava")
        capacities.append(capacity)

    edges = scenario.get("grafo")
    if not isinstance(edges, list):
        raise ValueError(f"{name}: grafo debe ser una lista de aristas")
    known = set(ids)
    seen_edges: set[frozenset[str]] = set()
    for index, edge in enumerate(edges):
        if not isinstance(edge, Mapping):
            raise ValueError(f"{name}: arista en posición {index} debe ser un objeto")
        u, v = edge.get("u"), edge.get("v")
        if not isinstance(u, str) or not isinstance(v, str) or u not in known or v not in known:
            raise ValueError(f"{name}: arista {index} referencia nodos desconocidos")
        if u == v:
            raise ValueError(f"{name}: no se permiten lazos en el grafo")
        key = frozenset((u, v))
        if key in seen_edges:
            raise ValueError(f"{name}: arista duplicada entre {u} y {v}")
        seen_edges.add(key)

    if name == "aditivo":
        h = scenario.get("h")
        if not isinstance(h, list) or len(h) != max(capacities, default=0) + 1:
            raise ValueError("aditivo.h debe tener max(capacidad) + 1 valores")
        if any(not _is_int(value) or value < 0 for value in h):
            raise ValueError("aditivo.h debe contener enteros no negativos")
        if h[0] != 0 or any(h[i] > h[i + 1] for i in range(len(h) - 1)):
            raise ValueError("aditivo.h debe iniciar en cero y ser no decreciente")
        marginal_h = [h[i + 1] - h[i] for i in range(len(h) - 1)]
        if any(marginal_h[i] < marginal_h[i + 1] for i in range(len(marginal_h) - 1)):
            raise ValueError("aditivo.h debe ser discretamente cóncava")


def validate_g2_variant3(data: Mapping[str, Any]) -> None:
    """Valida los dos escenarios y sus grafos, utilidades y presupuestos."""
    if not isinstance(data, Mapping) or data.get("caso") != "variante_3":
        raise ValueError("El campo caso debe ser 'variante_3'")
    additive = data.get("aditivo")
    competition = data.get("competencia")
    if not isinstance(additive, Mapping) or not isinstance(competition, Mapping):
        raise ValueError("Se requieren los escenarios aditivo y competencia")
    _validate_scenario("aditivo", additive, "grafo_aditivo")
    _validate_scenario("competencia", competition, "grafo_competencia")


def validate_g2_v3_competition_control(data: Mapping[str, Any]) -> None:
    """Valida el fixture oficial aislado de competencia G2-V3."""
    if not isinstance(data, Mapping) or data.get("caso") != "control_g2_v3_competencia":
        raise ValueError("El campo caso debe ser 'control_g2_v3_competencia'")
    _validate_scenario("control", data, "grafo_competencia")


def _prepare(scenario: Mapping[str, Any]):
    nodes = scenario["nodos"]
    ids = tuple(node["id"] for node in nodes)
    utilities = tuple(tuple(node["utilidad"]) for node in nodes)
    capacities = tuple(node["presupuesto_total_nodo"] for node in nodes)
    edges = tuple(
        (ids.index(edge["u"]), ids.index(edge["v"]))
        for edge in scenario["grafo"]
    )
    degrees = [0] * len(ids)
    for i, j in edges:
        degrees[i] += 1
        degrees[j] += 1
    return ids, utilities, capacities, edges, tuple(degrees)


def _objective(
    allocation: tuple[int, ...],
    utilities: tuple[tuple[int, ...], ...],
    edges: tuple[tuple[int, int], ...],
    gamma: float,
    scenario_name: str,
    h: tuple[int, ...] | None,
) -> float:
    base = sum(utilities[i][amount] for i, amount in enumerate(allocation))
    if scenario_name == "aditivo":
        assert h is not None
        degree = [0] * len(allocation)
        for i, j in edges:
            degree[i] += 1
            degree[j] += 1
        influence = sum(degree[i] * h[amount] for i, amount in enumerate(allocation))
        return float(base + gamma * influence)

    competition = sum(
        min(utilities[i][allocation[i]], utilities[j][allocation[j]])
        for i, j in edges
    )
    return float(base - gamma * competition)


def _solve_greedy(scenario: Mapping[str, Any], scenario_name: str) -> G2Variant3Solution:
    ids, utilities, capacities, edges, _ = _prepare(scenario)
    params = scenario["parametros"]
    budget = params["presupuesto_ruido_B"]
    gamma = float(params["gamma"])
    h = tuple(scenario["h"]) if scenario_name == "aditivo" else None
    allocation = [0] * len(ids)
    current = _objective(tuple(allocation), utilities, edges, gamma, scenario_name, h)
    trace: list[dict[str, Any]] = []

    for step in range(budget):
        best_index: int | None = None
        best_gain = 0.0
        for i in range(len(ids)):
            if allocation[i] >= capacities[i]:
                continue
            candidate = allocation.copy()
            candidate[i] += 1
            gain = _objective(tuple(candidate), utilities, edges, gamma, scenario_name, h) - current
            if gain > best_gain:
                best_gain = gain
                best_index = i
        if best_index is None:
            break
        allocation[best_index] += 1
        current += best_gain
        trace.append({
            "paso": step + 1,
            "nodo": ids[best_index],
            "ganancia_marginal": best_gain,
            "asignacion": dict(zip(ids, allocation)),
            "presupuesto_usado": step + 1,
            "utilidad_conjunta": current,
        })

    used = sum(allocation)
    return G2Variant3Solution(tuple(allocation), current, used, budget - used, tuple(trace))


def _solve_exact(scenario: Mapping[str, Any], scenario_name: str) -> G2Variant3Solution:
    ids, utilities, capacities, edges, _ = _prepare(scenario)
    params = scenario["parametros"]
    budget = params["presupuesto_ruido_B"]
    gamma = float(params["gamma"])
    h = tuple(scenario["h"]) if scenario_name == "aditivo" else None

    best_allocation = tuple(0 for _ in ids)
    best_value = _objective(best_allocation, utilities, edges, gamma, scenario_name, h)
    best_used = 0

    def enumerate_allocations(index: int, remaining: int, current: list[int]) -> None:
        nonlocal best_allocation, best_value, best_used
        if index == len(ids):
            candidate = tuple(current)
            value = _objective(candidate, utilities, edges, gamma, scenario_name, h)
            used = sum(candidate)
            if value > best_value or (value == best_value and used < best_used):
                best_allocation, best_value, best_used = candidate, value, used
            return
        for amount in range(min(capacities[index], remaining) + 1):
            current.append(amount)
            enumerate_allocations(index + 1, remaining - amount, current)
            current.pop()

    enumerate_allocations(0, budget, [])
    return G2Variant3Solution(best_allocation, best_value, best_used, budget - best_used, ())


def _count_feasible_states(capacities: list[int], budget: int, stop_after: int) -> int:
    """Cuenta vectores factibles con suma <= B, saturando en stop_after + 1."""
    counts = [0] * (budget + 1)
    counts[0] = 1
    for capacity in capacities:
        updated = [0] * (budget + 1)
        for spent, ways in enumerate(counts):
            if ways == 0:
                continue
            for amount in range(min(capacity, budget - spent) + 1):
                updated[spent + amount] += ways
        counts = updated
        if sum(counts) > stop_after:
            return stop_after + 1
    return sum(counts)


def _solve_scenario(
    scenario: Mapping[str, Any], scenario_name: str, exact_max_states: int | float
) -> G2Variant3ScenarioResult:
    greedy = _solve_greedy(scenario, scenario_name)
    capacities = [node["presupuesto_total_nodo"] for node in scenario["nodos"]]
    budget = scenario["parametros"]["presupuesto_ruido_B"]
    # Cuenta estados que realmente cumplen sum(x_i) <= B; la cota por producto
    # puede ser demasiado conservadora cuando el presupuesto es pequeño.
    state_count = _count_feasible_states(
        capacities, budget, int(exact_max_states)
    ) if math.isfinite(exact_max_states) else 0
    exact = (
        _solve_exact(scenario, scenario_name)
        if not math.isfinite(exact_max_states) or state_count <= exact_max_states
        else None
    )
    return G2Variant3ScenarioResult(
        scenario=scenario_name,
        model_assumption=(
            "influencia positiva por arista mediante h(x) y gamma"
            if scenario_name == "aditivo"
            else "penalización por solapamiento min(u_i(x_i), u_j(x_j)) en cada arista"
        ),
        greedy=greedy,
        exact=exact,
        greedy_is_optimal=(
            math.isclose(greedy.total_utility, exact.total_utility)
            if exact is not None else None
        ),
    )


def solve_g2_variant3(
    data: Mapping[str, Any], *, exact_max_states: int = 250_000
) -> G2Variant3Result:
    """Resuelve ambos escenarios y limita la enumeración exacta por estados.

    El voraz siempre se calcula. La referencia exacta se omite cuando la cota
    superior de vectores factibles supera exact_max_states. Usa None para
    solicitar explícitamente la enumeración sin límite.
    """
    validate_g2_variant3(data)
    if exact_max_states is not None and (
        isinstance(exact_max_states, bool)
        or not isinstance(exact_max_states, int)
        or exact_max_states < 0
    ):
        raise ValueError("exact_max_states debe ser un entero no negativo o None")

    def limit_for(scenario: Mapping[str, Any]) -> int | float:
        return math.inf if exact_max_states is None else exact_max_states

    return G2Variant3Result(
        additive=_solve_scenario(data["aditivo"], "aditivo", limit_for(data["aditivo"])),
        competition=_solve_scenario(data["competencia"], "competencia", limit_for(data["competencia"])),
    )


def solve_g2_v3_competition_control(
    data: Mapping[str, Any], *, exact_max_states: int | None = 250_000
) -> G2Variant3ScenarioResult:
    """Resuelve el control oficial aislado de competencia G2-V3."""
    validate_g2_v3_competition_control(data)
    if exact_max_states is not None and (
        isinstance(exact_max_states, bool)
        or not isinstance(exact_max_states, int)
        or exact_max_states < 0
    ):
        raise ValueError("exact_max_states debe ser un entero no negativo o None")
    limit = math.inf if exact_max_states is None else exact_max_states
    return _solve_scenario(data, "competencia", limit)


def main() -> None:
    parser = argparse.ArgumentParser(description="Resolver G2 variante 3")
    parser.add_argument(
        "input",
        nargs="?",
        default="datos/suministrados/interacciones_grafo.json",
        help="Ruta al JSON de G2 variante 3",
    )
    parser.add_argument(
        "--exact-max-states", type=int, default=250_000,
        help="Cota de estados para referencia exacta (0 la omite)",
    )
    args = parser.parse_args()
    result = solve_g2_variant3(load_g2_variant3(args.input), exact_max_states=args.exact_max_states)
    print(json.dumps(asdict(result), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
