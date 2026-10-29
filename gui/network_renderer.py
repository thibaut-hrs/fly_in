
import pygame

from models import Network, Zone, ZoneType


class NetworkRenderer:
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

    def __init__(
        self,
        screen: pygame.Surface,
        network: Network,
    ) -> None:
        self.screen = screen
        self.network = network

        self.font = pygame.font.Font(None, 24)
        self.title_font = pygame.font.Font(None, 36)

    def draw(self) -> None:
        self.screen.fill(self.BACKGROUND_COLOR)

        self._draw_title()

        positions = self._get_screen_positions()

        self._draw_connections(positions)
        self._draw_zones(positions)

    def _draw_title(self) -> None:
        title = self.title_font.render(
            "Network visualization",
            True,
            self.TEXT_COLOR,
        )
        self.screen.blit(title, (30, 25))

    def _get_screen_positions(self) -> dict[str, tuple[int, int]]:
        screen_width, screen_height = self.screen.get_size()

        map_left = self.MAP_PADDING
        map_top = self.HEADER_HEIGHT + self.MAP_PADDING
        map_width = screen_width - 2 * self.MAP_PADDING
        map_height = screen_height - map_top - self.MAP_PADDING

        zones = list(self.network.zones.values())

        min_x = min(zone.x for zone in zones)
        max_x = max(zone.x for zone in zones)
        min_y = min(zone.y for zone in zones)
        max_y = max(zone.y for zone in zones)

        # Avoid division by zero if all zones share one coordinate.
        x_range = max(max_x - min_x, 1)
        y_range = max(max_y - min_y, 1)

        usable_width = max(map_width - 2 * self.NODE_RADIUS, 1)
        usable_height = max(map_height - 2 * self.NODE_RADIUS, 1)

        # Keep the same scale on both axes to preserve proportions.
        scale = min(
            usable_width / x_range,
            usable_height / y_range,
        )

        graph_width = (max_x - min_x) * scale
        graph_height = (max_y - min_y) * scale

        offset_x = map_left + (map_width - graph_width) / 2
        offset_y = map_top + (map_height - graph_height) / 2

        positions: dict[str, tuple[int, int]] = {}

        for zone in zones:
            screen_x = offset_x + (zone.x - min_x) * scale

            # Invert Y because screen coordinates increase downward.
            screen_y = offset_y + (max_y - zone.y) * scale

            positions[zone.name] = (
                round(screen_x),
                round(screen_y),
            )

        return positions

    def _draw_connections(
        self,
        positions: dict[str, tuple[int, int]],
    ) -> None:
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

                capacity_text = self.font.render(
                    str(connection.max_link_capacity),
                    True,
                    self.TEXT_COLOR,
                )

                self.screen.blit(
                    capacity_text,
                    (midpoint[0] + 5, midpoint[1] + 5),
                )

    def _get_zone_color(self, zone: Zone) -> tuple[int, int, int]:
        if zone.color:
            try:
                return pygame.Color(zone.color)[:3]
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
        for zone in self.network.zones.values():
            position = positions[zone.name]
            color = self._get_zone_color(zone)

            pygame.draw.circle(
                self.screen,
                color,
                position,
                self.NODE_RADIUS,
            )

            # Highlight start and end zones with distinct borders.
            if zone == self.network.start_zone:
                border_color = self.START_COLOR
                border_width = 5
            elif zone == self.network.end_zone:
                border_color = self.END_COLOR
                border_width = 5
            else:
                border_color = self.TEXT_COLOR
                border_width = 2

            pygame.draw.circle(
                self.screen,
                border_color,
                position,
                self.NODE_RADIUS,
                width=border_width,
            )

            label = self.font.render(
                zone.name,
                True,
                self.TEXT_COLOR,
            )

            label_rect = label.get_rect(
                midtop=(
                    position[0],
                    position[1] + self.NODE_RADIUS + 5,
                )
            )

            self.screen.blit(label, label_rect)
