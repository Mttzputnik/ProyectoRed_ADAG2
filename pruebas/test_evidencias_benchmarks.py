"""Pruebas de persistencia de evidencias y generadores de benchmarks."""
import csv
import json
import tempfile
import unittest
from pathlib import Path

from algoritmos.evidencias import save_execution_evidence
from algoritmos.optimizacion_interacciones_grafo import validate_g2_variant3
from algoritmos.optimizacion_rondas_fallas import validate_g2_variant2
from experimentos.benchmark_v2_v3 import build_v2_instance, build_v3_instance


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


if __name__ == "__main__":
    unittest.main()
