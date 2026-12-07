"""Pruebas de G2 variante 3 y de los supuestos de interacción documentados."""
import json
import unittest
from pathlib import Path

from algoritmos.optimizacion_interacciones_grafo import solve_g2_variant3, validate_g2_variant3
from algoritmos.heuristica_competencia import solve_competition_local_search


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "datos" / "suministrados" / "interacciones_grafo.json"


class G2Variant3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with DATA_PATH.open("r", encoding="utf-8") as file:
            cls.data = json.load(file)

    def test_json_docente_es_valido(self):
        validate_g2_variant3(self.data)

    def test_aditivo_voraz_alcanza_el_optimo_del_modelo_propuesto(self):
        result = solve_g2_variant3(self.data).additive
        self.assertTrue(result.greedy_is_optimal)
        self.assertEqual(result.greedy.asignacion_presupuesto, (0, 1, 1, 1, 2, 0, 1, 1, 1, 0))
        self.assertEqual(result.exact.asignacion_presupuesto, result.greedy.asignacion_presupuesto)
        self.assertEqual(result.exact.total_utility, 118)
        self.assertEqual(result.greedy.budget_used, 8)

    def test_competencia_reproduce_la_pista_del_leeme(self):
        result = solve_g2_variant3(self.data).competition
        self.assertFalse(result.greedy_is_optimal)
        self.assertEqual(result.greedy.total_utility, 16)
        self.assertEqual(result.exact.total_utility, 18)
        self.assertEqual(result.exact.asignacion_presupuesto[8], 2)

    def test_heuristica_competencia_mejora_el_control_de_dos_nodos(self):
        scenario = {
            "parametros": {
                "variante": "grafo_competencia",
                "numero_nodos": 2,
                "presupuesto_ruido_B": 2,
                "gamma": 1,
            },
            "grafo": [{"u": "A", "v": "B"}],
            "nodos": [
                {"id": "A", "presupuesto_total_nodo": 2, "utilidad": [0, 6, 7]},
                {"id": "B", "presupuesto_total_nodo": 2, "utilidad": [0, 5, 9]},
            ],
        }
        result = solve_competition_local_search(scenario)
        self.assertEqual(result.greedy.allocation, (2, 0))
        self.assertEqual(result.greedy.total_utility, 7)
        self.assertEqual(result.improved.allocation, (0, 2))
        self.assertEqual(result.improved.total_utility, 9)
        self.assertEqual(len(result.transfers), 1)

    def test_admite_grafos_con_cantidad_variable_de_nodos(self):
        data = json.loads(json.dumps(self.data))
        for name in ("aditivo", "competencia"):
            scenario = data[name]
            scenario["nodos"] = scenario["nodos"][:2]
            ids = {node["id"] for node in scenario["nodos"]}
            scenario["grafo"] = [
                edge for edge in scenario["grafo"]
                if edge["u"] in ids and edge["v"] in ids
            ]
            scenario["parametros"]["numero_nodos"] = 2
            scenario["parametros"]["presupuesto_ruido_B"] = 1
        result = solve_g2_variant3(data)
        self.assertEqual(len(result.additive.greedy.asignacion_presupuesto), 2)
        self.assertEqual(len(result.competition.greedy.asignacion_presupuesto), 2)

    def test_presupuesto_mayor_que_capacidad_es_factible(self):
        data = json.loads(json.dumps(self.data))
        for scenario in (data["aditivo"], data["competencia"]):
            scenario["parametros"]["presupuesto_ruido_B"] = sum(
                node["presupuesto_total_nodo"] for node in scenario["nodos"]
            ) + 5
        result = solve_g2_variant3(data)
        self.assertGreater(result.additive.greedy.budget_remaining, 0)
        self.assertGreater(result.competition.greedy.budget_remaining, 0)

    def test_omite_exacto_al_superar_umbral_de_estados(self):
        result = solve_g2_variant3(self.data, exact_max_states=0)
        self.assertIsNone(result.additive.exact)
        self.assertIsNone(result.competition.exact)
        self.assertIsNone(result.additive.greedy_is_optimal)

    def test_rechaza_arista_duplicada_en_sentido_inverso(self):
        malformed = json.loads(json.dumps(self.data))
        malformed["aditivo"]["grafo"].append({"u": "N02", "v": "N01"})
        with self.assertRaisesRegex(ValueError, "arista duplicada"):
            validate_g2_variant3(malformed)

    def test_rechaza_utilidad_no_concava(self):
        malformed = json.loads(json.dumps(self.data))
        malformed["aditivo"]["nodos"][0]["utilidad"] = [0, 2, 5, 6]
        with self.assertRaisesRegex(ValueError, "discretamente cóncava"):
            validate_g2_variant3(malformed)


if __name__ == "__main__":
    unittest.main()
