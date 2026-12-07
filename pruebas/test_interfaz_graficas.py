import unittest

from interfaz.componentes.graficas import build_graph


class BuildGraphTests(unittest.TestCase):
    def test_keeps_isolated_nodes_and_edge_weights(self):
        scenario = {
            "nodos": [{"id": "A"}, {"id": "B"}, {"id": "aislado"}],
            "grafo": [{"u": "A", "v": "B", "peso": 0.75}],
        }

        graph = build_graph(scenario)

        self.assertEqual(set(graph.nodes), {"A", "B", "aislado"})
        self.assertEqual(graph.number_of_edges(), 1)
        self.assertEqual(graph["A"]["B"]["peso"], 0.75)
        self.assertEqual(graph["A"]["B"]["weight"], 0.75)

    def test_rejects_edges_with_unknown_endpoints(self):
        scenario = {
            "nodos": [{"id": "A"}],
            "grafo": [{"u": "A", "v": "B"}],
        }

        with self.assertRaisesRegex(ValueError, "nodo inexistente"):
            build_graph(scenario)


if __name__ == "__main__":
    unittest.main()
