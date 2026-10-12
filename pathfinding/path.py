from models import Zone, Connection


class Path:
    def __init__(
        self,
        zones: list[Zone],
        connections: list[Connection],
        cost: int,
    ) -> None:
        self.zones = zones
        self.connections = connections
        self.cost = cost
