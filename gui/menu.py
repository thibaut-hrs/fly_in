from pathlib import Path
import pygame
from collections.abc import Callable


class MapSelectionMenu:
    """Menu allowing the user to select a map by difficulty."""

    DIFFICULTIES = ("easy", "medium", "hard", "challenger")

    BACKGROUND_COLOR = (25, 28, 38)
    TEXT_COLOR = (235, 238, 245)
    SECONDARY_TEXT_COLOR = (160, 170, 190)
    BUTTON_COLOR = (48, 55, 72)
    BUTTON_HOVER_COLOR = (68, 80, 105)
    SELECTED_COLOR = (55, 115, 160)
    BORDER_COLOR = (85, 100, 125)

    def __init__(
        self,
        screen: pygame.Surface,
        maps_directory: Path,
        on_play: Callable[[Path], None]
    ) -> None:
        """Initialize the map selection menu.
        Args:
        screen (pygame.Surface): Pygame surface used for rendering.
        maps_directory (Path): Directory containing map files grouped
            by difficulty.
        on_play (Callable[[Path], None]): Callback invoked when the user
            starts the selected map.
        """

        self.screen = screen
        self.maps_directory = maps_directory
        self.on_play = on_play

        self.title_font = pygame.font.Font(None, 56)
        self.subtitle_font = pygame.font.Font(None, 28)
        self.button_font = pygame.font.Font(None, 26)
        self.map_font = pygame.font.Font(None, 24)

        self.maps = self._load_maps()
        self.selected_difficulty = "easy"
        self.selected_map: Path | None = None

        self.difficulty_buttons: dict[str, pygame.Rect] = {}
        self.map_buttons: dict[Path, pygame.Rect] = {}

        self.play_button = pygame.Rect(0, 0, 200, 50)

        self._create_layout()

    def _load_maps(self) -> dict[str, list[Path]]:
        """Discover available maps in the difficulty directories.
        Returns:
            dict[str, list[Path]]: Discover available maps in the
                difficulty directories.
        """
        maps: dict[str, list[Path]] = {}

        for difficulty in self.DIFFICULTIES:
            difficulty_directory = self.maps_directory / difficulty

            if not difficulty_directory.is_dir():
                maps[difficulty] = []
                continue

            maps[difficulty] = sorted(
                difficulty_directory.glob("*.txt"),
                key=lambda path: path.name,
            )

        return maps

    def _create_layout(self) -> None:
        """Create the rectangles used by the menu buttons."""
        screen_width = self.screen.get_width()
        screen_height = self.screen.get_height()

        button_width = 200
        button_height = 48
        button_gap = 20

        total_width = (
            len(self.DIFFICULTIES) * button_width
            + (len(self.DIFFICULTIES) - 1) * button_gap
        )

        start_x = (screen_width - total_width) // 2
        button_y = 180

        for index, difficulty in enumerate(self.DIFFICULTIES):
            x = start_x + index * (button_width + button_gap)

            self.difficulty_buttons[difficulty] = pygame.Rect(
                x, button_y, button_width, button_height
            )

        self._create_map_buttons()

        self.play_button.centerx = screen_width // 2
        self.play_button.y = screen_height - 100

    def _create_map_buttons(self) -> None:
        """Create a button for each map of the selected difficulty."""
        self.map_buttons.clear()

        screen_width = self.screen.get_width()
        button_width = min(600, screen_width - 100)
        button_height = 42
        button_gap = 10

        start_x = (screen_width - button_width) // 2
        start_y = 300

        for index, map_path in enumerate(
            self.maps[self.selected_difficulty]
        ):
            y = start_y + index * (button_height + button_gap)

            self.map_buttons[map_path] = pygame.Rect(
                start_x, y, button_width, button_height
            )

    def handle_event(self, event: pygame.event.Event) -> None:
        """Handle events relevant to the menu.
        Args:
            event (pygame.event.Event): Pygame event to process.
        """
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return

        for difficulty, rect in self.difficulty_buttons.items():
            if rect.collidepoint(event.pos):
                self.selected_difficulty = difficulty
                self.selected_map = None
                self._create_map_buttons()
                return

        for map_path, rect in self.map_buttons.items():
            if rect.collidepoint(event.pos):
                self.selected_map = map_path
                return

        if self.play_button.collidepoint(event.pos):
            if self.selected_map is not None:
                self.on_play(self.selected_map)

    def draw(self) -> None:
        """Draw the complete map selection menu."""
        self.screen.fill(self.BACKGROUND_COLOR)

        self._draw_title()
        self._draw_difficulty_buttons()
        self._draw_map_list()
        self._draw_play_button()

    def _draw_title(self) -> None:
        """Draw the title and subtitle."""
        screen_width = self.screen.get_width()

        title = self.title_font.render("FLY IN", True, self.TEXT_COLOR)
        subtitle = self.subtitle_font.render(
            "DRONE SIMULATION", True, self.SECONDARY_TEXT_COLOR
        )

        self.screen.blit(
            title,
            title.get_rect(center=(screen_width // 2, 65)),
        )
        self.screen.blit(
            subtitle,
            subtitle.get_rect(center=(screen_width // 2, 112)),
        )

    def _draw_difficulty_buttons(self) -> None:
        """Draw the difficulty selection buttons."""
        mouse_position = pygame.mouse.get_pos()

        for difficulty, rect in self.difficulty_buttons.items():
            if difficulty == self.selected_difficulty:
                color = self.SELECTED_COLOR
            elif rect.collidepoint(mouse_position):
                color = self.BUTTON_HOVER_COLOR
            else:
                color = self.BUTTON_COLOR

            pygame.draw.rect(
                self.screen, color, rect, border_radius=8
            )

            label = difficulty.upper().replace("_", " ")
            text = self.button_font.render(label, True, self.TEXT_COLOR)

            self.screen.blit(text, text.get_rect(center=rect.center))

    def _draw_map_list(self) -> None:
        """Draw the maps available for the selected difficulty."""
        screen_width = self.screen.get_width()

        heading = self.subtitle_font.render(
            "AVAILABLE MAPS", True, self.TEXT_COLOR
        )
        self.screen.blit(
            heading,
            heading.get_rect(center=(screen_width // 2, 260)),
        )

        if not self.map_buttons:
            message = self.map_font.render(
                "No maps available for this difficulty.",
                True,
                self.SECONDARY_TEXT_COLOR,
            )
            self.screen.blit(
                message,
                message.get_rect(center=(screen_width // 2, 330)),
            )
            return

        mouse_position = pygame.mouse.get_pos()

        for map_path, rect in self.map_buttons.items():
            if map_path == self.selected_map:
                color = self.SELECTED_COLOR
            elif rect.collidepoint(mouse_position):
                color = self.BUTTON_HOVER_COLOR
            else:
                color = self.BUTTON_COLOR

            pygame.draw.rect(
                self.screen, color, rect, border_radius=6
            )

            label = map_path.stem.replace("_", " ").title()
            text = self.map_font.render(label, True, self.TEXT_COLOR)

            self.screen.blit(
                text,
                text.get_rect(center=rect.center),
            )

    def _draw_play_button(self) -> None:
        """Draw the play button, disabled until a map is selected."""
        mouse_position = pygame.mouse.get_pos()

        if self.selected_map is None:
            color = (55, 60, 72)
            text_color = (125, 130, 145)
        elif self.play_button.collidepoint(mouse_position):
            color = (70, 155, 110)
            text_color = self.TEXT_COLOR
        else:
            color = (55, 130, 90)
            text_color = self.TEXT_COLOR

        pygame.draw.rect(
            self.screen, color, self.play_button, border_radius=8
        )

        text = self.button_font.render("PLAY", True, text_color)

        self.screen.blit(
            text,
            text.get_rect(center=self.play_button.center),
        )
