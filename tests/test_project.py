import unittest
from domain.models import Region, ResourceType, Request, DomainError, RequestStatus
from domain.scenario import Scenario
from cli import build_demo
from services.allocation import AllocationEngine
from services.simulation import compare_strategies
from strategies.criticality import CriticalityStrategy
from strategies.proportional import ProportionalStrategy
from strategies.maximization import MaximizationStrategy


class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.s = build_demo()

    def test_demo_data_and_criticality_water(self):
        AllocationEngine(CriticalityStrategy()).run(self.s, "AGUA")
        self.assertEqual({rid: self.s.requests[f"{rid}_AGUA"].reserved
                          for rid in ("AL", "GA", "BE", "DE")},
                         {"AL": 400, "GA": 500, "BE": 100, "DE": 0})
        self.s.assert_invariants()

    def test_proportional_largest_remainder(self):
        AllocationEngine(ProportionalStrategy()).run(self.s, "AGUA")
        values = [self.s.requests[x + "_AGUA"].reserved for x in ("AL", "BE", "GA", "DE")]
        self.assertEqual(values, [286, 214, 357, 143])
        self.assertEqual(sum(values), 1000)

    def test_maximization_maximum_count_water(self):
        AllocationEngine(MaximizationStrategy()).run(self.s, "AGUA")
        complete = [r for r in self.s.requests.values()
                    if r.resource_id == "AGUA" and r.reserved == r.quantity]
        self.assertEqual(len(complete), 3)
        self.assertEqual(sum(r.reserved for r in complete), 900)

    def test_stock_conservation_and_no_overallocation(self):
        AllocationEngine(CriticalityStrategy()).run(self.s)
        self.s.assert_invariants()
        for r in self.s.requests.values():
            self.assertLessEqual(r.reserved + r.delivered, r.quantity)

    def test_duplicate_and_invalid_quantity_rejected_atomically(self):
        before = self.s.inventory.snapshot()
        with self.assertRaises(DomainError):
            self.s.add_request(Request("AL_AGUA", "AL", "AGUA", 1))
        with self.assertRaises(DomainError):
            self.s.add_request(Request("BAD", "AL", "AGUA", 0))
        self.assertEqual(before, self.s.inventory.snapshot())

    def test_unknown_and_incompatible_resource(self):
        with self.assertRaises(DomainError):
            self.s.add_request(Request("X", "AL", "INEXISTENTE", 1))
        limited = Scenario()
        limited.add_region(Region("A", "A", 3))
        limited.add_region(Region("B", "B", 2))
        limited.add_resource(ResourceType("R", "Restrito", frozenset({"A"})), 10)
        with self.assertRaises(DomainError):
            limited.add_request(Request("P", "B", "R", 2))
        self.assertEqual(len(limited.requests), 0)

    def test_cancel_releases_only_reserved_balance(self):
        self.s.reserve("AL_AGUA", 100)
        self.s.deliver("AL_AGUA", 40)
        released = self.s.cancel("AL_AGUA")
        stock = self.s.inventory.get("AGUA")
        request = self.s.requests["AL_AGUA"]
        self.assertEqual(released, 60)
        self.assertEqual((stock.available, stock.reserved, stock.delivered), (960, 0, 40))
        self.assertEqual((request.reserved, request.delivered), (0, 40))
        self.assertEqual(request.status, RequestStatus.CANCELLED)
        self.s.assert_invariants()


    def test_released_balance_can_be_redistributed(self):
        self.s.reserve("AL_AGUA", 100)
        self.s.deliver("AL_AGUA", 40)
        self.s.cancel("AL_AGUA")
        self.s.reserve("GA_AGUA", 60)
        self.assertEqual(self.s.requests["AL_AGUA"].delivered, 40)
        self.assertEqual(self.s.requests["AL_AGUA"].reserved, 0)
        self.assertEqual(self.s.requests["GA_AGUA"].reserved, 60)
        self.s.assert_invariants()

    def test_delivery_cannot_exceed_request_reservation(self):
        before = self.s.inventory.snapshot()
        with self.assertRaises(DomainError):
            self.s.deliver("AL_AGUA", 1)
        self.assertEqual(before, self.s.inventory.snapshot())

    def test_dependency_blocked_until_prerequisite_delivered(self):
        self.s.add_dependency("AL_AGUA", "AL_GERADOR")
        with self.assertRaises(DomainError):
            self.s.reserve("AL_AGUA", 10)
        self.s.reserve("AL_GERADOR", 4)
        with self.assertRaises(DomainError):
            self.s.reserve("AL_AGUA", 10)
        self.s.deliver("AL_GERADOR", 4)
        self.s.reserve("AL_AGUA", 10)
        self.assertEqual(self.s.requests["AL_AGUA"].reserved, 10)

    def test_dependency_cycles_and_self_reference_rejected(self):
        self.s.add_dependency("AL_AGUA", "AL_GERADOR")
        with self.assertRaises(DomainError):
            self.s.add_dependency("AL_GERADOR", "AL_AGUA")
        with self.assertRaises(DomainError):
            self.s.add_dependency("BE_AGUA", "BE_AGUA")

    def test_criticality_change_affects_future_not_past_history(self):
        self.s.reserve("AL_AGUA", 10, "crit-test")
        old = self.s.history[-1].priority_snapshot
        self.s.change_criticality("AL", 1)
        self.s.reserve("GA_AGUA", 10, "crit-test")
        self.assertEqual(old, (5, "AL_AGUA"))
        self.assertEqual(self.s.history[-1].priority_snapshot, (4, "GA_AGUA"))

    def test_scenarios_are_independent(self):
        copy = self.s.clone("derivado")
        copy.reserve("AL_AGUA", 20)
        copy.change_criticality("AL", 1)
        self.assertEqual(self.s.requests["AL_AGUA"].reserved, 0)
        self.assertEqual(self.s.regions["AL"].criticality, 5)
        self.assertNotEqual(len(copy.history), len(self.s.history))

    def test_three_simulations_do_not_mutate_base(self):
        before = self.s.inventory.snapshot()
        results = compare_strategies(self.s)
        self.assertEqual(set(results), {"criticidade", "proporcional", "maximizacao"})
        self.assertEqual(before, self.s.inventory.snapshot())

    def test_tie_break_is_deterministic(self):
        scenario = Scenario()
        scenario.add_region(Region("B", "B", 3))
        scenario.add_region(Region("A", "A", 3))
        scenario.add_resource(ResourceType("R", "Recurso"), 5)
        scenario.add_request(Request("B1", "B", "R", 4))
        scenario.add_request(Request("A1", "A", "R", 4))
        AllocationEngine(CriticalityStrategy()).run(scenario)
        self.assertEqual(scenario.requests["A1"].reserved, 4)
        self.assertEqual(scenario.requests["B1"].reserved, 1)


    def test_classmethod_factory_builds_valid_scenario(self):
        scenario = Scenario.from_data(
            "Fábrica",
            [Region("R", "Região", 2)],
            [(ResourceType("X", "Recurso X"), 7)],
            [Request("P", "R", "X", 3)],
        )
        self.assertEqual(scenario.inventory.get("X").available, 7)
        self.assertIn("P", scenario.requests)

    def test_protocols(self):
        stock = self.s.inventory.get("AGUA")
        self.assertEqual(len(stock), 1000)
        self.assertIn(500, stock)
        self.assertNotIn(1001, stock)
        self.assertEqual(len(self.s.inventory), 4)
        self.assertIn("AGUA", self.s.inventory)

    def test_negative_reserve_and_cancel_twice(self):
        before = self.s.inventory.snapshot()
        with self.assertRaises(DomainError):
            self.s.reserve("AL_AGUA", -1)
        self.assertEqual(before, self.s.inventory.snapshot())
        self.s.cancel("AL_AGUA")
        after = self.s.inventory.snapshot()
        with self.assertRaises(DomainError):
            self.s.cancel("AL_AGUA")
        self.assertEqual(after, self.s.inventory.snapshot())


if __name__ == "__main__":
    unittest.main()
