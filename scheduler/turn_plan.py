from dataclasses import dataclass
from .move import Move


@dataclass
class TurnPlan:
    moves: list[Move]
