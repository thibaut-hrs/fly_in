from .move import Move
from .turn_plan import TurnPlan
from models import Drone, Network, DroneState, ZoneType, DroneSnapshot
from simulation.snapshot import SimulationSnapshot
from math import inf
from collections.abc import Sequence


DroneLike = Drone | DroneSnapshot


class Scheduler:
    """Choose legal, low-congestion drone movements for each turn."""
    ROUTE_SLACK = 2

    def __init__(
        self,
        network: Network,
        drones: list[Drone],
        remaining_costs: dict[str, float],
    ) -> None:
        """Store the network, drones, and precomputed route costs.

        Args:
            network (Network): Drone network used by the operation.
            drones (list[Drone]): Drones whose states are used by
                the operation.
            remaining_costs (dict[str, float]): Precomputed minimum remaining
                travel cost for each zone.
    """
        self.network = network
        self.drones = drones
        self.remaining_costs = remaining_costs

    def plan_turn(
        self,
        drones: Sequence[DroneLike],
        verify_restricted_arrivals: bool = True,
    ) -> TurnPlan:
        """Build a legal plan for the supplied drone state.

        Args:
            drones (Sequence[DroneLike]): Drones whose states are
                used by the operation.
            verify_restricted_arrivals (bool): Whether restricted-zone arrivals
                must be validated for the next turn.

        Returns:
            TurnPlan: a legal plan for the supplied drone state
        """
        candidate_moves = self.get_candidate_moves(
            drones,
            include_restricted=verify_restricted_arrivals,
        )

        arriving_drones = [
            drone
            for drone in drones
            if drone.is_in_transit()
        ]

        sorted_drones: list[DroneLike] = []
        remaining_cost: float = 0.0
        cost_from_start = self.remaining_costs[self.network.start_zone.name]

        while remaining_cost <= cost_from_start:
            for drone in drones:
                if drone.zone is None:
                    continue

                zone = drone.zone.name
                if self.remaining_costs[zone] == remaining_cost:
                    sorted_drones.append(drone)

            remaining_cost += 1.0

        planned_moves = self.select_moves(
            sorted_drones,
            candidate_moves,
            arriving_drones,
            verify_restricted_arrivals,
        )

        return TurnPlan(planned_moves)

    def schedule_turn(self) -> TurnPlan:
        """Build the next plan for the live simulation drones.

        Returns:
            TurnPlan: the next plan for the live simulation drones.
    """
        return self.plan_turn(self.drones)

    def get_candidate_moves(
        self,
        drones: Sequence[DroneLike],
        include_restricted: bool,
    ) -> list[Move]:
        """Return every goal-directed move available to the drones.
        Args:
            drones (Sequence[DroneLike]): Drones whose states are
                used by the operation.
            include_restricted (bool): Whether moves into restricted
                zones are included.

        Returns:
            list[Move]: every goal-directed move available to the drones.
        """
        moves: list[Move] = []

        for drone in drones:
            if drone.state != DroneState.IN_ZONE:
                continue

            if drone.zone is None:
                continue

            moves.extend(
                self.get_drone_candidates(
                    drone,
                    include_restricted,
                )
            )

        return moves

    def get_drone_candidates(
        self,
        drone: DroneLike,
        include_restricted: bool,
    ) -> list[Move]:
        """Return nearby goal-directed choices for one drone.

        A choice must make progress towards the end zone and may be at most
        two turns longer than the best local choice. This keeps alternatives
        available without allowing detours or cycles.

        Args:
            drone (DroneLike): Drone whose state is being processed.
            include_restricted (bool): Whether moves into restricted zones
                are included.

        Returns:
            list[Move]: nearby goal-directed choices for one drone.
        """
        if drone.zone is None:
            return []

        current_distance = self.remaining_costs[drone.zone.name]
        choices: list[tuple[float, int, str, Move]] = []
        best_cost = inf

        for connection in self.network.get_connections_from_zone(drone.zone):
            destination = connection.get_other_zone(drone.zone)
            remaining_cost = self.remaining_costs[destination.name]

            if (
                destination.is_blocked()
                or remaining_cost == inf
                or remaining_cost >= current_distance
            ):
                continue

            starts_transit = destination.zone_type == ZoneType.RESTRICTED
            if starts_transit and not include_restricted:
                continue

            route_cost = destination.movement_cost() + remaining_cost
            best_cost = min(best_cost, route_cost)
            priority_rank = (
                0
                if destination.zone_type == ZoneType.PRIORITY
                else 1
            )
            choices.append(
                (
                    route_cost,
                    priority_rank,
                    destination.name,
                    Move(
                        drone,
                        drone.zone,
                        destination,
                        connection,
                        starts_transit,
                    ),
                )
            )

        return [
            move
            for route_cost, _, _, move in sorted(choices)
            if route_cost <= best_cost + self.ROUTE_SLACK
        ]

    def get_zone_occupancy(
        self,
        drones: Sequence[DroneLike],
    ) -> dict[str, int]:
        """Count drones currently occupying each zone.

        Args:
            drones (Sequence[DroneLike]): Drones whose states are used
                by the operation.

        Returns:
            dict[str, int]: drones currently occupying each zone.
    """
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
            drones: Sequence[DroneLike],
            selected_moves: list[Move],
            arriving_drones: list[DroneLike]
    ) -> dict[str, int]:
        """Return zone occupancy after moves and mandatory arrivals.

        Args:
            drones (Sequence[DroneLike]): Drones whose states are used
                by the operation.
            selected_moves (list[Move]): Moves already selected for the
                current plan.
            arriving_drones (list[DroneLike]): Drones that must complete their
                transit during this turn.

        Returns:
            dict[str, int]: zone occupancy after moves and mandatory arrivals.
        """
        occupancy = self.get_zone_occupancy(drones)

        for move in selected_moves:

            occupancy[move.origin.name] -= 1

            if not move.starts_transit:
                occupancy[move.destination.name] += 1

        reservations = self.get_zone_reservations(arriving_drones)
        for zone_name, reserved_drones in reservations.items():
            occupancy[zone_name] += reserved_drones

        return occupancy

    def get_zone_reservations(
        self,
        arriving_drones: list[DroneLike],
    ) -> dict[str, int]:
        """Count the zone slots reserved by drones arriving this turn.

        A drone in transit cannot wait on its connection. Its destination must
        therefore keep one slot reserved until its mandatory arrival.

        Args:
            arriving_drones (list[DroneLike]): Drones that must complete their
            transit during this turn.

        Returns:
            dict[str, int]: the zone slots reserved by drones
                arriving this turn.
        """
        reservations = {
            zone_name: 0
            for zone_name in self.network.zones
        }

        for drone in arriving_drones:
            if drone.transit is not None:
                reservations[drone.transit.destination.name] += 1

        return reservations

    def get_projected_connection_trafic(
        self,
        selected_moves: list[Move],
    ) -> dict[str, int]:
        """Count planned crossings on each connection.
        Args:
            selected_moves (list[Move]): Moves already selected for the
            current plan.

        Returns:
            dict[str, int]: planned crossings on each connection.
        """
        connection_trafic: dict[str, int] = {
            name: 0
            for name in self.network.connections.keys()
        }

        for move in selected_moves:
            connection_trafic[move.connection.name] += 1

        return connection_trafic

    def is_plan_valid(
        self,
        drones: Sequence[DroneLike],
        selected_moves: list[Move],
        arriving_drones: list[DroneLike],
    ) -> bool:
        """Return whether a simultaneous set of moves respects capacities.

        Args:
            drones (Sequence[DroneLike]): Drones whose states are used by
                the operation.
            selected_moves (list[Move]): Moves already selected for the
                current plan.
            arriving_drones (list[DroneLike]): Drones that must complete their
                transit during this turn.

        Returns:
            bool: whether a simultaneous set of moves respects capacities.
        """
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

    def get_departure_priority(
        self,
        drone: DroneLike,
        drones: Sequence[DroneLike],
        arriving_drones: list[DroneLike],
    ) -> bool:
        if drone.state != DroneState.IN_ZONE or drone.zone is None:
            return False

        zone = drone.zone

        current_occupancy = sum(
            1
            for other_drone in drones
            if (
                other_drone.state == DroneState.IN_ZONE
                and other_drone.zone == zone
            )
        )

        reserved_arrivals = sum(
            1
            for arriving_drone in arriving_drones
            if (
                arriving_drone.transit is not None
                and arriving_drone.transit.destination == zone
            )
        )

        projected_occupancy = current_occupancy + reserved_arrivals

        return projected_occupancy > zone.max_drones

    def select_moves(
        self,
        drones: Sequence[DroneLike],
        candidates: list[Move],
        arriving_drones: list[DroneLike],
        verify_restricted_arrivals: bool,
    ) -> list[Move]:
        """Select one valid, best-ranked move for each eligible drone.

        Args:
            drones (Sequence[DroneLike]): Drones whose states are used by
                the operation.
            candidates (list[Move]): Candidate moves considered for selection.
            arriving_drones (list[DroneLike]): Drones that must complete their
                transit during this turn.
            verify_restricted_arrivals (bool): Whether restricted-zone arrivals
                must be validated for the next turn.

        Returns:
            list[Move]: one valid, best-ranked move for each eligible drone.
    """
        selected_moves: list[Move] = []
        zone_occupancy = self.get_zone_occupancy(drones)

        for drone in drones:
            drone_candidates = [
                move
                for move in candidates
                if move.drone.id == drone.id
            ]

            while drone_candidates:
                move = min(
                    drone_candidates,
                    key=lambda candidate: self.get_move_score(
                        candidate,
                        zone_occupancy,
                        selected_moves,
                    ),
                )
                drone_candidates.remove(move)
                proposed_moves = selected_moves + [move]

                if not self.is_plan_valid(
                    drones,
                    proposed_moves,
                    [
                        drone for drone in drones
                        if (
                            drone.transit is not None
                            and drone.transit.destination == move.destination
                        )
                    ],
                ):
                    continue

                if (
                    verify_restricted_arrivals
                    and self.has_restricted_move(proposed_moves)
                    and not self.has_valid_next_turn_plan(
                        drones,
                        proposed_moves,
                    )
                ):
                    continue

                selected_moves.append(move)
                break

        return selected_moves

    def get_move_score(
        self,
        move: Move,
        zone_occupancy: dict[str, int],
        selected_moves: list[Move],
    ) -> float:
        """Rank a legal route by cost and the traffic already using it.

        Args:
            move (Move): Value used as move.
            zone_occupancy (dict[str, int]): Value used as zone occupancy.
            selected_moves (list[Move]): Moves already selected for the
                current plan.

        Returns:
            float: Rank a legal route by cost and the traffic already using it.
        """
        route_cost = (
            move.destination.movement_cost()
            + self.remaining_costs[move.destination.name]
        )

        if move.destination == self.network.end_zone:
            return route_cost

        zone_capacity = move.destination.max_drones
        zone_traffic = (
            zone_occupancy[move.destination.name]
            + sum(
                1
                for selected_move in selected_moves
                if selected_move.destination == move.destination
            )
        ) / zone_capacity
        link_traffic = sum(
            1
            for selected_move in selected_moves
            if selected_move.connection == move.connection
        ) / move.connection.max_link_capacity
        priority_bonus = (
            0.25
            if move.destination.zone_type == ZoneType.PRIORITY
            else 0
        )

        return route_cost + zone_traffic + link_traffic - priority_bonus

    @staticmethod
    def has_restricted_move(moves: list[Move]) -> bool:
        """Return whether a plan starts at least one restricted transit."""
        return any(move.starts_transit for move in moves)

    def has_valid_next_turn_plan(
        self,
        drones: Sequence[DroneLike],
        selected_moves: list[Move],
    ) -> bool:
        """Check once that every newly reserved arrival can land next turn.

        The current plan starts restricted transits. After applying it to a
        snapshot, those drones become mandatory arrivals on the following
        turn. A single non-recursive future plan proves that the destination
        zones can be cleared in time. Restricted moves are intentionally not
        started in that future plan: their own landing check belongs to the
        real next turn, not to this feasibility check.

        Args:
            drones (Sequence[DroneLike]): Drones whose states are used by
                the operation.
            selected_moves (list[Move]): Moves already selected for the
                current plan.
            arriving_drones (list[DroneLike]): Drones that must complete
                their transit during this turn.

        Returns:
            bool: Check once that every newly reserved arrival can land
                next turn.
        """
        reference_snapshot = SimulationSnapshot.from_drones(drones)
        projected_state = self.create_projected_snapshot(
            reference_snapshot,
            selected_moves,
        )

        next_candidates = self.get_candidate_moves(
            projected_state.drones,
            include_restricted=True,
        )
        next_moves = self.select_feasibility_moves(
            projected_state.drones,
            next_candidates,
            [
                drone
                for drone in projected_state.drones
                if drone.is_in_transit()
            ],
        )

        if not self.is_plan_valid(
            projected_state.drones,
            next_moves,
            [
                drone
                for drone in projected_state.drones
                if drone.is_in_transit()
            ],
        ):
            return False

        return True

    def select_feasibility_moves(
        self,
        drones: Sequence[DroneLike],
        candidates: list[Move],
        arriving_drones: list[DroneLike],
    ) -> list[Move]:
        """Build one legal future turn without starting new transits.

        This helper has no lookahead of its own. It is used only to prove that
        the reservations already created for the next turn can be honoured.

        Args:
            drones (Sequence[DroneLike]): Drones whose states are used by
                the operation.
            candidates (list[Move]): Candidate moves considered for selection.
            arriving_drones (list[DroneLike]): Drones that must complete their
                transit during this turn.

        Returns:
            list[Move]: one legal future turn without starting new transits.
        """
        selected_moves: list[Move] = []

        for move in candidates:
            proposed_moves = selected_moves + [move]

            if self.is_plan_valid(
                drones,
                proposed_moves,
                arriving_drones,
            ):
                selected_moves.append(move)

        return selected_moves

    def create_projected_snapshot(
        self,
        reference_snapshot: SimulationSnapshot,
        selected_moves: list[Move],
    ) -> SimulationSnapshot:
        """Apply proposed moves to a copy for next-turn validation.

        Args:
            reference_snapshot (SimulationSnapshot): Snapshot of the
                drone states before applying proposed moves.
            selected_moves (list[Move]): Moves already selected for
                the current plan.
            arriving_drones (list[DroneLike]): Drones that must
                complete their transit during this turn.

        Returns:
            SimulationSnapshot: proposed moves to a copy for
                next-turn validation.
        """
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

        snapshot.apply_turn(
            TurnPlan(snapshot_moves),
            self.network.end_zone,
        )

        return snapshot
