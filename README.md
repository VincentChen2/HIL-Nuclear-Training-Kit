# Portable-Hardware-in-the-Loop-OT-Training-Kit-for-Global-Nuclear-Cybersecurity-Education

## ASHERAH Reactor Power Data Stream

Two Python scripts that read real-time reactor power from the ASHERAH
NPP Simulator via OPC UA, then stream it to a downstream device over
serial, while logging to CSV.

- `datastream.py` — the sender. Reads from OPC UA, prints to console,
  logs to CSV, and writes to a serial port.
- `virtual_pi.py` — a mock receiver for testing. Listens on a TCP
  socket and emulates the Raspberry Pi's LED behavior, so the entire
  pipeline can be validated without any hardware.

### What it does

The sender connects to the OPC UA server the ASHERAH Simulink model
exposes, locates the `RX_ReactorPower` node, and reads its value once
per second. Each sample is:

1. Printed to the console as a percentage (e.g. `99.9731 %`)
2. Appended to a CSV log with an ISO-8601 timestamp
3. Written to a serial port as an ASCII string followed by `\n`

The receiver parses each line, compares it to a configurable threshold,
and toggles an LED (or any other indicator) when the value crosses it.

The data pipeline looks like this:

    ASHERAH Simulink model
       ↓  (writes once per second)
    OPC UA Server (i4BrSrv on localhost:53530)
       ↓  (datastream.py reads)
       ├── Python console output
       ├── CSV log file (rx_power_log.csv)
       └── Serial port (real hardware or socket://localhost:5005)

### Prerequisites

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

1. Create a folder for this project, e.g. `C:\ANS_DataStream`.
2. Place `datastream.py` and `virtual_pi.py` inside it.
3. Open a terminal and navigate to the folder with the following command:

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

| Variable      | Default                       | Purpose |
|---------------|-------------------------------|---------|
| `URL`         | `opc.tcp://localhost:53530/`  | OPC UA server address. Change this only if the server is on a different machine or port. |
| `DELAY`       | `1`                           | Seconds between readings. Lower values give faster updates but may flood the console and produce larger logs. |
| `LOG_FILE`    | `rx_power_log.csv`            | Path to the output CSV file. Can be relative or absolute. |
| `SERIAL_PORT` | `socket://localhost:5005`     | Serial output target. Use `socket://host:port` for testing with `virtual_pi.py`, a COM port (e.g. `COM3`) for real hardware on Windows, or a device path (e.g. `/dev/ttyACM0`) on Linux. Set to `None` to disable serial output entirely. |
| `BAUD_RATE`   | `115200`                      | Serial baud rate. Only used when `SERIAL_PORT` is a real device. |

#### Receiver (`virtual_pi.py`)

| Variable    | Default   | Purpose                                                      |
|-------------|-----------|--------------------------------------------------------------|
| `HOST`      | `0.0.0.0` | Interface to bind to. `0.0.0.0` listens on all interfaces.   |
| `PORT`      | `5005`    | TCP port to listen on. Must match the port in `SERIAL_PORT`. |
| `THRESHOLD` | `100.26`  | Value above which the LED turns on. Set this to a value inside the drift range of the reactor power you observe, so the LED toggles visibly. |

### Testing strategy

The `socket://` URL scheme in pyserial lets the sender write to a TCP
socket as if it were a serial port. This makes it possible to test the
entire pipeline (sender logic, wire format, receiver parsing, and
threshold behavior) on the VDI alone, with no hardware.

Once the pipeline works with `virtual_pi.py`, the only unknown when
moving to real hardware is the physical serial link. The wire format,
parsing, and threshold logic are already proven.

### Troubleshooting

#### "Connection refused" or "Could not connect"

- The OPC UA server isn't running. Start `cancer.exe simulation.xml`
  (see Prerequisites above).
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

- You may be reading a different tag than expected. The reactor
  power in percent is `RX_ReactorPower`. If you want raw thermal
  power in watts, that's a different tag (search for `RX_TotalPower`
  or similar in the ANS I/O list).
- *Additional tags are in development.*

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

- Just a warning, nothing actually important is happening. The `opcua` library checks for optional
  cryptography support, but ANS's local OPC UA server doesn't use
  encryption. Ignore it, or silence it with `pip install cryptography`.

#### Python errors about `Node | None`

- Your Python version is older than 3.10. Either upgrade Python, or
  add this as the first line of the script:

        from __future__ import annotations

### Extending to real hardware

The `virtual_pi.py` receiver is a stand-in for a Raspberry Pi. To move
to real hardware:

1. Change `SERIAL_PORT` in `datastream.py` from
   `"socket://localhost:5005"` to the actual serial device path
   (e.g. `"COM3"` on Windows, `"/dev/ttyACM0"` on the Pi).
2. Replace `virtual_pi.py` with a script that opens the same serial
   port on the Pi and drives a GPIO pin based on the same threshold
   logic. The parsing code (buffer, split on `\n`, `float()`, compare)
   is identical — only the transport and the LED output change.
