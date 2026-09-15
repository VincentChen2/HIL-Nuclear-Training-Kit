# Portable-Hardware-in-the-Loop-OT-Training-Kit-for-Global-Nuclear-Cybersecurity-Education

## ASHERAH Reactor Power Data Stream

A toolkit for streaming real-time reactor power from the ASHERAH NPP
Simulator (running in MATLAB/Simulink) to external hardware over a
serial connection. The kit includes a sender that reads from the
simulator's OPC UA server, two receiver implementations (Raspberry Pi
and Arduino), a mock receiver for testing without hardware, and
diagnostic utilities for discovering available tags.

### What it does

The sender connects to the OPC UA server the ASHERAH Simulink model
exposes, locates the `RX_ReactorPower` node, and reads its value once
per second. Each sample is:

1. Printed to the console as a percentage (e.g. `99.9731 %`)
2. Appended to a CSV log with an ISO-8601 timestamp
3. Written to a serial port as an ASCII string followed by `\n`

The receiver parses each line, compares it to a configurable threshold,
and toggles an LED (or any other indicator) when the value crosses it.
Two receiver implementations are included:

- `pi_receiver.py` — for Raspberry Pi. Toggles a single LED at one
  threshold.
- `ANSoutput_1.1.ino` — for Arduino. Uses two LEDs (red above 100%,
  green at or below 100%).

The two receivers are not yet aligned. They were developed independently
and will be unified during the alpha prototype phase.

The data pipeline looks like this:

    ASHERAH Simulink model
       ↓  (writes once per second)
    OPC UA Server (i4BrSrv on localhost:53530)
       ↓  (datastream.py reads)
       ├── Python console output
       ├── CSV log file (rx_power_log.csv)
       └── Serial port (real hardware or socket://localhost:5005)

### Repository contents

    /
    ├── README.md
    ├── LICENSE
    ├── sender/
    │   └── datastream.py
    ├── receiver/
    │   ├── pi_receiver.py
    │   └── ANSoutput_1.1.ino
    ├── testing/
    │   └── virtual_pi.py
    ├── diagnostics/
    │   ├── datastream_diagnostics.m
    │   ├── reactor_diagnostics.m
    │   └── tags.py
    └── docs/
        ├── Directions.pdf
        └── Parameter Tags.pdf

| Directory      | File                       | Purpose                                                                                  |
|----------------|----------------------------|------------------------------------------------------------------------------------------|
| `sender/`      | `datastream.py`            | Reads reactor power from OPC UA, prints to console, logs to CSV, and streams to serial.  |
| `receiver/`    | `pi_receiver.py`           | Raspberry Pi receiver. Parses serial input and toggles a GPIO LED.                       |
|                | `ANSoutput_1.1.ino`        | Arduino receiver. Parses serial input and drives two LEDs (red/green).                   |
| `testing/`     | `virtual_pi.py`            | Mock receiver for testing on the VDI. Listens on TCP and emulates LED behavior.          |
| `diagnostics/` | `datastream_diagnostics.m` | MATLAB script that searches a Simulink model for candidate signal blocks.                |
|                | `reactor_diagnostics.m`    | MATLAB script that lists nonvirtual blocks inside the RX CORE subsystem.                 |
|                | `tags.py`                  | OPC UA client that walks the server tree and outputs a table of reactor tags.            |
| `docs/`        | `Directions.pdf`           | Raspberry Pi setup instructions (USB gadget mode, LED wiring, script deployment).        |
|                | `Parameter Tags.pdf`       | Reference table of 153 simulator tags and their real-reactor correlations.               |

### Before you begin

#### 1. ASHERAH must be running

The OPC UA server is started separately from the Simulink model. Before
running this script, make sure:

- The `i4BrSrv` OPC UA server is running. From the ASHERAH install
  folder, this is typically started with running the following commands in a terminal:

        cd [ANS_15JUL21]\I4\Win64
        cancer.exe simulation.xml

- The Simulink model is running (via `ans_app` START button, or by
pressing Run in Simulink after `ans_load` and `ans_simdiag_15jul21`).

Without a running simulation, the OPC UA tags will exist but their
values will be static (whatever they were at initialization).

#### 2. Python

Python 3.10 or newer is required. To check run the following command in a terminal:

        python --version

#### 3. Python packages

Install both required packages with the following commands in a terminal:

        pip install opcua
        pip install pyserial

If you get a permissions error, use `pip install --user opcua` and
`pip install --user pyserial` instead.

### Installation

1. Place `datastream.py` and `virtual_pi.py` in a folder, e.g.
   `C:\ANS_DataStream`.
2. Open a terminal and navigate to the folder with the following command:

        cd C:\ANS_DataStream

### Usage

Testing on the VDI without hardware requires two terminals, both opened
to the project folder.

**Terminal 1 — start the mock receiver:**

        python virtual_pi.py

Expected output:

    Mock Pi listening on 0.0.0.0:5005, threshold = 100.26 %
    Waiting for sender...

**Terminal 2 — start the sender** (with ASHERAH already running):

        python datastream.py

Expected output on Terminal 2:

    Connecting to opc.tcp://localhost:53530/...
    Connected successfully!
    Searching for 'RX_ReactorPower' in the node tree...
    Found node! NodeID: StringNodeId(ns=5;s=RX_ReactorPower)
    Serial output open on socket://localhost:5005 at 115200 baud
    Logging to rx_power_log.csv
    Reading values every 1 second. Press Ctrl+C to stop.
    RX_ReactorPower = 100.2746 %
    RX_ReactorPower = 100.2703 %
    RX_ReactorPower = 100.2660 %
    ...

Expected output on Terminal 1 when the value crosses the threshold:

    Sender connected from ('127.0.0.1', 53233)
    [   1] LED ON  (value = 100.2746 %, threshold = 100.26 %)
    [  18] LED OFF (value = 100.2594 %, threshold = 100.26 %)
    [  42] LED ON  (value = 100.2612 %, threshold = 100.26 %)
    ...

The mock receiver only prints when the LED **state changes**, so long
stretches of silence are normal. Press **Ctrl + C** in either terminal
to stop.

### Output files

A CSV file named `rx_power_log.csv` is created in the same folder as
the sender. It has a header row and one row per sample:

    timestamp,rx_reactor_power_pct
    2026-09-14T14:32:11.847,99.9731
    2026-09-14T14:32:12.849,99.9723
    2026-09-14T14:32:13.851,99.9715

Notes:

- The log is **overwritten** at the start of each run. If you want to
  accumulate logs across runs, change the `open(LOG_FILE, "w", ...)`
  call to `open(LOG_FILE, "a", ...)` and skip the header row when the
  file already exists.
- The file is **flushed after every row**, so no data is lost even if
  the script is interrupted with Ctrl+C.
- Timestamps are ISO 8601 with millisecond precision, which sorts
  correctly and parses cleanly in Excel, pandas, and most analysis
  tools.

### Configuration

#### Sender (`datastream.py`)

| Variable      | Default                      | Purpose                                                                                                                                                                                                                                   |
|---------------|------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `URL`         | `opc.tcp://localhost:53530/` | OPC UA server address. Change this only if the server is on a different machine or port.                                                                                                                                                  |
| `DELAY`       | `1`                          | Seconds between readings. Lower values give faster updates but may flood the console and produce larger logs.                                                                                                                             |
| `LOG_FILE`    | `rx_power_log.csv`           | Path to the output CSV file. Can be relative or absolute.                                                                                                                                                                                 |
| `SERIAL_PORT` | `socket://localhost:5005`    | Serial output target. Use `socket://host:port` for testing with `virtual_pi.py`, a COM port (e.g. `COM3`) for real hardware on Windows, or a device path (e.g. `/dev/ttyACM0`) on Linux. Set to `None` to disable serial output entirely. |
| `BAUD_RATE`   | `115200`                     | Serial baud rate. Must match the receiver.                                                                                                                                                                                                |

#### Mock receiver (`virtual_pi.py`)

| Variable    | Default   | Purpose                                                                                                                                      |
|-------------|-----------|----------------------------------------------------------------------------------------------------------------------------------------------|
| `HOST`      | `0.0.0.0` | Interface to bind to. `0.0.0.0` listens on all interfaces.                                                                                   |
| `PORT`      | `5005`    | TCP port to listen on. Must match the port in `SERIAL_PORT`.                                                                                 |
| `THRESHOLD` | `100`     | Value above which the LED turns on. Set this to a value inside the drift range of the reactor power you observe, so the LED toggles visibly. |

#### Raspberry Pi receiver (`pi_receiver.py`)

| Variable    | Default   | Purpose                                                       |
|-------------|-----------|---------------------------------------------------------------|
| `THRESHOLD` | `100`     | Value above which the LED turns on.                           |
| `BAUD_RATE` | `115200`  | Serial baud rate. Must match `BAUD_RATE` in `datastream.py`.  |
| `GPIO_PIN`  | `17`      | BCM pin number for the LED. GPIO 17 = physical pin 11.        |

#### Arduino receiver (`ANSoutput_1.1.ino`)

The Arduino sketch hardcodes its configuration as constants at the top
of the file:

| Constant     | Default | Purpose                                                       |
|--------------|---------|---------------------------------------------------------------|
| `redLight`   | `5`     | Digital pin for the red LED. On when reactor power > 100%.    |
| `greenLight` | `4`     | Digital pin for the green LED. On when reactor power ≤ 100%.  |

The baud rate is set inside `setup()` and must match `BAUD_RATE` in
`datastream.py`.

### Receiver setup — Raspberry Pi

Full step-by-step instructions are in `docs/Directions.pdf`. The
summary below is a quick reference; consult the PDF for hardware
wiring, USB gadget mode configuration, and troubleshooting.

#### What the receiver does

`pi_receiver.py` opens the incoming serial port, reads ASCII float
values terminated by newlines, and toggles a GPIO LED when the value
crosses a configurable threshold.

#### Pi requirements

- Raspberry Pi (developed and tested on a Pi Zero 2 W)
- Raspberry Pi OS installed and booted
- USB gadget mode enabled (see `Directions.pdf`, Section 3)
- `pyserial` and `gpiozero` installed:

        pip install pyserial gpiozero

- An LED wired to GPIO 17 (pin 11) with a 330 ohm resistor to GND
  (pin 6)

#### Pi deployment

Copy `pi_receiver.py` to the Pi (via USB drive, `scp`, or manual paste).
Then, with the Pi connected to the sender's USB port:

        python3 pi_receiver.py

Expected output:

    Using serial port: /dev/ttyGS0
    Baud rate: 115200, threshold: 100 %
    LED on GPIO 17. Waiting for data...

The LED will toggle as the reactor power crosses the threshold.

#### Adjusting the threshold

The default `THRESHOLD = 100` may or may not fall inside the range the
reactor power is currently drifting through. Observe the values printed
by `datastream.py` for ~30 seconds, pick a midpoint, and edit the
`THRESHOLD` constant at the top of `pi_receiver.py`.

### Receiver setup — Arduino

The Arduino sketch is standalone and was developed independently of the
Raspberry Pi receiver. It behaves differently: instead of toggling a
single LED at a threshold, it drives two LEDs based on whether the
reactor power is above or below 100%.

#### What the sketch does

- Reads incoming serial data with `Serial.parseFloat()`.
- If `currentPower > 100`, red LED on, green LED off.
- Otherwise, green LED on, red LED off.

#### Arduino requirements

- Arduino board with at least two digital outputs
- Two LEDs (one red, one green) with appropriate current-limiting
  resistors (typically 220–330 ohm)
- USB cable to connect the Arduino to the sender

#### Wiring

- Red LED to digital pin 5
- Green LED to digital pin 4
- Both LED cathodes to GND through resistors

#### Arduino deployment

1. Open `ANSoutput_1.1.ino` in the Arduino IDE.
2. Upload to the board.
3. Connect the Arduino to the sender via USB.
4. Note the COM port the Arduino appears as (Windows: Device Manager >
   Ports (COM & LPT); Linux/Mac: `ls /dev/tty.*`).
5. Set `SERIAL_PORT` in `datastream.py` to that port.
6. Run `datastream.py`. The LEDs will respond to the incoming values.

#### Behavior note

The Arduino sketch does not use a configurable threshold — the value
100 is hardcoded. To change it, edit the comparison inside `loop()`.

### Discovering tags

The OPC UA server exposes roughly 150+ reactor tags. If you want to
stream something other than `RX_ReactorPower`, this section shows how
to find what's available.

#### Generate a tag reference table

`diagnostics/tags.py` walks the OPC UA server tree, filters out
server-diagnostic nodes, and prints a two-column table of every
reactor-relevant tag and its likely real-reactor correlation. It was
used to generate `docs/Parameter Tags.pdf`.

With ASHERAH running, run:

    python tags.py

The console output is a plain-text table with columns `Parameter` and
`Real-Reactor Correlation`. To regenerate the PDF, redirect the output
to a text file and format it as needed.

The correlation mapping is a heuristic based on ANS documentation and
standard PWR nomenclature. It is defined in two dictionaries at the top
of the script (`SYSTEM_MAP` for subsystem prefixes, `TOKEN_MAP` for
individual tokens). If a tag isn't recognized, it passes through with
its raw name so you can spot it and extend the maps.

#### Search the Simulink model (advanced)

Two MATLAB scripts in `diagnostics/` help locate signals inside the
Simulink model itself, for cases where you need to trace a value back
to its source block:

- `datastream_diagnostics.m` — searches the model for blocks matching
  keywords like `PRIMARY`, `Core`, `Power`, `Flux`. Useful for finding
  which subsystem a signal lives in.
- `reactor_diagnostics.m` — lists the nonvirtual blocks (Gains, Sums,
  Integrators) inside the `RX CORE` subsystem. Useful for tracing a
  signal to the block that actually computes it.

Both scripts operate on the currently open model (`bdroot`). Run them
from the MATLAB Command Window with the ASHERAH model open.

### Troubleshooting

#### "Connection refused" or "Could not connect"

- The OPC UA server isn't running. Start `cancer.exe simulation.xml`
  (see Before you begin).
- The server is running on a different port. Check `simulation.xml`
  for the configured port and update `URL` in the script.

#### "Could not find 'RX_ReactorPower'"

- The script will print the top-level nodes it does see. Use that
  output to adjust the search in `find_node()`.
- The server may not have loaded its tag list. Make sure
  `simulation.xml` matches the ANS release you're running.

#### Values are static (not changing)

- The Simulink simulation isn't actually running. Confirm the
  simulation status in the Simulink toolbar, or check the ans_app
  window: the STOP button should be active, not START.

#### Values look wrong (e.g. always 0, or in the millions)

- You may be reading a different tag than expected. The reactor power
  in percent is `RX_ReactorPower`. If you want raw thermal power in
  watts, that's a different tag (search for `RX_TotalPower` or similar
  in `docs/Parameter Tags.pdf`).

#### The LED never toggles on `virtual_pi.py`

- The threshold is outside the range the reactor power is currently
  drifting through. Observe the values printed by the sender for ~30
  seconds, pick a midpoint, and set `THRESHOLD` in `virtual_pi.py` to
  that value.
- The sender never connected. Confirm Terminal 2 shows
  `Serial output open on socket://localhost:5005`.

#### The CSV file is empty or missing rows

- Check that the script was run from the folder where you expect the
  log to appear. Use the `cd` command from the Installation section
  before running.
- Confirm the process had permission to write to the folder. Try an
  absolute path like `C:\ANS_DataStream\rx_power_log.csv` in `LOG_FILE`
  if in doubt.

#### The Pi shows "No serial device found"

- The USB cable is in the wrong port. Use the OTG port, not the power
  port.
- USB gadget mode isn't enabled. See `docs/Directions.pdf`, Section 3.
- The cable is charge-only. Swap for a data cable.
- Checked paths are `/dev/ttyGS*`, `/dev/ttyACM*`, `/dev/ttyUSB*`.
  The error message lists what the script looked for.

#### No COM port appears on the sender

- Try a different USB cable (charge-only cables are a common cause).
- On Windows, install the Raspberry Pi USB serial driver.
- On Linux/Mac, check `ls /dev/tty.*` to see available devices.

#### The Pi LED doesn't toggle

- `THRESHOLD` in `pi_receiver.py` is outside the current reactor power
  range. Observe `datastream.py` output for ~30 seconds, pick a value
  in the middle of the range, and update the constant.
- The LED is wired to the wrong pin. Confirm the anode side connects
  to GPIO 17 (pin 11) through a 330 ohm resistor, and the cathode side
  connects to GND (pin 6).

#### `cryptography is not installed, use of crypto disabled`

- Just a warning, nothing actually important is happening. The `opcua`
  library checks for optional cryptography support, but ANS's local
  OPC UA server doesn't use encryption. Ignore it, or silence it with
  `pip install cryptography`.

#### Python errors about `Node | None`

- Your Python version is older than 3.10. Either upgrade Python, or
  add this as the first line of the script:

        from __future__ import annotations

### Extending

#### Streaming a different tag

1. Find the tag you want in `docs/Parameter Tags.pdf` (or regenerate
   with `tags.py`).
2. In `datastream.py`, replace `"RX_ReactorPower"` in the
   `find_node(...)` call with the tag name.
3. Update the print statement and CSV header to match.
4. If the tag name is longer or shorter than the original, adjust the
   wire format in the serial write if your receiver expects a fixed
   width.

#### Streaming multiple tags

The current wire format sends one float per line. To send multiple
values, you'll need to update both ends:

1. In `datastream.py`, build a single string with comma-separated
   values (e.g. `f"{power:.4f},{temp:.4f}\n"`) and write that to
   serial. Update the CSV writer to include the new columns.
2. In `pi_receiver.py` (or the Arduino sketch), split each incoming
   line on `,` and parse each field separately.

This will also require updating the receiver's threshold logic if the
different tags need different behaviors.

#### Swapping serial for a network transport

For longer distances or deployments where USB isn't practical, replace
the serial output with UDP or TCP. The `socket://` URL used in testing
already demonstrates the pattern — a real UDP sender is a small change
to `datastream.py`. The receiver would bind a socket instead of opening
a serial port, but the parsing logic stays identical.

#### Adding a new receiver

Any device that can read newline-terminated ASCII floats over serial
can act as a receiver. The parsing logic in `pi_receiver.py` (buffer,
split on `\n`, `float()`, compare to threshold) is transport-agnostic
and can be ported to any language or platform.
