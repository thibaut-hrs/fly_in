from models import Network, Zone, Connection
from .path import Path
from math import inf
from heapq import heapify, heappop, heappush


class PathFinder:
    def __init__(self, network: Network):
        self.network = network

    def find_path(self) -> Path:
        distance: dict[Zone, float] = {}
        for zone in self.network.zones.values():
            distance[zone] = inf
        distance[self.network.start_zone] = 0

        heap = []
        heap = heappush(heap, (0, self.network.start_zone))

        while heap:

            current_distance, current_zone = heappop(heap)
            connections = current_zone.

