from .app import App
from sys import stderr
from exceptions import ConfigError


def main() -> None:
    """Application entry point."""
    app = App()
    app.run()


if __name__ == "__main__":
    try:
        main()
    except ConfigError as e:
        print(f"Config error: {e}", file=stderr)
    except (EOFError, KeyboardInterrupt):
        print("Programm interrupted by user", file=stderr)
    except Exception as e:
        print(f"Unknown error: {e}", file=stderr)
