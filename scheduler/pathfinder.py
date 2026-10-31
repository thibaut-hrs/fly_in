from models import Network
from math import inf
from heapq import heappop, heappush


class PathFinder:
    """Compute route costs and shortest paths in a drone network."""

    def __init__(self, network: Network):
        """Store the network used for path computations.
        Args:
            network (Network): Drone network used by the operation.
        """
        self.network = network

    def find_remaining_costs(self) -> dict[str, float]:
        """Return the lowest remaining travel cost from every zone to goal.

        The graph is explored backwards from the end zone. Traversing an edge
        backwards still uses the cost of the forward destination zone, which
        keeps restricted-zone costs correct.

        Returns:
            dict[str, float]: the lowest remaining travel cost from
                every zone to goal.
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
