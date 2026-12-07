"""Campañas de cinco tamaños para las piezas nuevas G2-V2 y G2-V3."""
from __future__ import annotations
import argparse, csv, math, random, statistics, time
from pathlib import Path
from typing import Any, Callable
from algoritmos.heuristica_competencia import solve_competition_local_search
from algoritmos.optimizacion_interacciones_grafo import _solve_exact, _solve_greedy
from algoritmos.politicas_gasto_rondas import solve_round_policy

def make_v2(n: int, seed: int) -> dict[str, Any]:
    rng=random.Random(seed); nodes=[]; capacity=3
    for i in range(n):
        a=rng.randint(8,16); b=rng.randint(3,a-1); c=rng.randint(1,b)
        nodes.append({"id":f"N{i+1:03d}","presupuesto_total_nodo":capacity,
                      "utilidad":[0,a,a+b,a+b+c],"cubre":[f"e{i}_{j}" for j in range(4)]})
    rounds=4
    return {"caso":"variante_2","parametros":{"variante":"rondas_con_fallas","numero_nodos":n,
            "numero_rondas":rounds,"cupo_participantes_por_ronda_k":max(1,n//2),
            "presupuesto_ruido_B":max(1,n*2)},
            "fallas":{"modo":"fijadas","por_ronda":[[] for _ in range(rounds)]},"nodos":nodes}

def make_v3(n: int, seed: int) -> dict[str, Any]:
    rng=random.Random(seed); nodes=[]; capacity=2
    for i in range(n):
        a=rng.randint(6,14); b=max(1,a-rng.randint(1,4))
        nodes.append({"id":f"N{i+1:03d}","presupuesto_total_nodo":capacity,"utilidad":[0,a,a+b]})
    pairs=[(i,j) for i in range(n) for j in range(i+1,n)]; rng.shuffle(pairs)
    edges=[{"u":f"N{i+1:03d}","v":f"N{j+1:03d}"} for i,j in pairs[:round(.35*len(pairs))]]
    return {"parametros":{"variante":"grafo_competencia","numero_nodos":n,
            "presupuesto_ruido_B":n,"gamma":.5},"nodos":nodes,"grafo":edges}

def measure(fn: Callable[[],Any], repetitions: int):
    samples=[]; result=None
    for _ in range(repetitions):
        start=time.perf_counter(); result=fn(); samples.append(time.perf_counter()-start)
    return result,statistics.median(samples)

def run(output_dir="resultados",repetitions=5,seed=2026,
        v2_sizes=(10,20,40,80,160),v3_sizes=(4,6,8,10,12),exact_limit=500000):
    if repetitions<1 or exact_limit<1 or len(v2_sizes)<5 or len(v3_sizes)<5:
        raise ValueError("repetitions/exact_limit positivos y al menos cinco tamaños por variante")
    rows=[]
    for n in v2_sizes:
        data=make_v2(n,seed+n)
        for policy in ("uniform","front_loaded"):
            result,seconds=measure(lambda:solve_round_policy(data,policy=policy,
                failure_probability=.2,seed=seed+n),repetitions)
            rows.append({"variant":"G2-V2","n":n,"rounds":4,"algorithm":policy,
                "utility":result.total_utility,"seconds_median":seconds,"seed":seed+n,
                "repetitions":repetitions,"exact_available":False,
                "theoretical_bound":"O(T*(N*k*tau+N)+B*log(N))"})
    for n in v3_sizes:
        scenario=make_v3(n,seed+1000+n)
        greedy,gt=measure(lambda:_solve_greedy(scenario,"competencia"),repetitions)
        local,lt=measure(lambda:solve_competition_local_search(scenario),repetitions)
        state_bound=math.prod(node["presupuesto_total_nodo"]+1 for node in scenario["nodos"])
        exact=None; et=""
        if state_bound<=exact_limit:
            exact,et=measure(lambda:_solve_exact(scenario,"competencia"),repetitions)
        exact_value=exact.total_utility if exact is not None else None
        common={"variant":"G2-V3-competencia","n":n,"edges":len(scenario["grafo"]),
                "seed":seed+1000+n,"repetitions":repetitions,"exact_available":exact is not None,
                "state_space_upper_bound":state_bound}
        rows.append({**common,"algorithm":"greedy","utility":greedy.total_utility,
            "seconds_median":gt,"ratio_to_exact":greedy.total_utility/exact_value if exact_value else ""})
        rows.append({**common,"algorithm":"transfer_local_search","utility":local.improved.total_utility,
            "seconds_median":lt,"ratio_to_exact":local.improved.total_utility/exact_value if exact_value else ""})
        if exact is not None:
            rows.append({**common,"algorithm":"exact_reference","utility":exact_value,
                "seconds_median":et,"ratio_to_exact":1.0})
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True); path=out/"benchmark_segunda_entrega_g2.csv"
    with path.open("w",newline="",encoding="utf-8-sig") as file:
        writer=csv.DictWriter(file,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader(); writer.writerows(rows)
    return rows

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("--output-dir",default="resultados")
    parser.add_argument("--repetitions",type=int,default=5); parser.add_argument("--seed",type=int,default=2026)
    args=parser.parse_args(); rows=run(args.output_dir,args.repetitions,args.seed)
    print(f"Filas generadas: {len(rows)}; CSV: {Path(args.output_dir)/'benchmark_segunda_entrega_g2.csv'}")
if __name__=="__main__": main()
