import json
import unittest
from pathlib import Path

from algoritmos.reglas_sustentacion_v3 import run_v3_strategy

ROOT = Path(__file__).resolve().parents[1]
CONTROL = json.loads((ROOT / "datos/suministrados/control_competencia_dos_nodos.json").read_text(encoding="utf-8"))
FULL = json.loads((ROOT / "datos/suministrados/interacciones_grafo.json").read_text(encoding="utf-8"))


class G2V3DefenseRulesTests(unittest.TestCase):
    def test_rule1_transfers_only_one_unit_between_adjacent_nodes(self):
        result = run_v3_strategy(CONTROL, rule=1)
        for row in result.trace:
            self.assertEqual(row["unidades_transferidas"], 1)
            self.assertEqual({row["origen"], row["destino"]}, {"A", "B"})
        self.assertLessEqual(result.selected_result["budget_used"], 2)

    def test_rule2_keeps_at_most_two_candidates_and_finds_control_utility_nine(self):
        result = run_v3_strategy(CONTROL, rule=2)
        self.assertLessEqual(len(result.alternatives), 2)
        self.assertEqual(result.selected_result["allocation"], [0, 2])
        self.assertEqual(result.selected_result["total_utility"], 9)

    def test_rule3_compares_two_induced_subgraphs(self):
        result = run_v3_strategy(CONTROL, rule=3)
        self.assertEqual(len(result.alternatives), 2)
        self.assertEqual(result.selected_result["allocation"], [0, 2])
        self.assertEqual(result.selected_result["total_utility"], 9)

    def test_rules_accept_full_v3_case_and_use_competition_scenario(self):
        for rule in (1, 2, 3):
            result = run_v3_strategy(FULL, rule=rule)
            self.assertEqual(result.variant, 3)
            self.assertEqual(result.rule, rule)
            self.assertGreaterEqual(result.selected_result["budget_used"], 0)

    def test_rejects_unknown_rule_and_non_v3_case(self):
        with self.assertRaises(ValueError):
            run_v3_strategy(CONTROL, rule=4)
        with self.assertRaises(ValueError):
            run_v3_strategy({"caso": "variante_2"}, rule=1)


if __name__ == "__main__":
    unittest.main()
