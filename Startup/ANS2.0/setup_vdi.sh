#!/bin/bash

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

export PYTHONPATH="$HOME/.local/lib/python3.10/site-packages:$PYTHONPATH"

SIM_ARGS="$@"
if [ -z "$SIM_ARGS" ]; then
    SIM_ARGS="--sim v2"
fi

echo "=================================================="
echo " 1. Checking Dependencies (VDI)"
echo "=================================================="

if ! python3 -m pip --version &> /dev/null; then
    echo "WARNING: pip is not installed or not in your PATH."
else
    python3 -m pip install --user pyserial opcua selenium matplotlib pillow --force-reinstall || echo "Warning: Package installation failed."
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
python3 "$SCRIPT_DIR/automate_browser.py" &
BROWSER_PID=$!
sleep 3

echo ""
echo "=================================================="
echo " 4. Auto-Discovering Raspberry Pi"
echo "=================================================="

PI_IP=$(python3 "$SCRIPT_DIR/find_pi.py" | tail -n 1) || PI_IP="localhost"

echo "Connecting to Pi at: $PI_IP"

echo ""
echo "=================================================="
echo " 5. Starting Datastream (Sending to Pi)"
echo "=================================================="

pkill -f datastream.py 2>/dev/null || true
sleep 1

python3 "$SCRIPT_DIR/datastream.py" $SIM_ARGS --host "$PI_IP" || true

echo "Datastream stopped. Closing Browsers..."
kill $BROWSER_PID 2>/dev/null || true
echo "Done."