# find_pi.py
import socket
import sys

def find_pi():
    # Create a UDP socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.settimeout(3.0) # Wait up to 3 seconds for a reply

    print("Broadcasting for Raspberry Pi on the network...")
    try:
        # Broadcast the discovery message
        sock.sendto(b"DISCOVER_ANS_SERVER", ('<broadcast>', 5006))
        
        # Wait for the Pi to reply
        data, addr = sock.recvfrom(1024)
        ip = data.decode('ascii')
        print(f"Found Pi at: {ip}")
        print(ip) # Print just the IP so bash can capture it
    except socket.timeout:
        print("Could not find the Pi. Make sure it is running Dashboard_GUI.py.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error during discovery: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        sock.close()

if __name__ == "__main__":
    find_pi()