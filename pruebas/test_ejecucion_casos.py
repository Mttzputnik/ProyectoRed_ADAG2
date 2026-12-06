import copy
import json
import unittest
from pathlib import Path

from algoritmos.ejecutor_casos import solve_case


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datos" / "administrados"


class G2RunnerTests(unittest.TestCase):
    def load(self, variant):
        with (DATA / {1: "costos_participacion.json", 2: "rondas_con_fallas.json", 3: "interacciones_grafo.json"}[variant]).open(encoding="utf-8") as file:
            return json.load(file)

    def test_dispatches_and_verifies_variant_1(self):
        report = solve_case(self.load(1))
        self.assertEqual(report["caso"], "variante_1")
        self.assertTrue(report["verificacion"]["valido"])
        self.assertIn("presupuesto total", report["verificacion"]["restricciones"])

    def test_dispatches_and_verifies_variant_2(self):
        report = solve_case(self.load(2))
        self.assertEqual(report["caso"], "variante_2")
        self.assertTrue(report["verificacion"]["valido"])
        self.assertTrue(report["heuristica_secuencial"]["verificacion"]["valido"])
        self.assertLessEqual(
            report["heuristica_secuencial"]["resultado"]["total_utility"],
            report["resultado"]["total_utility"],
        )

    def test_dispatches_and_verifies_variant_3(self):
        report = solve_case(self.load(3))
        self.assertEqual(report["caso"], "variante_3")
        self.assertTrue(report["verificacion"]["valido"])

    def test_accepts_valid_variant_1_with_different_node_count(self):
        data = self.load(1)
        extra = copy.deepcopy(data["nodos"][0])
        extra["id"] = "NUEVO"
        data["nodos"].append(extra)
        data["parametros"]["numero_nodos"] += 1
        report = solve_case(data, exact_max_nodes=0)
        self.assertTrue(report["verificacion"]["valido"])

    def test_rejects_unknown_case(self):
        with self.assertRaisesRegex(ValueError, "No se reconoce"):
            solve_case({"caso": "otra_variante"})

    def test_verification_report_respects_v1_budget(self):
        data = self.load(1)
        # El solver se ejecuta sobre datos válidos; el verificador también se
        # prueba directamente en la suite específica de cada variante.
        report = solve_case(data)
        self.assertLessEqual(
            report["resultado"]["selected_cost"],
            data["parametros"]["presupuesto_participacion_W"],
        )


if __name__ == "__main__":
    unittest.main()
