from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from scheduler import Path


class ZoneType(Enum):
    NORMAL = 1
    BLOCKED = 2
    RESTRICTED = 3
    PRIORITY = 4


class DroneState(Enum):
    IN_ZONE = 1
    IN_TRANSIT = 2
    DELIVERED = 3


@dataclass
class Zone:
    name: str
    x: int
    y: int
    zone_type: ZoneType
    color: str | None
    max_drones: int

    def is_blocked(self) -> bool:
        return self.zone_type == ZoneType.BLOCKED

    def is_accessible(self) -> bool:
        return self.zone_type != ZoneType.BLOCKED

    def movement_cost(self) -> int:
        if self.zone_type == ZoneType.RESTRICTED:
            return 2
        return 1


@dataclass
class Connection:
    name: str
    zone_a: Zone
    zone_b: Zone
    max_link_capacity: int

    def get_other_zone(self, zone: Zone) -> Zone:
        if zone == self.zone_a:
            return self.zone_b
        elif zone == self.zone_b:
            return self.zone_a
        else:
            raise ValueError(
                f"{zone.name} is not one of the two zones of this connection"
            )


@dataclass
class Transit:
    connection: Connection
    origin: Zone
    destination: Zone


@dataclass
class TransitSnapshot:
    connection: Connection
    origin: Zone
    destination: Zone

    @classmethod
    def from_transit(
        cls,
        transit: Transit | None,
    ) -> "TransitSnapshot | None":
        if transit is None:
            return None

        return cls(
            connection=transit.connection,
            origin=transit.origin,
            destination=transit.destination,
        )


TransitLike = Transit | TransitSnapshot


class Drone:
    def __init__(self, id: int, start_zone: Zone) -> None:
        self.id: int = id
        self.state: DroneState = DroneState.IN_ZONE
        self.zone: Zone | None = start_zone
        self.transit: TransitLike | None = None
        self.path: "Path | None" = None
        self.path_index: int = 0

    def is_delivered(self) -> bool:
        return self.state == DroneState.DELIVERED

    def is_in_transit(self) -> bool:
        return self.state == DroneState.IN_TRANSIT


class DroneSnapshot(Drone):
    def __init__(
        self,
        id: int,
        state: DroneState,
        zone: Zone | None,
        transit: TransitLike | None,
        path: "Path | None",
        path_index: int
    ):
        self.id: int = id
        self.state: DroneState = state
        self.zone: Zone | None = zone
        self.transit: TransitLike | None = transit
        self.path: "Path | None" = path
        self.path_index = path_index

    @classmethod
    def from_drone(cls, drone: Drone) -> "DroneSnapshot":
        return cls(
            id=drone.id,
            state=drone.state,
            zone=drone.zone,
            transit=TransitSnapshot.from_transit(drone.transit),
            path=drone.path,
            path_index=drone.path_index,
        )


class Network:
    def __init__(
            self,
            zones: dict[str, Zone],
            connections: dict[str, Connection],
            start_zone: Zone,
            end_zone: Zone
    ) -> None:
        self.zones: dict[str, Zone] = zones
        self.connections: dict[str, Connection] = connections
        self.start_zone: Zone = start_zone
        self.end_zone: Zone = end_zone

        self.adjacency: dict[str, list[Connection]] = {}
        for key in self.zones.keys():
            self.adjacency[key] = []
        for connection in self.connections.values():
            self.adjacency[connection.zone_a.name].append(connection)
            self.adjacency[connection.zone_b.name].append(connection)

    def add_zone(self, new_zone: Zone) -> None:
        if self.zones.get(new_zone.name) is not None:
            raise ValueError(
                f"A zone with the name '{new_zone.name}' already exists"
            )

        self.zones[new_zone.name] = new_zone
        self.adjacency[new_zone.name] = []

    def add_connection(self, new_connection: Connection) -> None:
        if (
            self.zones.get(new_connection.zone_a.name) is None
            or self.zones.get(new_connection.zone_b.name) is None
        ):
            raise ValueError(
                "One of the two point of the connection "
                f"{new_connection.name} doesn't exist, "
                "unable to append the connection to the network"
            )
        if self.has_connection(new_connection.name):
            raise ValueError(
                f"The connection {new_connection.name} already exists"
            )

        self.connections[new_connection.name] = new_connection
        self.adjacency[new_connection.zone_a.name].append(new_connection)
        self.adjacency[new_connection.zone_b.name].append(new_connection)

    def get_zone(self, zone_name: str) -> Zone:
        zone: Zone | None = self.zones.get(zone_name)
        if zone is None:
            raise ValueError(f"Can't find zone {zone_name} in the network")
        else:
            return zone

    def get_connections_from_zone(self, zone: Zone) -> list[Connection]:
        connections: list[Connection] | None = self.adjacency.get(zone.name)
        if connections is None:
            raise ValueError(f"Can't find zone {zone.name} in the network")
        else:
            return connections

    def get_connection(self, connection_name: str) -> Connection:
        connection: Connection | None = self.connections.get(connection_name)
        if connection is None:
            raise ValueError(
                f"Cant find connection {connection_name} "
                "in the network"
            )
        return connection

    def has_zone(self, zone_name: str) -> bool:
        return zone_name in self.zones

    def has_connection(self, connection_name: str) -> bool:
        return connection_name in self.connections

    def print_network(self) -> None:
        print("    NETWORK    \n")

        print("Zones:")
        for zone in self.zones.values():
            print(
                f"    Name: {zone.name} (x={zone.x}, y={zone.y}), "
                f"type: {zone.zone_type}, color: {zone.color}, "
                f"max_drones: {zone.max_drones}"
            )
        print("")

        print("Connections:")
        for connection in self.connections.values():
            print(
                f"    Name: {connection.name}, "
                f"max_drones: {connection.max_link_capacity}"
            )
        print("")

        print("Adjacancy:")
        for name, connections in self.adjacency.items():
            print(f"    {name} connections: ", end="")
            for connection in connections:
                print(f"{connection.name}, ", end="")
            print("")
