# Portable-Hardware-in-the-Loop-OT-Training-Kit-for-Global-Nuclear-Cybersecurity-Education

## ASHERAH Reactor Power Data Stream

A Python script that reads real-time reactor power values from the
ASHERAH NPP Simulator via OPC UA and prints them to the console.

### What it does

Connects to the OPC UA server that the ASHERAH Simulink model exposes,
locates the `RX_ReactorPower` node, and reads its value once per second.
Values are printed to the console as percentages (e.g. `99.9731 %`).

The data pipeline looks like this:

    ASHERAH Simulink model
       ↓  (writes once per second)
    OPC UA Server (i4BrSrv on localhost:53530)
       ↓  (this script reads)
    Python console output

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

#### 3. The `opcua` Python package

Install with the following command in a terminal:

        pip install opcua

If you get a permissions error, use the following command instead:

        pip install --user opcua


### Installation

1. Create a folder for this project, e.g. `C:\ANS_DataStream`.
2. Place `datastream.py` inside it.
3. Open a terminal and navigate to the folder with the following command:

        cd C:\ANS_DataStream


### Usage

With the ASHERAH simulation running, run the command:

        python datastream.py

You should see output like:

    Connecting to opc.tcp://localhost:53530/...
    Connected successfully!
    Searching for 'RX_ReactorPower' in the node tree...
    Found node! NodeID: StringNodeId(ns=5;s=RX_ReactorPower)
    Reading values every 1 second. Press Ctrl+C to stop.
    RX_ReactorPower = 99.9731 %
    RX_ReactorPower = 99.9723 %
    RX_ReactorPower = 99.9715 %
    ...


To stop, press **Ctrl + C**.

### Configuration

Two values at the top of `datastream.py` can be edited:

| Variable | Default | Purpose |
|----------|---------|---------|
| `URL`    | `opc.tcp://localhost:53530/` | OPC UA server address. Change this only if the server is on a different machine or port. |
| `DELAY`  | `1` | Seconds between readings. Lower values give faster updates but may flood the console. |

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

#### Python errors about `Node | None`

- Your Python version is older than 3.10. Either upgrade Python, or
  add this as the first line of the script:

        from __future__ import annotations