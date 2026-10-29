from dataclasses import dataclass
from models import Drone, DroneSnapshot, TransitSnapshot, DroneState, Zone
from scheduler import TurnPlan


@dataclass
class SimulationSnapshot:
    drones: list[DroneSnapshot]

    @classmethod
    def from_drones(
        cls,
        drones: list[Drone],
    ) -> "SimulationSnapshot":
        return cls([
            DroneSnapshot.from_drone(drone)
            for drone in drones
        ])

    def copy(self) -> "SimulationSnapshot":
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
                path=drone.path,
                path_index=drone.path_index,
            )
            for drone in self.drones
        ])

    def apply_turn(
        self,
        turn_plan: TurnPlan,
        end_zone: Zone,
    ) -> None:
        arriving_drones = [
            drone
            for drone in self.drones
            if drone.is_in_transit()
        ]

        for move in turn_plan.moves:
            drone = move.drone

            drone.path_index += 1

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
