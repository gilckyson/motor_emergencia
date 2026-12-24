from __future__ import annotations

from dataclasses import dataclass
from copy import deepcopy
from .models import DomainError, Region, ResourceType, Request, RequestStatus
from .inventory import Inventory


@dataclass(frozen=True)
class HistoryEntry:
    sequence: int
    action: str
    request_id: str | None
    resource_id: str | None
    quantity: int
    policy: str
    priority_snapshot: tuple[int, str] | None
    note: str


class Scenario:
    """Agregado de domínio. Cópias profundas isolam todos os estados mutáveis."""

    def __init__(self, name: str = "Cenário"):
        self.name = name
        self.regions: dict[str, Region] = {}
        self.resources: dict[str, ResourceType] = {}
        self.inventory = Inventory()
        self.requests: dict[str, Request] = {}
        self.history: list[HistoryEntry] = []
        self._sequence = 0

    @classmethod
    def from_data(cls, name, regions, resources, requests):
        """Fábrica alternativa: monta um cenário validando cada entidade.

        resources contém pares (ResourceType, estoque_inicial).
        """
        scenario = cls(name)
        for region in regions:
            scenario.add_region(region)
        for resource, stock in resources:
            scenario.add_resource(resource, stock)
        for request in requests:
            scenario.add_request(request)
        return scenario

    def add_region(self, region: Region) -> None:
        if region.id in self.regions:
            raise DomainError(f"Região duplicada: {region.id}")
        self.regions[region.id] = region

    def add_resource(self, resource: ResourceType, stock: int) -> None:
        if resource.id in self.resources:
            raise DomainError(f"Recurso duplicado: {resource.id}")
        if resource.allowed_regions is not None:
            missing = resource.allowed_regions - self.regions.keys()
            if missing:
                raise DomainError(f"Regiões de compatibilidade inexistentes: {sorted(missing)}")
        self.resources[resource.id] = resource
        try:
            self.inventory.add(resource, stock)
        except Exception:
            del self.resources[resource.id]
            raise

    def add_request(self, request: Request) -> None:
        if request.id in self.requests:
            raise DomainError(f"Solicitação duplicada: {request.id}")
        if request.region_id not in self.regions:
            raise DomainError(f"Região inexistente: {request.region_id}")
        if request.resource_id not in self.resources:
            raise DomainError(f"Recurso inexistente: {request.resource_id}")
        if not self.resources[request.resource_id].is_compatible(request.region_id):
            raise DomainError("Recurso incompatível com a região.")
        for dependency in request.dependencies:
            if dependency not in self.requests:
                raise DomainError(f"Pré-requisito inexistente: {dependency}")
        self.requests[request.id] = request
        try:
            self._assert_acyclic()
        except Exception:
            del self.requests[request.id]
            raise

    def add_dependency(self, request_id: str, prerequisite_id: str) -> None:
        request = self._request(request_id)
        self._request(prerequisite_id)
        if request_id == prerequisite_id:
            raise DomainError("Uma solicitação não pode depender de si mesma.")
        if prerequisite_id in request.dependencies:
            return
        request.dependencies.add(prerequisite_id)
        try:
            self._assert_acyclic()
        except Exception:
            request.dependencies.remove(prerequisite_id)
            raise

    def _assert_acyclic(self) -> None:
        visiting, visited = set(), set()

        def visit(node):
            if node in visiting:
                raise DomainError("Dependência circular detectada.")
            if node in visited:
                return
            visiting.add(node)
            for dep in self.requests[node].dependencies:
                if dep not in self.requests:
                    raise DomainError(f"Pré-requisito inexistente: {dep}")
                visit(dep)
            visiting.remove(node)
            visited.add(node)

        for request_id in self.requests:
            visit(request_id)

    def _request(self, request_id: str) -> Request:
        try:
            return self.requests[request_id]
        except KeyError:
            raise DomainError(f"Solicitação inexistente: {request_id}") from None

    def eligible(self, request: Request) -> bool:
        return (request.status == RequestStatus.ACTIVE and request.pending > 0
                and all(self.requests[d].complete for d in request.dependencies))

    def reserve(self, request_id: str, quantity: int, policy: str = "manual") -> None:
        request = self._request(request_id)
        # Validar tudo antes de qualquer mutação: rejeições são atômicas.
        if not self.eligible(request):
            raise DomainError("Solicitação cancelada, concluída ou bloqueada por dependência.")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            raise DomainError("Quantidade deve ser um inteiro positivo.")
        if quantity > request.pending:
            raise DomainError("Reserva excede a demanda pendente.")
        resource = self.resources[request.resource_id]
        if not resource.is_compatible(request.region_id):
            raise DomainError("Recurso incompatível com a região.")
        self.inventory.reserve(request.resource_id, quantity)
        request.reserved += quantity
        self._record("reserva", request, quantity, policy, "Reserva efetuada.")

    def deliver(self, request_id: str, quantity: int, policy: str = "manual") -> None:
        request = self._request(request_id)
        if request.status != RequestStatus.ACTIVE:
            raise DomainError("Solicitação cancelada.")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            raise DomainError("Quantidade deve ser um inteiro positivo.")
        if quantity > request.reserved:
            raise DomainError("Entrega excede a reserva desta solicitação.")
        self.inventory.deliver(request.resource_id, quantity)
        request.reserved -= quantity
        request.delivered += quantity
        self._record("entrega", request, quantity, policy, "Entrega efetuada.")

    def cancel(self, request_id: str, policy: str = "manual") -> int:
        request = self._request(request_id)
        if request.status == RequestStatus.CANCELLED:
            raise DomainError("Solicitação já cancelada.")
        released = request.reserved
        if released:
            self.inventory.release(request.resource_id, released)
            request.reserved = 0
        request.status = RequestStatus.CANCELLED
        self._record("cancelamento", request, released, policy,
                     f"Saldo reservado liberado; {request.delivered} já entregue preservado.")
        return released

    def change_criticality(self, region_id: str, value: int) -> None:
        try:
            region = self.regions[region_id]
        except KeyError:
            raise DomainError(f"Região inexistente: {region_id}") from None
        region.set_criticality(value)
        self._record_raw("criticidade", None, None, 0, "configuração",
                         None, f"Criticidade de {region_id} alterada para {value}.")

    def _record(self, action, request, quantity, policy, note):
        region = self.regions[request.region_id]
        self._record_raw(action, request.id, request.resource_id, quantity, policy,
                         (region.criticality, request.id), note)

    def _record_raw(self, action, request_id, resource_id, quantity, policy, priority, note):
        self._sequence += 1
        self.history.append(HistoryEntry(self._sequence, action, request_id, resource_id,
                                         quantity, policy, priority, note))

    def clone(self, name: str | None = None) -> "Scenario":
        result = deepcopy(self)
        result.name = name or f"{self.name} (cópia)"
        return result

    def assert_invariants(self):
        self.inventory.assert_invariants()
        for request in self.requests.values():
            if min(request.reserved, request.delivered, request.pending) < 0:
                raise AssertionError("Estado negativo ou demanda excedida.")
            if request.reserved + request.delivered > request.quantity:
                raise AssertionError("Solicitação recebeu mais que o solicitado.")
        for resource_id, stock in self.inventory._stocks.items():
            reserved_by_requests = sum(r.reserved for r in self.requests.values()
                                       if r.resource_id == resource_id)
            delivered_by_requests = sum(r.delivered for r in self.requests.values()
                                        if r.resource_id == resource_id)
            if reserved_by_requests != stock.reserved or delivered_by_requests != stock.delivered:
                raise AssertionError("Estoque não corresponde às solicitações.")
