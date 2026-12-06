"""Verificación independiente de V3 con influencia vecinal."""
from __future__ import annotations
import math
from collections.abc import Mapping
from typing import Any

def _require(ok: bool, message: str) -> None:
    if not ok: raise ValueError(f"Verificación independiente fallida: {message}")

def verify_neighbor_case(data: Mapping[str, Any], result: Mapping[str, Any]) -> dict[str, Any]:
    params, nodes = data["parametros"], data["nodos"]
    ids = [node["id"] for node in nodes]
    _require(len(ids) == len(set(ids)), "V3 vecinal: identificadores duplicados")
    _require(len(ids) == params["numero_nodos"], "V3 vecinal: numero_nodos no coincide")
    idx = {node_id:i for i,node_id in enumerate(ids)}
    caps = [node["capacidad"] for node in nodes]
    coeff = [node["coeficiente"] for node in nodes]
    budget, alpha = params["presupuesto"], result["alpha"]
    if "alpha" in params:
        _require(math.isclose(float(params["alpha"]), float(alpha), rel_tol=0, abs_tol=1e-12),
                 "V3 vecinal: alpha de salida no coincide con la entrada")
    _require(isinstance(budget,int) and not isinstance(budget,bool) and budget >= 0, "V3 vecinal: presupuesto inválido")
    _require(isinstance(alpha,(int,float)) and not isinstance(alpha,bool) and math.isfinite(alpha) and alpha >= 0, "V3 vecinal: alpha inválido")
    for i in range(len(nodes)):
        _require(isinstance(caps[i],int) and not isinstance(caps[i],bool) and caps[i]>=0, f"capacidad inválida en {ids[i]}")
        _require(isinstance(coeff[i],(int,float)) and not isinstance(coeff[i],bool) and math.isfinite(coeff[i]) and coeff[i]>0, f"coeficiente inválido en {ids[i]}")
    adj=[[] for _ in nodes]; seen=set()
    for edge in data["grafo"]:
        u,v,w=edge["u"],edge["v"],edge["peso"]
        _require(u in idx and v in idx, "V3 vecinal: arista con nodo desconocido")
        _require(u!=v, "V3 vecinal: no se permiten lazos")
        key=frozenset((u,v)); _require(key not in seen, "V3 vecinal: arista duplicada"); seen.add(key)
        _require(isinstance(w,(int,float)) and not isinstance(w,bool) and math.isfinite(w) and w>0, "V3 vecinal: peso inválido")
        i,j=idx[u],idx[v]; adj[i].append((j,float(w))); adj[j].append((i,float(w)))
    def objective(x):
        y=[float(v) for v in x]
        for i,amount in enumerate(x):
            for j,w in adj[i]: y[j]+=alpha*w*amount
        return math.fsum(coeff[i]*math.log1p(y[i]) for i in range(len(nodes))),y
    for label in ("greedy","exact"):
        sol=result.get(label)
        if sol is None: continue
        x=sol["allocation"]
        _require(len(x)==len(nodes), f"V3 vecinal {label}: longitud incorrecta")
        _require(all(isinstance(v,int) and not isinstance(v,bool) and 0<=v<=caps[i] for i,v in enumerate(x)), f"V3 vecinal {label}: asignación/capacidad inválida")
        used=sum(x); _require(used<=budget, f"V3 vecinal {label}: excede presupuesto")
        _require(used==sol["budget_used"], f"V3 vecinal {label}: gasto incorrecto")
        _require(budget-used==sol["budget_remaining"], f"V3 vecinal {label}: saldo incorrecto")
        value,y=objective(x)
        _require(math.isclose(value,sol["total_utility"],rel_tol=1e-9,abs_tol=1e-9), f"V3 vecinal {label}: utilidad recalculada incorrecta")
        if label=="greedy":
            _require(len(sol["trace"])==used, "V3 vecinal: traza incompleta")
            _require(tuple(sol["effective_inputs"])==tuple(y), "V3 vecinal: entradas efectivas incorrectas")
    if result.get("exact") is not None:
        _require(result["greedy"]["total_utility"]<=result["exact"]["total_utility"]+1e-9, "V3 vecinal: voraz supera exacto")
    return {"valido":True,"restricciones":["identificadores únicos","grafo simple no dirigido","coeficientes positivos","pesos positivos","alpha no negativo","asignaciones enteras","capacidades","presupuesto","objetivo recalculado","traza"]}
