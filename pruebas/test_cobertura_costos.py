import json
import unittest
from pathlib import Path

from algoritmos.cobertura_con_costos import load_g2_variant1, solve_g2_variant1, validate_g2_variant1


DATA_PATH = Path(__file__).parents[1] / "datos" / "administrados" / "costos_participacion.json"


class G2Variant1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_g2_variant1(DATA_PATH)

    def test_sample_loads_and_has_ten_nodes(self):
        self.assertEqual(len(self.data["nodos"]), 10)
        self.assertEqual(self.data["parametros"]["presupuesto_participacion_W"], 12)

    def test_greedy_respects_budget_and_reports_coverage(self):
        result = solve_g2_variant1(self.data)
        self.assertEqual(result.selected, ("N01", "N08", "N05", "N02"))
        self.assertEqual(result.selected_cost, 12)
        self.assertEqual(result.remaining_budget, 0)
        self.assertEqual(result.coverage, 12)
        self.assertEqual(len(result.covered_elements), 12)
        self.assertEqual(sum(result.marginal_gains), result.coverage)

    def test_greedy_trace_has_consistent_running_budget(self):
        result = solve_g2_variant1(self.data)
        self.assertEqual([row["presupuesto_consumido"] for row in result.greedy_trace], [2, 4, 9, 12])
        self.assertEqual([row["presupuesto_restante"] for row in result.greedy_trace], [10, 8, 3, 0])
        self.assertEqual([row["cobertura_acumulada"] for row in result.greedy_trace], [3, 6, 10, 12])

    def test_exact_reference_is_not_worse_than_greedy(self):
        result = solve_g2_variant1(self.data)
        self.assertEqual(result.exact_coverage, 12)
        self.assertGreaterEqual(result.exact_coverage, result.coverage)
        self.assertLessEqual(result.exact_cost, result.budget)

    def test_accepts_node_count_different_from_sample(self):
        data = json.loads(json.dumps(self.data))
        for index in range(10):
            node = dict(data["nodos"][index % len(self.data["nodos"])])
            node["id"] = f"EXTRA{index}"
            data["nodos"].append(node)
        data["parametros"]["numero_nodos"] = len(data["nodos"])
        result = solve_g2_variant1(data, exact_max_nodes=5)
        self.assertEqual(len(result.selected) <= len(data["nodos"]), True)
        self.assertIsNone(result.exact_coverage)

    def test_can_skip_exact_reference_for_large_instances(self):
        result = solve_g2_variant1(self.data, exact_max_nodes=0)
        self.assertIsNone(result.exact_selected)
        self.assertIsNone(result.exact_cost)
        self.assertIsNone(result.exact_coverage)
        self.assertEqual(result.coverage, 12)

    def test_rejects_duplicate_node_ids(self):
        malformed = json.loads(json.dumps(self.data))
        malformed["nodos"][1]["id"] = malformed["nodos"][0]["id"]
        with self.assertRaisesRegex(ValueError, "duplicado"):
            validate_g2_variant1(malformed)

    def test_rejects_nonpositive_participation_cost(self):
        malformed = json.loads(json.dumps(self.data))
        malformed["nodos"][0]["costo_participacion"] = 0
        with self.assertRaisesRegex(ValueError, "entero positivo"):
            validate_g2_variant1(malformed)

    def test_rejects_declared_node_count_mismatch(self):
        malformed = json.loads(json.dumps(self.data))
        malformed["parametros"]["numero_nodos"] = 9
        with self.assertRaisesRegex(ValueError, "numero_nodos"):
            validate_g2_variant1(malformed)


if __name__ == "__main__":
    unittest.main()
