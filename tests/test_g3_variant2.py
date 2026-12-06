import json
import unittest
from pathlib import Path

from src.g3_variant2 import load_g3_variant2, solve_g3_variant2, validate_g3_variant2


DATA = Path("data/segundaEntrega/g3/variante_2.json")


class G3Variant2Tests(unittest.TestCase):
    def setUp(self):
        self.data = load_g3_variant2(DATA)

    def test_greedy_covers_all_six_risks(self):
        result = solve_g3_variant2(self.data)
        self.assertEqual(set(result.greedy.covered_risks), {f"R{i}" for i in range(1, 7)})

    def test_greedy_audit_cost_exceeds_exact_minimum(self):
        result = solve_g3_variant2(self.data)
        self.assertEqual(result.greedy.audit_cost, 10)
        self.assertEqual(result.exact.audit_cost, 7)
        self.assertFalse(result.greedy_audit_is_minimum)

    def test_knapsack_uses_remaining_budget_and_respects_total(self):
        result = solve_g3_variant2(self.data)
        self.assertEqual(result.greedy.acceleration_cost, 20)
        self.assertEqual(result.greedy.total_budget_used, 30)
        self.assertLessEqual(result.greedy.total_budget_used, result.budget)

    def test_exact_plan_has_expected_reduction(self):
        result = solve_g3_variant2(self.data)
        self.assertEqual(result.exact.time_reduction, 31)
        self.assertEqual(result.exact.acceleration_cost, 23)
        self.assertEqual(result.exact.budget_remaining, 0)

    def test_flow_must_be_a_chain(self):
        invalid = json.loads(json.dumps(self.data))
        invalid["flujo"][0]["destino"] = "E03"
        with self.assertRaisesRegex(ValueError, "cadena"):
            validate_g3_variant2(invalid)

    def test_uncoverable_risk_is_rejected(self):
        invalid = json.loads(json.dumps(self.data))
        invalid["etapas"] = [dict(s, riesgos_cubiertos_auditoria_completa=[]) for s in invalid["etapas"]]
        with self.assertRaisesRegex(ValueError, "ninguna auditoría"):
            validate_g3_variant2(invalid)


if __name__ == "__main__":
    unittest.main()
