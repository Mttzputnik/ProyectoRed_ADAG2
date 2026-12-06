"""Benchmark V3 vecinal: tiempo mediano, memoria pico y calidad vs exacto."""
from __future__ import annotations
import argparse,csv,itertools,math,random,statistics,time,tracemalloc
from pathlib import Path
from algoritmos.asignacion_influencia_vecinal import build_neighbors,greedy_neighbor_allocate,local_search_neighbor_allocate,exact_neighbor_allocate,concave_tangent_upper_bound

def _instance(n,density,fraction,seed):
    rng=random.Random(seed); coeff=[rng.uniform(.5,2.5) for _ in range(n)]
    caps=[3+i%2 for i in range(n)]; pairs=list(itertools.combinations(range(n),2)); rng.shuffle(pairs)
    edges=[(u,v,rng.uniform(.1,1.0)) for u,v in pairs[:round(density*len(pairs))]]
    return coeff,build_neighbors(n,edges),caps,round(sum(caps)*fraction)

def _measure(fn,repetitions):
    times=[]; peak=0; result=None
    for _ in range(repetitions):
        tracemalloc.start(); start=time.perf_counter(); result=fn()
        times.append(time.perf_counter()-start); peak=max(peak,tracemalloc.get_traced_memory()[1]); tracemalloc.stop()
    return result,statistics.median(times),peak

def run_campaign(output_dir="resultados",repetitions=5,seed=2026,sizes=(5,8,12,16),
                 densities=(.1,.3,.6,1.),budget_fractions=(.25,.5,.75),
                 alphas=(0.,.2,.5,1.),exact_limit=100_000):
    if repetitions<1 or exact_limit<1 or any(n<1 for n in sizes): raise ValueError("repetitions, exact_limit y tamaños deben ser positivos")
    if any(not 0<=v<=1 for v in (*densities,*budget_fractions)): raise ValueError("densidad/fracción fuera de [0,1]")
    if any(not math.isfinite(a) or a<0 for a in alphas): raise ValueError("alpha debe ser finito y no negativo")
    rows=[]
    for n,d,f,a in itertools.product(sizes,densities,budget_fractions,alphas):
        s=seed+n*1009+int(d*1000)*31+int(f*100)+int(a*10000)
        coeff,graph,caps,budget=_instance(n,d,f,s)
        greedy,gt,gm=_measure(lambda:greedy_neighbor_allocate(coeff,graph,caps,budget,alpha=a),repetitions)
        local,lt,lm=_measure(lambda:local_search_neighbor_allocate(coeff,graph,caps,budget,alpha=a),repetitions)
        upper=concave_tangent_upper_bound(greedy.allocation,coeff,graph,caps,budget,alpha=a)
        states=math.prod(min(c,budget)+1 for c in caps); exact=None
        if states<=exact_limit:
            exact,et,em=_measure(lambda:exact_neighbor_allocate(coeff,graph,caps,budget,alpha=a,max_allocations=exact_limit),repetitions)
        else: et,em="",""
        common={"variant":"V3_INFLUENCIA_VECINAL","n":n,"edges":sum(map(len,graph))//2,"density":d,
                "budget_fraction":f,"budget":budget,"alpha":a,"state_space_upper_bound":states,
                "continuous_upper_bound":upper,"seed":s,"repetitions":repetitions,"exact_available":exact is not None}
        ratio=greedy.total_utility/exact.total_utility if exact and exact.total_utility else ""
        local_ratio=local.total_utility/exact.total_utility if exact and exact.total_utility else ""
        rows.append({**common,"algorithm":"lazy_greedy","utility":greedy.total_utility,"seconds_median":gt,"peak_memory_bytes":gm,"ratio_to_exact":ratio})
        rows.append({**common,"algorithm":"local_search","utility":local.total_utility,"seconds_median":lt,"peak_memory_bytes":lm,"ratio_to_exact":local_ratio})
        if exact: rows.append({**common,"algorithm":"exact_enumeration","utility":exact.total_utility,"seconds_median":et,"peak_memory_bytes":em,"ratio_to_exact":1.0})
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True); path=out/"benchmark_influencia_vecinal.csv"
    with path.open("w",newline="",encoding="utf-8-sig") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--repetitions",type=int,default=5)
    p.add_argument("--seed",type=int,default=2026); p.add_argument("--exact-limit",type=int,default=100000)
    p.add_argument("--output-dir",type=Path,default=Path("resultados")); a=p.parse_args()
    rows=run_campaign(a.output_dir,a.repetitions,a.seed,exact_limit=a.exact_limit)
    print(f"Benchmark generado: {len(rows)} filas en {a.output_dir/'benchmark_influencia_vecinal.csv'}")
if __name__=="__main__": main()
