#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

echo "=== [VM1: ics-scada-vm] Installing base packages ==="
sudo apt-get update -y
sudo apt-get install -y \
  curl gnupg ca-certificates build-essential python3 python3-pip python3-venv \
  nginx openssl ufw fail2ban net-tools jq git

echo "=== [VM1: ics-scada-vm] Installing Node.js 20 LTS ==="
if ! command -v node >/dev/null 2>&1 || ! node -v | grep -q '^v20\.'; then
  curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
  sudo apt-get install -y nodejs
fi
node -v
npm -v

echo "=== [VM1: ics-scada-vm] Installing Node-RED globally ==="
if ! command -v node-red >/dev/null 2>&1; then
  sudo npm install -g --unsafe-perm node-red
fi

echo "=== [VM1: ics-scada-vm] Setting up Node-RED userDir & plugins ==="
mkdir -p /home/icsadmin/.node-red
cd /home/icsadmin/.node-red
if [ ! -f package.json ]; then
  echo '{"name":"ics-scada-nodered","version":"1.0.0","private":true}' > package.json
fi
npm install --no-audit --no-fund node-red-dashboard node-red-contrib-modbus

echo "=== [VM1: ics-scada-vm] Deploying Node-RED SCADA flows & baseline settings ==="
cp /tmp/ics_deploy/flows.json /home/icsadmin/.node-red/flows.json
cp /tmp/ics_deploy/settings_baseline.js /home/icsadmin/.node-red/settings.js
chown -R icsadmin:icsadmin /home/icsadmin/.node-red

echo "=== [VM1: ics-scada-vm] Installing nodered.service ==="
sudo tee /etc/systemd/system/nodered.service >/dev/null <<'UNIT'
[Unit]
Description=ICS SCADA Node-RED Server
After=network.target

[Service]
Type=simple
User=icsadmin
Group=icsadmin
WorkingDirectory=/home/icsadmin/.node-red
Environment="NODE_OPTIONS=--max-old-space-size=512"
ExecStart=/usr/bin/node-red --userDir /home/icsadmin/.node-red --settings /home/icsadmin/.node-red/settings.js
Restart=always
RestartSec=3
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
UNIT

sudo systemctl daemon-reload
sudo systemctl enable nodered
sudo systemctl restart nodered
sleep 5

echo "=== [VM1: ics-scada-vm] Verification ==="
sudo systemctl is-active nodered
sudo ss -tlnp | grep ':1880' || true
curl -sI http://127.0.0.1:1880/ui/ | head -n 5 || true
echo "VM1 SCADA setup complete!"
