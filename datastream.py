from opcua import Client
from opcua.common.node import Node
import time

# The OPC UA server URL (from the ANS User Guide)
URL = "opc.tcp://localhost:53530/"
DELAY = 1

def find_node(node: Node, target_name: str, depth: int = 0) -> Node | None:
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
        print(f"Reading values every {DELAY} second{'s' if DELAY != 1 else ''}. Press Ctrl+C to stop.")
        while True:
            value = rx_node.get_value()
            print(f"RX_ReactorPower = {value:.4f} %")
            time.sleep(DELAY)

except KeyboardInterrupt:
    print("\nStopping...")
except Exception as e:
    print(f"Error: {e}")
finally:
    client.disconnect()
    print("Disconnected.")