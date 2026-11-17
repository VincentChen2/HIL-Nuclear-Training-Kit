#!/bin/bash

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

echo "=================================================="
echo " 1. Installing System Packages (Raspberry Pi)"
echo "=================================================="

echo "Installing python3-tk, python3-pyserial, python3-matplotlib, python3-pil.imagetk..."
sudo apt-get update
sudo apt-get install -y python3-tk python3-pyserial python3-matplotlib python3-pil.imagetk

echo ""
echo "=================================================="
echo " 2. Starting Dashboard GUI"
echo "=================================================="

pkill -f Dashboard_GUI.py 2>/dev/null || true
sleep 1

echo "Launching Dashboard GUI..."
python3 "$SCRIPT_DIR/Dashboard_GUI.py"

echo "GUI closed."