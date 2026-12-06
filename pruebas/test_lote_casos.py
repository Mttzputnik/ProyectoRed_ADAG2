import json
import tempfile
import unittest
from pathlib import Path

from algoritmos.lote_casos import run_batch

ROOT = Path(__file__).resolve().parents[1]


class BatchExecutionTests(unittest.TestCase):
    def test_batch_continues_after_invalid_json_and_writes_audit_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "input"
            output = root / "output"
            source.mkdir()
            valid = json.loads((ROOT / "datos/administrados/costos_participacion.json").read_text(encoding="utf-8"))
            (source / "01_valid.json").write_text(json.dumps(valid), encoding="utf-8")
            (source / "02_invalid.json").write_text("{invalid", encoding="utf-8")
            report = run_batch(source, output_dir=output, save_evidence=False)
            self.assertEqual(report["total_archivos"], 2)
            self.assertEqual(report["correctos"], 1)\n            valid_row = report["casos"][0]\n            self.assertGreater(valid_row["tamano_entrada_bytes"], 0)\n            self.assertGreater(valid_row["llamadas_funcion_python"], 0)\n            self.assertGreater(valid_row["memoria_pico_bytes"], 0)
            self.assertEqual(report["errores"], 1)
            self.assertTrue((output / "resumen_lote.csv").exists())
            self.assertTrue((output / "informe_lote.json").exists())

    def test_batch_accepts_nested_files_and_deterministic_order(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "input"
            nested = source / "nested"
            nested.mkdir(parents=True)
            for name in ("b.json", "a.json"):
                (nested / name).write_text(json.dumps({"caso": "unknown"}), encoding="utf-8")
            report = run_batch(source, output_dir=root / "out", save_evidence=False)
            self.assertEqual([row["archivo"] for row in report["casos"]],
                             ["nested/a.json", "nested/b.json"])

    def test_batch_rejects_output_inside_input(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "input"
            source.mkdir()
            with self.assertRaisesRegex(ValueError, "no puede estar dentro"):
                run_batch(source, output_dir=source / "out", save_evidence=False)

    def test_batch_rejects_oversized_input(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "input"
            source.mkdir()
            (source / "large.json").write_text("{}" * 100, encoding="utf-8")
            report = run_batch(source, output_dir=root / "out",
                               max_file_bytes=10, save_evidence=False)
            self.assertEqual(report["errores"], 1)
            self.assertIn("excede el límite", report["casos"][0]["error"])


if __name__ == "__main__":
    unittest.main()
