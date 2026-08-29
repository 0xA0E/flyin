import sys
import re
from typing import Dict, List, Optional, Set, Tuple, Any


class ParserError(Exception):
    """Custom exception for all parsing errors."""
    pass


class Zone:
    """Represents a drone hub or zone."""
    def __init__(self, name: str, x: int, y: int, category: str):
        self.name: str = name
        self.x: int = x
        self.y: int = y
        self.category: str = category
        self.zone_type: str = "normal"
        self.color: Optional[str] = None
        self.max_drones: float = 1.0

    def set_metadata(
        self, metadata_str: str, line_num: int, raw_line: str
    ) -> None:
        """Parses and applies metadata tags from the brackets."""
        if not metadata_str:
            return

        tags = metadata_str.split()
        for tag in tags:
            if "=" not in tag:
                raise ParserError(
                    f"Line {line_num}: Invalid syntax '{tag}'. "
                    f"Cause: {raw_line}"
                )
            key, value = tag.split("=", 1)

            if key == "zone":
                valid_types = ["normal", "blocked", "restricted", "priority"]
                if value not in valid_types:
                    raise ParserError(
                        f"Line {line_num}: Invalid type '{value}'. "
                        f"Cause: {raw_line}"
                    )
                self.zone_type = value
            elif key == "color":
                self.color = value
            elif key == "max_drones":
                try:
                    capacity = int(value)
                    if capacity <= 0:
                        raise ValueError
                    if self.category not in ["start_hub", "end_hub"]:
                        self.max_drones = capacity
                except ValueError:
                    raise ParserError(
                        f"Line {line_num}: max_drones must be a positive "
                        f"integer. Cause: {raw_line}"
                    )
            else:
                raise ParserError(
                    f"Line {line_num}: Unknown key '{key}'. "
                    f"Cause: {raw_line}"
                )


class Connection:
    """Represents a bidirectional path between two zones."""
    def __init__(self, zone1: str, zone2: str):
        self.zone1: str = zone1
        self.zone2: str = zone2
        self.max_link_capacity: int = 1

    def set_metadata(
        self, metadata_str: str, line_num: int, raw_line: str
    ) -> None:
        """Parses connection-specific metadata."""
        if not metadata_str:
            return

        tags = metadata_str.split()
        for tag in tags:
            if "=" not in tag:
                raise ParserError(
                    f"Line {line_num}: Invalid syntax '{tag}'. "
                    f"Cause: {raw_line}"
                )
            key, value = tag.split("=", 1)

            if key == "max_link_capacity":
                try:
                    capacity = int(value)
                    if capacity <= 0:
                        raise ValueError
                    self.max_link_capacity = capacity
                except ValueError:
                    raise ParserError(
                        f"Line {line_num}: max_link_capacity must be a "
                        f"positive integer. Cause: {raw_line}"
                    )
            elif key == "color":
                pass
            else:
                raise ParserError(
                    f"Line {line_num}: Unknown key '{key}'. "
                    f"Cause: {raw_line}"
                )


class SimulationMap:
    """Container for the entire parsed map data."""
    def __init__(self) -> None:
        self.nb_drones: int = 0
        self.zones: Dict[str, Zone] = {}
        self.connections: List[Connection] = []
        self.start_zone: Optional[str] = None
        self.end_zone: Optional[str] = None
        self._connection_set: Set[Tuple[str | Any, ...]] = set()


class Parser:
    """Reads and validates the drone network simulation map."""

    DRONE_RE = re.compile(r"^nb_drones:\s*(\d+)$")
    ZONE_RE = re.compile(
        r"^(start_hub|end_hub|hub):\s+([^\s\-]+)\s+"
        r"(-?\d+)\s+(-?\d+)(?:\s+\[(.*?)\])?$"
    )
    CONNECTION_RE = re.compile(
        r"^connection:\s+([^\s\-]+)-([^\s\-]+)(?:\s+\[(.*?)\])?$"
    )

    def __init__(self, filepath: str):
        self.filepath: str = filepath
        self.sim_map: SimulationMap = SimulationMap()

    def parse(self) -> SimulationMap:
        """Executes parsing and returns the populated SimulationMap."""
        try:
            with open(self.filepath, 'r') as file:
                lines = file.readlines()
        except FileNotFoundError:
            raise ParserError(f"File not found: {self.filepath}")

        nb_drones_found = False

        for line_num, raw_line in enumerate(lines, start=1):
            line = raw_line.strip()

            if not line or line.startswith("#"):
                continue

            if "#" in line:
                line = line.split("#")[0].strip()

            if not nb_drones_found:
                match = self.DRONE_RE.match(line)
                if not match:
                    raise ParserError(
                        f"Line {line_num}: Expected 'nb_drones: "
                        f"<positive_integer>'. Cause: {line}"
                    )

                drones = int(match.group(1))
                if drones <= 0:
                    raise ParserError(
                        f"Line {line_num}: nb_drones must be a positive "
                        f"integer. Cause: {line}"
                    )
                self.sim_map.nb_drones = drones
                nb_drones_found = True
                continue

            if line.startswith(("start_hub:", "end_hub:", "hub:")):
                self._parse_zone(line, line_num)

            elif line.startswith("connection:"):
                self._parse_connection(line, line_num)

            else:
                raise ParserError(
                    f"Line {line_num}: Unrecognized syntax. Cause: {line}"
                )

        if not self.sim_map.start_zone:
            raise ParserError("Validation Error: Missing 'start_hub'.")
        if not self.sim_map.end_zone:
            raise ParserError("Validation Error: Missing 'end_hub'.")

        return self.sim_map

    def _parse_zone(self, line: str, line_num: int) -> None:
        match = self.ZONE_RE.match(line)
        if not match:
            raise ParserError(
                f"Line {line_num}: Invalid zone syntax. Cause: {line}"
            )

        category, name, x_str, y_str, metadata = match.groups()

        if name in self.sim_map.zones:
            raise ParserError(
                f"Line {line_num}: Duplicate zone '{name}'. Cause: {line}"
            )

        if category == "start_hub":
            if self.sim_map.start_zone:
                raise ParserError(
                    f"Line {line_num}: Multiple start hubs. Cause: {line}"
                )
            self.sim_map.start_zone = name
        elif category == "end_hub":
            if self.sim_map.end_zone:
                raise ParserError(
                    f"Line {line_num}: Multiple end hubs. Cause: {line}"
                )
            self.sim_map.end_zone = name

        zone = Zone(name, int(x_str), int(y_str), category)
        if category in ["start_hub", "end_hub"]:
            zone.max_drones = float('inf')

        zone.set_metadata(metadata, line_num, line)
        self.sim_map.zones[name] = zone

    def _parse_connection(self, line: str, line_num: int) -> None:
        match = self.CONNECTION_RE.match(line)
        if not match:
            raise ParserError(
                f"Line {line_num}: Invalid conn syntax. Cause: {line}"
            )

        z1, z2, metadata = match.groups()

        if z1 not in self.sim_map.zones or z2 not in self.sim_map.zones:
            raise ParserError(
                f"Line {line_num}: Unknown zones. Cause: {line}"
            )

        if z1 == z2:
            raise ParserError(
                f"Line {line_num}: Cannot connect to self. Cause: {line}"
            )

        conn_tuple = tuple(sorted([z1, z2]))
        if conn_tuple in self.sim_map._connection_set:
            raise ParserError(
                f"Line {line_num}: Duplicate conn. Cause: {line}"
            )

        self.sim_map._connection_set.add(conn_tuple)

        connection = Connection(z1, z2)
        connection.set_metadata(metadata, line_num, line)
        self.sim_map.connections.append(connection)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 parser.py <map_file.txt>")
        sys.exit(1)

    try:
        parser_inst = Parser(sys.argv[1])
        network = parser_inst.parse()
        print(f"Drones: {network.nb_drones}")
        print(f"Start: {network.start_zone}, End: {network.end_zone}")
        print(f"Zones: {len(network.zones)}")
        print(f"Connections: {len(network.connections)}")
    except ParserError as e:
        print(f"Error: {e}")
        sys.exit(1)
