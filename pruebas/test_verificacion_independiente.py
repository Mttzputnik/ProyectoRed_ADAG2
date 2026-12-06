import json
import unittest
from pathlib import Path
from types import SimpleNamespace

from algoritmos.ejecutor_casos import solve_case
from algoritmos.verificacion_independiente import _verify_v1, _verify_v2, _verify_v2_greedy, _verify_v3


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datos" / "administrados"


def load_case(number):
    with (DATA / {1: "costos_participacion.json", 2: "rondas_con_fallas.json", 3: "interacciones_grafo.json"}[number]).open(encoding="utf-8") as file:
        return json.load(file)


class IndependentVerificationTests(unittest.TestCase):
    def test_all_reference_cases_pass_independent_verification(self):
        for number in (1, 2, 3):
            with self.subTest(variant=number):
                report = solve_case(load_case(number))
                self.assertTrue(report["verificacion"]["valido"])

    def test_v1_rejects_unknown_selected_node(self):
        data = load_case(1)
        result = SimpleNamespace(
            selected=("NO_EXISTE",), selected_cost=0, coverage=0,
            covered_elements=(), remaining_budget=data["parametros"]["presupuesto_participacion_W"],
            marginal_gains=(0,), exact_selected=None, exact_cost=None, exact_coverage=None,
        )
        with self.assertRaisesRegex(ValueError, "nodo inexistente"):
            _verify_v1(data, result)

    def test_v2_sequential_heuristic_is_independently_verified(self):
        data = load_case(2)
        report = solve_case(data)
        self.assertTrue(report["heuristica_secuencial"]["verificacion"]["valido"])
        self.assertLessEqual(
            report["heuristica_secuencial"]["resultado"]["total_utility"],
            report["resultado"]["total_utility"],
        )

    def test_v2_rejects_missing_round_even_if_zip_would_ignore_it(self):
        data = load_case(2)
        result = SimpleNamespace(
            selected_by_round=(), allocation_by_round=(),
            cumulative_allocation=(0,) * len(data["nodos"]),
            budget_spent=0, budget_remaining=data["parametros"]["presupuesto_ruido_B"],
            utility_by_node=(0,) * len(data["nodos"]), total_utility=0,
        )
        with self.assertRaisesRegex(ValueError, "cantidad de selecciones"):
            _verify_v2(data, result)

    def test_v2_rejects_boolean_as_integer_allocation(self):
        data = load_case(2)
        report = solve_case(data)["resultado"]
        # bool es subtipo de int en Python, pero no es una cantidad válida de unidades.
        result = SimpleNamespace(**{
            "selected_by_round": tuple(tuple(x) for x in report["selected_by_round"]),
            "allocation_by_round": tuple(tuple(x) for x in report["allocation_by_round"]),
            "cumulative_allocation": tuple(report["cumulative_allocation"]),
            "budget_spent": report["budget_spent"],
            "budget_remaining": report["budget_remaining"],
            "utility_by_node": tuple(report["utility_by_node"]),
            "total_utility": report["total_utility"],
        })
        allocation = [list(row) for row in result.asignacion_presupuesto_by_round]
        # Use a zero-allocation node in a round and replace its value with True.
        allocation[0][0] = True
        result.asignacion_presupuesto_by_round = tuple(tuple(row) for row in allocation)
        with self.assertRaisesRegex(ValueError, "asignación inválida"):
            _verify_v2(data, result)

    def test_v3_objective_recalculation_rejects_forged_utility(self):
        data = load_case(3)
        report = solve_case(data)["resultado"]
        additive = report["additive"]
        greedy = SimpleNamespace(
            allocation=tuple(additive["greedy"]["allocation"]),
            total_utility=additive["greedy"]["total_utility"] + 100,
            budget_used=additive["greedy"]["budget_used"],
            budget_remaining=additive["greedy"]["budget_remaining"],
        )
        exact_data = additive["exact"]
        exact = SimpleNamespace(**exact_data) if exact_data is not None else None
        result = SimpleNamespace(
            additive=SimpleNamespace(greedy=greedy, exact=exact),
            competition=SimpleNamespace(
                greedy=SimpleNamespace(**report["competition"]["greedy"]),
                exact=(SimpleNamespace(**report["competition"]["exact"])
                       if report["competition"]["exact"] is not None else None),
            ),
        )
        with self.assertRaisesRegex(ValueError, "utilidad no coincide"):
            _verify_v3(data, result)


if __name__ == "__main__":
    unittest.main()
