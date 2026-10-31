from models import Zone, Connection


class Path:
    """Represent a complete route and its total movement cost."""

    def __init__(
        self,
        zones: list[Zone],
        connections: list[Connection],
        cost: int,
    ) -> None:
        """Create a path from ordered zones and connections.
        Args:
            zones (list[Zone]): Zones that make up the network or path.
            connections (list[Connection]): Connections that make up
                the network or path.
            cost (int): Total movement cost of the path.
        """
        self.zones = zones
        self.connections = connections
        self.cost = cost
