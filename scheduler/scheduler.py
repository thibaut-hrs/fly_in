from .move import Move
from .turn_plan import TurnPlan
from models import Drone, Network, DroneState, ZoneType, Zone, Transit


class Scheduler:
    def __init__(
        self,
        network: Network,
        drones: list[Drone],
    ) -> None:
        self.network = network
        self.drones = drones

    def schedule_turn(self) -> TurnPlan:
        candidate_moves: list[Move] = self.get_candidate_moves()

        arriving_drones: list[Drone] = [
            drone for drone in self.drones
            if drone.is_in_transit()
        ]

        planned_moves: list[Move] = self.select_moves(
            candidate_moves,
            arriving_drones
        )

        return TurnPlan(planned_moves)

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

    def get_projected_zone_occupancy(
            self,
            selected_moves: list[Move],
            arriving_drones: list[Drone]
    ) -> dict[str, int]:
        occupancy = self.get_zone_occupancy()

        for move in selected_moves:

            occupancy[move.origin.name] -= 1

            #if move.starts_transit is True:
            #    continue

            occupancy[move.destination.name] += 1

        for drone in arriving_drones:
            if drone.transit is None:
                continue

            occupancy[drone.transit.destination.name] += 1

        return occupancy

    def get_projected_connection_trafic(
        self,
        selected_moves: list[Move],
    ) -> dict[str, int]:
        connection_trafic: dict[str, int] = {
            name: 0
            for name in self.network.connections.keys()
        }

        for move in selected_moves:
            connection_trafic[move.connection.name] += 1

        return connection_trafic

    def is_plan_valid(
        self,
        selected_moves: list[Move],
        arriving_drones: list[Drone],
    ) -> bool:
        drone_list: set[Drone] = set()

        for move in selected_moves:
            if move.drone in drone_list:
                return False
            drone_list.add(move.drone)

        for drone in arriving_drones:
            if drone in drone_list:
                return False
            drone_list.add(drone)

        projected_zone_occupancy: dict[str, int]
        projected_zone_occupancy = self.get_projected_zone_occupancy(
            selected_moves,
            arriving_drones
        )

        for zone_name, projected_cap in projected_zone_occupancy.items():
            max_cap: int = self.network.get_zone(zone_name).max_drones
            if (
                zone_name == self.network.end_zone.name
                or zone_name == self.network.start_zone.name
            ):
                continue
            if projected_cap > max_cap or projected_cap < 0:
                return False

        projected_connection_occupancy: dict[str, int] = (
            self.get_projected_connection_trafic(selected_moves)
        )
        for connection_name, occupancy in (
            projected_connection_occupancy.items()
        ):
            max_cap = self.network.get_connection(
                connection_name
            ).max_link_capacity
            if occupancy > max_cap:
                return False

        return True

    def select_moves(
        self,
        candidates: list[Move],
        arriving_drones: list[Drone],
    ) -> list[Move]:
        selected_moves: list[Move] = []


        for move in candidates:
            if self.is_plan_valid(
                selected_moves + [move],
                arriving_drones
            ):
                
                selected_moves.append(move)

        return selected_moves
