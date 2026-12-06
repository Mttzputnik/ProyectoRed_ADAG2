import math
import unittest

from algoritmos.asignacion_presupuesto import greedy_allocate
from algoritmos.asignacion_influencia_vecinal import (
    build_neighbors,
    exact_neighbor_allocate,
    greedy_neighbor_allocate,
)


class NeighborAllocationTests(unittest.TestCase):
    def test_build_neighbors_creates_undirected_adjacency(self):
        neighbors = build_neighbors(3, [(0, 1, 0.5), (1, 2, 1.0)])
        self.assertEqual(neighbors[0], ((1, 0.5),))
        self.assertEqual(neighbors[1], ((0, 0.5), (2, 1.0)))
        self.assertEqual(neighbors[2], ((1, 1.0),))

    def test_zero_influence_matches_separable_heap_allocation(self):
        coefficients = [1.0, 2.0, 1.5]
        capacities = [3, 2, 2]
        budget = 4
        marginal_rows = [
            [
                a * (math.log1p(x + 1) - math.log1p(x))
                for x in range(capacity)
            ]
            for a, capacity in zip(coefficients, capacities)
        ]
        expected = greedy_allocate(marginal_rows, budget)
        actual = greedy_neighbor_allocate(
            coefficients, [(), (), ()], capacities, budget, alpha=0
        )
        self.assertEqual(actual.asignacion_presupuesto, expected.asignacion_presupuesto)
        self.assertAlmostEqual(actual.total_utility, expected.utility)

    def test_greedy_is_feasible_and_bounded_by_exact(self):
        neighbors = build_neighbors(4, [(0, 1, 1.0), (1, 2, 0.5), (2, 3, 1.0)])
        coefficients = [1.0, 1.5, 1.2, 0.8]
        capacities = [2, 2, 2, 2]
        greedy = greedy_neighbor_allocate(
            coefficients, neighbors, capacities, 4, alpha=0.3
        )
        exact = exact_neighbor_allocate(
            coefficients, neighbors, capacities, 4, alpha=0.3
        )
        self.assertLessEqual(sum(greedy.asignacion_presupuesto), 4)
        for amount, capacity in zip(greedy.asignacion_presupuesto, capacities):
            self.assertLessEqual(amount, capacity)
        self.assertLessEqual(greedy.total_utility, exact.total_utility + 1e-9)

    def test_exact_search_respects_enumeration_limit(self):
        neighbors = build_neighbors(8, [])
        with self.assertRaisesRegex(ValueError, "max_allocations"):
            exact_neighbor_allocate(
                [1.0] * 8, neighbors, [4] * 8, 20, max_allocations=10
            )

    def test_rejects_invalid_graph_edges(self):
        with self.assertRaisesRegex(ValueError, "lazos"):
            build_neighbors(2, [(0, 0, 1.0)])
        with self.assertRaisesRegex(ValueError, "duplicada"):
            build_neighbors(2, [(0, 1, 1.0), (1, 0, 1.0)])


if __name__ == "__main__":
    unittest.main()
