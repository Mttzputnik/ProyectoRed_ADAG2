import unittest
from pathlib import Path

from algoritmos.optimizacion_rondas_fallas import load_g2_variant2, solve_g2_variant2, validate_g2_variant2


DATA = Path(__file__).resolve().parents[1] / "datos/suministrados/rondas_con_fallas.json"


class G2Variant2Tests(unittest.TestCase):
    def setUp(self):
        self.data = load_g2_variant2(DATA)

    def test_sample_loads_with_three_rounds(self):
        self.assertEqual(self.data["parametros"]["numero_rondas"], 3)
        self.assertEqual(len(self.data["nodos"]), 10)

    def test_solution_respects_total_budget_and_node_capacities(self):
        result = solve_g2_variant2(self.data)
        self.assertLessEqual(result.budget_spent, result.total_budget)
        self.assertEqual(result.budget_spent + result.budget_remaining, result.total_budget)
        for node, amount in zip(self.data["nodos"], result.cumulative_allocation):
            self.assertLessEqual(amount, node["presupuesto_total_nodo"])
            self.assertGreaterEqual(amount, 0)

    def test_each_round_respects_failures_and_participant_limit(self):
        result = solve_g2_variant2(self.data)
        k = self.data["parametros"]["cupo_participantes_por_ronda_k"]
        for round_index, selected in enumerate(result.selected_by_round):
            failed = set(self.data["fallas"]["por_ronda"][round_index])
            self.assertLessEqual(len(selected), k)
            self.assertTrue(set(selected).isdisjoint(failed))

    def test_trace_budget_is_cumulative_and_monotonic(self):
        result = solve_g2_variant2(self.data)
        previous = 0
        for row in result.trace:
            self.assertGreaterEqual(row["presupuesto_consumido_acumulado"], previous)
            self.assertEqual(
                row["presupuesto_consumido_acumulado"] + row["presupuesto_restante"],
                result.total_budget,
            )
            previous = row["presupuesto_consumido_acumulado"]

    def test_exact_search_respects_transition_limit(self):
        with self.assertRaisesRegex(ValueError, "max_transitions"):
            solve_g2_variant2(self.data, max_transitions=1)

    def test_result_is_reproducible(self):
        self.assertEqual(solve_g2_variant2(self.data), solve_g2_variant2(self.data))

    def test_rejects_invalid_utility_table_length(self):
        invalid = {**self.data, "nodos": [dict(node) for node in self.data["nodos"]]}
        invalid["nodos"][0]["utilidad"] = [0]
        with self.assertRaisesRegex(ValueError, "capacidad"):
            validate_g2_variant2(invalid)

    def test_rejects_nonconcave_utility_table(self):
        invalid = {**self.data, "nodos": [dict(node) for node in self.data["nodos"]]}
        invalid["nodos"][4]["utilidad"] = [0, 10, 15, 30]
        with self.assertRaisesRegex(ValueError, "discretamente cóncava"):
            validate_g2_variant2(invalid)

    def test_rejects_unknown_failed_node(self):
        invalid = {**self.data, "fallas": {"modo": "fijadas", "por_ronda": [list(row) for row in self.data["fallas"]["por_ronda"]]}}
        invalid["fallas"]["por_ronda"][0].append("N99")
        with self.assertRaisesRegex(ValueError, "desconocidos"):
            validate_g2_variant2(invalid)


if __name__ == "__main__":
    unittest.main()
