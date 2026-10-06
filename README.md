# Portable-Hardware-in-the-Loop-OT-Training-Kit-for-Global-Nuclear-Cybersecurity-Education

## ASHERAH / ARCADE Reactor Power Data Stream

A toolkit for streaming real-time reactor power from an ASHERAH NPP
Simulator or the ARCADE training environment to external hardware over
a serial connection. The kit includes a sender that reads from either
OPC UA or Modbus, two receiver implementations (Raspberry Pi and
Arduino), a mock receiver for testing without hardware, and diagnostic
utilities for discovering available OPC UA tags.

### What it does

The sender reads the `RX_ReactorPower` value once per second from one
of three deployments (ASHERAH 1.0, ASHERAH 2.0, or ARCADE) and fans each
sample out three ways:

1. Printed to the console as a percentage (e.g. `99.9731 %`)
2. Appended to a CSV log with an ISO-8601 timestamp
3. Written to a serial port as an ASCII string followed by `\n`

The receiver parses each line, compares it to a configurable threshold,
and toggles an LED (or any other indicator) when the value crosses it.
Two receiver implementations are included:

- `pi_receiver.py` — for Raspberry Pi. Toggles a single LED at one
  threshold. Setup details in `docs/Directions.pdf`.
- `ANSoutput_1.1.ino` — for Arduino. Uses two LEDs (red above 100%,
  green at or below 100%).

The two receivers are not yet aligned. They were developed independently
and will be unified during the alpha prototype phase.

The data pipeline looks like this:

    ASHERAH 1.0 / 2.0              ARCADE environment
    (OPC UA server)                (Modbus, SG PLC)
         ↓                              ↓
         └──────── datastream.py ───────┘
                       ↓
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
        ├── Parameter Tags.pdf
        ├── Starting ANS2.0.pdf
        └── Starting ARCADE.pdf

| Directory      | File                       | Purpose                                                                                     |
|----------------|----------------------------|---------------------------------------------------------------------------------------------|
| `sender/`      | `datastream.py`            | Reads reactor power (OPC UA or Modbus), prints to console, logs to CSV, streams to serial.  |
| `receiver/`    | `pi_receiver.py`           | Raspberry Pi receiver. Parses serial input and toggles a GPIO LED.                          |
|                | `ANSoutput_1.1.ino`        | Arduino receiver. Parses serial input and drives two LEDs (red/green).                      |
| `testing/`     | `virtual_pi.py`            | Mock receiver for testing on the VDI. Listens on TCP and emulates LED behavior.             |
| `diagnostics/` | `datastream_diagnostics.m` | MATLAB script that searches a Simulink model for candidate signal blocks.                   |
|                | `reactor_diagnostics.m`    | MATLAB script that lists nonvirtual blocks inside the RX CORE subsystem.                    |
|                | `tags.py`                  | OPC UA client that walks the server tree and outputs a table of reactor tags.               |
| `docs/`        | `Directions.pdf`           | Raspberry Pi receiver setup (gadget mode, wiring, deployment, Pi-specific troubleshooting). |
|                | `Parameter Tags.pdf`       | Reference table of 153 OPC UA tags and their real-reactor correlations.                     |
|                | `Starting ANS2.0.pdf`      | Step-by-step instructions for starting the ANS 2.0 environment.                             |
|                | `Starting ARCADE.pdf`      | Step-by-step instructions for starting the ARCADE environment.                              |

### Before you begin

#### 1. Deployment must be running

Each supported deployment has its own startup procedure. See the
corresponding document:

- **ASHERAH 1.0 (local Simulink).** See the ASHERAH 1.0 User Guide
  included with the ANS_15JUL21 release.
- **ASHERAH 2.0 (containerized).** See `docs/Starting ANS2.0.pdf`.
- **ARCADE (minimega / Modbus).** See `docs/Starting ARCADE.pdf`.

Without a running simulation, the values will be static or the
connection will be refused.

#### 2. Python

Python 3.10 or newer is required. To check run the following command in a terminal:

        python --version

#### 3. Python packages

The packages needed depend on which deployments you intend to use:

| Package    | Needed for                                     |
|------------|------------------------------------------------|
| `opcua`    | `--sim v1`, `--sim v2` (OPC UA sources)        |
| `pyserial` | Serial output to real hardware (COM port, etc.)|

Install with:

        pip install opcua pyserial

If you get a permissions error, use `pip install --user opcua pyserial`.

The `--sim arcade` preset uses only Python's standard library — no
installation required. On hosts without `pyserial`, the mock receiver
(`socket://localhost:5005`) still works via a built-in fallback.

### Installation

1. Place `datastream.py` and `virtual_pi.py` in a folder, e.g.
   `C:\ANS_DataStream`.
2. Open a terminal and navigate to the folder with the following command:

        cd C:\ANS_DataStream

### Usage

The sender accepts two optional flags that select which deployment to
connect to:

    python datastream.py --sim v1       # ASHERAH 1.0 (OPC UA, localhost)
    python datastream.py --sim v2       # ASHERAH 2.0 (OPC UA, networked)
    python datastream.py --sim arcade   # ARCADE (Modbus, SG PLC)
    python datastream.py --url opc.tcp://host:port/   # custom OPC UA URL

If neither flag is given, the default is `--sim v1`. The `--url` flag
is only valid for OPC UA presets.

Testing without hardware requires two terminals, both opened to the
project folder.

**Terminal 1 — start the mock receiver:**

        python virtual_pi.py

Expected output:

    Mock Pi listening on 0.0.0.0:5005, threshold = 100.26 %
    Waiting for sender...

**Terminal 2 — start the sender** (with the deployment already running):

        python datastream.py --sim arcade

Expected output on Terminal 2:

    Connecting to Modbus PLC 20.0.1.15:502, register 2056, slave 1...
    Connected successfully!
    Note: pyserial not installed, using socket fallback.
    Serial output open on socket://localhost:5005 at 115200 baud
    Logging to rx_power_log.csv
    Reading values every 1 second. Press Ctrl+C to stop.
    RX_ReactorPower = 99.9865 %
    RX_ReactorPower = 99.9866 %
    RX_ReactorPower = 99.9866 %
    ...

Expected output on Terminal 1 when the value crosses the threshold:

    Sender connected from ('127.0.0.1', 53233)
    [   1] LED ON  (value = 99.9865 %, threshold = 99.9860 %)
    [  42] LED OFF (value = 99.9859 %, threshold = 99.9860 %)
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

| Variable       | Default                       | Purpose                                                                                                                                                                                  |
|----------------|-------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `SIM_PRESETS`  | see below                     | Dictionary of known deployments, keyed by short name. Edit here to add or update deployments.                                                                                            |
| `DEFAULT_SIM`  | `"v1"`                        | Which preset to use if `--sim` is not passed.                                                                                                                                            |
| `DELAY`        | `1`                           | Seconds between readings.                                                                                                                                                                |
| `LOG_FILE`     | `rx_power_log.csv`            | Path to the output CSV file.                                                                                                                                                             |
| `SERIAL_PORT`  | `socket://localhost:5005`     | Serial output target. Use `socket://host:port` for testing, a COM port (e.g. `COM3`) for hardware on Windows, or a device path (e.g. `/dev/ttyACM0`) on Linux. Set to `None` to disable. |
| `BAUD_RATE`    | `115200`                      | Serial baud rate. Must match the receiver.                                                                                                                                               |

Current `SIM_PRESETS`:

    {
        "v1":     {"proto": "opcua",  "url": "opc.tcp://localhost:53530/", "tag": "RX_ReactorPower"},
        "v2":     {"proto": "opcua",  "url": "opc.tcp://10.2.1.10:53530/", "tag": "RX_ReactorPower"},
        "arcade": {"proto": "modbus", "ip": "20.0.1.15", "port": 502, "register": 2056, "slave": 1},
    }

#### Receivers

Receiver configuration tables are documented alongside each receiver's
setup instructions:

- Raspberry Pi: see `docs/Directions.pdf`.
- Arduino: see the Arduino receiver section below.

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

#### Configuration

The Arduino sketch hardcodes its configuration as constants at the top
of the file:

| Constant     | Default | Purpose                                                       |
|--------------|---------|---------------------------------------------------------------|
| `redLight`   | `5`     | Digital pin for the red LED. On when reactor power > 100%.    |
| `greenLight` | `4`     | Digital pin for the green LED. On when reactor power ≤ 100%.  |

The baud rate is set inside `setup()` and must match `BAUD_RATE` in
`datastream.py`.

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

The OPC UA deployments expose roughly 150+ reactor tags. If you want to
stream something other than `RX_ReactorPower`, this section shows how
to find what's available.

**Note:** This tooling only applies to the OPC UA presets (`v1`, `v2`).
ARCADE exposes a fixed set of tags through the DataBroker's Modbus
mapping; see the DataBroker config for the register list.

#### Generate a tag reference table

`diagnostics/tags.py` walks the OPC UA server tree, filters out
server-diagnostic nodes, and prints a two-column table of every
reactor-relevant tag and its likely real-reactor correlation. It was
used to generate `docs/Parameter Tags.pdf`.

With ASHERAH running, run:

    python tags.py --sim v2

The `--sim` flag works the same as in `datastream.py`.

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

- The deployment isn't running. See Before you begin for the startup
  procedure for your deployment.
- The wrong `--sim` preset was used. Confirm the address printed by
  the sender matches the deployment you intended to connect to.

#### "Could not find 'RX_ReactorPower'" (OPC UA presets)

- The script will print the top-level nodes it does see. Use that
  output to adjust the search in `find_node()`.
- The server may not have loaded its tag list. Make sure the simulator
  is fully initialized before running the sender.

#### Modbus read fails (ARCADE preset)

- Confirm the ARCADE environment is up and the PLC is reachable:

        python3 -c "import socket; s=socket.socket(); s.settimeout(3); s.connect(('20.0.1.15',502)); print('reachable'); s.close()"

- If the connection succeeds but values are zero, the register address
  may be wrong. Verify against `/opt/DB/input.json` inside the SIM VM.
- If values look scrambled, check the Modbus slave ID. The default is
  `1`, but some PLC configurations use `0` or `255`.

#### Values are static (not changing)

- The simulation isn't actually running. Confirm the deployment UI
  shows the simulation in an active state.

#### Values look wrong (e.g. always 0, or in the millions)

- You may be reading a different tag than expected. The reactor power
  in percent is `RX_ReactorPower`. For raw thermal power in watts, see
  a different tag (search for `RX_TotalPower` or similar in
  `docs/Parameter Tags.pdf`).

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

#### `cryptography is not installed, use of crypto disabled`

- Just a warning. The `opcua` library checks for optional cryptography
  support, and most ASHERAH deployments don't require it. Ignore it, or
  silence it with `pip install cryptography`.

#### Python errors about `Node | None`

- Your Python version is older than 3.10. Either upgrade Python, or
  add this as the first line of the script:

        from __future__ import annotations

#### Hardware-specific problems (Pi)

- See `docs/Directions.pdf` for Pi-specific troubleshooting.

### Extending

#### Streaming a different tag

1. Find the tag you want in `docs/Parameter Tags.pdf` (or regenerate
   with `tags.py`).
2. In `datastream.py`, update the `"tag"` field in the relevant
   `SIM_PRESETS` entry.
3. Update the print statement and CSV header to match.

For ARCADE, update the `"register"` field instead.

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

#### Adding a new deployment

Add an entry to the `SIM_PRESETS` dictionary at the top of
`datastream.py`. For OPC UA sources, specify `"proto": "opcua"` and a
`"url"`. For Modbus sources, specify `"proto": "modbus"` along with
`"ip"`, `"port"`, `"register"`, and `"slave"`.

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
