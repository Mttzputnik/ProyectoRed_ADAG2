"""Configuración central y documentada de las hipótesis de los modelos G2.

Los valores describen los supuestos actualmente implementados por el equipo;
no se presentan como fórmulas oficiales externas al repositorio.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping

DEFAULT_MODEL_CONFIG: dict[str, Any] = {
    "version": "1.1",
    "v1": {
        "name": "Cobertura con costos de participación",
        "objective": "maximizar elementos cubiertos bajo presupuesto y costos",
        "exact_max_nodes": 18,
        "max_seed_combinations": 100_000,
    },
    "v2": {
        "name": "Asignación conjunta por rondas con fallas",
        "objective": "maximizar la utilidad acumulada respetando presupuesto, capacidades, fallas y cupo por ronda",
        "max_states": 1_000_000,
        "max_transitions": 10_000_000,
        "failure_mode": "fijadas",
        "utility_assumption": "función discreta no decreciente y cóncava por nodo",
    },
    "v3": {
        "name": "Asignación discreta con interacción en grafo",
        "exact_max_states": 250_000,
        "budget_constraint": "sum(x_i) <= B",
        "gamma": 0.5,
        "influence": {
            "name": "Influencia vecinal ponderada",
            "alpha": 0.3,
            "max_allocations": 200_000,
            "utility": "sum_i a_i log(1 + x_i + alpha * sum_j w_ij*x_j)",
            "assumptions": ["a_i > 0", "w_ij >= 0", "alpha >= 0", "grafo no dirigido"],
        },
        "additive": {
            "equation": "F(x) = sum_i u_i(x_i) + gamma * sum_(i,j)inE (h(x_i) + h(x_j))",
            "interpretation": "la influencia local se pondera por el grado del nodo",
        },
        "competition": {
            "equation": "F(x) = sum_i u_i(x_i) - gamma * sum_(i,j)inE min(u_i(x_i), u_j(x_j))",
            "interpretation": "se descuenta una contribución solapada por arista",
        },
        "warning": "Las ecuaciones aditiva y de competencia son supuestos de modelado del equipo.",
    },
}


def get_default_config() -> dict[str, Any]:
    """Devuelve una copia mutable de la configuración predeterminada."""
    return deepcopy(DEFAULT_MODEL_CONFIG)


def merge_model_config(overrides: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Combina sobreescrituras anidadas sin modificar los valores globales."""
    config = get_default_config()
    if overrides is None:
        return config
    if not isinstance(overrides, Mapping):
        raise TypeError("La configuración del modelo debe ser un objeto JSON")

    def merge(target: dict[str, Any], source: Mapping[str, Any], prefix: str = "") -> None:
        for key, value in source.items():
            if key not in target:
                raise ValueError(f"Parámetro de configuración desconocido: {prefix}{key}")
            if isinstance(target[key], dict):
                if not isinstance(value, Mapping):
                    raise TypeError(f"{prefix}{key} debe ser un objeto")
                merge(target[key], value, f"{prefix}{key}.")
            else:
                target[key] = value

    merge(config, overrides)
    for path in (("v1", "exact_max_nodes"), ("v1", "max_seed_combinations"),
                 ("v2", "max_states"), ("v2", "max_transitions"),
                 ("v3", "exact_max_states"), ("v3", "influence", "max_allocations")):
        value = config[path[0]][path[1]] if len(path) == 2 else config[path[0]][path[1]][path[2]]
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError(f"{'.'.join(path)} debe ser un entero positivo")
    gamma = config["v3"]["gamma"]
    alpha = config["v3"]["influence"]["alpha"]
    if isinstance(gamma, bool) or not isinstance(gamma, (int, float)) or not 0 <= gamma < float("inf"):
        raise ValueError("v3.gamma debe ser finito y no negativo")
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) or not 0 <= alpha < float("inf"):
        raise ValueError("v3.influence.alpha debe ser finito y no negativo")
    return config


def describe_model(case: str) -> dict[str, Any]:
    """Expone los supuestos relevantes de una variante para sus evidencias."""
    config = get_default_config()
    key = {
        "variante_1": "v1",
        "variante_2": "v2",
        "variante_3": "v3",
        "control_g2_v3_competencia": "v3",
        "variante_3_vecinal": "v3",
    }.get(case)
    if key is None:
        raise ValueError(f"Variante desconocida: {case}")
    return {"version_configuracion": config["version"], "modelo": config[key]}
