"""Resolución exacta de G2 variante 2: rondas con fallas y cupo de participantes.

Interpretación del JSON de prueba:
- presupuesto_ruido_B es un presupuesto total para las tres rondas;
- presupuesto_total_nodo es la capacidad acumulada del nodo en toda la ejecución;
- utilidad[x] es la utilidad total del nodo al recibir x unidades;
- en cada ronda solo pueden recibir unidades nodos activos y como máximo k nodos;
- el presupuesto no gastado queda disponible en las rondas siguientes.

Se resuelve conjuntamente el calendario de participantes y la asignación mediante
programación dinámica exacta. La implementación está destinada a instancias pequeñas.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping


@dataclass(frozen=True)
class G2Variant2Result:
    selected_by_round: tuple[tuple[str, ...], ...]
    allocation_by_round: tuple[tuple[int, ...], ...]
    cumulative_allocation: tuple[int, ...]
    total_budget: int
    budget_spent: int
    budget_remaining: int
    total_utility: int
    utility_by_node: tuple[int, ...]
    trace: tuple[dict[str, Any], ...]


def load_g2_variant2(path: str | Path) -> dict[str, Any]:
    """Carga y valida el JSON de G2 variante 2."""
    try:
        with Path(path).open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"No fue posible leer el archivo JSON: {exc}") from exc
    validate_g2_variant2(data)
    return data


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_g2_variant2(data: Mapping[str, Any]) -> None:
    """Valida estructura, fallas, capacidades y tablas de utilidad."""
    if not isinstance(data, Mapping) or data.get("caso") != "variante_2":
        raise ValueError("El campo caso debe ser 'variante_2'")
    params = data.get("parametros")
    if not isinstance(params, Mapping) or params.get("variante") != "rondas_con_fallas":
        raise ValueError("La variante debe ser 'rondas_con_fallas'")

    n = params.get("numero_nodos")
    rounds = params.get("numero_rondas")
    k = params.get("cupo_participantes_por_ronda_k")
    budget = params.get("presupuesto_ruido_B")
    for name, value, minimum in (
        ("numero_nodos", n, 1),
        ("numero_rondas", rounds, 1),
        ("cupo_participantes_por_ronda_k", k, 1),
        ("presupuesto_ruido_B", budget, 0),
    ):
        if not _is_int(value) or value < minimum:
            raise ValueError(f"{name} debe ser un entero >= {minimum}")

    nodes = data.get("nodos")
    if not isinstance(nodes, list) or len(nodes) != n:
        raise ValueError("nodos debe ser una lista y coincidir con numero_nodos")
    ids: list[str] = []
    for index, node in enumerate(nodes):
        if not isinstance(node, Mapping):
            raise ValueError(f"El nodo en posición {index} debe ser un objeto")
        node_id = node.get("id")
        if not isinstance(node_id, str) or not node_id.strip() or node_id in ids:
            raise ValueError(f"Identificador de nodo inválido o duplicado en posición {index}")
        ids.append(node_id)
        capacity = node.get("presupuesto_total_nodo")
        utility = node.get("utilidad")
        if not _is_int(capacity) or capacity < 0:
            raise ValueError(f"presupuesto_total_nodo de {node_id} debe ser entero no negativo")
        if not isinstance(utility, list) or len(utility) != capacity + 1:
            raise ValueError(f"utilidad de {node_id} debe contener capacidad + 1 valores")
        if any(not _is_int(value) or value < 0 for value in utility):
            raise ValueError(f"utilidad de {node_id} debe contener enteros no negativos")
        if utility[0] != 0 or any(utility[i] > utility[i + 1] for i in range(capacity)):
            raise ValueError(f"utilidad de {node_id} debe iniciar en cero y ser no decreciente")

    failures = data.get("fallas")
    if not isinstance(failures, Mapping) or failures.get("modo") != "fijadas":
        raise ValueError("fallas.modo debe ser 'fijadas'")
    by_round = failures.get("por_ronda")
    if not isinstance(by_round, list) or len(by_round) != rounds:
        raise ValueError("fallas.por_ronda debe tener una lista por cada ronda")
    known = set(ids)
    for round_index, failed in enumerate(by_round, start=1):
        if not isinstance(failed, list):
            raise ValueError(f"Las fallas de la ronda {round_index} deben ser una lista")
        if any(not isinstance(node_id, str) for node_id in failed):
            raise ValueError(f"Los identificadores de fallas en ronda {round_index} deben ser cadenas")
        if len(set(failed)) != len(failed) or any(node_id not in known for node_id in failed):
            raise ValueError(f"Hay identificadores duplicados o desconocidos en ronda {round_index}")


def solve_g2_variant2(data: Mapping[str, Any]) -> G2Variant2Result:
    """Optimiza conjuntamente participantes y asignaciones de todas las rondas.

    Cada estado representa las unidades acumuladas por nodo. La recurrencia prueba
    todas las distribuciones factibles de la ronda actual y conserva el mejor
    resultado futuro. La utilidad de cada nodo se contabiliza una sola vez según
    su asignación acumulada final.
    """
    validate_g2_variant2(data)
    params = data["parametros"]
    nodes = data["nodos"]
    ids = tuple(node["id"] for node in nodes)
    capacities = tuple(node["presupuesto_total_nodo"] for node in nodes)
    utilities = tuple(tuple(node["utilidad"]) for node in nodes)
    total_budget = params["presupuesto_ruido_B"]
    k = params["cupo_participantes_por_ronda_k"]
    failed_by_round = data["fallas"]["por_ronda"]
    active_by_round = tuple(
        tuple(i for i, node_id in enumerate(ids) if node_id not in set(failed))
        for failed in failed_by_round
    )

    def round_actions(state: tuple[int, ...], active: tuple[int, ...], budget_left: int):
        """Genera vectores de incremento con a lo sumo k receptores."""
        action = [0] * len(ids)

        def visit(position: int, positive_count: int, units_left: int):
            if position == len(active):
                yield tuple(action)
                return
            node_index = active[position]
            max_add = min(capacities[node_index] - state[node_index], units_left)
            # Primero no asignar; después probar incrementos positivos en orden.
            action[node_index] = 0
            yield from visit(position + 1, positive_count, units_left)
            if positive_count < k:
                for amount in range(1, max_add + 1):
                    action[node_index] = amount
                    yield from visit(position + 1, positive_count + 1, units_left - amount)
            action[node_index] = 0

        yield from visit(0, 0, budget_left)

    @lru_cache(maxsize=None)
    def best_from(round_index: int, state: tuple[int, ...]):
        if round_index == len(active_by_round):
            value = sum(utilities[i][state[i]] for i in range(len(ids)))
            return value, ()

        spent = sum(state)
        budget_left = total_budget - spent
        best_value = -1
        best_schedule: tuple[tuple[int, ...], ...] = ()
        best_remaining = -1
        active = active_by_round[round_index]

        for action in round_actions(state, active, budget_left):
            next_state = tuple(state[i] + action[i] for i in range(len(ids)))
            future_value, future_schedule = best_from(round_index + 1, next_state)
            remaining = total_budget - sum(next_state)
            schedule = (action,) + future_schedule
            if (
                future_value > best_value
                or (future_value == best_value and remaining > best_remaining)
                or (
                    future_value == best_value
                    and remaining == best_remaining
                    and schedule < best_schedule
                )
            ):
                best_value = future_value
                best_schedule = schedule
                best_remaining = remaining
        return best_value, best_schedule

    initial = tuple(0 for _ in ids)
    optimum, schedule = best_from(0, initial)
    cumulative = [0] * len(ids)
    selected_by_round: list[tuple[str, ...]] = []
    allocation_by_round: list[tuple[int, ...]] = []
    trace: list[dict[str, Any]] = []
    spent_before = 0

    for round_number, action in enumerate(schedule, start=1):
        selected_indices = tuple(i for i, amount in enumerate(action) if amount > 0)
        selected_by_round.append(tuple(ids[i] for i in selected_indices))
        allocation_by_round.append(tuple(action))
        for i, amount in enumerate(action):
            cumulative[i] += amount
        spent_round = sum(action)
        spent_before += spent_round
        trace.append({
            "ronda": round_number,
            "nodos_fallidos": list(failed_by_round[round_number - 1]),
            "participantes": [ids[i] for i in selected_indices],
            "asignacion": {ids[i]: action[i] for i in selected_indices},
            "presupuesto_consumido_ronda": spent_round,
            "presupuesto_consumido_acumulado": spent_before,
            "presupuesto_restante": total_budget - spent_before,
            "utilidad_acumulada": sum(utilities[i][cumulative[i]] for i in range(len(ids))),
        })

    utility_by_node = tuple(utilities[i][cumulative[i]] for i in range(len(ids)))
    return G2Variant2Result(
        selected_by_round=tuple(selected_by_round),
        allocation_by_round=tuple(allocation_by_round),
        cumulative_allocation=tuple(cumulative),
        total_budget=total_budget,
        budget_spent=spent_before,
        budget_remaining=total_budget - spent_before,
        total_utility=sum(utility_by_node),
        utility_by_node=utility_by_node,
        trace=tuple(trace),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Resolver G2 variante 2")
    parser.add_argument(
        "input",
        nargs="?",
        default="data/segundaEntrega/g2/variante_2.json",
        help="Ruta al JSON de G2 variante 2",
    )
    args = parser.parse_args()
    result = solve_g2_variant2(load_g2_variant2(args.input))
    print(json.dumps(asdict(result), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
