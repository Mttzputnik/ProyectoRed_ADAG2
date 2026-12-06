import copy,json,unittest,random
from pathlib import Path
from algoritmos.ejecutor_casos import solve_case
from algoritmos.asignacion_influencia_vecinal import build_neighbors,greedy_neighbor_allocate,exact_neighbor_allocate,concave_tangent_upper_bound,local_search_neighbor_allocate
ROOT=Path(__file__).resolve().parents[1]; CASE=ROOT/"datos"/"administrados"/"influencia_vecinal.json"
class NeighborIntegrationTests(unittest.TestCase):
    def setUp(self): self.data=json.loads(CASE.read_text(encoding="utf-8"))
    def test_case_runs_and_verifies(self):
        r=solve_case(self.data); self.assertEqual(r["caso"],"variante_3_vecinal")
        self.assertTrue(r["verificacion"]["valido"]); self.assertIsNotNone(r["resultado"]["exact"])
        self.assertLessEqual(r["resultado"]["greedy"]["total_utility"],r["resultado"]["exact"]["total_utility"]+1e-9)
        self.assertGreaterEqual(r["resultado"]["local_search"]["total_utility"],
                                r["resultado"]["greedy"]["total_utility"]-1e-9)
        self.assertGreaterEqual(r["resultado"]["continuous_upper_bound"],
                                r["resultado"]["exact"]["total_utility"]-1e-9)
    def test_reproducible(self):
        a,b=solve_case(self.data),solve_case(self.data)
        self.assertEqual(a["resultado"]["greedy"]["allocation"],b["resultado"]["greedy"]["allocation"])
    def test_exact_limit_fallback(self):
        r=solve_case(self.data,neighbor_max_allocations=1)
        self.assertIsNone(r["resultado"]["exact"]); self.assertTrue(r["verificacion"]["valido"])
    def test_unknown_node_rejected(self):
        d=copy.deepcopy(self.data); d["grafo"][0]["v"]="UNKNOWN"
        with self.assertRaisesRegex(ValueError,"nodo inexistente"): solve_case(d)
    def test_zero_influence(self):
        g=build_neighbors(3,[(0,1,.5),(1,2,.7)])
        a=greedy_neighbor_allocate([1.,2.,1.5],g,[2,2,2],3,alpha=0)
        b=exact_neighbor_allocate([1.,2.,1.5],g,[2,2,2],3,alpha=0)
        self.assertAlmostEqual(a.total_utility,b.total_utility)
        local = local_search_neighbor_allocate([1.,2.,1.5],g,[2,2,2],3,alpha=0)
        self.assertGreaterEqual(local.total_utility,a.total_utility-1e-9)
        self.assertGreaterEqual(concave_tangent_upper_bound(a.allocation,[1.,2.,1.5],g,[2,2,2],3,alpha=0),
                                b.total_utility-1e-9)
    def test_random_small_instances_greedy_never_exceeds_exact(self):
        rng = random.Random(714)
        for _ in range(100):
            n = rng.randint(2, 6)
            edges = [(i, j, rng.uniform(0.1, 1.0))
                     for i in range(n) for j in range(i + 1, n)
                     if rng.random() < 0.4]
            graph = build_neighbors(n, edges)
            coeff = [rng.uniform(0.2, 2.0) for _ in range(n)]
            caps = [rng.randint(1, 3) for _ in range(n)]
            budget = rng.randint(0, sum(caps))
            alpha = rng.uniform(0, 0.8)
            greedy = greedy_neighbor_allocate(coeff, graph, caps, budget, alpha=alpha)
            local = local_search_neighbor_allocate(coeff, graph, caps, budget, alpha=alpha)
            exact = exact_neighbor_allocate(coeff, graph, caps, budget, alpha=alpha)
            upper = concave_tangent_upper_bound(greedy.allocation, coeff, graph, caps,
                                                budget, alpha=alpha)
            self.assertLessEqual(greedy.total_utility, exact.total_utility + 1e-9)
            self.assertGreaterEqual(local.total_utility, greedy.total_utility - 1e-9)
            self.assertGreaterEqual(upper, exact.total_utility - 1e-9)
            from algoritmos.cotas_continuas_vecinales import frank_wolfe_neighbor_relaxation
            relaxation = frank_wolfe_neighbor_relaxation(
                coeff, graph, caps, budget, alpha=alpha, initial=greedy.allocation, max_iterations=30
            )
            self.assertGreaterEqual(relaxation["upper_bound"], exact.total_utility - 1e-8)

    def test_negative_alpha_rejected(self):
        d=copy.deepcopy(self.data); d["parametros"]["alpha"]=-.1
        with self.assertRaisesRegex(ValueError,"alpha"): solve_case(d)
if __name__=="__main__": unittest.main()
