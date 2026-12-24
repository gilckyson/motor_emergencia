from .base import Allocation, priority_key


class ProportionalStrategy:
    name = "proporcional"

    def plan(self, scenario, resource_id, request_ids):
        stock = scenario.inventory.get(resource_id).available
        ordered = sorted(request_ids, key=lambda rid: priority_key(scenario, rid))
        total = sum(scenario.requests[rid].pending for rid in ordered)
        if not ordered or stock <= 0 or total <= 0:
            return []
        # Método dos maiores restos: piso das quotas e unidades restantes
        # para as maiores partes fracionárias. Empate pela prioridade e ID.
        quotas = {}
        remainders = {}
        for rid in ordered:
            numerator = stock * scenario.requests[rid].pending
            quotas[rid], remainder = divmod(numerator, total)
            remainders[rid] = remainder
        remaining = stock - sum(quotas.values())
        tie_order = {rid: index for index, rid in enumerate(ordered)}
        for rid in sorted(ordered, key=lambda x: (-remainders[x], tie_order[x]))[:remaining]:
            quotas[rid] += 1
        return [Allocation(rid, quotas[rid]) for rid in ordered if quotas[rid] > 0]
