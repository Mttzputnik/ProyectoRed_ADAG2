import json
import tempfile
import unittest
import zipfile
from io import BytesIO
from pathlib import Path

from algoritmos.ejecutor_casos import solve_case
from algoritmos.politicas_gasto_rondas import solve_round_policy
from algoritmos.verificacion_independiente import verify_round_policy_result
from experimentos.generar_evidencias_controles import generate_control_evidence
from interfaz.aplicacion import _archive_evidence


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
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / "informe.json").write_text("{}", encoding="utf-8")
            (folder / "trazas.csv").write_text("seccion,indice\n", encoding="utf-8")

            with zipfile.ZipFile(BytesIO(_archive_evidence(folder))) as archive:
                self.assertEqual(
                    set(archive.namelist()),
                    {"informe.json", "trazas.csv"},
                )


if __name__ == "__main__":
    unittest.main()
