import json
import unittest
from pathlib import Path
from src.g3_variant3 import load_g3_variant3, solve_g3_variant3, validate_g3_variant3

DATA = Path("data/segundaEntrega/g3/variante_3.json")

class G3Variant3Tests(unittest.TestCase):
    def setUp(self):
        self.data = load_g3_variant3(DATA)

    def test_baseline_uses_critical_path(self):
        self.assertEqual(solve_g3_variant3(self.data).baseline_duration, 69)

    def test_greedy_respects_budget(self):
        result = solve_g3_variant3(self.data)
        self.assertEqual(result.greedy.accelerated_stages, ("E01", "E03", "E10"))
        self.assertEqual(result.greedy.project_duration, 52)
        self.assertEqual(result.greedy.budget_used, 15)
        self.assertLessEqual(result.greedy.budget_used, result.budget)

    def test_exact_finds_optimum(self):
        result = solve_g3_variant3(self.data)
        self.assertEqual(result.exact.accelerated_stages, ("E01", "E02", "E07", "E10"))
        self.assertEqual(result.exact.acceleration_cost, 19)
        self.assertEqual(result.exact.project_duration, 48)
        self.assertEqual(result.exact.duration_reduction, 21)
        self.assertFalse(result.greedy_is_optimal)

    def test_exact_branch_durations(self):
        self.assertEqual(solve_g3_variant3(self.data).exact.branch_durations,
                         (("Rama 1", 48), ("Rama 2", 48), ("Rama 3", 36)))

    def test_rejects_cross_branch_shared_intermediate(self):
        invalid = json.loads(json.dumps(self.data))
        invalid["flujo"].append({"origen": "E03", "destino": "E06"})
        with self.assertRaisesRegex(ValueError, "cruces"):
            validate_g3_variant3(invalid)

    def test_rejects_invalid_reduction(self):
        invalid = json.loads(json.dumps(self.data))
        invalid["etapas"][0]["reduccion_tiempo_si_acelera"] = 10
        with self.assertRaisesRegex(ValueError, "menor que su duración"):
            validate_g3_variant3(invalid)

    def test_rejects_cycle(self):
        invalid = json.loads(json.dumps(self.data))
        invalid["flujo"].append({"origen": "E04", "destino": "E02"})
        with self.assertRaisesRegex(ValueError, "ciclo"):
            solve_g3_variant3(invalid)

if __name__ == "__main__":
    unittest.main()
