"""
Stream real-time reactor parameters from ASHERAH or ARCADE to hardware.

Reads multiple parameter values at 1 Hz, then fans each sample out three
ways: to the console, to a CSV log, and to a serial port. The serial
output can target real hardware (a COM port or device path) or a TCP
socket for testing against ``virtual_pi.py``.

Supports three deployments:

    --sim v1      ASHERAH 1.0 (OPC UA at localhost:53530)
    --sim v2      ASHERAH 2.0 (OPC UA at 10.2.1.10:53530)
    --sim arcade  ARCADE environment (Modbus at 20.0.1.15:502)

Only ``pyserial`` is needed for real hardware serial output. On hosts
without it, a socket:// target still works via a built-in fallback.
"""

from __future__ import annotations

import argparse
import csv
import socket
import struct
import time
from datetime import datetime
from typing import Any

# ==============================================================================
# CONFIGURATION: Parameters to stream
# Add, remove, or reorder the dictionaries in this list to change what is
# extracted from the simulator.
# ==============================================================================
PARAMETERS: list[dict[str, Any]] = [
    {
        "name": "RX_ReactorPower",
        "opcua": "RX_ReactorPower",
        "modbus": {"ip": "20.0.1.15", "port": 502, "register": 2056, "slave": 1}
    },
    {
        "name": "SG1_Press",
        "opcua": "SG1_Press",
        "modbus": {"ip": "20.0.1.15", "port": 502, "register": 2052, "slave": 1}
    },
    {
        "name": "RC1_PumpFlow",
        "opcua": "RC1_PumpFlow",
        "modbus": {"ip": "20.0.1.10", "port": 502, "register": 2052, "slave": 1}
    }
]

# Named presets for known deployments.
SIM_PRESETS: dict[str, dict[str, str]] = {
    "v1":     {"proto": "opcua",  "url": "opc.tcp://localhost:53530/"},
    "v2":     {"proto": "opcua",  "url": "opc.tcp://10.2.1.10:53530/"},
    "arcade": {"proto": "modbus"},
}
DEFAULT_SIM = "v1"

parser = argparse.ArgumentParser(
    description="Stream reactor parameters to console, CSV, and serial.",
)
parser.add_argument(
    "--sim",
    choices=sorted(SIM_PRESETS.keys()),
    default=DEFAULT_SIM,
    help=f"Which deployment to connect to (default: {DEFAULT_SIM}).",
)
parser.add_argument(
    "--url",
    default=None,
    help="Override the OPC UA URL (only valid for OPC UA presets).",
)
args = parser.parse_args()

preset = SIM_PRESETS[args.sim]

DELAY = 1
LOG_FILE = "reactor_log.csv"

# Serial output configuration
#   Set SERIAL_PORT = None to disable serial output entirely
#   For testing on the VDI, use "socket://localhost:5005"
#   For real hardware, use a COM port like "COM3" or "/dev/ttyUSB0"
SERIAL_PORT = "socket://localhost:5005"
BAUD_RATE = 115200


class SocketSerial:
    """
    Minimal pyserial-compatible wrapper for socket:// URLs.

    Used as a fallback when pyserial is not installed. Only supports
    socket:// URLs, and only the .write() and .close() methods.
    """

    def __init__(self, url: str) -> None:
        """
        Initialize the socket serial connection.

        Args:
            url: A socket URL in the format "socket://host:port".
        """
        if not url.startswith("socket://"):
            raise ValueError(f"SocketSerial only supports socket:// URLs, got {url}")
        hostport = url[len("socket://"):]
        host, port = hostport.rsplit(":", 1)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((host, int(port)))

    def write(self, data: bytes) -> int:
        """
        Send data over the socket.

        Args:
            data: The bytes to send.

        Returns:
            The number of bytes sent.
        """
        self.sock.sendall(data)
        return len(data)

    def close(self) -> None:
        """
        Close the socket connection.
        """
        self.sock.close()


def open_serial(url: str, baud: int) -> Any:
    """
    Open a serial output, preferring pyserial and falling back to a
    socket wrapper for socket:// URLs.

    Args:
        url: Serial device URL (e.g. socket://localhost:5005, COM3).
        baud: Baud rate.

    Returns:
        A serial port object with .write() and .close() methods.

    Raises:
        Exception if neither method can open the target.
    """
    try:
        import serial
        return serial.serial_for_url(url, baud, timeout=1)
    except ImportError:
        if url.startswith("socket://"):
            print("Note: pyserial not installed, using socket fallback.")
            return SocketSerial(url)
        raise


def find_node(node: Any, target_name: str, depth: int = 0) -> Any | None:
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


def read_modbus_registers(ip: str, port: int, register: int, slave: int, count: int = 2) -> tuple[int, ...]:
    """
    Read holding registers from a Modbus TCP device.

    Args:
        ip: PLC IP address.
        port: TCP port (usually 502).
        register: Starting register address.
        slave: Modbus unit/slave ID.
        count: Number of 16-bit registers to read.

    Returns:
        Tuple of register values.
    """
    request = struct.pack(
        ">HHHBBHH",
        1, 0, 6,
        slave, 3,
        register, count,
    )
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(3)
        s.connect((ip, port))
        s.sendall(request)
        response = s.recv(256)
    if len(response) < 9:
        raise RuntimeError(f"Short response: {response.hex()}")
    return struct.unpack(">" + "H" * count, response[9:9 + 2 * count])


def regs_to_float(regs: tuple[int, ...]) -> float:
    """
    Combine two 16-bit registers into a 32-bit big-endian float.

    Args:
        regs: Tuple of two 16-bit register values.

    Returns:
        Float value.
    """
    return struct.unpack(">f", struct.pack(">HH", regs[0], regs[1]))[0]


class OPCUAReader:
    """
    Reads multiple tags from an OPC UA server.
    """

    def __init__(self, url: str, parameters: list[dict[str, Any]]) -> None:
        """
        Initialize the OPC UA reader.

        Args:
            url: The OPC UA server URL.
            parameters: The list of parameter configuration dictionaries.
        """
        self.url = url
        self.parameters = parameters
        self.client = None
        self.nodes: list[Any | None] = []

    def connect(self) -> None:
        """
        Connect to the OPC UA server and resolve all configured nodes.

        Raises:
            RuntimeError: If the server connection fails.
        """
        from opcua import Client
        print(f"Connecting to {self.url}...")
        self.client = Client(self.url)
        self.client.connect()
        print("Connected successfully!")
        
        root = self.client.get_root_node()
        for p in self.parameters:
            tag = p["opcua"]
            print(f"Searching for '{tag}' in the node tree...")
            node = find_node(root, tag)
            if node is None:
                print(f"  [WARNING] Could not find '{tag}'. Value will be NaN.")
            else:
                print(f"  [OK] Found node! NodeID: {node.nodeid}")
            self.nodes.append(node)

    def get_values(self) -> list[float]:
        """
        Read the current value for all configured nodes.

        Returns:
            A list of float values, with NaN for any failed reads.
        """
        values = []
        for node in self.nodes:
            if node is None:
                values.append(float("nan"))
            else:
                try:
                    values.append(node.get_value())
                except Exception:
                    values.append(float("nan"))
        return values

    def close(self) -> None:
        """
        Disconnect from the OPC UA server.
        """
        if self.client is not None:
            self.client.disconnect()
            print("Disconnected.")


class ModbusReader:
    """
    Reads multiple floats from Modbus holding registers.
    """

    def __init__(self, parameters: list[dict[str, Any]]) -> None:
        """
        Initialize the Modbus reader.

        Args:
            parameters: The list of parameter configuration dictionaries.
        """
        self.parameters = parameters

    def connect(self) -> None:
        """
        Test the Modbus connection by attempting an initial read.
        """
        print("Testing Modbus connections...")
        self.get_values()
        print("Connected successfully!")

    def get_values(self) -> list[float]:
        """
        Read the current value for all configured Modbus registers.

        Returns:
            A list of float values, with NaN for any failed reads.
        """
        values = []
        for p in self.parameters:
            m = p["modbus"]
            try:
                regs = read_modbus_registers(m["ip"], m["port"], m["register"], m["slave"])
                values.append(regs_to_float(regs))
            except Exception as e:
                print(f"Error reading {p['name']} from {m['ip']}: {e}")
                values.append(float("nan"))
        return values

    def close(self) -> None:
        """
        Clean up Modbus resources (no-op, as connections are per-read).
        """
        pass


# Build the reader from the selected preset
reader: Any
if preset["proto"] == "opcua":
    url = args.url if args.url else preset["url"]
    reader = OPCUAReader(url, PARAMETERS)
elif preset["proto"] == "modbus":
    if args.url:
        parser.error("--url is only valid with OPC UA presets.")
    reader = ModbusReader(PARAMETERS)

log_file = None
writer = None
serial_port = None

try:
    reader.connect()

    # Attempt to open serial output
    if SERIAL_PORT is not None:
        try:
            serial_port = open_serial(SERIAL_PORT, BAUD_RATE)
            print(f"Serial output open on {SERIAL_PORT} at {BAUD_RATE} baud")
        except Exception as e:
            print(f"Warning: could not open serial port {SERIAL_PORT}: {e}")
            print("Continuing without serial output.")
            serial_port = None

    # Logging
    log_file = open(LOG_FILE, "w", newline="")
    writer = csv.writer(log_file)
    
    # Create CSV header: timestamp, RX_ReactorPower, SG1_Press, etc.
    headers = ["timestamp"] + [p["name"] for p in PARAMETERS]
    writer.writerow(headers)
    log_file.flush()
    print(f"Logging to {LOG_FILE}")

    print(f"Reading values every {DELAY} second{'s' if DELAY != 1 else ''}. Press Ctrl+C to stop.")
    while True:
        values = reader.get_values()
        timestamp = datetime.now().isoformat(timespec="milliseconds")
        
        # Console Print
        pretty_vals = ", ".join(f"{p['name']}={v:.4f}" for p, v in zip(PARAMETERS, values))
        print(f"{timestamp} | {pretty_vals}")
        
        # CSV Write
        writer.writerow([timestamp] + [f"{v:.4f}" for v in values])
        log_file.flush()

        # Serial Write (comma-separated)
        if serial_port is not None:
            try:
                # Example wire format: "99.9865,6.4712,877.3925\n"
                serial_line = ",".join(f"{v:.4f}" for v in values) + "\n"
                serial_port.write(serial_line.encode("ascii"))
            except Exception as e:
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
    reader.close()