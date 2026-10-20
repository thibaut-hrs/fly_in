from models import Network, Drone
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

        if not self.optimum_path:
            raise ConfigError(
                "Unable to find a path between start zone and end zone, "
                "make sure they are linked by at least one connection"
            )

        self.drones: list[Drone] = []
        for i in range(starting_drones):
            drone = Drone(i, self.start_zone)
            drone.path = self.optimum_path
            self.drones.append(drone)

        self.scheduler = Scheduler(self.network, self.drones)


    def

    def is_finished(self) -> bool:
        return all(drone.is_delivered() for drone in self.drones)
