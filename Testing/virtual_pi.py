import socket

HOST = "0.0.0.0"
PORT = 5005
THRESHOLD = 100.26

def handle_connection(conn, addr):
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
            try:
                value = float(line.decode("ascii").strip())
            except (ValueError, UnicodeDecodeError):
                print(f"[skip] malformed packet: {line!r}")
                continue
            sample_count += 1
            new_state = value > THRESHOLD
            if new_state != led_state:
                print(f"[{sample_count:4d}] LED {'ON ' if new_state else 'OFF'}  "
                      f"(value = {value:.4f} %, threshold = {THRESHOLD} %)")
                led_state = new_state

print(f"Mock Pi listening on {HOST}:{PORT}, threshold = {THRESHOLD} %")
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