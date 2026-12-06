import json
import unittest
from pathlib import Path

from algoritmos.cobertura_con_costos import solve_g2_variant1
from algoritmos.variantes_cobertura_costos import (
    budgeted_coverage_algorithm_a,
    budgeted_coverage_algorithm_b,
)


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "datos" / "suministrados" / "costos_participacion.json"


class BudgetedCoverageVariantsTests(unittest.TestCase):
    def setUp(self):
        with CASE.open(encoding="utf-8") as file:
            self.data = json.load(file)
        self.sets = {node["id"]: set(node["cubre"]) for node in self.data["nodos"]}
        self.costs = {node["id"]: node["costo_participacion"] for node in self.data["nodos"]}
        self.budget = self.data["parametros"]["presupuesto_participacion_W"]

    def test_algorithm_a_and_b_respect_budget(self):
        for algorithm in (budgeted_coverage_algorithm_a, budgeted_coverage_algorithm_b):
            result = algorithm(self.sets, self.costs, self.budget)
            with self.subTest(algorithm=algorithm.__name__):
                self.assertLessEqual(sum(self.costs[node] for node in result.selected), self.budget)
                self.assertEqual(len(set(result.selected)), len(result.selected))
                self.assertEqual(result.utility, len(set().union(*(self.sets[node] for node in result.selected))))

    def test_algorithm_a_protects_against_expensive_best_singleton(self):
        sets = {
            "cheap": {"a", "b"},
            "expensive": set("abcdefghij"),
        }
        costs = {"cheap": 1, "expensive": 10}
        result = budgeted_coverage_algorithm_a(sets, costs, 10)
        self.assertEqual(result.selected, ("expensive",))
        self.assertEqual(result.utility, 10)

    def test_b_is_not_worse_than_a_on_reference_case(self):
        a = budgeted_coverage_algorithm_a(self.sets, self.costs, self.budget)
        b = budgeted_coverage_algorithm_b(self.sets, self.costs, self.budget)
        self.assertGreaterEqual(b.utility, a.utility)

    def test_algorithm_b_protects_against_excessive_enumeration(self):
        sets = {f"N{i}": {i} for i in range(30)}
        costs = {node: 1 for node in sets}
        with self.assertRaisesRegex(ValueError, "semillas de tamaño 3"):
            budgeted_coverage_algorithm_b(sets, costs, 20, max_seed_combinations=10)

    def test_unified_solver_reports_a_b_and_exact_reference(self):
        result = solve_g2_variant1(self.data)
        self.assertGreaterEqual(result.algorithm_a_coverage, result.coverage)
        self.assertGreaterEqual(result.algorithm_b_coverage, result.algorithm_a_coverage)
        self.assertGreaterEqual(result.exact_coverage, result.algorithm_b_coverage)


if __name__ == "__main__":
    unittest.main()
