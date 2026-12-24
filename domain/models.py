from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class DomainError(ValueError):
    """Erro previsível de validação ou regra de negócio."""


class RequestStatus(str, Enum):
    ACTIVE = "ativa"
    CANCELLED = "cancelada"


@dataclass
class Region:
    id: str
    name: str
    criticality: int

    def __post_init__(self):
        if not self.id.strip() or not self.name.strip():
            raise DomainError("Identificador e nome da região são obrigatórios.")
        self.set_criticality(self.criticality)

    def set_criticality(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
            raise DomainError("Criticidade deve ser um inteiro entre 1 e 5.")
        self.criticality = value

    def __str__(self) -> str:
        return f"{self.name} (criticidade {self.criticality})"

    def __repr__(self) -> str:
        return f"Region(id={self.id!r}, name={self.name!r}, criticality={self.criticality})"


@dataclass(frozen=True)
class ResourceType:
    id: str
    name: str
    allowed_regions: Optional[frozenset[str]] = None

    def __post_init__(self):
        if not self.id.strip() or not self.name.strip():
            raise DomainError("Identificador e nome do recurso são obrigatórios.")
        if self.allowed_regions is not None and not self.allowed_regions:
            raise DomainError("A lista de regiões compatíveis não pode ser vazia.")

    def is_compatible(self, region_id: str) -> bool:
        return self.allowed_regions is None or region_id in self.allowed_regions

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return f"ResourceType(id={self.id!r}, name={self.name!r}, allowed_regions={self.allowed_regions!r})"


@dataclass
class ResourceStock:
    resource: ResourceType
    initial: int
    available: int = field(init=False)
    reserved: int = 0
    delivered: int = 0

    def __post_init__(self):
        if isinstance(self.initial, bool) or not isinstance(self.initial, int) or self.initial < 0:
            raise DomainError("Estoque inicial deve ser um inteiro não negativo.")
        self.available = self.initial
        self.assert_invariant()

    def assert_invariant(self) -> None:
        values = (self.available, self.reserved, self.delivered)
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in values):
            raise AssertionError("Parcelas do estoque devem ser inteiros não negativos.")
        if self.available + self.reserved + self.delivered != self.initial:
            raise AssertionError("Conservação do estoque violada.")

    def __len__(self) -> int:
        return self.available

    def __contains__(self, quantity: int) -> bool:
        return isinstance(quantity, int) and 0 <= quantity <= self.available

    def __str__(self) -> str:
        return (f"{self.resource.name}: disponível={self.available}, "
                f"reservado={self.reserved}, entregue={self.delivered}")

    def __repr__(self) -> str:
        return (f"ResourceStock(resource={self.resource.id!r}, initial={self.initial}, "
                f"available={self.available}, reserved={self.reserved}, delivered={self.delivered})")


@dataclass
class Request:
    id: str
    region_id: str
    resource_id: str
    quantity: int
    dependencies: set[str] = field(default_factory=set)
    reserved: int = 0
    delivered: int = 0
    status: RequestStatus = RequestStatus.ACTIVE

    def __post_init__(self):
        if not self.id.strip() or not self.region_id.strip() or not self.resource_id.strip():
            raise DomainError("ID, região e recurso da solicitação são obrigatórios.")
        if isinstance(self.quantity, bool) or not isinstance(self.quantity, int) or self.quantity <= 0:
            raise DomainError("Quantidade solicitada deve ser um inteiro positivo.")
        if self.reserved < 0 or self.delivered < 0 or self.reserved + self.delivered > self.quantity:
            raise DomainError("Estado inicial inválido para a solicitação.")
        self.dependencies = set(self.dependencies)

    @property
    def pending(self) -> int:
        return self.quantity - self.reserved - self.delivered

    @property
    def complete(self) -> bool:
        return self.delivered == self.quantity

    def __lt__(self, other):
        if not isinstance(other, Request):
            return NotImplemented
        return (self.quantity, self.id) < (other.quantity, other.id)

    def __eq__(self, other):
        if not isinstance(other, Request):
            return NotImplemented
        return self.id == other.id

    def __hash__(self):
        return hash(self.id)

    def __str__(self) -> str:
        return (f"Pedido {self.id}: {self.region_id}/{self.resource_id}, "
                f"solicitado={self.quantity}, reservado={self.reserved}, entregue={self.delivered}")

    def __repr__(self) -> str:
        return (f"Request(id={self.id!r}, region_id={self.region_id!r}, "
                f"resource_id={self.resource_id!r}, quantity={self.quantity}, "
                f"reserved={self.reserved}, delivered={self.delivered}, status={self.status.value!r})")
