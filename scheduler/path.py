from models import Zone, Connection


class Path:
    """Represent a complete route and its total movement cost."""

    def __init__(
        self,
        zones: list[Zone],
        connections: list[Connection],
        cost: int,
    ) -> None:
        """Create a path from ordered zones and connections."""
        self.zones = zones
        self.connections = connections
        self.cost = cost
