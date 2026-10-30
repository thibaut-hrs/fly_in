from parser import ConfigParser
from models import Network
from exceptions import ConfigError
from simulation import Simulation


if __name__ == "__main__":
    parser = ConfigParser()
    try:
        parsed_config = parser.parse("maps/easy/01_linear_path.txt")
        network: Network = parser.build_network(parsed_config)
        network.print_network()
        print()

        simulation = Simulation(network, parsed_config.nb_drones)

        simulation.run()

    except ConfigError as e:
        print(f"error: {e}")
