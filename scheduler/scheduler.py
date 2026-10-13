from .move import Move
from .turn_plan import TurnPlan
from models import Drone, Network, DroneState, ZoneType


class Scheduler:
    def __init__(
        self,
        network: Network,
        drones: list[Drone],
    ) -> None:
        self.network = network
        self.drones = drones

    def schedule_turn(self) -> TurnPlan:
        ...

    def get_candidate_moves(self) -> list[Move]:
        moves: list[Move] = []

        for drone in self.drones:

            if drone.state != DroneState.IN_ZONE:
                continue

            if drone.path is None or drone.zone is None:
                continue

            if drone.path_index >= len(drone.path.zones) - 1:
                continue

            next_zone = drone.path.zones[drone.path_index + 1]
            next_connection = drone.path.connections[drone.path_index]
            starts_transit = next_zone.zone_type == ZoneType.RESTRICTED

            new_move: Move = Move(
                drone,
                drone.zone,
                next_zone,
                next_connection,
                starts_transit
            )

            moves.append(new_move)

        return moves

    def get_zone_occupancy(self) -> dict[str, int]:
        zone_occupancy: dict[str, int] = {
            zone: 0
            for zone in self.network.zones.keys()
        }

        for drone in self.drones:
            if drone.state != DroneState.IN_ZONE:
                continue

            if drone.zone is None:
                continue

            zone_occupancy[drone.zone.name] += 1

        return zone_occupancy
