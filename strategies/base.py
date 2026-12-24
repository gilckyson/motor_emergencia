from dataclasses import dataclass
from typing import Protocol
from domain.scenario import Scenario


@dataclass(frozen=True)
class Allocation:
    request_id: str
    quantity: int


class Strategy(Protocol):
    name: str

    def plan(self, scenario: Scenario, resource_id: str,
             request_ids: tuple[str, ...]) -> list[Allocation]: ...


def priority_key(scenario: Scenario, request_id: str):
    request = scenario.requests[request_id]
    region = scenario.regions[request.region_id]
    # Criticidade decrescente; ID crescente como desempate reproduzível.
    return (-region.criticality, request.id)
