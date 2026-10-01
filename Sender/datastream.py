"""
Stream real-time reactor power from ASHERAH or ARCADE to hardware.

Reads the reactor power value at 1 Hz, then fans each sample out three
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

from __future__ import annotations    # <-- new: makes annotations lazy

import argparse
import csv
import socket
import struct
import time
from datetime import datetime

# Named presets for known deployments.
SIM_PRESETS = {
    "v1":     {"proto": "opcua",  "url": "opc.tcp://localhost:53530/", "tag": "RX_ReactorPower"},
    "v2":     {"proto": "opcua",  "url": "opc.tcp://10.2.1.10:53530/", "tag": "RX_ReactorPower"},
    "arcade": {"proto": "modbus", "ip": "20.0.1.15", "port": 502, "register": 2056, "slave": 1},
}
DEFAULT_SIM = "v1"

parser = argparse.ArgumentParser(
    description="Stream reactor power to console, CSV, and serial.",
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
LOG_FILE = "rx_power_log.csv"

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

    def __init__(self, url):
        # Parse "socket://host:port"
        if not url.startswith("socket://"):
            raise ValueError(f"SocketSerial only supports socket:// URLs, got {url}")
        hostport = url[len("socket://"):]
        host, port = hostport.rsplit(":", 1)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((host, int(port)))

    def write(self, data):
        self.sock.sendall(data)
        return len(data)

    def close(self):
        self.sock.close()


def open_serial(url, baud):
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


def find_node(node, target_name: str, depth: int = 0):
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


def read_modbus_registers(ip, port, register, slave, count=2):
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


def regs_to_float(regs):
    """
    Combine two 16-bit registers into a 32-bit big-endian float.

    Args:
        regs: Tuple of two 16-bit register values.

    Returns:
        Float value.
    """
    return struct.unpack(">f", struct.pack(">HH", regs[0], regs[1]))[0]


class OPCUAReader:
    """Reads a single tag from an OPC UA server."""

    def __init__(self, url, tag):
        self.url = url
        self.tag = tag
        self.client = None
        self.node = None

    def connect(self):
        # Import here so this module can be loaded on hosts without opcua.
        from opcua import Client
        print(f"Connecting to {self.url}...")
        self.client = Client(self.url)
        self.client.connect()
        print("Connected successfully!")
        print(f"Searching for '{self.tag}' in the node tree...")
        root = self.client.get_root_node()
        self.node = find_node(root, self.tag)
        if self.node is None:
            raise RuntimeError(f"Could not find '{self.tag}' in the node tree.")
        print(f"Found node! NodeID: {self.node.nodeid}")

    def get_value(self):
        return self.node.get_value()

    def close(self):
        if self.client is not None:
            self.client.disconnect()
            print("Disconnected.")


class ModbusReader:
    """Reads a float from a pair of Modbus holding registers."""

    def __init__(self, ip, port, register, slave):
        self.ip = ip
        self.port = port
        self.register = register
        self.slave = slave

    def connect(self):
        print(f"Connecting to Modbus PLC {self.ip}:{self.port}, "
              f"register {self.register}, slave {self.slave}...")
        self.get_value()
        print("Connected successfully!")

    def get_value(self):
        regs = read_modbus_registers(self.ip, self.port, self.register, self.slave)
        return regs_to_float(regs)

    def close(self):
        pass


# Build the reader from the selected preset
if preset["proto"] == "opcua":
    url = args.url if args.url else preset["url"]
    reader = OPCUAReader(url, preset["tag"])
elif preset["proto"] == "modbus":
    if args.url:
        parser.error("--url is only valid with OPC UA presets.")
    reader = ModbusReader(preset["ip"], preset["port"], preset["register"], preset["slave"])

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
    writer.writerow(["timestamp", "rx_reactor_power_pct"])
    log_file.flush()
    print(f"Logging to {LOG_FILE}")

    print(f"Reading values every {DELAY} second{'s' if DELAY != 1 else ''}. Press Ctrl+C to stop.")
    while True:
        value = reader.get_value()
        timestamp = datetime.now().isoformat(timespec="milliseconds")
        print(f"RX_ReactorPower = {value:.4f} %")
        writer.writerow([timestamp, f"{value:.4f}"])
        log_file.flush()

        if serial_port is not None:
            try:
                serial_port.write(f"{value:.4f}\n".encode("ascii"))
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