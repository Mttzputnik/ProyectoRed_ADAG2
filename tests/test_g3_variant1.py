"""Pruebas de G3 variante 1."""
import json
import unittest
from pathlib import Path

from src.g3_variant1 import load_g3_variant1, solve_g3_variant1, validate_g3_variant1


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "segundaEntrega" / "g3" / "variante_1.json"


class G3Variant1Tests(unittest.TestCase):
    def setUp(self):
        self.data = load_g3_variant1(SAMPLE)

    def test_json_docente_es_valido(self):
        self.assertEqual(len(self.data["etapas"]), 10)
        self.assertEqual(len(self.data["categorias_riesgo"]), 8)

    def test_voraz_cubre_todos_los_riesgos(self):
        result = solve_g3_variant1(self.data)
        self.assertEqual(
            result.greedy_covered_risks,
            tuple(f"R{i}" for i in range(1, 9)),
        )
        self.assertEqual(result.selected_greedy, ("E03", "E01", "E10", "E09"))
        self.assertEqual(result.greedy_cost, 16)

    def test_exacto_encuentra_costo_minimo(self):
        result = solve_g3_variant1(self.data)
        self.assertEqual(result.selected_exact, ("E01", "E05", "E06"))
        self.assertEqual(result.exact_cost, 13)
        self.assertFalse(result.greedy_is_optimal)

    def test_importancia_pondera_la_ganancia(self):
        modified = json.loads(json.dumps(self.data))
        modified["categorias_riesgo"][0]["importancia"] = 5
        result = solve_g3_variant1(modified)
        self.assertGreaterEqual(result.greedy_total_importance, 12)

    def test_rechaza_riesgo_no_cubierto(self):
        modified = json.loads(json.dumps(self.data))
        modified["etapas"] = [
            stage for stage in modified["etapas"]
            if stage["id"] != "E04"
        ]
        modified["parametros"]["numero_etapas"] = len(modified["etapas"])
        # E04 es la única etapa que cubre R7 junto con otras etapas;
        # el caso sigue siendo factible, así que se elimina R7 de todo el universo
        # para construir una entrada con un identificador sin cobertura.
        modified["categorias_riesgo"].append({
            "id": "R9", "categoria": "r9", "importancia": 1
        })
        modified["parametros"]["numero_categorias_riesgo"] = 9
        with self.assertRaisesRegex(ValueError, "ninguna auditoría"):
            validate_g3_variant1(modified)

    def test_rechaza_costo_no_positivo(self):
        modified = json.loads(json.dumps(self.data))
        modified["etapas"][0]["costo_auditoria"] = 0
        with self.assertRaisesRegex(ValueError, "entero positivo"):
            validate_g3_variant1(modified)


if __name__ == "__main__":
    unittest.main()
