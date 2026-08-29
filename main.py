import sys
from parser import Parser, ParserError
from engine import SimulationEngine


def main() -> None:
    """Main execution point for the Fly-in project."""
    if len(sys.argv) < 2:
        print('Usage: make run ARGS="<map_file.txt>"')
        sys.exit(1)

    filepath = sys.argv[1]

    try:
        parser = Parser(filepath)
        sim_map = parser.parse()

        engine = SimulationEngine(sim_map)
        engine.run()

    except ParserError as e:
        print(f"Parsing Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Simulation Error: {e}")
        sys.exit(1)
    except BaseException as e:
        print(f"Program Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
