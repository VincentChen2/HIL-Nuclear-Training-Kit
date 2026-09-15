"""
Receive reactor power over serial and drive a Raspberry Pi GPIO LED.

Opens the incoming serial device, reads newline-terminated ASCII floats,
and toggles an LED whenever the value crosses a configurable threshold.
Only acts on state changes, so the console and GPIO stay quiet during
long stretches where the value stays on one side of the threshold.

Assumes USB gadget mode is enabled on the Pi and the sender is configured
to write to the corresponding device. See ``docs/Directions.pdf`` for
setup instructions.
"""

import glob
import sys
import serial
from gpiozero import LED

# Configuration
THRESHOLD = 100      # LED turns ON when value > threshold
BAUD_RATE = 115200
GPIO_PIN = 17        # BCM numbering. GPIO 17 = physical pin 11.

def find_serial_port() -> str | None:
    """
    Return the first available serial device, or None if none found.

    Tries ``/dev/ttyGS*``, then ``/dev/ttyACM*``, then ``/dev/ttyUSB*``.

    Returns:
        Path to a serial device, or None.
    """
    patterns = ["/dev/ttyGS*", "/dev/ttyACM*", "/dev/ttyUSB*"]
    for pat in patterns:
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[0]
    return None

port = find_serial_port()
if port is None:
    print("No serial device found. Checked /dev/ttyGS*, /dev/ttyACM*, /dev/ttyUSB*")
    sys.exit(1)

print(f"Using serial port: {port}")
print(f"Baud rate: {BAUD_RATE}, threshold: {THRESHOLD} %")

led = LED(GPIO_PIN)
led.off()
print(f"LED on GPIO {GPIO_PIN}. Waiting for data...")

ser = serial.Serial(port, BAUD_RATE, timeout=1)
buffer = b""
led_state = False

try:
    while True:
        data = ser.read(4096)
        if not data:
            continue
        buffer += data
        while b"\n" in buffer:
            line, buffer = buffer.split(b"\n", 1)
            try:
                value = float(line.decode("ascii").strip())
            except (ValueError, UnicodeDecodeError):
                print(f"[skip] malformed: {line!r}")
                continue
            new_state = value > THRESHOLD
            if new_state != led_state:
                print(f"LED {'ON ' if new_state else 'OFF'}  (value = {value:.4f} %)")
                led.on() if new_state else led.off()
                led_state = new_state

except KeyboardInterrupt:
    print("\nStopping...")
finally:
    led.off()
    ser.close()
    print("Cleaned up.")