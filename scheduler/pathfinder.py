from models import Network, Zone, Connection
from .path import Path
from math import inf
from heapq import heappop, heappush


class PathFinder:
    """Compute route costs and shortest paths in a drone network."""

    def __init__(self, network: Network):
        """Store the network used for path computations."""
        self.network = network

    def find_path(self) -> Path | None:
        """Return one shortest path from start to end when it exists."""
        distance: dict[str, float] = {}
        for zone in self.network.zones.values():
            distance[zone.name] = inf
        distance[self.network.start_zone.name] = 0

        previous_zone: dict[str, str | None] = {}
        previous_connection: dict[str, Connection | None] = {}

        previous_zone[self.network.start_zone.name] = None
        previous_connection[self.network.start_zone.name] = None

        heap: list[tuple[float, str]] = [(0, self.network.start_zone.name)]

        current_zone: str | None

        while heap:

            current_distance, current_zone = heappop(heap)

            if current_distance > distance[current_zone]:
                continue

            connections: list[Connection]
            connections = self.network.adjacency[current_zone]

            for connection in connections:
                next_zone = connection.get_other_zone(
                    self.network.zones[current_zone]
                )

                if next_zone.is_blocked():
                    continue

                new_distance = (
                    current_distance + next_zone.movement_cost()
                )

                if new_distance < distance[next_zone.name]:
                    distance[next_zone.name] = new_distance
                    previous_zone[next_zone.name] = current_zone
                    previous_connection[next_zone.name] = connection

                    heappush(heap, (new_distance, next_zone.name))

        if distance[self.network.end_zone.name] == inf:
            return None

        path_zones: list[Zone] = []
        path_connections: list[Connection] = []

        current_zone = self.network.end_zone.name

        while current_zone is not None:
            path_zones.append(self.network.zones[current_zone])

            current_connection = previous_connection[current_zone]

            if current_connection is not None:
                path_connections.append(current_connection)

            current_zone = previous_zone[current_zone]

        path_zones.reverse()
        path_connections.reverse()

        return Path(
            path_zones,
            path_connections,
            int(distance[self.network.end_zone.name])
        )

    def find_remaining_costs(self) -> dict[str, float]:
        """Return the lowest remaining travel cost from every zone to goal.

        The graph is explored backwards from the end zone. Traversing an edge
        backwards still uses the cost of the forward destination zone, which
        keeps restricted-zone costs correct.
        """
        distance: dict[str, float] = {
            zone.name: inf
            for zone in self.network.zones.values()
        }
        end_zone = self.network.end_zone
        distance[end_zone.name] = 0
        heap: list[tuple[float, str]] = [(0, end_zone.name)]

        while heap:
            current_distance, current_name = heappop(heap)

            if current_distance > distance[current_name]:
                continue

            current_zone = self.network.zones[current_name]
            for connection in self.network.adjacency[current_name]:
                previous_zone = connection.get_other_zone(current_zone)

                if previous_zone.is_blocked():
                    continue

                new_distance = (
                    current_distance + current_zone.movement_cost()
                )
                if new_distance < distance[previous_zone.name]:
                    distance[previous_zone.name] = new_distance
                    heappush(
                        heap,
                        (new_distance, previous_zone.name),
                    )

        return distance
