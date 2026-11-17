# relay.py (Runs on the Laptop Host)
import socket
import threading
import sys

LISTEN_PORT = 5005
PI_IP = "172.20.10.3"  # <--- CHANGE THIS TO YOUR PI'S ACTUAL IP ADDRESS
PI_PORT = 5005

def handle_vdi(client_sock):
    print("VDI connected. Attempting to connect to Pi...")
    try:
        # Connect to the Raspberry Pi
        pi_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        pi_sock.connect((PI_IP, PI_PORT))
        print("Connected to Pi. Relaying data...")
        
        while True:
            data = client_sock.recv(4096)
            if not data:
                break
            pi_sock.sendall(data)
            
    except Exception as e:
        print(f"Error relaying to Pi: {e}")
    finally:
        client_sock.close()
        if 'pi_sock' in locals():
            pi_sock.close()
        print("Connection closed.")

def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", LISTEN_PORT))
    server.listen(1)
    print(f"Relay listening on port {LISTEN_PORT}. Waiting for VDI...")
    print(f"Forwarding to Pi at {PI_IP}:{PI_PORT}")

    while True:
        client_sock, addr = server.accept()
        print(f"VDI connected from {addr}")
        threading.Thread(target=handle_vdi, args=(client_sock,), daemon=True).start()

if __name__ == "__main__":
    main()