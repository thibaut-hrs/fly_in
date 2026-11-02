import pygame
from pathlib import Path
from .menu import MapSelectionMenu
from parser import ConfigParser
from .network_renderer import NetworkRenderer
from simulation import Simulation
from models import Network


class App:
    """Main application responsible for the Pygame window and event loop."""

    WINDOW_WIDTH = 1900
    WINDOW_HEIGHT = 1000
    WINDOW_TITLE = "Fly In - Drone Simulation"
    FPS = 60

    def __init__(self) -> None:
        """Initialize the application."""
        pygame.init()

        self.screen = pygame.display.set_mode(
            (self.WINDOW_WIDTH, self.WINDOW_HEIGHT)
        )
        pygame.display.set_caption(self.WINDOW_TITLE)

        self.clock = pygame.time.Clock()
        self.running = False

        project_root = Path(__file__).resolve().parent.parent
        maps_directory = project_root / "maps"

        self.network: Network | None = None
        self.starting_drones = 0
        self.error_message: str | None = None

        self.menu = MapSelectionMenu(
            self.screen,
            maps_directory,
            self._load_selected_map,
        )

        self.renderer: NetworkRenderer | None = None

        self.simulation: Simulation | None = None
        self.simulation_finished = False

        self.auto_playing = False
        self.turn_interval_ms = 1000
        self.last_turn_time = 0

        self.control_font = pygame.font.Font(None, 28)

        self.next_turn_button = pygame.Rect(30, 900, 150, 40)
        self.play_pause_button = pygame.Rect(195, 900, 150, 40)
        self.menu_button = pygame.Rect(360, 900, 120, 40)

        self.animation_duration_ms = 600
        self.animation_start_time = 0

        self.animation_start_positions: (
            dict[str, tuple[float, float]] | None
        ) = None
        self.animation_end_positions: (
            dict[str, tuple[float, float]] | None
        ) = None
        self.visual_positions: dict[str, tuple[float, float]] | None = None

    def run(self) -> None:
        """Run the main application loop."""
        self.running = True

        while self.running:
            self._handle_events()
            self._update()
            self._draw()

            self.clock.tick(self.FPS)

        self._quit()

    def _handle_events(self) -> None:
        """Handle window, menu, and simulation-control events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif self.renderer is None:
                self.auto_playing = False
                self.renderer = None
                self.simulation = None
                self.simulation_finished = False
                self._reset_animation()
                self.menu.handle_event(event)

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.next_turn_button.collidepoint(event.pos):
                    self._advance_turn()

                elif self.play_pause_button.collidepoint(event.pos):
                    if not self.simulation_finished:
                        self.auto_playing = not self.auto_playing
                        self.last_turn_time = pygame.time.get_ticks()

                elif self.menu_button.collidepoint(event.pos):
                    self.auto_playing = False
                    self.renderer = None
                    self.simulation = None
                    self.simulation_finished = False

    def _update(self) -> None:
        """Advance animation or automatic simulation playback."""
        if self.animation_start_positions is not None:
            self._update_animation()
            return

        if not self.auto_playing:
            return

        if self.simulation_finished:
            self.renderer = None

        current_time = pygame.time.get_ticks()

        if current_time - self.last_turn_time >= self.turn_interval_ms:
            self._advance_turn()
            self.last_turn_time = current_time

    def _reset_animation(self) -> None:
        """Clear all state used to interpolate drone positions."""
        self.animation_start_positions = None
        self.animation_end_positions = None
        self.visual_positions = None
        self.animation_start_time = 0

    def _draw(self) -> None:
        """Draw either the map selector or the active simulation."""
        if self.renderer is None:
            self.menu.draw()
        else:
            drones = self.simulation.drones if self.simulation else []

            self.renderer.draw(
                drones,
                self.visual_positions,
            )

            self._draw_simulation_controls()

        pygame.display.flip()

    def _draw_simulation_controls(self) -> None:
        """Draw simulation controls and the current turn status."""
        buttons = [
            (self.next_turn_button, "Next turn"),
            (
                self.play_pause_button,
                "Pause" if self.auto_playing else "Play",
            ),
            (self.menu_button, "Menu"),
        ]

        for rect, label in buttons:
            pygame.draw.rect(
                self.screen,
                (55, 65, 80),
                rect,
                border_radius=6,
            )

            pygame.draw.rect(
                self.screen,
                (180, 190, 205),
                rect,
                width=2,
                border_radius=6,
            )

            text = self.control_font.render(
                label,
                True,
                (245, 245, 245),
            )

            self.screen.blit(text, text.get_rect(center=rect.center))

        if self.simulation is not None:
            status = (
                f"Finished ({self.simulation.current_turn} Turns)"
                if self.simulation_finished
                else f"Turn: {self.simulation.current_turn}"
            )

            status_text = self.control_font.render(
                status,
                True,
                (245, 245, 245),
            )

            self.screen.blit(status_text, (520, 910))

            if len(self.simulation.drones) > 1000:
                self._draw_overpopulation_warning()

    def _draw_overpopulation_warning(self) -> None:
        """Draw a warning if a map has too may drones"""
        rect = pygame.Rect(30, 950, 650, 40)
        pygame.draw.rect(
            self.screen,
            (228, 60, 60),
            rect,
            border_radius=6
        )

        pygame.draw.rect(
            self.screen,
            (165, 0, 0),
            rect,
            width=2,
            border_radius=6
        )

        font = pygame.font.Font(None, 28)
        text = font.render(
            "Warning: too many drones can cause performance issues",
            True,
            (236, 236, 236)
        )

        self.screen.blit(text, text.get_rect(center=rect.center))

    def _quit(self) -> None:
        """Cleanly shut down Pygame."""
        pygame.quit()

    def _load_selected_map(self, map_path: Path) -> None:
        """Parse a map and create its renderer and simulation.
        Args:
        map_path (Path): Path to the selected map file.
        """
        try:
            self._reset_animation()

            parser = ConfigParser()

            config = parser.parse(str(map_path))
            network = parser.build_network(config)

            self.network = network
            self.starting_drones = config.nb_drones
            self.error_message = None

            print(map_path)
            self.renderer = NetworkRenderer(
                self.screen,
                network,
                map_path.stem.replace("_", " ").title()
            )

            print(f"Map loaded: {map_path.name}")
            print(f"Number of drones: {self.starting_drones}")
            print(f"Number of zones: {len(network.zones)}")
            print(f"Number of connections: {len(network.connections)}")
            print(f"Start zone: {network.start_zone.name}")
            print(f"End zone: {network.end_zone.name}")

            self.simulation = Simulation(
                network,
                config.nb_drones,
            )
            self.simulation_finished = self.simulation.is_finished()

        except Exception as error:
            self.network = None
            self.error_message = str(error)
            print(f"Failed to load map: {error}")

    def _advance_turn(self) -> None:
        """Run one simulation turn and start its visual animation."""
        if self.simulation is None or self.simulation_finished:
            return

        renderer = self.renderer
        if renderer is None:
            return

        # Do not start a new turn while the previous one is animated.
        if self.animation_start_positions is not None:
            return

        # Record the visual position before the turn.
        self.animation_start_positions = (
            renderer.get_drone_positions(self.simulation.drones)
        )

        # Advance the simulation state.
        self.simulation.step()

        # Record the logical position after the turn.
        self.animation_end_positions = (
            renderer.get_drone_positions(self.simulation.drones)
        )

        self.animation_start_time = pygame.time.get_ticks()
        self.visual_positions = self.animation_start_positions

        self.simulation_finished = self.simulation.is_finished()

        if self.simulation_finished:
            self.auto_playing = False
            print("Simulation finished.")

    def _update_animation(self) -> None:
        """Interpolate drone positions until the current animation ends."""
        if self.animation_start_positions is None:
            return

        elapsed = pygame.time.get_ticks() - self.animation_start_time
        progress = min(elapsed / self.animation_duration_ms, 1.0)

        # Ease in and out for smoother departures and arrivals.
        progress = progress * progress * (3 - 2 * progress)

        start_positions = self.animation_start_positions
        end_positions = self.animation_end_positions

        if end_positions is None:
            self._reset_animation()
            return

        self.visual_positions = {}

        for drone_id, end in end_positions.items():
            start = start_positions.get(drone_id, end)

            x = start[0] + progress * (end[0] - start[0])
            y = start[1] + progress * (end[1] - start[1])

            self.visual_positions[drone_id] = (x, y)

        if elapsed >= self.animation_duration_ms:
            self.visual_positions = end_positions
            self.animation_start_positions = None
            self.animation_end_positions = None
