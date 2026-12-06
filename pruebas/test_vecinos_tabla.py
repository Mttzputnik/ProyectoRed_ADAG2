import json
import unittest
from pathlib import Path

from algoritmos.ejecutor_casos import solve_case
from algoritmos.vecinos_tabla import solve_table_neighbor_case, table_value


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datos" / "sinteticos" / "vecinales"


class TableNeighborTests(unittest.TestCase):
    def _load(self, name):
        return json.loads((DATA / name).read_text(encoding="utf-8"))

    def test_table_interpolation_and_saturation(self):
        self.assertEqual(table_value([0, 4, 6], 0.5), 2)
        self.assertEqual(table_value([0, 4, 6], 8), 6)

    def test_additive_reordered_objective_is_exactly_solved_by_greedy(self):
        report = solve_table_neighbor_case(self._load("tabla_aditivo_demo.json"))
        self.assertTrue(report["verificacion"]["valido"])
        self.assertEqual(report["resultado"]["subcaso"], "aditivo")
        self.assertAlmostEqual(
            report["resultado"]["greedy"]["utility"],
            report["resultado"]["exact"]["utility"],
        )

    def test_competition_greedy_does_not_exceed_exact_reference(self):
        report = solve_table_neighbor_case(self._load("tabla_competencia_demo.json"))
        self.assertTrue(report["verificacion"]["valido"])
        greedy = report["resultado"]["greedy"]
        exact = report["resultado"]["exact"]
        self.assertLessEqual(greedy["utility"], exact["utility"] + 1e-9)

    def test_table_case_uses_unified_executor(self):
        report = solve_case(self._load("tabla_aditivo_demo.json"))
        self.assertEqual(report["caso"], "variante_3_vecinal_tabla")
        self.assertTrue(report["verificacion"]["valido"])

    def test_nonconcave_table_is_rejected(self):
        data = self._load("tabla_aditivo_demo.json")
        data["nodos"][0]["tabla"] = [0, 1, 5]
        with self.assertRaisesRegex(ValueError, "cóncavas"):
            solve_table_neighbor_case(data)


if __name__ == "__main__":
    unittest.main()
