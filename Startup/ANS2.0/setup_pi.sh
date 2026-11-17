#!/bin/bash

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

echo "=================================================="
echo " 1. Installing System Packages (Raspberry Pi)"
echo "=================================================="

echo "Updating apt repositories..."
sudo apt-get update

echo "Installing GUI and system packages..."
sudo apt-get install -y python3-tk python3-serial python3-matplotlib python3-pil.imagetk

if ! python3 -c "import serial" &> /dev/null; then
    echo "WARNING: 'serial' module not found. Attempting pip fallback..."
    python3 -m pip install --break-system-packages pyserial matplotlib pillow || echo "Pip fallback failed."
fi

echo ""
echo "=================================================="
echo " 2. Starting Dashboard GUI"
echo "=================================================="

pkill -f Dashboard_GUI.py 2>/dev/null || true
sleep 1

echo "Launching Dashboard GUI..."
python3 "$SCRIPT_DIR/Dashboard_GUI.py"

echo "GUI closed."