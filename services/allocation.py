from domain.models import DomainError, RequestStatus
from strategies.criticality import CriticalityStrategy
from strategies.proportional import ProportionalStrategy
from strategies.maximization import MaximizationStrategy


STRATEGIES = {
    "1": CriticalityStrategy,
    "2": ProportionalStrategy,
    "3": MaximizationStrategy,
}


class AllocationEngine:
    def __init__(self, strategy=None):
        self.strategy = strategy or CriticalityStrategy()

    def run(self, scenario, resource_id=None):
        """Planeja sobre fotografia congelada de pedidos elegíveis e aplica reservas."""
        if resource_id is not None and resource_id not in scenario.resources:
            raise DomainError(f"Recurso inexistente: {resource_id}")
        resource_ids = [resource_id] if resource_id else sorted(scenario.resources)
        planned = []
        for rid in resource_ids:
            eligible_ids = tuple(sorted(
                request.id for request in scenario.requests.values()
                if request.resource_id == rid and scenario.eligible(request)
            ))
            # A política é chamável/substituível; plano calculado antes de aplicar.
            allocations = self.strategy.plan(scenario, rid, eligible_ids)
            for allocation in allocations:
                # A validação do domínio continua sendo a autoridade final.
                scenario.reserve(allocation.request_id, allocation.quantity, self.strategy.name)
                planned.append(allocation)
        scenario.assert_invariants()
        return planned
