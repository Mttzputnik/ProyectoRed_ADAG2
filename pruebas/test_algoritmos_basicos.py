import unittest

from algoritmos.asignacion_presupuesto import greedy_allocate, brute_force_allocate
from algoritmos.generador_instancias import generate_coverage_instance, generate_concave_marginals
from algoritmos.seleccion_cobertura import greedy_max_coverage, exact_max_coverage, greedy_budgeted_coverage
from algoritmos.simulacion_multirronda import run_rounds


class AllocationTests(unittest.TestCase):
    def test_greedy_matches_exact_small(self):
        rows = [[9, 6, 3], [8, 5, 2], [7, 4, 1]]
        self.assertAlmostEqual(greedy_allocate(rows, 5).utility, brute_force_allocate(rows, 5).utility)

    def test_invalid_nonconcave(self):
        with self.assertRaises(ValueError):
            greedy_allocate([[1, 2]], 1)

    def test_budget_above_total_capacity_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "capacidad total"):
            greedy_allocate([[4, 2], [3]], 4)

    def test_budget_must_be_nonnegative_integer(self):
        for invalid in (-1, 1.5, True):
            with self.subTest(budget=invalid):
                with self.assertRaises(ValueError):
                    greedy_allocate([[4, 2]], invalid)

    def test_zero_budget_returns_zero_allocation(self):
        result = greedy_allocate([[4, 2], [], [3]], 0)
        self.assertEqual(result.asignacion_presupuesto, (0, 0, 0))
        self.assertEqual(result.utility, 0.0)

    def test_full_capacity_uses_every_marginal(self):
        result = greedy_allocate([[4, 2], [], [3]], 3)
        self.assertEqual(result.asignacion_presupuesto, (2, 0, 1))
        self.assertEqual(result.utility, 9.0)


class SelectionTests(unittest.TestCase):
    def test_greedy_valid_and_bounded_by_optimum(self):
        sets = {0: {1, 2, 3}, 1: {3, 4, 5}, 2: {6, 7}, 3: {1, 7, 8}}
        greedy = greedy_max_coverage(sets, 2)
        exact = exact_max_coverage(sets, 2)
        self.assertLessEqual(greedy.utility, exact.utility)
        self.assertEqual(len(greedy.selected), 2)

    def test_zero_and_full_cardinality_boundaries(self):
        sets = {0: {1}, 1: set(), 2: {2}}
        empty = greedy_max_coverage(sets, 0)
        full = exact_max_coverage(sets, 3)
        self.assertEqual(empty.selected, ())
        self.assertEqual(empty.utility, 0)
        self.assertEqual(len(full.selected), 3)
        self.assertEqual(full.utility, 2)

    def test_cardinality_must_be_integer(self):
        for invalid in (-1, 1.5, True, 5):
            with self.subTest(k=invalid):
                with self.assertRaises(ValueError):
                    greedy_max_coverage({0: {1}, 1: {2}}, invalid)

    def test_at_most_and_exactly_k_have_same_optimum_value(self):
        sets = {0: {1, 2}, 1: {2, 3}, 2: set(), 3: {4}}
        exact = exact_max_coverage(sets, 2)
        self.assertEqual(exact.utility, 3)

    def test_budgeted_respects_budget(self):
        sets = {0: {1, 2, 3}, 1: {3, 4}, 2: {5, 6}}
        costs = {0: 3, 1: 2, 2: 2}
        result = greedy_budgeted_coverage(sets, costs, 4)
        self.assertLessEqual(sum(costs[n] for n in result.selected), 4)


class SimulationTests(unittest.TestCase):
    def test_rounds_respect_cumulative_node_capacities(self):
        sets = {0: {"a"}, 1: {"b"}}
        gains = [[5, 4, 3], [4, 3, 2]]
        rounds = run_rounds(
            sets, gains, rounds=3, k=2, budget_per_round=2,
            seed=1, node_total_capacities=[1, 2],
        )
        self.assertEqual(rounds[0].cumulative_allocation, (1, 1))
        self.assertEqual(rounds[-1].cumulative_allocation, (1, 2))
        self.assertLessEqual(rounds[-1].cumulative_allocation[0], 1)
        self.assertLessEqual(rounds[-1].cumulative_allocation[1], 2)

    def test_rounds_reject_capacity_larger_than_available_marginals(self):
        sets = {0: {"a"}}
        gains = [[5, 4]]
        with self.assertRaisesRegex(ValueError, "no puede superar"):
            run_rounds(
                sets, gains, rounds=1, k=1, budget_per_round=1,
                node_total_capacities=[3],
            )

    def test_rounds_reproducible(self):
        sets = generate_coverage_instance(8, 30, seed=3)
        gains = generate_concave_marginals(8, 5, seed=4)
        a = run_rounds(sets, gains, rounds=3, k=3, budget_per_round=4, seed=7)
        b = run_rounds(sets, gains, rounds=3, k=3, budget_per_round=4, seed=7)
        self.assertEqual(a, b)
        self.assertEqual(len(a), 3)


if __name__ == "__main__":
    unittest.main()
