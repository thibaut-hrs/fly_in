from dataclasses import dataclass
from enum import Enum


class ZoneType(Enum):
    """Describe the movement rule applied to a zone."""
    NORMAL = 1
    BLOCKED = 2
    RESTRICTED = 3
    PRIORITY = 4


class DroneState(Enum):
    """Describe a drone's current position in the simulation."""
    IN_ZONE = 1
    IN_TRANSIT = 2
    DELIVERED = 3


@dataclass
class Zone:
    """Represent a named location in the drone network."""
    name: str
    x: int
    y: int
    zone_type: ZoneType
    color: str | None
    max_drones: int

    def is_blocked(self) -> bool:
        """Return whether drones cannot enter this zone."""
        return self.zone_type == ZoneType.BLOCKED

    def is_accessible(self) -> bool:
        """Return whether drones may enter this zone."""
        return self.zone_type != ZoneType.BLOCKED

    def movement_cost(self) -> int:
        """Return the number of turns needed to enter this zone."""
        if self.zone_type == ZoneType.RESTRICTED:
            return 2
        return 1


@dataclass
class Connection:
    """Represent a bidirectional link between two zones."""
    name: str
    zone_a: Zone
    zone_b: Zone
    max_link_capacity: int

    def get_other_zone(self, zone: Zone) -> Zone:
        """Return the endpoint opposite to ``zone``.
        Args:
            zone (Zone): Zone involved in the operation.
        """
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
    """Store a drone movement that spans two simulation turns."""
    connection: Connection
    origin: Zone
    destination: Zone


@dataclass
class TransitSnapshot:
    """Store an immutable-style copy of a transit movement."""
    connection: Connection
    origin: Zone
    destination: Zone

    @classmethod
    def from_transit(
        cls,
        transit: "TransitLike | None",
    ) -> "TransitSnapshot | None":
        """Create a snapshot from a transit movement when one exists.
        Args:
            transit ('TransitLike | None'): Transit movement to copy
            or inspect.

        Returns:
            'TransitSnapshot | None': a snapshot from a transit
            movement when one exists.
        """
        if transit is None:
            return None

        return cls(
            connection=transit.connection,
            origin=transit.origin,
            destination=transit.destination,
        )


TransitLike = Transit | TransitSnapshot


class Drone:
    """Represent one drone managed by the simulation."""
    def __init__(self, id: int, start_zone: Zone) -> None:
        """Create a drone positioned in the start zone.
        Args:
            id (int): Unique identifier of the drone.
            start_zone (Zone): Starting zone of the network.
        """
        self.id: int = id
        self.state: DroneState = DroneState.IN_ZONE
        self.zone: Zone | None = start_zone
        self.transit: TransitLike | None = None

    def is_delivered(self) -> bool:
        """Return whether the drone has reached the end zone."""
        return self.state == DroneState.DELIVERED

    def is_in_transit(self) -> bool:
        """Return whether the drone is crossing a restricted connection."""
        return self.state == DroneState.IN_TRANSIT


class DroneSnapshot(Drone):
    """Represent a copy of a drone used for future-turn validation."""
    def __init__(
        self,
        id: int,
        state: DroneState,
        zone: Zone | None,
        transit: TransitLike | None,
    ):
        """Create a snapshot with an explicit state.
        Args:
            id (int): Unique identifier of the drone.
            state (DroneState): Current state of the drone.
            zone (Zone | None): Zone involved in the operation.
            transit (TransitLike | None): Transit movement to copy or inspect.
        """
        self.id: int = id
        self.state: DroneState = state
        self.zone: Zone | None = zone
        self.transit: TransitLike | None = transit

    @classmethod
    def from_drone(cls, drone: Drone) -> "DroneSnapshot":
        """Create a snapshot from a live drone.
        Args:
            drone (Drone): Drone whose state is being processed.

        Returns:
            'DroneSnapshot': a snapshot from a live drone.
        """
        return cls(
            id=drone.id,
            state=drone.state,
            zone=drone.zone,
            transit=TransitSnapshot.from_transit(drone.transit),
        )


class Network:
    """Store zones, connections, and fast adjacency lookups."""
    def __init__(
            self,
            zones: dict[str, Zone],
            connections: dict[str, Connection],
            start_zone: Zone,
            end_zone: Zone
    ) -> None:
        """Create a network from validated zones and connections.
        Args:
            zones (dict[str, Zone]): Zones that make up the network or path.
            connections (dict[str, Connection]): Connections that make up
                the network or path.
            start_zone (Zone): Starting zone of the network.
            end_zone (Zone): Destination zone of the network.
        """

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
        """Add a zone and initialise its adjacency list.
        Args:
            new_zone (Zone): Zone to add to the network.
        """
        if self.zones.get(new_zone.name) is not None:
            raise ValueError(
                f"A zone with the name '{new_zone.name}' already exists"
            )

        self.zones[new_zone.name] = new_zone
        self.adjacency[new_zone.name] = []

    def add_connection(self, new_connection: Connection) -> None:
        """Add a connection between two existing zones.
        Args:
            new_connection (Connection): Connection to add to the network.
        """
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
        """Return a zone by name or raise an informative error.
        Args:
            zone_name (str): Name of the zone to retrieve or check.

        Returns:
            Zone: a zone by name or raise an informative error.
        """
        zone: Zone | None = self.zones.get(zone_name)
        if zone is None:
            raise ValueError(f"Can't find zone {zone_name} in the network")
        else:
            return zone

    def get_connections_from_zone(self, zone: Zone) -> list[Connection]:
        """Return every connection attached to ``zone``.
        Args:
            zone (Zone): Zone involved in the operation.

        Returns:
            list[Connection]: every connection attached to ``zone``.
        """

        connections: list[Connection] | None = self.adjacency.get(zone.name)
        if connections is None:
            raise ValueError(f"Can't find zone {zone.name} in the network")
        else:
            return connections

    def get_connection(self, connection_name: str) -> Connection:
        """Return a connection by name or raise an informative error.
        Args:
            connection_name (str): Name of the connection to retrieve or check.

        Returns:
            Connection: a connection by name or raise an informative error.
        """

        connection: Connection | None = self.connections.get(connection_name)
        if connection is None:
            raise ValueError(
                f"Cant find connection {connection_name} "
                "in the network"
            )
        return connection

    def has_zone(self, zone_name: str) -> bool:
        """Return whether a zone with this name exists.
        Args:
            zone_name (str): Name of the zone to retrieve or check.

        Returns:
            bool: whether a zone with this name exists.
        """

        return zone_name in self.zones

    def has_connection(self, connection_name: str) -> bool:
        """Return whether a connection with this name exists.
        Args:
            connection_name (str): Name of the connection to retrieve or check.

        Returns:
            bool: whether a connection with this name exists.
        """
        return connection_name in self.connections

    def print_network(self) -> None:
        """Print a human-readable representation of the network."""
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
