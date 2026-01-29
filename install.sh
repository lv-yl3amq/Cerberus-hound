#!/bin/bash

# 1. Check if running as Root
if [ "$EUID" -ne 0 ]
  then echo "[-] Please run as root (sudo ./install.sh)"
  exit
fi

echo "[*] Updating system package list..."
apt update

echo "[*] Installing hacking & network tools..."
# 'aircrack-ng' for WiFi attacks, 'dsniff' contains arpspoof, 'nmap' for scanning
apt install -y aircrack-ng dsniff nmap python3-pip net-tools wireless-tools

echo "[*] Installing Python dependencies..."
# If you have a requirements.txt file, uncomment the line below:
# pip3 install -r requirements.txt

# Create a directory for loot if it doesn't exist
if [ ! -d "loot" ]; then
  mkdir loot
  echo "[+] Created 'loot' directory for captures."
fi

echo "[+] Installation complete!"
echo "    Usage: sudo python3 main.py (or your agent script)"
