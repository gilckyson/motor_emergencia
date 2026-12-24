from .models import DomainError, ResourceStock, ResourceType


class Inventory:
    """Estoque por tipo de recurso. Cada unidade ocupa exatamente uma parcela."""

    def __init__(self):
        self._stocks: dict[str, ResourceStock] = {}

    def add(self, resource: ResourceType, quantity: int) -> None:
        if resource.id in self._stocks:
            raise DomainError(f"Recurso duplicado: {resource.id}")
        self._stocks[resource.id] = ResourceStock(resource, quantity)

    def get(self, resource_id: str) -> ResourceStock:
        try:
            return self._stocks[resource_id]
        except KeyError:
            raise DomainError(f"Recurso inexistente: {resource_id}") from None

    def reserve(self, resource_id: str, quantity: int) -> None:
        stock = self.get(resource_id)
        self._validate_positive(quantity)
        if quantity > stock.available:
            raise DomainError("Estoque disponível insuficiente.")
        stock.available -= quantity
        stock.reserved += quantity
        stock.assert_invariant()

    def deliver(self, resource_id: str, quantity: int) -> None:
        stock = self.get(resource_id)
        self._validate_positive(quantity)
        if quantity > stock.reserved:
            raise DomainError("Entrega excede o total reservado.")
        stock.reserved -= quantity
        stock.delivered += quantity
        stock.assert_invariant()

    def release(self, resource_id: str, quantity: int) -> None:
        stock = self.get(resource_id)
        self._validate_positive(quantity)
        if quantity > stock.reserved:
            raise DomainError("Liberação excede o total reservado.")
        stock.reserved -= quantity
        stock.available += quantity
        stock.assert_invariant()

    @staticmethod
    def _validate_positive(quantity: int) -> None:
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            raise DomainError("Quantidade da operação deve ser um inteiro positivo.")

    def __iter__(self):
        return iter(self._stocks.values())

    def __len__(self):
        return len(self._stocks)

    def __contains__(self, resource_id: str):
        return resource_id in self._stocks

    def snapshot(self) -> dict[str, tuple[int, int, int, int]]:
        return {key: (s.initial, s.available, s.reserved, s.delivered)
                for key, s in sorted(self._stocks.items())}

    def assert_invariants(self) -> None:
        for stock in self._stocks.values():
            stock.assert_invariant()
