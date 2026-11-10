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
    # --- Phase 1: Reactor and control rods ---
    {"name": "CTRL_RXPowerSetpoint", "opcua": "CTRL_RXPowerSetpoint", "modbus": None},
    {"name": "CR_PosCmd", "opcua": "CR_PosCmd", "modbus": None},
    {"name": "CR_Position", "opcua": "CR_Position", "modbus": None},
    {"name": "CR_SCRAMCmd", "opcua": "CR_SCRAMCmd", "modbus": None},
    {"name": "CR_SCRAM", "opcua": "CR_SCRAM", "modbus": None},
    # RX_ReactorPower is supported in ARCADE
    {"name": "RX_ReactorPower", "opcua": "RX_ReactorPower", "modbus": {"ip": "20.0.1.15", "port": 502, "register": 2056, "slave": 1}},
    {"name": "RX_MeanCoolTemp", "opcua": "RX_MeanCoolTemp", "modbus": None},

    # --- Phase 1: Pressurizer ---
    {"name": "CTRL_PZPressSetPoint", "opcua": "CTRL_PZPressSetPoint", "modbus": None},
    {"name": "PZ_Press", "opcua": "PZ_Press", "modbus": None},
    {"name": "PZ_Level", "opcua": "PZ_Level", "modbus": None},
    {"name": "PZ_Temp", "opcua": "PZ_Temp", "modbus": None},
    {"name": "PZ_MainHeaterPowCmd", "opcua": "PZ_MainHeaterPowCmd", "modbus": None},
    {"name": "PZ_CL1SprayValveCmd", "opcua": "PZ_CL1SprayValveCmd", "modbus": None},

    # --- Phase 1: Turbine ---
    {"name": "CTRL_TBSpeedSetpoint", "opcua": "CTRL_TBSpeedSetpoint", "modbus": None},
    {"name": "TB_Speed", "opcua": "TB_Speed", "modbus": None},
    {"name": "TB_InSteamPress", "opcua": "TB_InSteamPress", "modbus": None},

    # --- Phase 1: System ---
    {"name": "INT_SimulationTime", "opcua": "INT_SimulationTime", "modbus": None},

    # --- Phase 2 ---
    {"name": "RX_TotalReac", "opcua": "RX_TotalReac", "modbus": None},
    {"name": "RX_FuelTemp", "opcua": "RX_FuelTemp", "modbus": None},
    {"name": "RX_CladTemp", "opcua": "RX_CladTemp", "modbus": None},
    {"name": "RX_InCoolTemp", "opcua": "RX_InCoolTemp", "modbus": None},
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
parser.add_argument(
    "--port",
    default=None,
    help="Manually specify serial port (e.g., COM3, /dev/ttyACM0). Defaults to auto-detect.",
)
args = parser.parse_args()

preset = SIM_PRESETS[args.sim]

DELAY = 1
LOG_FILE = "reactor_log.csv"
BAUD_RATE = 115200


class SocketSerial:
    """
    Minimal pyserial-compatible wrapper for socket:// URLs.
    """

    def __init__(self, url: str) -> None:
        if not url.startswith("socket://"):
            raise ValueError(f"SocketSerial only supports socket:// URLs, got {url}")
        hostport = url[len("socket://"):]
        host, port = hostport.rsplit(":", 1)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((host, int(port)))

    def write(self, data: bytes) -> int:
        self.sock.sendall(data)
        return len(data)

    def close(self) -> None:
        self.sock.close()


def find_serial_port() -> str | None:
    """
    Automatically detect the hardware serial port across Windows, Linux, and macOS.
    Looks for USB-connected devices (like a Raspberry Pi in gadget mode).
    """
    try:
        from serial.tools import list_ports
    except ImportError:
        return None

    ports = list(list_ports.comports())
    if not ports:
        return None

    # Look for standard USB serial descriptors
    for p in ports:
        desc = p.description.lower()
        dev = p.device.lower()
        # Matches "USB Serial Device", "USB ACM", "Raspberry Pi", etc.
        if "usb" in desc or "acm" in dev or "usbmodem" in dev:
            return p.device

    # Fallback to the first available port if no obvious USB match
    return ports[0].device


def open_serial(port: str, baud: int) -> Any:
    try:
        import serial
        return serial.serial_for_url(port, baud, timeout=1)
    except ImportError:
        if port.startswith("socket://"):
            print("Note: pyserial not installed, using socket fallback.")
            return SocketSerial(port)
        raise


def find_node(node: Any, target_name: str, depth: int = 0) -> Any | None:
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
    request = struct.pack(">HHHBBHH", 1, 0, 6, slave, 3, register, count)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(3)
        s.connect((ip, port))
        s.sendall(request)
        response = s.recv(256)
    if len(response) < 9:
        raise RuntimeError(f"Short response: {response.hex()}")
    return struct.unpack(">" + "H" * count, response[9:9 + 2 * count])


def regs_to_float(regs: tuple[int, ...]) -> float:
    return struct.unpack(">f", struct.pack(">HH", regs[0], regs[1]))[0]


class OPCUAReader:
    def __init__(self, url: str, parameters: list[dict[str, Any]]) -> None:
        self.url = url
        self.parameters = parameters
        self.client = None
        self.nodes: list[Any | None] = []

    def connect(self) -> None:
        from opcua import Client
        print(f"Connecting to {self.url}...")
        self.client = Client(self.url)
        self.client.connect()
        print("Connected successfully!")
        
        root = self.client.get_root_node()
        for p in self.parameters:
            tag = p["opcua"]
            node = find_node(root, tag)
            if node is None:
                print(f"  [WARNING] Could not find '{tag}'. Value will be NaN.")
            self.nodes.append(node)
        print(f"Resolved {len([n for n in self.nodes if n is not None])}/{len(self.parameters)} nodes.")

    def get_values(self) -> list[float]:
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
        if self.client is not None:
            try:
                self.client.disconnect()
                print("Disconnected.")
            except Exception:
                pass


class ModbusReader:
    def __init__(self, parameters: list[dict[str, Any]]) -> None:
        self.parameters = parameters

    def connect(self) -> None:
        print("Testing Modbus connections...")
        for p in self.parameters:
            if p.get("modbus"):
                try:
                    self._read_single(p)
                    print(f"  [OK] {p['name']} reachable.")
                except Exception as e:
                    print(f"  [WARNING] Could not read {p['name']}: {e}")
        print("Connected successfully!")

    def _read_single(self, p: dict[str, Any]) -> float:
        m = p["modbus"]
        regs = read_modbus_registers(m["ip"], m["port"], m["register"], m["slave"])
        return regs_to_float(regs)

    def get_values(self) -> list[float]:
        values = []
        for p in self.parameters:
            if not p.get("modbus"):
                values.append(float("nan"))
                continue
            try:
                values.append(self._read_single(p))
            except Exception as e:
                print(f"Error reading {p['name']}: {e}")
                values.append(float("nan"))
        return values

    def close(self) -> None:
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

    # Determine which port to use
    target_port = args.port
    if target_port is None:
        target_port = find_serial_port()
        if target_port:
            print(f"Auto-detected serial port: {target_port}")
        else:
            print("No serial port detected automatically. Continuing without serial output.")
    else:
        print(f"Using manually specified serial port: {target_port}")

    if target_port is not None:
        try:
            serial_port = open_serial(target_port, BAUD_RATE)
            print(f"Serial output open on {target_port} at {BAUD_RATE} baud")
        except Exception as e:
            print(f"Warning: could not open serial port {target_port}: {e}")
            print("Continuing without serial output.")
            serial_port = None

    log_file = open(LOG_FILE, "w", newline="")
    writer = csv.writer(log_file)
    
    # Create CSV header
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

        # Serial Write
        if serial_port is not None:
            try:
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