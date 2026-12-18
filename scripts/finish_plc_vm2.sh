#!/usr/bin/env bash
set -euo pipefail

echo "=== [1/4] Repairing libasiopal in dnp3_src ==="
cd /opt/OpenPLC_v3/utils/dnp3_src
sudo rm -f libasiopal.so*
sudo cmake .
sudo make asiopal
sudo make
sudo make install
sudo ldconfig

echo "=== [2/4] Deploying & Compiling factory_control.st ==="
sed -i 's/\r$//' /tmp/ics_deploy/factory_control.st
sudo cp /tmp/ics_deploy/factory_control.st /opt/OpenPLC_v3/webserver/st_files/factory_control.st
sudo chmod 644 /opt/OpenPLC_v3/webserver/st_files/factory_control.st
cd /opt/OpenPLC_v3/webserver
sudo ./scripts/compile_program.sh factory_control.st

echo "=== [3/4] Configuring openplc.db (Auto-RUN + Modbus TCP 502) ==="
sudo python3 - <<'PYEOF'
import sqlite3
conn = sqlite3.connect("/opt/OpenPLC_v3/webserver/openplc.db")
cur = conn.cursor()
cur.execute("DELETE FROM Programs WHERE File = ?", ("factory_control.st",))
cur.execute(
    "INSERT INTO Programs (Name, Description, File, Date_upload) VALUES (?, ?, ?, strftime('%s','now'))",
    ("Factory Thermal & Pressure Control", "Simulated industrial factory PLC (Temp/Pressure/Motor/Fan/E-Stop)", "factory_control.st")
)
with open("/opt/OpenPLC_v3/webserver/active_program", "w") as f:
    f.write("factory_control.st\n")
cur.execute("UPDATE Settings SET Value = 'true' WHERE Key = 'Start_run_mode'")
cur.execute("UPDATE Settings SET Value = '502' WHERE Key = 'Modbus_port'")
conn.commit()
print("Programs:", cur.execute("SELECT Prog_ID, Name, File FROM Programs").fetchall())
print("Settings:", cur.execute("SELECT Key, Value FROM Settings").fetchall())
conn.close()
PYEOF

sudo systemctl daemon-reload
sudo systemctl enable openplc
sudo systemctl restart openplc
sleep 5

echo "=== [4/4] Setting up & Starting Factory Physics Simulator ==="
sudo mkdir -p /opt/ics_factory
sed -i 's/\r$//' /tmp/ics_deploy/factory_physics.py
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
sleep 4

echo "=== VM2 FINAL VERIFICATION ==="
sudo systemctl is-active openplc
sudo systemctl is-active ics-factory-physics
sudo ss -tlnp | grep -E ':(502|8080)\b' || true
echo "VM2 PLC & Factory Physics READY!"
