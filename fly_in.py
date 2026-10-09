from parser import ConfigParser, ZoneDefinition
from exceptions import ConfigError


if __name__ == "__main__":
    hub_str = "hub: delta 10 10 [color=green zone=blocked max_drones=9]"
    parser = ConfigParser()
    try:
        hub: ZoneDefinition = parser._parse_hub(hub_str, 5)
        print(hub)
    except ConfigError as e:
        print(f"error: {e}")
