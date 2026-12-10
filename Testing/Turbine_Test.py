"""
Pi pin 2  (5V)             -> Board IN  VCC
Pi pin 6  (GND)            -> Board IN  GRD
Pi pin 33 (GPIO 13, BCM)   -> Board IN3        (PWM signal)
Pi pin 4  (5V)             -> Motor wire 1     (motor positive side)
Motor wire 2               -> Board OUT3
"""
from time import sleep
from gpiozero import PWMOutputDevice, OutputDevice

PWM_PIN = 13        #BCM GPIO number (physical pin 33), goes to IN3
IN4_PIN = None      
                    
#small motors often won't start below roughly 30% duty cycle
MIN_START = 0.30


def set_speed(motor, speed):
    """speed: 0.0 (stopped) to 1.0 (full). Values outside the range are clamped."""
    speed = max(0.0, min(1.0, speed))
    if speed == 0:
        motor.value = 0
    else:
        #map 0-1 onto MIN_START-1 so any non-zero speed actually turns the motor
        motor.value = MIN_START + (1.0 - MIN_START) * speed
    return speed


motor = PWMOutputDevice(PWM_PIN)
in4 = OutputDevice(IN4_PIN) if IN4_PIN is not None else None  # stays low (off)

try:
    print("Stepping through speeds. Press Ctrl+C to stop.")

    #Step up
    for pct in (0, 25, 50, 60, 70, 80, 60, 40, 60, 80, 100):
        speed = set_speed(motor, pct / 100)
        print(f"Speed {pct:3d}%  (PWM duty {motor.value:.2f})")
        sleep(3)

    #Smooth ramp down
    print("Ramping down...")
    for pct in range(100, -1, -5):
        set_speed(motor, pct / 100)
        sleep(0.2)

    print("Done.")

except KeyboardInterrupt:
    print("\nStopped by user.")

finally:
    motor.off()
    motor.close()
    if in4 is not None:
        in4.close()
