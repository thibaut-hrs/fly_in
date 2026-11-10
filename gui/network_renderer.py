import pygame
from models import Network, Zone, ZoneType
import math
from models import Drone, DroneState
from pathlib import Path
import random


class NetworkRenderer:
    """Draw a network and animate drone positions with Pygame."""
    BACKGROUND_COLOR = (24, 28, 36)
    CONNECTION_COLOR = (115, 125, 140)
    TEXT_COLOR = (240, 240, 240)
    START_COLOR = (70, 200, 120)
    END_COLOR = (245, 190, 70)

    NODE_RADIUS = 22
    MAP_PADDING = 60
    HEADER_HEIGHT = 70

    ZONE_TYPE_COLORS = {
        ZoneType.NORMAL: (90, 155, 235),
        ZoneType.BLOCKED: (100, 100, 100),
        ZoneType.RESTRICTED: (225, 100, 100),
        ZoneType.PRIORITY: (190, 120, 235),
    }

    DRONE_RADIUS = 9

    DRONE_IMAGES = [
        "drone_dark_blue.png",
        "drone_green.png",
        "drone_lila.png",
        "drone_navy.png",
        "drone_orange.png",
        "drone_pink.png",
        "drone_purple.png",
        "drone_red.png",
        "drone_sky_blue.png",
        "drone_yellow.png"
    ]

    BG_IMAGES = [
        "ig_bg_1.png",
        "ig_bg_2.png",
        "ig_bg_3.png"
    ]

    DRONE_SIZE = 60

    HUB_IMG = "hub.png"
    RESTRICTED_HUB_IMG = "hub_restricted.png"
    PRIORITY_HUB_IMG = "hub_priority.png"
    BLOCKED_HUB_IMG = "hub_blocked.png"
    START_HUB_IMG = "hub_start.png"
    END_HUB_IMG = "hub_end.png"

    START_END_hub_size = 120
    hub_size = 90

    def __init__(
        self,
        screen: pygame.Surface,
        network: Network,
        map_name: str
    ) -> None:
        """Initialise drawing assets for one network map.
        Args:
        screen (pygame.Surface): Pygame surface used for rendering.
        network (Network): Drone network used by the operation.
        map_name (str): Display name of the map.
    """
        self.screen = screen
        self.network = network
        self.map_name = map_name

        self.min_x = min(zone.x for zone in network.zones.values())
        self.max_x = max(zone.x for zone in network.zones.values())
        self.min_y = min(zone.y for zone in network.zones.values())
        self.max_y = max(zone.y for zone in network.zones.values())

        self.drone_size = 60
        self.hub_size = 130
        self.start_end_hub_size = 160

        self.width = self.max_x - self.min_x
        if self.width >= 12:
            self.drone_size = 30
            self.hub_size = 65
            self.start_end_hub_size = 80

        self.font = pygame.font.Font(None, 24)
        self.title_font = pygame.font.Font(None, 36)

        self.positions: dict[str, tuple[int, int]] = {}

        images_directory = Path(__file__).resolve().parent / "images"

        self.drone_images = [
            pygame.transform.smoothscale(
                pygame.image.load(images_directory / filename).convert_alpha(),
                (self.drone_size, self.drone_size),
            )
            for filename in self.DRONE_IMAGES
        ]

        self.background = pygame.transform.scale(
            pygame.image.load(
                images_directory / random.choice(self.BG_IMAGES)), (1900, 1000)
        )

        self.hub_image = pygame.transform.scale(
            pygame.image.load(images_directory / self.HUB_IMG),
            (self.hub_size, self.hub_size)
        )
        self.restricted_hub_image = pygame.transform.scale(
            pygame.image.load(images_directory / self.RESTRICTED_HUB_IMG),
            (self.hub_size, self.hub_size)
        )
        self.blocked_hub_image = pygame.transform.scale(
            pygame.image.load(images_directory / self.BLOCKED_HUB_IMG),
            (self.hub_size, self.hub_size)
        )
        self.priority_hub_image = pygame.transform.scale(
            pygame.image.load(images_directory / self.PRIORITY_HUB_IMG),
            (self.hub_size, self.hub_size)
        )
        self.start_hub_image = pygame.transform.scale(
            pygame.image.load(images_directory / self.START_HUB_IMG),
            (self.start_end_hub_size, self.start_end_hub_size)
        )
        self.end_hub_image = pygame.transform.scale(
            pygame.image.load(images_directory / self.END_HUB_IMG),
            (self.start_end_hub_size, self.start_end_hub_size)
        )

    def draw(
        self,
        drones: list[Drone] | None = None,
        visual_positions: dict[str, tuple[float, float]] | None = None,
    ) -> None:
        """Draw the map, its connections, and optional drones.
        Args:
        drones (list[Drone] | None): Drones whose states are used by
            the operation.
        visual_positions (dict[str, tuple[float, float]] | None):
            Optional drone positions used for the current animation frame.
        """
        self.screen.blit(self.background, (0, 0))
        self._draw_title()

        self.positions = self._get_screen_positions()

        self._draw_connections(self.positions)
        self._draw_zones(self.positions)

        if drones is not None:
            self._draw_drones(drones, visual_positions)

    def _draw_title(self) -> None:
        """Draw the current map name in the header."""
        title = self.title_font.render(
            f"MAP: {self.map_name}",
            True,
            self.TEXT_COLOR,
        )
        self.screen.blit(title, (30, 25))

    def _get_screen_positions(self) -> dict[str, tuple[int, int]]:
        """Scale network coordinates to fit the visible drawing area.
        Returns:
        dict[str, tuple[int, int]]: Scale network coordinates to fit
        the visible drawing area.
        """
        screen_width, screen_height = self.screen.get_size()

        map_left = self.MAP_PADDING
        map_top = self.HEADER_HEIGHT + self.MAP_PADDING
        map_width = screen_width - 2 * self.MAP_PADDING
        map_height = screen_height - map_top - self.MAP_PADDING

        zones = list(self.network.zones.values())

        # Avoid division by zero if all zones share one coordinate.
        x_range = max(self.max_x - self.min_x, 1)
        y_range = max(self.max_y - self.min_y, 1)

        usable_width = max(map_width - 2 * self.NODE_RADIUS, 1)
        usable_height = max(map_height - 2 * self.NODE_RADIUS, 1)

        # Keep the same scale on both axes to preserve proportions.
        scale = min(
            usable_width / x_range,
            usable_height / y_range,
        )

        graph_width = (self.max_x - self.min_x) * scale
        graph_height = (self.max_y - self.min_y) * scale

        offset_x = map_left + (map_width - graph_width) / 2
        offset_y = map_top + (map_height - graph_height) / 2

        positions: dict[str, tuple[int, int]] = {}

        for zone in zones:
            screen_x = offset_x + (zone.x - self.min_x) * scale

            # Invert Y because screen coordinates increase downward.
            screen_y = offset_y + (self.max_y - zone.y) * scale

            positions[zone.name] = (
                round(screen_x),
                round(screen_y),
            )

        return positions

    def get_drone_positions(
        self,
        drones: list[Drone],
    ) -> dict[str, tuple[float, float]]:
        """Return display positions for drones in zones or in transit.
        Args:
        drones (list[Drone]): Drones whose states are used by the operation.

    Returns:
        dict[str, tuple[float, float]]: display positions for drones in
            zones or in transit.
        """
        positions: dict[str, tuple[float, float]] = {}

        for drone in drones:
            if drone.state == DroneState.IN_TRANSIT:
                if drone.transit is None:
                    continue

                origin = self.positions[drone.transit.origin.name]
                destination = self.positions[drone.transit.destination.name]

                connection_drones = [
                    other for other in drones
                    if other.transit is not None
                    and other.transit.connection == drone.transit.connection
                ]

                index = connection_drones.index(drone)
                count = len(connection_drones)
                t = (index + 0.5) / count

                x = origin[0] + t * (destination[0] - origin[0])
                y = origin[1] + t * (destination[1] - origin[1])

            else:
                if drone.zone is None:
                    continue

                zone_drones = [
                    other for other in drones
                    if other.state != DroneState.IN_TRANSIT
                    and other.zone == drone.zone
                ]

                index = zone_drones.index(drone)
                count = len(zone_drones)
                center_x, center_y = self.positions[drone.zone.name]

                if count == 1:
                    x, y = center_x, center_y
                else:
                    angle = 2 * math.pi * index / count
                    x = center_x + 27 * math.cos(angle)
                    y = center_y + 27 * math.sin(angle)

            positions[str(drone.id)] = (x, y)

        return positions

    def _draw_connections(
        self,
        positions: dict[str, tuple[int, int]],
    ) -> None:
        """Draw every connection and its optional capacity label.
        Args:
            positions (dict[str, tuple[int, int]]): Mapping of zone
            names to their screen coordinates.
        """
        for connection in self.network.connections.values():
            start = positions[connection.zone_a.name]
            end = positions[connection.zone_b.name]

            pygame.draw.line(
                self.screen,
                self.CONNECTION_COLOR,
                start,
                end,
                width=3,
            )

            # Show the capacity when it is greater than one.
            if connection.max_link_capacity > 1:
                midpoint = (
                    (start[0] + end[0]) // 2,
                    (start[1] + end[1]) // 2,
                )

                text = str(connection.max_link_capacity)
                if len(text) > 10:
                    text = text[:10] + "..."
                capacity_text = self.font.render(
                    text,
                    True,
                    self.TEXT_COLOR,
                )

                self.screen.blit(
                    capacity_text,
                    (midpoint[0] + 5, midpoint[1] + 5),
                )

    def _get_zone_color(self, zone: Zone) -> tuple[int, int, int]:
        """Return the configured or default colour for a zone.
        Args:
            zone (Zone): Zone involved in the operation.

        Returns:
            tuple[int, int, int]: the configured or default colour for a zone.
        """
        if zone.color:
            try:
                color = pygame.Color(zone.color)
                return color.r, color.g, color.b
            except ValueError:
                pass

        return self.ZONE_TYPE_COLORS.get(
            zone.zone_type,
            self.ZONE_TYPE_COLORS[ZoneType.NORMAL],
        )

    def _draw_zones(
        self,
        positions: dict[str, tuple[int, int]],
    ) -> None:
        """Draw every zone, its border, and its name.
        Args:
        positions (dict[str, tuple[int, int]]): Mapping of zone names to
            their screen coordinates.
        """
        for zone in self.network.zones.values():
            position = positions[zone.name]
            color = self._get_zone_color(zone)

            if (
                zone != self.network.start_zone
                and zone != self.network.end_zone
            ):
                if zone.zone_type == ZoneType.RESTRICTED:
                    image = self.restricted_hub_image.copy()
                elif zone.zone_type == ZoneType.BLOCKED:
                    image = self.blocked_hub_image.copy()
                elif zone.zone_type == ZoneType.PRIORITY:
                    image = self.priority_hub_image.copy()
                else:
                    image = self.hub_image.copy()

                pixelarray = pygame.PixelArray(image)
                pixelarray.replace((255, 0, 0), color, distance=0.2)
                del pixelarray

            else:
                if zone == self.network.start_zone:
                    image = self.start_hub_image
                else:
                    image = self.end_hub_image

            image_rect = image.get_rect(center=position)

            self.screen.blit(image, image_rect)


            text: str = zone.name
            if len(text) > 20:
                text = text[:20] + "..."
            label = self.font.render(
                text,
                True,
                self.TEXT_COLOR,
            )

            label_rect = label.get_rect(
                midtop=(
                    position[0],
                    position[1] + self.NODE_RADIUS + (
                        45 if self.width < 12 else 15
                    ),
                )
            )

            self.screen.blit(label, label_rect)

    def _draw_drones(
        self,
        drones: list[Drone],
        visual_positions: dict[str, tuple[float, float]] | None = None,
    ) -> None:
        """Draw drone sprites at logical or animated positions.
        Args:
        drones (list[Drone]): Drones whose states are used by the operation.
        visual_positions (dict[str, tuple[float, float]] | None): Optional
            drone positions used for the current animation frame.
        """
        logical_positions = (
            visual_positions
            if visual_positions is not None
            else self.get_drone_positions(drones)
        )

        for index, drone in enumerate(drones):
            x, y = logical_positions[str(drone.id)]
            x, y = round(x), round(y)

            image = self.drone_images[index % len(self.drone_images)]

            image_rect = image.get_rect(center=(x, y))

            self.screen.blit(image, image_rect)

            label = self.font.render(str(drone.id), True, self.TEXT_COLOR)
            self.screen.blit(
                label,
                (x + self.DRONE_RADIUS + 3, y - label.get_height() // 2),
            )
