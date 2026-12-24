from .base import Allocation, priority_key


class MaximizationStrategy:
    name = "maximizacao"

    def plan(self, scenario, resource_id, request_ids):
        stock = scenario.inventory.get(resource_id).available
        # Para maximizar a quantidade de pedidos completos com demandas
        # indivisíveis e estoque uniforme, selecionar os menores pedidos primeiro.
        # Empates: criticidade maior, depois ID crescente.
        ordered = sorted(
            request_ids,
            key=lambda rid: (scenario.requests[rid].pending,
                             priority_key(scenario, rid))
        )
        result = []
        for rid in ordered:
            need = scenario.requests[rid].pending
            if need <= stock:
                result.append(Allocation(rid, need))
                stock -= need
        return result
