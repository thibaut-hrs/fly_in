import pygame
from pathlib import Path
from .menu import MapSelectionMenu


class App:
    """Main application responsible for the Pygame window and event loop."""

    WINDOW_WIDTH = 1280
    WINDOW_HEIGHT = 720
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

        self.menu = MapSelectionMenu(self.screen, maps_directory)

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
        """Draw the current screen."""
        self.menu.draw()

    def _quit(self) -> None:
        """Cleanly shut down Pygame."""
        pygame.quit()
