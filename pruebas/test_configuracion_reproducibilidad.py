"""Pruebas para configuración central, evidencia y campaña de complejidad."""
import csv
import json
import tempfile
import unittest
from pathlib import Path

from algoritmos.configuracion_modelo import get_default_config, merge_model_config
from algoritmos.evidencias import save_execution_evidence
from experimentos.benchmark_complejidad_v2_v3 import make_v2, make_v3, run_campaign


class ModelConfigTests(unittest.TestCase):
    def test_configuracion_es_copia_y_admite_sobreescrituras(self):
        config = merge_model_config({"v3": {"gamma": 0.8}})
        self.assertEqual(config["v3"]["gamma"], 0.8)
        self.assertEqual(get_default_config()["v3"]["gamma"], 0.5)

    def test_rechaza_claves_desconocidas_y_limites_invalidos(self):
        with self.assertRaises(ValueError):
            merge_model_config({"v2": {"max_state": 10}})
        with self.assertRaises(ValueError):
            merge_model_config({"v1": {"exact_max_nodes": 0}})


class ReproducibilityTests(unittest.TestCase):
    def test_preserva_entrada_parametros_y_resumen_global(self):
        source = {"caso": "variante_1", "parametros": {"presupuesto": 10}}
        report = {"caso": "variante_1", "resultado": {"total_utility": 7},
                  "verificacion": {"valido": True}}
        with tempfile.TemporaryDirectory() as temporary:
            folder = save_execution_evidence(
                report, source_name="caso.json", output_root=temporary,
                input_data=source, execution_parameters={"exact_max_nodes": 12},
                elapsed_seconds=0.012, algorithm="v1_reference",
                model_config={"version": "test"},
            )
            self.assertEqual(json.loads((folder / "entrada.json").read_text())["caso"], "variante_1")
            metadata = json.loads((folder / "metadatos.json").read_text())
            self.assertEqual(metadata["parametros_ejecucion"]["exact_max_nodes"], 12)
            self.assertEqual(metadata["algoritmo"], "v1_reference")
            self.assertIn("python_version", metadata)
            with (Path(temporary) / "resumen.csv").open(encoding="utf-8-sig") as file:
                self.assertEqual(len(list(csv.DictReader(file))), 1)

    def test_campaign_varia_rondas_fallas_densidad_y_presupuesto(self):
        self.assertEqual(make_v2(4, 2, 0.25, 10), make_v2(4, 2, 0.25, 10))
        self.assertEqual(make_v3(4, 0.5, 0.5, 10, "aditivo"),
                         make_v3(4, 0.5, 0.5, 10, "aditivo"))
        with tempfile.TemporaryDirectory() as temporary:
            rows = run_campaign(
                output_dir=temporary, repetitions=1, v2_sizes=(4,),
                v2_rounds=(2,), failure_rates=(0.0, 0.5), v3_sizes=(4,),
                densities=(0.25, 1.0), budget_fractions=(0.25, 0.75),
                exact_limit=5000,
            )
            self.assertTrue((Path(temporary) / "benchmark_complejidad_v2_v3.csv").exists())
            self.assertTrue(any(row["variant"] == "V2" and row["failure_rate"] == 0.5 for row in rows))
            self.assertTrue(any(row["variant"] == "V3" and row["density"] == 1.0 for row in rows))


if __name__ == "__main__":
    unittest.main()
