import unittest

from algoritmos.asignacion_influencia_vecinal import build_neighbors, exact_neighbor_allocate
from algoritmos.cotas_continuas_vecinales import frank_wolfe_neighbor_relaxation
from algoritmos.simulacion_vecinal_multirronda import simulate_neighbor_rounds
from experimentos.generar_datos_vecinales import make_instance
from algoritmos.ejecutor_casos import solve_case
from pathlib import Path
import json


class AdvancedNeighborTests(unittest.TestCase):
    def test_frank_wolfe_bound_dominates_integer_optimum(self):
        graph = build_neighbors(4, [(0, 1, .5), (1, 2, .8), (2, 3, .4)])
        coefficients, capacities, budget, alpha = [1.2, 2.0, 1.5, .9], [3, 3, 3, 3], 5, .4
        exact = exact_neighbor_allocate(coefficients, graph, capacities, budget, alpha=alpha)
        result = frank_wolfe_neighbor_relaxation(coefficients, graph, capacities, budget, alpha=alpha)
        self.assertGreaterEqual(result["upper_bound"] + 1e-8, exact.total_utility)
        self.assertLessEqual(sum(result["allocation_continua"]), budget + 1e-7)

    def test_frank_wolfe_rejects_infeasible_start(self):
        graph = build_neighbors(2, [(0, 1, 1.0)])
        with self.assertRaisesRegex(ValueError, "presupuesto"):
            frank_wolfe_neighbor_relaxation([1, 1], graph, [2, 2], 2, initial=[2, 2])

    def test_multiround_is_reproducible_and_respects_capacities(self):
        nodes = [{"id": "a", "coeficiente": 1.2, "capacidad": 3},
                 {"id": "b", "coeficiente": 1.0, "capacidad": 2},
                 {"id": "c", "coeficiente": 1.5, "capacidad": 3}]
        edges = [{"u": "a", "v": "b", "peso": .5}, {"u": "b", "v": "c", "peso": .8}]
        a = simulate_neighbor_rounds(nodes, edges, rounds=4, budget_per_round=2,
                                     failure_probability=.2, seed=77)
        b = simulate_neighbor_rounds(nodes, edges, rounds=4, budget_per_round=2,
                                     failure_probability=.2, seed=77)
        self.assertEqual(a, b)
        self.assertLessEqual(a["cumulative_allocation"]["a"], 3)
        self.assertLessEqual(a["cumulative_allocation"]["b"], 2)
        self.assertLessEqual(a["cumulative_allocation"]["c"], 3)

    def test_multiround_contract_runs_through_unified_executor(self):
        root = Path(__file__).resolve().parents[1]
        data = json.loads((root / "datos/sinteticos/vecinales/multirronda_demo.json").read_text(encoding="utf-8"))
        report = solve_case(data)
        self.assertEqual(report["caso"], "variante_3_vecinal_multirronda")
        self.assertTrue(report["verificacion"]["valido"])
        self.assertEqual(len(report["resultado"]["rounds"]), data["parametros"]["rondas"])

    def test_tangent_bound_rejects_unknown_utility_derivative(self):
        graph = build_neighbors(2, [(0, 1, 0.5)])
        from algoritmos.asignacion_influencia_vecinal import concave_tangent_upper_bound
        with self.assertRaisesRegex(ValueError, "g_prime"):
            concave_tangent_upper_bound([1, 0], [1, 1], graph, [2, 2], 2,
                                        g=lambda value: value ** 0.5)

    def test_dataset_generator_is_deterministic_and_valid(self):
        a = make_instance(12, .2, 123)
        b = make_instance(12, .2, 123)
        self.assertEqual(a, b)
        self.assertEqual(a["caso"], "variante_3_vecinal")
        self.assertEqual(len(a["nodos"]), 12)
        self.assertGreaterEqual(len(a["grafo"]), 11)


if __name__ == "__main__":
    unittest.main()
