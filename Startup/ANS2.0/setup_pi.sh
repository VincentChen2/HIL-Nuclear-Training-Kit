#!/bin/bash

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

echo "=================================================="
echo " 1. Installing System Packages (Raspberry Pi)"
echo "=================================================="

if ! dpkg -s python3-tk &> /dev/null; then
    echo "Installing python3-tk and python3-pil.imagetk..."
    sudo apt-get update
    sudo apt-get install -y python3-tk python3-pil.imagetk
else
    echo "System GUI packages already installed."
fi

echo ""
echo "=================================================="
echo " 2. Installing Python Packages (Raspberry Pi)"
echo "=================================================="

echo "Installing pip packages..."
python3 -m pip install --user pyserial matplotlib pillow || echo "Warning: Pip installation failed. The GUI may not launch."

echo ""
echo "=================================================="
echo " 3. Starting Dashboard GUI"
echo "=================================================="

pkill -f Dashboard_GUI.py 2>/dev/null || true
sleep 1

echo "Launching Dashboard GUI..."
python3 "$SCRIPT_DIR/Dashboard_GUI.py"

echo "GUI closed."