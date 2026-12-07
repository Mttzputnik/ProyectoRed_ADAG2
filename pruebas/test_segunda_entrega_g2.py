"""Controles oficiales y regresiones de la segunda entrega G2 2026-B."""
import json
import unittest
from pathlib import Path

from algoritmos.cobertura_con_costos import load_g2_variant1, solve_g2_variant1
from algoritmos.heuristica_competencia import solve_competition_local_search
from algoritmos.controles_segunda_entrega import competition_control_case, exact_competition_control
from algoritmos.optimizacion_rondas_fallas import load_g2_variant2
from algoritmos.politicas_gasto_rondas import budget_schedule, solve_round_policy


ROOT = Path(__file__).resolve().parents[1]


class SecondDeliveryG2Tests(unittest.TestCase):
    def test_v1_algorithm_a_has_required_bound_on_supplied_instance(self):
        data = load_g2_variant1(ROOT / "datos/suministrados/costos_participacion.json")
        result = solve_g2_variant1(data, exact_max_nodes=18)
        self.assertIsNotNone(result.exact_coverage)
        self.assertGreaterEqual(
            result.algorithm_a_coverage / result.exact_coverage,
            0.5 * (1 - 2.718281828459045 ** -1) - 1e-12,
        )
        self.assertLessEqual(result.algorithm_a_cost, result.budget)

    def test_uniform_schedule_is_floor_budget_over_rounds(self):
        self.assertEqual(budget_schedule(15, 4, "uniform"), (3, 3, 3, 3))

    def test_front_loaded_schedule_is_proportional_and_uses_full_budget(self):
        schedule = budget_schedule(15, 4, "front_loaded")
        self.assertEqual(sum(schedule), 15)
        self.assertEqual(tuple(sorted(schedule, reverse=True)), schedule)

    def test_v2_policies_are_reproducible_and_feasible(self):
        data = load_g2_variant2(ROOT / "datos/suministrados/rondas_con_fallas.json")
        for policy in ("uniform", "front_loaded"):
            first = solve_round_policy(data, policy=policy, failure_probability=0.2, seed=2026)
            second = solve_round_policy(data, policy=policy, failure_probability=0.2, seed=2026)
            self.assertEqual(first, second)
            self.assertLessEqual(first.budget_spent, data["parametros"]["presupuesto_ruido_B"])
            self.assertEqual(first.budget_spent + first.budget_remaining,
                             data["parametros"]["presupuesto_ruido_B"])
            for i, node in enumerate(data["nodos"]):
                self.assertLessEqual(first.cumulative_allocation[i], node["presupuesto_total_nodo"])

    def test_v2_probability_one_means_no_participants(self):
        data = load_g2_variant2(ROOT / "datos/suministrados/rondas_con_fallas.json")
        result = solve_round_policy(data, policy="front_loaded", failure_probability=1.0, seed=7)
        self.assertEqual(result.budget_spent, 0)
        self.assertEqual(result.total_utility, 0)

    def test_v3_official_competition_control(self):
        scenario = competition_control_case()
        result = solve_competition_local_search(scenario)
        optimum = exact_competition_control(scenario)
        self.assertEqual(result.greedy.allocation, (2, 0))
        self.assertEqual(result.greedy.total_utility, 7)
        self.assertEqual(result.improved.allocation, (0, 2))
        self.assertEqual(result.improved.total_utility, 9)
        self.assertEqual(optimum["asignacion"], (0, 2))
        self.assertEqual(optimum["utilidad"], 9)

    def test_v3_transfer_trace_is_reproducible(self):
        result = solve_competition_local_search(competition_control_case())
        self.assertEqual(result.transfers, solve_competition_local_search(competition_control_case()).transfers)
        self.assertGreaterEqual(len(result.transfers), 1)


if __name__ == "__main__":
    unittest.main()
