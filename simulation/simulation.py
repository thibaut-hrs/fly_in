from models import (
    Network, Drone, DroneState, Transit, DroneSnapshot
)
from scheduler import Scheduler, TurnPlan, Path, PathFinder
from exceptions import ConfigError


class Simulation:
    def __init__(
        self,
        network: Network,
        starting_drones: int,
    ) -> None:
        self.network = network
        self.current_turn = 0
        self.start_zone = network.start_zone
        self.end_zone = network.end_zone
        self.pathfinder = PathFinder(self.network)
        self.optimum_path: Path | None = self.pathfinder.find_path()

        if self.optimum_path is None:
            raise ConfigError(
                "Unable to find a path between start zone and end zone, "
                "make sure they are linked by at least one path"
            )

        self.drones: list[Drone] = []
        for i in range(starting_drones):
            drone = Drone(i, self.start_zone)
            drone.path = self.optimum_path
            self.drones.append(drone)

        self.scheduler = Scheduler(self.network, self.drones)

    def run(self) -> None:
        while not self.is_finished():
            self.step()
        print(f"Simulation finished in {self.current_turn} turns.")

    def step(self) -> None:
        if self.is_finished():
            return

        self.current_turn += 1

        arriving_drones: list[Drone] = [
            drone for drone in self.drones
            if drone.is_in_transit()
        ]

        turn_plan: TurnPlan = self.scheduler.schedule_turn()

        for move in turn_plan.moves:
            move.drone.path_index += 1

            if not move.starts_transit:
                move.drone.zone = move.destination
                if move.drone.zone == self.end_zone:
                    move.drone.state = DroneState.DELIVERED
                print(
                    f"D{move.drone.id}-{move.destination.name}",
                    end=" "
                )

            else:
                transit = Transit(
                    move.connection,
                    move.origin,
                    move.destination
                )
                move.drone.state = DroneState.IN_TRANSIT
                move.drone.zone = None
                move.drone.transit = transit
                print(
                    f"D{move.drone.id}-{move.connection.name}",
                    end=" "
                )

        for drone in arriving_drones:
            if drone.transit is None:
                raise RuntimeError(
                    f"Drone {drone.id} is in transit without a Transit object"
                )
            drone.zone = drone.transit.destination
            drone.transit = None
            if drone.zone == self.end_zone:
                drone.state = DroneState.DELIVERED
            else:
                drone.state = DroneState.IN_ZONE
            print(
                f"D{drone.id}-{drone.zone.name}",
                end=" "
            )

        print("")

    def is_finished(self) -> bool:
        return all(drone.is_delivered() for drone in self.drones)
