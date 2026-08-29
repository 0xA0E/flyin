This project has been created as part of the 42 curriculum by abel-hac.

## Description
**Fly-in** is an algorithmic simulation project designed to efficiently route a fleet of autonomous drones through a network of connected hubs. The program parses a custom configuration file defining nodes, edges, zone capacities, and restrictions, and then computes the optimal turn-by-turn routing to transport all drones from the start zone to the end zone in the fewest turns possible without causing traffic deadlocks.

## Instructions
- run with: make run ARGS="path_to_map_file"

### Prerequisites
- Python 3.10+
- `make`

### Installation
Run the following command to install required development and linting dependencies (`flake8`, `mypy`):
```bash
make install
