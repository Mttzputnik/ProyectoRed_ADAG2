"""Regresiones de contratos con identificadores y entradas no idénticas a los demos."""
import copy
import json
import unittest
from pathlib import Path

from algoritmos.ejecutor_casos import solve_case

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datos" / "administrados"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


class ContractGeneralizationTests(unittest.TestCase):
    def test_v2_accepts_arbitrary_node_identifiers_and_remaps_failures(self):
        data = load("rondas_con_fallas.json")
        mapping = {node["id"]: f"equipo-{index:02d}" for index, node in enumerate(data["nodos"], 1)}
        for node in data["nodos"]:
            node["id"] = mapping[node["id"]]
        data["fallas"]["por_ronda"] = [
            [mapping[node_id] for node_id in failed]
            for failed in data["fallas"]["por_ronda"]
        ]
        report = solve_case(data)
        self.assertTrue(report["verificacion"]["valido"])
        assigned = {
            node_id
            for round_nodes in report["resultado"]["selected_by_round"]
            for node_id in round_nodes
        }
        self.assertTrue(assigned.issubset(set(mapping.values())))

    def test_v3_accepts_arbitrary_identifiers_and_relabels_edges(self):
        data = load("interacciones_grafo.json")
        for scenario_name in ("aditivo", "competencia"):
            scenario = data[scenario_name]
            mapping = {node["id"]: f"red-{index:02d}"
                       for index, node in enumerate(scenario["nodos"], 1)}
            for node in scenario["nodos"]:
                node["id"] = mapping[node["id"]]
            for edge in scenario["grafo"]:
                edge["u"] = mapping[edge["u"]]
                edge["v"] = mapping[edge["v"]]
        report = solve_case(data)
        self.assertTrue(report["verificacion"]["valido"])

    def test_v1_accepts_empty_and_new_coverage_elements(self):
        data = load("costos_participacion.json")
        data["nodos"][0]["cubre"] = []
        data["nodos"][1]["cubre"].append("elemento_nuevo_fuera_del_demo")
        report = solve_case(data)
        self.assertTrue(report["verificacion"]["valido"])

    def test_rejects_duplicate_node_identifiers_with_clear_error(self):
        data = load("costos_participacion.json")
        data["nodos"][1]["id"] = data["nodos"][0]["id"]
        with self.assertRaisesRegex(ValueError, "duplicado"):
            solve_case(data)


if __name__ == "__main__":
    unittest.main()
