from models import (
    Network, Drone, DroneState, Transit
)
from scheduler import Scheduler, TurnPlan, PathFinder
from exceptions import ConfigError


class Simulation:
    """Advance drones through a network until every drone is delivered."""

    def __init__(
        self,
        network: Network,
        starting_drones: int,
    ) -> None:
        """Create drones, route costs, and a scheduler for one network.

        Args:
            network (Network): Drone network used by the operation.
            starting_drones (int): Number of drones to create at
                the starting zone.
        """
        self.network = network
        self.current_turn = 0
        self.start_zone = network.start_zone
        self.end_zone = network.end_zone
        self.pathfinder = PathFinder(self.network)
        self.remaining_costs = self.pathfinder.find_remaining_costs()

        if self.remaining_costs[self.start_zone.name] == float("inf"):
            raise ConfigError(
                "Unable to find a path between start zone and end zone, "
                "make sure they are linked by at least one path"
            )

        self.drones: list[Drone] = []
        for i in range(starting_drones):
            drone = Drone(i, self.start_zone)
            self.drones.append(drone)

        self.scheduler = Scheduler(
            self.network,
            self.drones,
            self.remaining_costs,
        )

    def run(self) -> None:
        """Run turns until every drone reaches the end zone."""
        while not self.is_finished():
            self.step()
            self.is_current_plan_valid()
        print(f"Simulation finished in {self.current_turn} turns.")

    def step(self) -> None:
        """Compute and apply one simultaneous simulation turn."""
        if self.is_finished():
            return

        self.current_turn += 1

        arriving_drones: list[Drone] = [
            drone for drone in self.drones
            if drone.is_in_transit()
        ]

        turn_plan: TurnPlan = self.scheduler.schedule_turn()

        for move in turn_plan.moves:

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

    def is_current_plan_valid(self) -> bool:
        connection_occupation: dict[str, int] = {
            connection: 0 for connection in self.network.connections.keys()
        }
        zone_occupation: dict[str, int] = {
            zone: 0 for zone in self.network.zones.keys()
        }

        for drone in self.drones:
            if drone.zone is not None:
                zone_occupation[drone.zone.name] += 1
            elif drone.transit is not None:
                connection_occupation[drone.transit.connection.name] += 1

        plan_is_valid = True

        for connection_name, occupation in connection_occupation.items():
            connection = self.network.get_connection(connection_name)
            if connection.max_link_capacity < occupation:
                print(f"Connection {connection_name}: too much drones")
                plan_is_valid = False

        for zone_name, occupation in zone_occupation.items():
            zone = self.network.get_zone(zone_name)
            if (
                zone == self.network.start_zone
                or zone == self.network.end_zone
            ):
                continue
            if zone.max_drones < occupation:
                print(f"Zone {zone_name}: too much drones")
                plan_is_valid = False

        return plan_is_valid

    def is_finished(self) -> bool:
        """Return whether every drone has been delivered."""
        return all(drone.is_delivered() for drone in self.drones)
