#!/bin/bash

set -e

echo "=================================================="
echo " 1. Checking Python Dependencies"
echo "=================================================="

if ! python3 -m pip --version &> /dev/null; then
    echo "WARNING: pip is not installed or not in your PATH."
    echo "You may need to run: sudo apt install python3-pip python3-venv"
    echo "Attempting to continue anyway..."
else
    echo "Installing/updating required Python packages..."
    python3 -m pip install --user pyserial opcua selenium || echo "Warning: Package installation failed. Script may crash if packages are missing."
fi

echo ""
echo "=================================================="
echo " 2. Starting ANS 2.0 Deployment"
echo "=================================================="

cd /ans20/ANS_RTW_V2.0 || { echo "Error: Could not find /ans20/ANS_RTW_V2.0"; exit 1; }
echo "Running ans_deploy..."
sudo ./ans_deploy 1 | tee /tmp/ans_deploy.log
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
python3 automate_browser.py