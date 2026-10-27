from .move import Move
from .turn_plan import TurnPlan
from models import Drone, Network, DroneState, ZoneType, DroneSnapshot
from simulation.snapshot import SimulationSnapshot


DroneLike = Drone | DroneSnapshot

class Scheduler:
    def __init__(
        self,
        network: Network,
        drones: list[Drone],
    ) -> None:
        self.network = network
        self.drones = drones

    def plan_turn(
        self,
        drones: list[DroneLike],
    ) -> TurnPlan:
        candidate_moves = self.get_candidate_moves(drones)

        arriving_drones = [
            drone
            for drone in drones
            if drone.is_in_transit()
        ]

        planned_moves = self.select_moves(
            drones,
            candidate_moves,
            arriving_drones,
        )

        return TurnPlan(planned_moves)

    def schedule_turn(self) -> TurnPlan:
        return self.plan_turn(self.drones)

    def get_candidate_moves(self, drones: list[DroneLike]) -> list[Move]:
        moves: list[Move] = []

        for drone in drones:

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

    def get_zone_occupancy(self, drones: list[DroneLike]) -> dict[str, int]:
        zone_occupancy: dict[str, int] = {
            zone: 0
            for zone in self.network.zones.keys()
        }

        for drone in drones:
            if drone.state != DroneState.IN_ZONE:
                continue

            if drone.zone is None:
                continue

            zone_occupancy[drone.zone.name] += 1

        return zone_occupancy

    def get_projected_zone_occupancy(
            self,
            drones: list[DroneLike],
            selected_moves: list[Move],
            arriving_drones: list[Drone]
    ) -> dict[str, int]:
        occupancy = self.get_zone_occupancy(drones)

        for move in selected_moves:

            occupancy[move.origin.name] -= 1

            if not move.starts_transit:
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
        drones: list[DroneLike],
        selected_moves: list[Move],
        arriving_drones: list[Drone],
    ) -> bool:
        drone_list: set[DroneLike] = set()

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
            drones,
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
        drones: list[DroneLike],
        candidates: list[Move],
        arriving_drones: list[DroneLike],
    ) -> list[Move]:
        selected_moves: list[Move] = []

        reference_snapshot = SimulationSnapshot.from_drones(drones)

        for move in candidates:
            proposed_moves = selected_moves + [move]

            if not self.is_plan_valid(
                drones,
                proposed_moves,
                arriving_drones,
            ):
                continue

            projected_snapshot = self.create_projected_snapshot(
                reference_snapshot,
                proposed_moves,
                arriving_drones,
            )

            if not self.is_next_turn_valid(projected_snapshot):
                continue

            selected_moves.append(move)

        return selected_moves

    def is_next_turn_valid(
        self,
        snapshot: SimulationSnapshot,
    ) -> bool:
        projected_state = snapshot.copy()

        next_plan = self.plan_turn(projected_state.drones)

        if not self.is_plan_valid(
            projected_state.drones,
            next_plan.moves,
            [
                drone
                for drone in projected_state.drones
                if drone.is_in_transit()
            ],
        ):
            return False

        projected_state.apply_turn(
            next_plan,
            self.network.end_zone,
        )

        return True

    def create_projected_snapshot(
        self,
        reference_snapshot: SimulationSnapshot,
        selected_moves: list[Move],
        arriving_drones: list[DroneLike],
    ) -> SimulationSnapshot:
        snapshot = reference_snapshot.copy()

        snapshot_by_id = {
            drone.id: drone
            for drone in snapshot.drones
        }

        snapshot_moves: list[Move] = []

        for move in selected_moves:
            snapshot_drone = snapshot_by_id[move.drone.id]

            snapshot_moves.append(
                Move(
                    drone=snapshot_drone,
                    origin=move.origin,
                    destination=move.destination,
                    connection=move.connection,
                    starts_transit=move.starts_transit,
                )
            )

        snapshot_arrivals = [
            snapshot_by_id[drone.id]
            for drone in arriving_drones
        ]

        snapshot.apply_turn(
            TurnPlan(snapshot_moves),
            self.network.end_zone,
        )

        return snapshot
