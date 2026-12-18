#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

echo "=== [VM2: ics-plc-vm] Installing base packages ==="
sudo apt-get update -y
sudo apt-get install -y \
  git curl net-tools sqlite3 ufw fail2ban \
  python3 python3-pip python3-venv \
  build-essential pkg-config bison flex autoconf automake libtool make \
  cmake libssl-dev

echo "=== [VM2: ics-plc-vm] Installing OpenPLC Runtime v3 ==="
if [ ! -d /opt/OpenPLC_v3 ]; then
  sudo git clone --depth 1 https://github.com/thiagoralves/OpenPLC_v3.git /opt/OpenPLC_v3
fi

cd /opt/OpenPLC_v3
if [ ! -f /opt/OpenPLC_v3/webserver/core/openplc ]; then
  echo "Running OpenPLC_v3 install.sh linux..."
  sudo DEBIAN_FRONTEND=noninteractive ./install.sh linux
fi

echo "=== [VM2: ics-plc-vm] Deploying Factory Control ST Program ==="
sudo cp /tmp/ics_deploy/factory_control.st /opt/OpenPLC_v3/webserver/st_files/factory_control.st
sudo chmod 644 /opt/OpenPLC_v3/webserver/st_files/factory_control.st

cd /opt/OpenPLC_v3/webserver
echo "Compiling factory_control.st via OpenPLC scripts/compile_program.sh..."
sudo ./scripts/compile_program.sh factory_control.st

echo "Registering factory_control.st as active program & enabling autostart + Modbus TCP 502 in openplc.db..."
sudo python3 - <<'PYEOF'
import sqlite3, os

db_path = "/opt/OpenPLC_v3/webserver/openplc.db"
conn = sqlite3.connect(db_path)
cur = conn.cursor()

# Ensure factory_control.st is in Programs table
cur.execute("DELETE FROM Programs WHERE File = ?", ("factory_control.st",))
cur.execute(
    "INSERT INTO Programs (Name, Description, File, Date_upload) VALUES (?, ?, ?, strftime('%s','now'))",
    ("Factory Thermal & Pressure Control", "Simulated industrial factory PLC (Temp/Pressure/Motor/Fan/E-Stop)", "factory_control.st")
)

# Set active_program file
with open("/opt/OpenPLC_v3/webserver/active_program", "w") as f:
    f.write("factory_control.st\n")

# Enable auto-run on boot and Modbus TCP port 502
cur.execute("UPDATE Settings SET Value = 'true' WHERE Key = 'Start_run_mode'")
cur.execute("UPDATE Settings SET Value = '502' WHERE Key = 'Modbus_port'")
conn.commit()

print("Programs:", cur.execute("SELECT Prog_ID, Name, File FROM Programs").fetchall())
print("Settings:", cur.execute("SELECT Key, Value FROM Settings").fetchall())
conn.close()
PYEOF

echo "=== [VM2: ics-plc-vm] Ensuring openplc.service is enabled and running ==="
sudo systemctl daemon-reload
sudo systemctl enable openplc
sudo systemctl restart openplc
sleep 4
sudo systemctl status openplc --no-pager || true

echo "=== [VM2: ics-plc-vm] Setting up Factory Physics Simulator ==="
sudo mkdir -p /opt/ics_factory
sudo cp /tmp/ics_deploy/factory_physics.py /opt/ics_factory/factory_physics.py
sudo chmod 755 /opt/ics_factory/factory_physics.py

if [ ! -d /opt/ics_factory/venv ]; then
  sudo python3 -m venv /opt/ics_factory/venv
fi
sudo /opt/ics_factory/venv/bin/pip install --upgrade pip
sudo /opt/ics_factory/venv/bin/pip install "pymodbus>=3.6,<4.0"

sudo tee /etc/systemd/system/ics-factory-physics.service >/dev/null <<'UNIT'
[Unit]
Description=ICS Simulated Factory Thermal & Pressure Physics Plant
After=network.target openplc.service
Wants=openplc.service

[Service]
Type=simple
ExecStart=/opt/ics_factory/venv/bin/python /opt/ics_factory/factory_physics.py
Restart=always
RestartSec=3
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
UNIT

sudo systemctl daemon-reload
sudo systemctl enable ics-factory-physics
sudo systemctl restart ics-factory-physics
sleep 3

echo "=== [VM2: ics-plc-vm] Verification ==="
sudo ss -tlnp | grep -E ':(502|8080)\b' || true
sudo systemctl is-active openplc
sudo systemctl is-active ics-factory-physics
echo "VM2 PLC setup complete!"
