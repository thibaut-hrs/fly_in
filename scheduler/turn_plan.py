from dataclasses import dataclass
from .move import Move


@dataclass
class TurnPlan:
    """Group all simultaneous movements selected for one turn."""
    moves: list[Move]
