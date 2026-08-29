from typing import List, Dict, Tuple, Optional
from parser import SimulationMap


class Drone:
    """Represents an individual drone navigating the network."""
    def __init__(self, drone_id: int, current_zone: str):
        self.drone_id: int = drone_id
        self.name: str = f"D{drone_id}"
        self.current_zone: str = current_zone
        self.path: List[str] = []
        self.in_transit: bool = False
        self.transit_target: Optional[str] = None
        self.transit_connection: Optional[str] = None
        self.finished: bool = False


class SimulationEngine:
    """Handles pathfinding and turn-by-turn simulation."""

    COLORS = {
        "red": "\033[91m", "green": "\033[92m", "yellow": "\033[93m",
        "blue": "\033[94m", "gray": "\033[90m", "reset": "\033[0m"
    }

    def __init__(self, sim_map: SimulationMap):
        self.sim_map: SimulationMap = sim_map

        start_zone = sim_map.start_zone or ""
        drones = []
        for i in range(1, sim_map.nb_drones + 1):
            drones.append(Drone(i, start_zone))
        self.drones: List[Drone] = drones

        self.turn: int = 0
        self.adjacency_list: Dict[str, List[str]] = self._build_graph()

    def _build_graph(self) -> Dict[str, List[str]]:
        """Builds a bidirectional adjacency list for pathfinding."""
        graph: Dict[str, List[str]] = {
            name: [] for name in self.sim_map.zones
        }
        for conn in self.sim_map.connections:
            graph[conn.zone1].append(conn.zone2)
            graph[conn.zone2].append(conn.zone1)
        return graph

    def _calculate_path_cost(self, path: List[str]) -> float:
        """Calculates the weighted cost of a path to prioritize routes."""
        cost = 0.0
        for node in path[1:]:  # Skip start node
            z_type = self.sim_map.zones[node].zone_type
            if z_type == "restricted":
                cost += 2.0
            elif z_type == "priority":
                cost += 0.8  # Weighted slightly less than 1 to prefer it
            else:
                cost += 1.0
        return cost

    def find_multiple_paths(self, max_paths: int = 5) -> List[List[str]]:
        """Finds multiple viable paths using BFS to distribute traffic."""
        start = self.sim_map.start_zone
        end = self.sim_map.end_zone
        if not start or not end:
            return []

        paths: List[List[str]] = []
        queue: List[Tuple[str, List[str]]] = [(start, [start])]
        iterations = 0
        max_iterations = 5000  # Safety bound to prevent memory explosion

        while queue and len(paths) < max_paths and iterations < max_iterations:
            iterations += 1
            current, path = queue.pop(0)

            if current == end:
                paths.append(path)
                continue

            for neighbor in self.adjacency_list.get(current, []):
                zone = self.sim_map.zones[neighbor]
                # Avoid loops and blocked zones
                if neighbor not in path and zone.zone_type != "blocked":
                    queue.append((neighbor, path + [neighbor]))

        paths.sort(key=self._calculate_path_cost)
        return paths

    def assign_paths(self) -> None:
        """Distributes drones across multiple paths to maximize throughput."""
        paths = self.find_multiple_paths(max_paths=5)
        if not paths:
            raise ValueError("No valid path from start to end exists!")
        # Round-robin assignment across the best available paths
        for i, drone in enumerate(self.drones):
            drone.path = paths[i % len(paths)].copy()

    def _get_connection_capacity(self, z1: str, z2: str) -> int:
        """Retrieves max capacity of connection between two zones."""
        for conn in self.sim_map.connections:
            match_1 = (conn.zone1 == z1 and conn.zone2 == z2)
            match_2 = (conn.zone1 == z2 and conn.zone2 == z1)
            if match_1 or match_2:
                return conn.max_link_capacity
        return 1

    def format_output(self, movements: List[str]) -> str:
        """Formats the turn output with optional ANSI colors."""
        if not movements:
            return ""
        return " ".join(movements)

    def run(self) -> None:
        """Executes the simulation turn-by-turn."""
        self.assign_paths()
        end_zone = self.sim_map.end_zone

        while not all(d.finished for d in self.drones):
            self.turn += 1
            turn_movements: List[str] = []

            occupancy: Dict[str, int] = {z: 0 for z in self.sim_map.zones}
            link_occupancy: Dict[Tuple[str, str], int] = {}

            for d in self.drones:
                if not d.finished and not d.in_transit:
                    occupancy[d.current_zone] += 1

            for drone in self.drones:
                if drone.finished:
                    continue

                if drone.in_transit:
                    dest = drone.transit_target
                    if dest:
                        drone.current_zone = dest
                        if dest == end_zone:
                            drone.finished = True
                        drone.in_transit = False
                        occupancy[dest] += 1
                        turn_movements.append(f"{drone.name}-{dest}")
                    continue

                if not drone.path or len(drone.path) == 1:
                    continue

                next_zone_name = drone.path[1]
                next_zone = self.sim_map.zones[next_zone_name]

                link = tuple(sorted([drone.current_zone, next_zone_name]))
                link_cap = self._get_connection_capacity(
                    drone.current_zone, next_zone_name
                )

                current_link_occ = link_occupancy.get(link, 0)  # type: ignore
                if current_link_occ >= link_cap:
                    continue  # Link is full, wait

                dest_cap = next_zone.max_drones
                dest_occ = occupancy[next_zone_name]
                if dest_occ >= dest_cap and next_zone_name != end_zone:
                    continue  # Zone is full, wait

                # Valid move found
                link_occupancy[link] = current_link_occ + 1  # type: ignore
                occupancy[drone.current_zone] -= 1

                c_color = ""
                if next_zone.color:
                    c_color = self.COLORS.get(next_zone.color, "")
                reset = self.COLORS["reset"] if c_color else ""

                if next_zone.zone_type == "restricted":
                    drone.in_transit = True
                    drone.transit_target = next_zone_name
                    conn_str = f"{drone.current_zone}-{next_zone_name}"
                    drone.transit_connection = conn_str
                    drone.path.pop(0)

                    mov_str = f"{c_color}{drone.name}-{conn_str}{reset}"
                    turn_movements.append(mov_str)
                else:
                    drone.current_zone = next_zone_name
                    drone.path.pop(0)
                    occupancy[next_zone_name] += 1
                    if next_zone_name == end_zone:
                        drone.finished = True

                    mov_str = f"{c_color}{drone.name}-{next_zone_name}{reset}"
                    turn_movements.append(mov_str)

            if turn_movements:
                print(self.format_output(turn_movements))

        print(f"\nSimulation complete in {self.turn} turns.")
