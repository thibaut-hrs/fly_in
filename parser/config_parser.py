from enum import Enum
from .definitions import ParsedConfig, ZoneDefinition, ConnectionDefinition
from exceptions import ConfigError
from models import ZoneType


class ParserSection(Enum):
    HEADER = 1
    ZONES = 2
    CONNECTIONS = 3


class ConfigParser:
    def parse(self, filename: str) -> ParsedConfig:
        with open(filename) as f:
            lines: list[str] = f.readlines()
            section: ParserSection = ParserSection.HEADER

            nb_drones: int | None = None
            start_hub: ZoneDefinition | None = None
            end_hub: ZoneDefinition | None = None
            zones: list[ZoneDefinition] = []
            connections: list[ConnectionDefinition] = []

            for line_number, line in enumerate(lines, start=1):

                line = line.strip()

                if not line or line.startswith('#'):
                    continue

                elif line.startswith("nb_drones:"):
                    if section != ParserSection.HEADER:
                        raise ConfigError(
                            f"line {line_number}: bad positionning for nb_drones line"
                        )
                    if nb_drones is not None:
                        raise ConfigError(
                            f"line {line_number}: nb_drones already defined"
                        )
                    nb_drones = self._parse_nb_drones(line, line_number)

                elif line.startswith("start_hub:"):
                    if start_hub is not None:
                        raise ConfigError(
                            f"line {line_number}: start_hub already defined"
                        )
                    if section != ParserSection.HEADER:
                        raise ConfigError(
                            f"line {line_number}: bad positionning for start_hub line"
                        )
                    start_hub = self._parse_hub_endpoint(line, line_number)


                elif line.startswith("end_hub:"):
                    if end_hub is not None:
                        raise ConfigError(
                            f"line {line_number}: end_hub already defined"
                        )
                    if section != ParserSection.HEADER:
                        raise ConfigError(
                            f"line {line_number}: bad positionning for end_hub line"
                        )
                    self._parse_hub_endpoint(line, line_number)

                elif line.startswith("hub:"):
                    if section == ParserSection.CONNECTIONS:
                        raise ConfigError(
                            f"line {line_number}: bad positionning for connection line"
                        )
                    section = ParserSection.ZONES
                    zones.append(self._parse_hub(line, line_number))

                elif line.startswith("connection:"):
                    if section == ParserSection.HEADER:
                        raise ConfigError(
                            f"line {line_number}: bad positionning for connection line"
                        )
                    section = ParserSection.CONNECTIONS

                else:
                    raise ConfigError(
                        f"line {line_number}: invalid format"
                    )

            if nb_drones is None:
                raise ConfigError("Missing nb_drones")

            if start_hub is None:
                raise ConfigError("Missing start_hub")

            if end_hub is None:
                raise ConfigError("Missing end_hub")

    def _parse_nb_drones(self, line: str, line_number: int) -> int:
        parts: list[str] = line.split(":", 1)
        value_str: str = parts[1].strip()

        if not value_str:
            raise ConfigError(f"line {line_number}: missing value")

        try:
            value: int = int(value_str)
        except ValueError as e:
            raise ConfigError(
                f"line {line_number}: wrong value format ({value_str}), "
                "this should be a valid integer"
            ) from e

        if value <= 0:
            raise ConfigError(
                f"line {line_number}: nb_drones must be greater than 0"
            )

        return value

    def _parse_hub_endpoint(self, line: str, line_number: int) -> ZoneDefinition:
        parts: list[str] = line.split(":", 1)
        raw_args: str = parts[1].strip()

        if not raw_args:
            raise ConfigError(f"line {line_number}: missing value")

        arguments: list[str] = raw_args.split(maxsplit=3)
        if len(arguments) < 3:
            raise ConfigError(
                f"line {line_number}: wrong value format ({raw_args.strip()}), "
                "(correct format: 'start_hub: <name> <x> <y> [metadata]')"
            )

        name: str = arguments[0].strip()

        try:
            x: int = int(arguments[1])
            y: int = int(arguments[2])
            if x < 0 or y < 0:
                raise ValueError
        except ValueError as e:
            raise ConfigError(
                f"line {line_number}: coordinates must be valid integers "
                "equal or greater than 0"
            ) from e

        color: str | None = None

        if len(arguments) > 3:
            metadata = arguments[3]

            if not metadata.startswith("[") or not metadata.endswith("]"):
                raise ConfigError(
                    f"line {line_number}: starting hub metadata format must be "
                    "[color=<color>]"
                )

            metadata = metadata[1:-1]

            parts = metadata.split("=", 1)

            if len(parts) != 2 or parts[0] != "color" or not parts[1]:
                raise ConfigError(
                    f"line {line_number}: starting hub metadata format must be "
                    "[color=<color>]"
                )

            color = parts[1]

        hub = ZoneDefinition(name, x, y, ZoneType.NORMAL, color, 0)
            
        return hub

    def _parse_hub(self, line: str, line_number: int) -> ZoneDefinition:
        parts: list[str] = line.split(":", 1)
        raw_args: str = parts[1].strip()

        if not raw_args:
            raise ConfigError(f"line {line_number}: missing value")

        arguments: list[str] = raw_args.split(maxsplit=3)
        if len(arguments) < 3:
            raise ConfigError(
                f"line {line_number}: wrong value format ({raw_args.strip()}), "
                "(correct format: 'start_hub: <name> <x> <y> [metadata]')"
            )

        name: str = arguments[0].strip()

        try:
            x: int = int(arguments[1])
            y: int = int(arguments[2])
            if x < 0 or y < 0:
                raise ValueError
        except ValueError as e:
            raise ConfigError(
                f"line {line_number}: coordinates must be valid integers "
                "equal or greater than 0"
            ) from e

        zone_type: ZoneType = ZoneType.NORMAL
        color: str | None = None
        max_drones: int = 1

        if len(arguments) > 3:
            metadata = arguments[3]

            zone_defined: bool = False
            color_defined: bool = False
            max_drones_defined: bool = False

            if not metadata.startswith("[") or not metadata.endswith("]"):
                raise ConfigError(
                    f"line {line_number}: hub metadata format must be "
                    "[zone=<zone> color=<color> max_drones=<max_drones>]"
                )

            metadata = metadata[1:-1]

            metadata_parts = metadata.split()
            if len(metadata_parts) > 3:
                raise ConfigError(
                    f"line {line_number}: hub metadata format must be "
                    "[zone=<zone> color=<color> max_drones=<max_drones>]"
                )

            for part in metadata_parts:
                parameter: list[str] = part.split("=", 1)

                if (
                    len(parameter) != 2 or not parameter[1]
                    or (
                        parameter[0] != "zone"
                        and parameter[0] != "color"
                        and parameter[0] != "max_drones"
                    )
                ):
                    raise ConfigError(
                        f"line {line_number}: hub metadata format must be "
                        "[zone=<zone> color=<color> max_drones=<max_drones>]"
                    )

                if parameter[0] == "zone":
                    if zone_defined is True:
                        raise ConfigError(
                            f"line {line_number}: hub metadata format must be "
                            "[zone=<zone> color=<color> max_drones=<max_drones>]"
                        )
                    zone_defined = True
                    if parameter[1] == "normal":
                        zone_type = ZoneType.NORMAL
                    elif parameter[1] == "blocked":
                        zone_type = ZoneType.BLOCKED
                    elif parameter[1] == "restricted":
                        zone_type = ZoneType.RESTRICTED
                    elif parameter[1] == "priority":
                        zone_type = ZoneType.PRIORITY
                    else:
                        raise ConfigError(
                            f"line {line_number}: invalid zone type, "
                            "available zones are normal, blocked, restricted or priority"
                        )

                if parameter[0] == "color":
                    if color_defined is True:
                        raise ConfigError(
                            f"line {line_number}: hub metadata format must be "
                            "[zone=<zone> color=<color> max_drones=<max_drones>]"
                        )
                    color_defined = True
                    color = parameter[1]

                if parameter[0] == "max_drones":
                    if max_drones_defined is True:
                        raise ConfigError(
                            f"line {line_number}: hub metadata format must be "
                            "[zone=<zone> color=<color> max_drones=<max_drones>]"
                        )
                    max_drones_defined = True
                    try:
                        max_drones = int(parameter[1])
                        if max_drones < 1:
                            raise ValueError
                    except ValueError as e:
                        raise ConfigError(
                            f"line {line_number}: max_drones must be an integer "
                            "greater than 0"
                        ) from e

            hub = ZoneDefinition(name, x, y, zone_type, color, max_drones)

            return hub
