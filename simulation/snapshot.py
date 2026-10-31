from dataclasses import dataclass
from models import Drone, DroneSnapshot, TransitSnapshot, DroneState, Zone
from collections.abc import Sequence
from scheduler import TurnPlan


@dataclass
class SimulationSnapshot:
    """Hold a copy of drone state for restricted-arrival validation."""
    drones: list[DroneSnapshot]

    @classmethod
    def from_drones(
        cls,
        drones: Sequence[Drone | DroneSnapshot],
    ) -> "SimulationSnapshot":
        """Create a snapshot from live drones or another snapshot.

        Args:
            drones (Sequence[Drone | DroneSnapshot]): Drones whose
                states are used by the operation.

        Returns:
            'SimulationSnapshot': a snapshot from live drones
                or another snapshot.
        """
        return cls([
            DroneSnapshot.from_drone(drone)
            for drone in drones
        ])

    def copy(self) -> "SimulationSnapshot":
        """Return an independent copy of this snapshot.

        Returns:
            'SimulationSnapshot': an independent copy of this snapshot.
        """
        return SimulationSnapshot([
            DroneSnapshot(
                id=drone.id,
                state=drone.state,
                zone=drone.zone,
                transit=(
                    None
                    if drone.transit is None
                    else TransitSnapshot(
                        connection=drone.transit.connection,
                        origin=drone.transit.origin,
                        destination=drone.transit.destination,
                    )
                ),
            )
            for drone in self.drones
        ])

    def apply_turn(
        self,
        turn_plan: TurnPlan,
        end_zone: Zone,
    ) -> None:
        """Apply a validated turn plan to the copied drone states.

        Args:
            turn_plan (TurnPlan): Validated set of simultaneous moves to apply.
            end_zone (Zone): Destination zone of the network.
        """
        arriving_drones = [
            drone
            for drone in self.drones
            if drone.is_in_transit()
        ]

        for move in turn_plan.moves:
            drone = move.drone

            if move.starts_transit:
                drone.state = DroneState.IN_TRANSIT
                drone.zone = None
                drone.transit = TransitSnapshot(
                    connection=move.connection,
                    origin=move.origin,
                    destination=move.destination,
                )
            else:
                drone.zone = move.destination

                if drone.zone == end_zone:
                    drone.state = DroneState.DELIVERED

        for drone in arriving_drones:
            if drone.transit is None:
                raise RuntimeError(
                    f"Drone {drone.id} is in transit without a Transit object"
                )

            drone.zone = drone.transit.destination
            drone.transit = None

            if drone.zone == end_zone:
                drone.state = DroneState.DELIVERED
            else:
                drone.state = DroneState.IN_ZONE
