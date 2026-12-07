import json
import unittest
from pathlib import Path

from algoritmos.reglas_sustentacion import run_strategy

ROOT = Path(__file__).resolve().parents[1]
V2 = json.loads((ROOT / "datos/suministrados/rondas_con_fallas.json").read_text(encoding="utf-8"))
V3_CONTROL = json.loads((ROOT / "datos/suministrados/control_competencia_dos_nodos.json").read_text(encoding="utf-8"))


class G2DefenseRulesTests(unittest.TestCase):
    def test_v2_rule1_local_exchange_respects_budget_and_capacities(self):
        result = run_strategy(V2, variant=2, rule=1, failure_probability=0.2, seed=2026)
        payload = result.selected_result
        self.assertLessEqual(payload["budget_spent"], V2["parametros"]["presupuesto_ruido_B"])
        self.assertEqual(payload["budget_spent"] + payload["budget_remaining"],
                         V2["parametros"]["presupuesto_ruido_B"])
        for node, amount in zip(V2["nodos"], payload["cumulative_allocation"]):
            self.assertLessEqual(amount, node["presupuesto_total_nodo"])

    def test_v2_rule2_compares_both_policies_with_same_seed(self):
        result = run_strategy(V2, variant=2, rule=2, failure_probability=0.2, seed=2026)
        self.assertEqual(len(result.alternatives), 2)
        utilities = [item["total_utility"] for item in result.alternatives]
        self.assertEqual(result.selected_result["total_utility"], max(utilities))
        self.assertEqual(result.alternatives[0]["seed"], result.alternatives[1]["seed"])

    def test_v2_rule3_returns_one_of_two_halves_with_half_budget(self):
        result = run_strategy(V2, variant=2, rule=3, failure_probability=0.2, seed=2026)
        self.assertEqual(len(result.alternatives), 2)
        half_budget = V2["parametros"]["presupuesto_ruido_B"] // 2
        self.assertLessEqual(result.selected_result["budget_spent"], half_budget)
        self.assertEqual(result.selected_result["total_utility"],
                         max(item["total_utility"] for item in result.alternatives))

    def test_v3_rule1_only_transfers_one_unit_over_an_edge(self):
        result = run_strategy(V3_CONTROL, variant=3, rule=1)
        for row in result.trace:
            self.assertEqual(row["unidades_transferidas"], 1)
            self.assertIn(row["origen"], {"A", "B"})
            self.assertIn(row["destino"], {"A", "B"})
        self.assertLessEqual(result.selected_result["budget_used"], 2)

    def test_v3_rule2_keeps_two_candidates_and_reaches_control_optimum(self):
        result = run_strategy(V3_CONTROL, variant=3, rule=2)
        self.assertLessEqual(len(result.alternatives), 2)
        self.assertEqual(result.selected_result["allocation"], [0, 2])
        self.assertEqual(result.selected_result["total_utility"], 9)

    def test_v3_rule3_compares_two_induced_subgraphs(self):
        result = run_strategy(V3_CONTROL, variant=3, rule=3)
        self.assertEqual(len(result.alternatives), 2)
        self.assertEqual(result.selected_result["allocation"], [0, 2])
        self.assertEqual(result.selected_result["total_utility"], 9)

    def test_rejects_unsupported_variant_or_rule(self):
        with self.assertRaises(ValueError):
            run_strategy(V2, variant=1, rule=1)
        with self.assertRaises(ValueError):
            run_strategy(V2, variant=2, rule=4)


if __name__ == "__main__":
    unittest.main()
