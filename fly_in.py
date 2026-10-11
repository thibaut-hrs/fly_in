from parser import ConfigParser
from models import Network
from exceptions import ConfigError


if __name__ == "__main__":
    parser = ConfigParser()
    try:
        parsed_config = parser.parse("maps/easy/02_simple_fork.txt")
        network: Network = parser.build_network(parsed_config)
        network.print_network()
    except ConfigError as e:
        print(f"error: {e}")
