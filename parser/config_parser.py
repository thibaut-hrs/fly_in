from enum import Enum
from .definitions import ParsedConfig


class ParserSection(Enum):
    HEADER = 1
    ZONES = 2
    CONNECTIONS = 3


class ConfigParser:
    def __init__(self):
        pass

    def parse(filename: str) -> ParsedConfig:
        with open(filename) as f:
            lines: list[str] = f.readlines()
            section: ParserSection | None = None

            for line_number, line in enumerate(lines, start=1):

                if (
                    line.startswith("nb_drones")
                    or line.startswith("start_hub")
                    or line.startswith("end_hub"):
                ):

                elif line == "zones:":
                    section = ParserSection.ZONES

                elif line == "connections:":
                    section = ParserSection.CONNECTIONS

                