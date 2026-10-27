from dataclasses import dataclass
from models import Drone, Zone, Connection, DroneSnapshot


DroneLike = Drone | DroneSnapshot


@dataclass
class Move:
    drone: DroneLike
    origin: Zone
    destination: Zone
    connection: Connection
    starts_transit: bool
