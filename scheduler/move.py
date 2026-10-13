from dataclasses import dataclass
from models import Drone, Zone, Connection


@dataclass
class Move:
    drone: Drone
    origin: Zone
    destination: Zone
    connection: Connection
    starts_transit: bool
