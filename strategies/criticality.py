from .base import Allocation, priority_key


class CriticalityStrategy:
    name = "criticidade"

    def plan(self, scenario, resource_id, request_ids):
        stock = scenario.inventory.get(resource_id).available
        ordered = sorted(request_ids, key=lambda rid: priority_key(scenario, rid))
        result = []
        for rid in ordered:
            if stock <= 0:
                break
            request = scenario.requests[rid]
            amount = min(request.pending, stock)
            if amount:
                result.append(Allocation(rid, amount))
                stock -= amount
        return result
