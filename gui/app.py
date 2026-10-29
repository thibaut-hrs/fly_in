import pygame
from pathlib import Path
from .menu import MapSelectionMenu
from parser import ConfigParser
from .network_renderer import NetworkRenderer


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

        self.network = None
        self.starting_drones = 0
        self.error_message = None

        self.menu = MapSelectionMenu(
            self.screen,
            maps_directory,
            self._load_selected_map,
)

        self.renderer: NetworkRenderer | None = None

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
        """Process Pygame events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            else:
                self.menu.handle_event(event)

    def _update(self) -> None:
        """Update the application state."""
        pass

    def _draw(self) -> None:
        if self.renderer is not None:
            self.renderer.draw()
        else:
            self.menu.draw()

        pygame.display.flip()

    def _quit(self) -> None:
        """Cleanly shut down Pygame."""
        pygame.quit()

    def _load_selected_map(self, map_path: Path) -> None:
        try:
            parser = ConfigParser()

            config = parser.parse(str(map_path))
            network = parser.build_network(config)

            self.network = network
            self.starting_drones = config.nb_drones
            self.error_message = None

            self.renderer = NetworkRenderer(self.screen, network)

            print(f"Map loaded: {map_path.name}")
            print(f"Number of drones: {self.starting_drones}")
            print(f"Number of zones: {len(network.zones)}")
            print(f"Number of connections: {len(network.connections)}")
            print(f"Start zone: {network.start_zone.name}")
            print(f"End zone: {network.end_zone.name}")

        except Exception as error:
            self.network = None
            self.error_message = str(error)
            print(f"Failed to load map: {error}")
