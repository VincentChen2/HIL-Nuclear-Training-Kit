# relay.py (Run on the Host Laptop)
import socket
import threading
import serial
import serial.tools.list_ports

# ==============================================================================
# CONFIGURATION
# ==============================================================================
LISTEN_PORT = 5005
# Set to a specific port (e.g., "COM4" or "/dev/ttyACM0") if auto-detect fails. 
# Set to None to auto-detect.
SERIAL_PORT = None 
BAUD_RATE = 115200
# ==============================================================================

def find_pi_port():
    ports = list(serial.tools.list_ports.comports())
    for p in ports:
        # Skip motherboard serial ports (ttyS) and look for USB ACM or USB serial
        if "ttyS" in p.device: continue
        if "usb" in p.description.lower() or "acm" in p.device.lower():
            return p.device
    return None

def handle_vdi(client_sock, ser):
    while True:
        try:
            data = client_sock.recv(4096)
            if not data:
                break
            # Write directly to the USB serial cable
            ser.write(data)
        except Exception as e:
            print(f"Error: {e}")
            break
    client_sock.close()
    print("VDI disconnected.")

def main():
    # 1. Connect to Pi via USB
    port = SERIAL_PORT or find_pi_port()
    if not port:
        print("ERROR: Could not find the Pi's USB serial port.")
        return
    
    print(f"Connecting to Pi on {port}...")
    try:
        ser = serial.Serial(port, BAUD_RATE, timeout=1)
    except Exception as e:
        print(f"Failed to open {port}: {e}")
        print("Are you in the dialout group? Is the cable plugged in?")
        return

    # 2. Listen for VDI over TCP
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", LISTEN_PORT))
    server.listen(1)
    
    print(f"Relay listening on port {LISTEN_PORT}. Waiting for VDI...")
    print("Press Ctrl+C to stop.")

    try:
        while True:
            client_sock, addr = server.accept()
            print(f"VDI connected from {addr}")
            # Handle the VDI in a background thread so we can accept new connections if needed
            threading.Thread(target=handle_vdi, args=(client_sock, ser), daemon=True).start()
    except KeyboardInterrupt:
        print("\nStopping relay...")
    finally:
        ser.close()
        server.close()

if __name__ == "__main__":
    main()