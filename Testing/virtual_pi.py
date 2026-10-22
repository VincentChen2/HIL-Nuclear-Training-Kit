"""
Mock multi-parameter receiver for VDI testing.

Listens on a TCP socket and parses comma-separated float values, one
sample per newline-terminated line. Emulates a single-LED receiver that
watches a specific column (configured via TARGET_INDEX) and toggles when
that value crosses a threshold.

Used in place of a real Pi or Arduino when testing the sender without
hardware. The wire format expects: "val1,val2,val3\\n"
"""

import socket
from typing import Any

HOST = "0.0.0.0"
PORT = 5005
THRESHOLD = 100.26

# The index of the parameter to monitor (0 = first item in sender's PARAMETERS list).
# 0 = RX_ReactorPower, 1 = SG1_Press, 2 = RC1_PumpFlow (assuming default sender config)
TARGET_INDEX = 0


def handle_connection(conn: socket.socket, addr: tuple[str, int]) -> None:
    """
    Parse comma-separated floats from a sender and drive a virtual LED.

    Args:
        conn: Connected socket object.
        addr: Sender address (IP, port).

    Returns:
        None
    """
    print(f"Sender connected from {addr}")
    buffer = b""
    led_state = None
    sample_count = 0
    
    while True:
        data = conn.recv(4096)
        if not data:
            print("Sender disconnected.")
            return
        buffer += data
        while b"\n" in buffer:
            line, buffer = buffer.split(b"\n", 1)
            text = line.decode("ascii", errors="replace").strip()
            
            if not text:
                continue
                
            # Split the comma-separated string into individual values
            fields = text.split(",")
            
            try:
                # Extract the specific column we care about
                value = float(fields[TARGET_INDEX])
            except (ValueError, IndexError) as e:
                print(f"[skip] malformed packet or missing column: {text!r} (Error: {e})")
                continue
                
            sample_count += 1
            new_state = value > THRESHOLD
            
            if new_state != led_state:
                print(f"[{sample_count:4d}] LED {'ON ' if new_state else 'OFF'}  "
                      f"(target value = {value:.4f}, threshold = {THRESHOLD})")
                led_state = new_state


print(f"Mock Pi listening on {HOST}:{PORT}, threshold = {THRESHOLD}")
print(f"Monitoring column index {TARGET_INDEX} of incoming data.")
print("Waiting for sender...")

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen(1)
    
    while True:
        conn, addr = s.accept()
        with conn:
            handle_connection(conn, addr)
        print("Waiting for next sender...")