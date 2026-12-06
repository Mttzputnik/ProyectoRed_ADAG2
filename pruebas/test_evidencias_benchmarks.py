"""Pruebas de persistencia de evidencias y generadores de benchmarks."""
import csv
import json
import tempfile
import unittest
from pathlib import Path

from algoritmos.evidencias import save_execution_evidence
from algoritmos.optimizacion_interacciones_grafo import solve_g2_variant3, validate_g2_variant3
from algoritmos.optimizacion_rondas_fallas import solve_g2_variant2, validate_g2_variant2
from experimentos.benchmark_v2_v3 import build_v2_instance, build_v3_instance, run as run_benchmarks


class EvidenceTests(unittest.TestCase):
    def test_guarda_json_csv_trazas_y_verificacion(self):
        report = {
            "caso": "variante_2",
            "resultado": {
                "total_utility": 25,
                "trace": ({"ronda": 1, "presupuesto_restante": 3},
                          {"ronda": 2, "presupuesto_restante": 0}),
            },
            "verificacion": {"valido": True, "restricciones": ["presupuesto", "capacidad"]},
            "heuristica_secuencial": {
                "resultado": {"trace": ({"ronda": 1, "ganancia": 4},)},
                "verificacion": {"valido": True},
            },
        }
        with tempfile.TemporaryDirectory() as temporary:
            folder = save_execution_evidence(report, source_name="caso prueba.json",
                                             output_root=temporary)
            expected = {
                "informe.json", "resultado.json", "resultado.csv",
                "trazas.json", "trazas.csv", "verificacion.json",
                "verificacion.csv", "metadatos.json",
            }
            self.assertEqual({path.name for path in folder.iterdir()}, expected)
            saved = json.loads((folder / "informe.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["caso"], "variante_2")
            with (folder / "trazas.csv").open(encoding="utf-8-sig") as file:
                trace_rows = list(csv.DictReader(file))
            self.assertEqual(len(trace_rows), 3)
            verification = json.loads((folder / "verificacion.json").read_text(encoding="utf-8"))
            self.assertTrue(verification["principal"]["valido"])
            self.assertTrue(verification["heuristica_secuencial"]["valido"])

    def test_evidencias_no_sobrescriben_ejecuciones(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = {"caso": "variante_1", "resultado": {}, "verificacion": {}}
            first = save_execution_evidence(report, output_root=temporary)
            second = save_execution_evidence(report, output_root=temporary)
            self.assertNotEqual(first, second)

    def test_generadores_v2_v3_crean_instancias_validas_y_reproducibles(self):
        v2 = build_v2_instance(4, 2026)
        self.assertEqual(v2, build_v2_instance(4, 2026))
        validate_g2_variant2(v2)
        v3 = build_v3_instance(4, 2026)
        self.assertEqual(v3, build_v3_instance(4, 2026))
        validate_g2_variant3(v3)

    def test_v2_presupuesto_cero_y_todos_fallidos(self):
        data = build_v2_instance(4, 2026)
        data["parametros"]["presupuesto_ruido_B"] = 0
        data["fallas"]["por_ronda"] = [[node["id"] for node in data["nodos"]]
                                       for _ in range(data["parametros"]["numero_rondas"])]
        result = solve_g2_variant2(data)
        self.assertEqual(result.budget_spent, 0)
        self.assertEqual(result.total_utility, 0)
        self.assertTrue(all(not selected for selected in result.selected_by_round))

    def test_v3_presupuesto_cero_produce_asignacion_nula(self):
        data = build_v3_instance(4, 2026)
        for scenario in (data["aditivo"], data["competencia"]):
            scenario["parametros"]["presupuesto_ruido_B"] = 0
        result = solve_g2_variant3(data)
        self.assertEqual(result.additive.greedy.allocation, (0, 0, 0, 0))
        self.assertEqual(result.additive.exact.total_utility, 0)
        self.assertEqual(result.competition.exact.total_utility, 0)

    def test_instancia_sintetica_mayor_se_valida_sin_forzar_optimo(self):
        validate_g2_variant2(build_v2_instance(8, 99))
        validate_g2_variant3(build_v3_instance(8, 99))

    def test_benchmark_v2_v3_exporta_comparaciones(self):
        with tempfile.TemporaryDirectory() as temporary:
            rows = run_benchmarks(repetitions=1, seed=7, output_dir=temporary, sizes=(4,))
            output = Path(temporary) / "benchmark_v2_v3.csv"
            self.assertTrue(output.exists())
            self.assertTrue(any(row["variant"] == "V2" for row in rows))
            self.assertTrue(any(row["variant"] == "V3" for row in rows))
            self.assertTrue(any(row["algorithm"] == "sequential_greedy" for row in rows))
            self.assertTrue(any(row["algorithm"] == "marginal_greedy" for row in rows))


if __name__ == "__main__":
    unittest.main()
