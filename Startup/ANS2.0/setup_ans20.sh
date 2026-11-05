#!/bin/bash

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

export PYTHONPATH="$HOME/.local/lib/python3.10/site-packages:$PYTHONPATH"

SIM_ARGS="$@"
if [ -z "$SIM_ARGS" ]; then
    SIM_ARGS="--sim v2"
fi

echo "=================================================="
echo " 1. Checking Dependencies"
echo "=================================================="

if ! python3 -m pip --version &> /dev/null; then
    echo "WARNING: pip is not installed or not in your PATH."
else
    echo "Installing/updating required Python packages..."
    python3 -m pip install --user pyserial opcua selenium matplotlib pillow --force-reinstall || echo "Warning: Package installation failed."
fi

if ! python3 -c "import tkinter" &> /dev/null; then
    echo "WARNING: python3-tkinter is not installed. The GUI will fail to launch."
fi

echo ""
echo "=================================================="
echo " 2. Starting ANS 2.0 Deployment"
echo "=================================================="

cd /ans20/ANS_RTW_V2.0 || { echo "Error: Could not find /ans20/ANS_RTW_V2.0"; exit 1; }
echo "Running ans_deploy..."
sudo ./ans_deploy 1 | tee /tmp/ans_deploy.log
sleep 1

echo "Waiting for deployment to finish..."
while ! grep -qi "done" /tmp/ans_deploy.log; do
    sleep 2
done
echo "Deployment finished!"

echo ""
echo "=================================================="
echo " 3. Launching Browser Automation"
echo "=================================================="

sleep 5
echo "Running automation script from: $SCRIPT_DIR"
python3 "$SCRIPT_DIR/automate_browser.py" &
BROWSER_PID=$!
sleep 3

echo ""
echo "=================================================="
echo " 4. Starting Dashboard and Datastream"
echo "=================================================="

pkill -f Dashboard_GUI.py 2>/dev/null || true
pkill -f datastream.py 2>/dev/null || true
sleep 1

echo "Starting Dashboard GUI in the background..."
python3 "$SCRIPT_DIR/Dashboard_GUI.py" --auto &
GUI_PID=$!

echo "Waiting for GUI to bind to port 5005..."
while ! python3 -c "import socket; s=socket.socket(); s.settimeout(0.5); s.connect(('127.0.0.1', 5005))" 2>/dev/null; do
    sleep 0.5
done
echo "GUI is ready!"

echo "Starting Datastream ($SIM_ARGS)..."
python3 "$SCRIPT_DIR/datastream.py" $SIM_ARGS || true

echo "Datastream stopped. Closing GUI and Browsers..."
kill $GUI_PID 2>/dev/null || true
kill $BROWSER_PID 2>/dev/null || true
echo "Done."