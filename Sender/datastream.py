"""
Stream real-time reactor power from the ASHERAH NPP Simulator to hardware.

Reads the ``RX_ReactorPower`` tag from the simulator's OPC UA server at
1 Hz, then fans each sample out three ways: to the console, to a CSV log,
and to a serial port. The serial output can target real hardware (a COM
port or device path) or a TCP socket for testing against ``virtual_pi.py``.

Supports both ASHERAH 1.0 (localhost) and 2.0 (networked). Select the
deployment with ``--sim v1`` or ``--sim v2``; override the URL entirely
with ``--url``.

Requires the ASHERAH OPC UA server to be running, plus the Simulink
model (1.0) or the containerized stack (2.0) to be actively simulating.
See the project README for setup instructions.
"""

from opcua import Client
from opcua.common.node import Node
import argparse
import serial
import csv
import time
from datetime import datetime

# Named presets for known ASHERAH deployments.
SIM_URLS = {
    "v1": "opc.tcp://localhost:53530/",
    "v2": "opc.tcp://10.2.1.10:53530/",
}
DEFAULT_SIM = "v1"

# Parse command-line arguments
parser = argparse.ArgumentParser(
    description="Stream ASHERAH reactor power to console, CSV, and serial.",
)
parser.add_argument(
    "--sim",
    choices=sorted(SIM_URLS.keys()),
    default=DEFAULT_SIM,
    help=f"Which ASHERAH deployment to connect to (default: {DEFAULT_SIM}).",
)
parser.add_argument(
    "--url",
    default=None,
    help="Override the OPC UA URL directly (bypasses --sim).",
)
args = parser.parse_args()

URL = args.url if args.url else SIM_URLS[args.sim]

DELAY = 1
LOG_FILE = "rx_power_log.csv"

# Serial output configuration
#   Set SERIAL_PORT = None to disable serial output entirely
#   For testing on the VDI, use "socket://localhost:5005"
#   For real hardware, use a COM port like "COM3" or "/dev/ttyUSB0"
SERIAL_PORT = "socket://localhost:5005"
BAUD_RATE = 115200

def find_node(node: Node, target_name: str, depth: int = 0) -> Node | None:
    """
    Recursively search an OPC UA node tree for a child with the given name.

    Args:
        node: Node to search from.
        target_name: Browse name to match (exact, case-sensitive).
        depth: Recursion depth. Do not set manually.

    Returns:
        The matching node, or None if not found within the depth limit.
    """
    if depth > 10:
        return None
    try:
        children = node.get_children()
    except Exception:
        return None
    
    for child in children:
        try:
            name = child.get_browse_name().Name
        except Exception:
            continue
        if name == target_name:
            return child
        result = find_node(child, target_name, depth + 1)
        if result:
            return result
    return None

print(f"Connecting to {URL}...")
client = Client(URL)
log_file = None
writer = None
serial_port = None

try:
    client.connect()
    print("Connected successfully!")
    
    print("Searching for 'RX_ReactorPower' in the node tree...")
    root = client.get_root_node()
    rx_node = find_node(root, "RX_ReactorPower")
    
    if rx_node is None:
        print("Could not find 'RX_ReactorPower'.")
        print("Here are the top-level nodes:")
        for child in root.get_children():
            print(f"  - {child.get_browse_name().Name}")
    else:
        print(f"Found node! NodeID: {rx_node.nodeid}")
        
        # Attempt to open serial output
        if SERIAL_PORT is not None:
            try:
                serial_port = serial.serial_for_url(SERIAL_PORT, BAUD_RATE, timeout=1)
                print(f"Serial output open on {SERIAL_PORT} at {BAUD_RATE} baud")
            except serial.SerialException as e:
                print(f"Warning: could not open serial port {SERIAL_PORT}: {e}")
                print("Continuing without serial output.")
                serial_port = None
        
        # Logging
        log_file = open(LOG_FILE, "w", newline="")
        writer = csv.writer(log_file)
        writer.writerow(["timestamp", "rx_reactor_power_pct"])
        log_file.flush()
        print(f"Logging to {LOG_FILE}")
        
        print(f"Reading values every {DELAY} second{'s' if DELAY != 1 else ''}. Press Ctrl+C to stop.")
        while True:
            value = rx_node.get_value()
            timestamp = datetime.now().isoformat(timespec="milliseconds")
            print(f"RX_ReactorPower = {value:.4f} %")
            writer.writerow([timestamp, f"{value:.4f}"])
            log_file.flush()
            
            # Send to serial
            if serial_port is not None:
                try:
                    serial_port.write(f"{value:.4f}\n".encode("ascii"))
                except serial.SerialException as e:
                    print(f"Serial write failed: {e}")
                    print("Disabling serial output.")
                    serial_port = None
            
            time.sleep(DELAY)

except KeyboardInterrupt:
    print("\nStopping...")
except Exception as e:
    print(f"Error: {e}")
finally:
    if serial_port is not None:
        serial_port.close()
        print("Serial port closed.")
    if log_file is not None:
        log_file.close()
        print(f"Log saved to {LOG_FILE}")
    client.disconnect()
    print("Disconnected.")