import csv
import json
import tempfile
import unittest
import zipfile
from io import BytesIO
from pathlib import Path

from algoritmos.evidencias import _portable_path, save_execution_evidence
from algoritmos.ejecutor_casos import solve_case
from algoritmos.politicas_gasto_rondas import solve_round_policy
from algoritmos.verificacion_independiente import verify_round_policy_result
from experimentos.generar_evidencias_controles import generate_control_evidence


ROOT = Path(__file__).resolve().parents[1]


class G2ControlEvidenceTests(unittest.TestCase):
    def test_official_competition_fixture_runs_through_main_executor(self):
        path = ROOT / "datos" / "suministrados" / "control_competencia_dos_nodos.json"
        data = json.loads(path.read_text(encoding="utf-8"))

        report = solve_case(data)

        self.assertTrue(report["verificacion"]["valido"])
        self.assertEqual(report["resultado"]["greedy"]["allocation"], (2, 0))
        self.assertEqual(report["resultado"]["exact"]["allocation"], (0, 2))
        self.assertEqual(report["resultado"]["local_search"]["improved"]["allocation"], (0, 2))
        self.assertEqual(len(report["resultado"]["local_search"]["transfers"]), 1)

    def test_uniform_policy_separates_unprogrammed_remainder(self):
        path = ROOT / "datos" / "suministrados" / "rondas_con_fallas.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["parametros"]["presupuesto_ruido_B"] = 16
        result = solve_round_policy(
            data, policy="uniform", failure_probability=1.0, seed=2026
        )
        recorded_input = json.loads(json.dumps(data))
        recorded_input["fallas"]["por_ronda"] = [
            row["fallidos"] for row in result.trace
        ]

        verification = verify_round_policy_result(recorded_input, result)

        self.assertTrue(verification["valido"])
        self.assertEqual(result.scheduled_budgets, (5, 5, 5))
        self.assertEqual(result.unprogrammed_budget, 1)
        self.assertEqual(result.budget_remaining, 16)
        self.assertEqual(
            result.unprogrammed_budget + result.trace[-1]["remanente_trasladado"],
            result.budget_remaining,
        )

    def test_evidence_generator_writes_verified_control_packages(self):
        with tempfile.TemporaryDirectory() as temporary:
            folders = generate_control_evidence(temporary)

            self.assertEqual(len(folders), 5)
            for folder in folders:
                report = json.loads((folder / "informe.json").read_text(encoding="utf-8"))
                self.assertTrue(report["verificacion"]["valido"])
                self.assertTrue((folder / "entrada.json").is_file())
                self.assertTrue((folder / "trazas.csv").is_file())
                self.assertTrue((folder / "metadatos.json").is_file())

    def test_evidence_archive_contains_case_files(self):
        from interfaz.aplicacion import _archive_evidence

        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / "informe.json").write_text("{}", encoding="utf-8")
            (folder / "trazas.csv").write_text("seccion,indice\n", encoding="utf-8")

            with zipfile.ZipFile(BytesIO(_archive_evidence(folder))) as archive:
                self.assertEqual(
                    set(archive.namelist()),
                    {"informe.json", "trazas.csv"},
                )

    def test_summary_separates_competition_utilities_and_normalizes_paths(self):
        fixture_path = ROOT / "datos" / "suministrados" / "control_competencia_dos_nodos.json"
        input_data = json.loads(fixture_path.read_text(encoding="utf-8"))
        report = solve_case(input_data)

        with tempfile.TemporaryDirectory(dir=ROOT) as temporary:
            output_dir = Path(temporary) / "controles_g2"
            output_dir.mkdir()
            legacy_folder = output_dir / "expediente_anterior"
            legacy_folder.mkdir()
            (legacy_folder / "informe.json").write_text(
                json.dumps(report),
                encoding="utf-8",
            )
            summary_path = output_dir / "resumen.csv"
            legacy_fields = [
                "id_ejecucion", "fecha_utc", "caso", "algoritmo", "archivo_entrada",
                "duracion_segundos", "valido", "utilidad_total", "directorio_evidencias",
            ]
            with summary_path.open("w", newline="", encoding="utf-8-sig") as file:
                writer = csv.DictWriter(file, fieldnames=legacy_fields)
                writer.writeheader()
                writer.writerow({
                    "id_ejecucion": "legacy",
                    "caso": "caso_anterior",
                    "archivo_entrada": str(fixture_path),
                    "directorio_evidencias": str(legacy_folder),
                    "utilidad_total": "7",
                })

            folder = save_execution_evidence(
                report,
                source_name=str(fixture_path),
                output_root=output_dir,
                input_data=input_data,
            )

            with summary_path.open("r", newline="", encoding="utf-8-sig") as file:
                reader = csv.DictReader(file)
                rows = list(reader)
                fields = reader.fieldnames or []

        current = next(row for row in rows if row["caso"] == "control_g2_v3_competencia")
        previous = next(row for row in rows if row["id_ejecucion"] == "legacy")
        self.assertIn("utilidad_voraz", fields)
        self.assertIn("utilidad_mejorada", fields)
        self.assertIn("utilidad_exacta", fields)
        self.assertIn("fuente_utilidad_total", fields)
        self.assertEqual(float(current["utilidad_total"]), 9.0)
        self.assertEqual(float(current["utilidad_voraz"]), 7.0)
        self.assertEqual(float(current["utilidad_mejorada"]), 9.0)
        self.assertEqual(float(current["utilidad_exacta"]), 9.0)
        self.assertEqual(current["fuente_utilidad_total"], "referencia_exacta")
        self.assertEqual(
            current["archivo_entrada"],
            "datos/suministrados/control_competencia_dos_nodos.json",
        )
        self.assertEqual(
            current["directorio_evidencias"],
            folder.relative_to(ROOT).as_posix(),
        )
        self.assertEqual(
            previous["directorio_evidencias"],
            legacy_folder.relative_to(ROOT).as_posix(),
        )
        self.assertEqual(float(previous["utilidad_total"]), 9.0)
        self.assertEqual(float(previous["utilidad_voraz"]), 7.0)
        self.assertEqual(float(previous["utilidad_exacta"]), 9.0)
        self.assertFalse(Path(current["directorio_evidencias"]).is_absolute())
        self.assertEqual(
            _portable_path(
                f"/home/runner/work/{ROOT.name}/{ROOT.name}/resultados/controles_g2/run"
            ),
            "resultados/controles_g2/run",
        )


if __name__ == "__main__":
    unittest.main()
