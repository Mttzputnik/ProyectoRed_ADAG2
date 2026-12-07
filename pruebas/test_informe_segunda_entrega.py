import csv
import tempfile
import unittest
from pathlib import Path

from experimentos.generar_informe_g2 import build_report


class G2ReportTests(unittest.TestCase):
    def test_builds_one_report_from_all_campaigns(self):
        with tempfile.TemporaryDirectory() as temporary:
            results_dir = Path(temporary) / "resultados"
            results_dir.mkdir()
            report_path = Path(temporary) / "informe.md"

            v1_rows = []
            for n in (8, 10, 12, 14, 16):
                for algorithm in (
                    "greedy_ratio", "algorithm_a", "algorithm_b", "exact_reference"
                ):
                    v1_rows.append({
                        "n": n,
                        "universe_size": n * 6,
                        "algorithm": algorithm,
                        "median_seconds": 0.001,
                        "theoretical_scale_tau_1": n**2,
                        "theoretical_bound": "O(N^2*tau)",
                        "coverage": 10,
                        "approximation_ratio": 1.0,
                        "repetitions": 5,
                        "seed": 2026 + n,
                        "python_version": "3.12",
                        "platform": "test-platform",
                    })
            self._write_csv(
                results_dir / "benchmark_cobertura_costos.csv",
                v1_rows,
            )

            v2v3_rows = []
            for n in (10, 20, 40, 80, 160):
                for algorithm in ("uniform", "front_loaded"):
                    v2v3_rows.append({
                        "variant": "G2-V2",
                        "n": n,
                        "rounds": 4,
                        "participants_per_round": max(1, n // 2),
                        "budget": 2 * n,
                        "algorithm": algorithm,
                        "utility": 20,
                        "seconds_median": 0.002,
                        "theoretical_scale_tau_1": n**2,
                        "exact_available": False,
                        "repetitions": 5,
                        "seed": 2026 + n,
                    })
            for model in ("aditivo", "competencia"):
                for n in (4, 6, 8, 10, 12):
                    algorithms = (
                        ("greedy", "exact_reference")
                        if model == "aditivo"
                        else ("greedy", "transfer_local_search", "exact_reference")
                    )
                    for algorithm in algorithms:
                        v2v3_rows.append({
                            "variant": f"G2-V3-{model}",
                            "model": model,
                            "n": n,
                            "edges": n // 2,
                            "budget": n,
                            "algorithm": algorithm,
                            "utility": 30,
                            "seconds_median": 0.003,
                            "ratio_to_exact": 1.0,
                            "exact_available": True,
                            "state_space_upper_bound": 3**n,
                            "theoretical_bound": "O(B*N*(N+M))",
                            "theoretical_scale": n**3,
                            "repetitions": 5,
                            "seed": 3026 + n,
                        })
            self._write_csv(
                results_dir / "benchmark_segunda_entrega_g2.csv",
                v2v3_rows,
            )

            generated = build_report(results_dir, report_path)

            self.assertEqual(generated, report_path)
            report = report_path.read_text(encoding="utf-8")
            self.assertTrue(report.startswith("# Informe de segunda entrega"))
            self.assertIn("G2-V1 — Cobertura con costos", report)
            self.assertIn("G2-V2 — Rondas con fallas", report)
            self.assertIn("G2-V3 — Interacciones en grafos", report)
            self.assertIn("Escala T(N)", report)
            self.assertIn(r"| N | \|U\| | Algoritmo |", report)
            self.assertIn("Búsqueda local", report)
            self.assertIn("3.12", report)

    @staticmethod
    def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
        with path.open("w", newline="", encoding="utf-8") as file:
            fieldnames = list(dict.fromkeys(
                key for row in rows for key in row
            ))
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    unittest.main()
