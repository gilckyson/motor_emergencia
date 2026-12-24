from dataclasses import dataclass
from domain.scenario import Scenario
from services.allocation import AllocationEngine, STRATEGIES


@dataclass(frozen=True)
class ScenarioSummary:
    name: str
    delivered: int
    complete_requests: int
    unmet_demand: int
    available: int
    reserved: int
    delivered_by_stock: int


def summarize(scenario: Scenario) -> ScenarioSummary:
    return ScenarioSummary(
        name=scenario.name,
        delivered=sum(r.delivered for r in scenario.requests.values()),
        complete_requests=sum(r.complete for r in scenario.requests.values()),
        unmet_demand=sum(r.pending for r in scenario.requests.values()
                         if r.status.value == "ativa"),
        available=sum(s.available for s in scenario.inventory),
        reserved=sum(s.reserved for s in scenario.inventory),
        delivered_by_stock=sum(s.delivered for s in scenario.inventory),
    )


def compare_strategies(base: Scenario):
    results = {}
    for key, strategy_class in STRATEGIES.items():
        independent = base.clone(f"{base.name} — {strategy_class.name}")
        allocations = AllocationEngine(strategy_class()).run(independent)
        # Na simulação comparativa, cada reserva planejada é considerada entregue.
        # Isso permite comparar entrega efetiva sem confundir reserva com entrega
        # no modelo de domínio: cada entrega ainda passa por Scenario.deliver.
        for allocation in allocations:
            independent.deliver(allocation.request_id, allocation.quantity,
                                 f"simulação:{strategy_class.name}")
        independent.assert_invariants()
        results[strategy_class.name] = (independent, summarize(independent))
    return results
