from dataclasses import dataclass
from ..models import ZoneType


@dataclass
class ZoneDefinition:
    name: str
    x: int
    y: int
    zone_type: ZoneType
    color: str | None
    max_drones: int


@dataclass
class ConnectionDefinition:
    name: str
    zone_a_name: str
    zone_b_name: str
    max_link_capacity: int


@dataclass
class ParsedConfig:
    nb_drones: int
    start_zone_name: str
    end_zone_name: str
    zones: list[ZoneDefinition]
    connections: list[ConnectionDefinition]
