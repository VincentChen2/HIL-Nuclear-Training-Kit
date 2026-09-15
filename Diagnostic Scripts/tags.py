"""
List all reactor-relevant tags exposed by the ASHERAH OPC UA server.

Walks the server's node tree, filters out OPC UA server diagnostics
(Auditing, BuildDate, MaxNodesPerRead, etc.), and prints a two-column
table mapping each reactor tag to a human-readable description. Used to
generate ``docs/Parameter Tags.pdf``.

The tag-to-description mapping is heuristic: it splits tags on underscores
and CamelCase boundaries, then looks up each token in a fixed dictionary
based on ANS documentation and standard PWR nomenclature. Unrecognized
tokens pass through unchanged so they can be extended by hand.

Requires the ASHERAH OPC UA server to be running. See the project README
for setup instructions.
"""

from opcua import Client
from opcua.common.node import Node
import re
import sys

URL = "opc.tcp://localhost:53530/"
MAX_DEPTH = 15

VALID_PREFIXES = {
    "AF", "CC", "CD", "CE", "CR", "CTRL", "FW", "GN", "INT", "PZ", "RC1", "RC2", "RCP", "RX", "SD", "SG1", "SG2", "TB",
}

# ANS Abbreviations
SYSTEM_MAP = {
    "AF":   "Auxiliary Feedwater",
    "CC":   "Condenser Cooling",
    "CD":   "Condenser",
    "CE":   "Condensate Extraction",
    "CR":   "Control Rod",
    "CTRL": "Control System Setpoint",
    "FW":   "Feedwater",
    "GN":   "Generator",
    "INT":  "Simulation Control",
    "PZ":   "Pressurizer",
    "RC1":  "Reactor Coolant Loop 1",
    "RC2":  "Reactor Coolant Loop 2",
    "RCP":  "Reactor Coolant Pump",
    "RX":   "Reactor Core / Primary System",
    "SD":   "Steam Dump",
    "SG1":  "Steam Generator 1",
    "SG2":  "Steam Generator 2",
    "TB":   "Turbine",
}

# Common PWR abbreviations
TOKEN_MAP = {
    "Press":    "Pressure",
    "Temp":     "Temperature",
    "Pow":      "Power",
    "Pos":      "Position",
    "Cmd":      "Command",
    "Elec":     "Electrical",
    "Freq":     "Frequency",
    "Diff":     "Differential",
    "Clad":     "Cladding",
    "Cool":     "Coolant",
    "Reac":     "Reactivity",
    "Ctrl":     "Control",
    "Iso":      "Isolation",
    "Break":    "Breaker",
    "Cond":     "Condensate",
    "In":       "Inlet",
    "Out":      "Outlet",
    "Gen":      "Generator",
    "Flow":     "Flow",
    "Speed":    "Speed",
    "Level":    "Level",
    "Pump":     "Pump",
    "Valve":    "Valve",
    "Steam":    "Steam",
    "Water":    "Water",
    "Main":     "Main",
    "Backup":   "Backup",
    "Safety":   "Safety",
    "Spray":    "Spray",
    "Heater":   "Heater",

    # Secondary subsystem prefixes appearing inside other tags (CTRL_*, RX_*)
    "RC1":      "Reactor Coolant Loop 1",
    "RC2":      "Reactor Coolant Loop 2",
    "SG1":      "Steam Generator 1",
    "SG2":      "Steam Generator 2",
    "CD":       "Condenser",
    "PZ":       "Pressurizer",
    "TB":       "Turbine",
    "RX":       "Reactor",
    "GN":       "Generator",
    "CL1":      "Cold Leg 1",
    "CL2":      "Cold Leg 2",
}

COMPOUND_MAP = {
    "OnOff":    "On/Off",
    "SetPoint": "Setpoint",
}


def split_camel(s: str) -> list:
    """
    Split a CamelCase identifier into its component words.

    Args:
        s: Identifier to split.

    Returns:
        List of word tokens.
    """
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", s)
    s = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", s)
    return s.split()


def correlate(tag: str) -> str | None:
    """
    Return a human-readable description for a reactor tag.

    Args:
        tag: Raw OPC UA browse name (e.g. ``RX_ReactorPower``).

    Returns:
        Formatted description, or None if the tag is not a reactor tag.
    """
    if "_" not in tag:
        return None
    prefix, rest = tag.split("_", 1)
    if prefix not in VALID_PREFIXES:
        return None

    system = SYSTEM_MAP.get(prefix, prefix)

    for k, v in COMPOUND_MAP.items():
        rest = rest.replace(k, v)
    tokens = split_camel(rest)

    described = []
    for token in tokens:
        mapped = TOKEN_MAP.get(token, token)
        if described and described[-1] == mapped:
            continue
        described.append(mapped)

    if described and described[0] == system:
        described = described[1:]

    return f"{system} - {' '.join(described)}"


def walk(node: Node, rows: list, depth: int = 0) -> None:
    """
    Recursively collect browse names of all readable nodes.

    Args:
        node: Node to walk from.
        rows: Accumulator list. Appended in-place.
        depth: Recursion depth. Do not set manually.
    """
    if depth > MAX_DEPTH:
        return
    try:
        children = node.get_children()
    except Exception:
        return
    for child in children:
        try:
            name = child.get_browse_name().Name
        except Exception:
            continue
        try:
            child.get_value()
            rows.append(name)
        except Exception:
            pass
        walk(child, rows, depth + 1)


print(f"Connecting to {URL}...")
client = Client(URL)

try:
    client.connect()
    print("Connected successfully!")

    root = client.get_root_node()
    objects = root.get_child(["0:Objects"])
    rows: list = []
    walk(objects, rows)
    print(f"Found {len(rows)} readable tags.")

    correlated = []
    for tag in sorted(rows):
        description = correlate(tag)
        if description is not None:
            correlated.append((tag, description))

    print(f"Showing {len(correlated)} reactor-relevant tags.\n")

    header = f"{'Parameter':<42} {'Real-Reactor Correlation':<60}"
    print(header)
    print("-" * len(header))
    for tag, description in correlated:
        print(f"{tag:<42} {description:<60}")

except KeyboardInterrupt:
    print("\nStopping...")
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)
finally:
    client.disconnect()
    print("\nDisconnected.")