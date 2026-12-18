#!/usr/bin/env bash
set -euo pipefail

echo "=== [VM2: ics-plc-vm] Applying ICS Cybersecurity Hardening ==="

# 1. SSH Hardening
sudo tee /etc/ssh/sshd_config.d/99-ics-hardening.conf >/dev/null <<'EOF'
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
MaxAuthTries 3
X11Forwarding no
AllowTcpForwarding no
ClientAliveInterval 300
ClientAliveCountMax 2
EOF
sudo sshd -t && sudo systemctl reload ssh

# 2. Fail2Ban Configuration
sudo tee /etc/fail2ban/jail.local >/dev/null <<'EOF'
[DEFAULT]
bantime = 1h
findtime = 10m
maxretry = 3

[sshd]
enabled = true
EOF
sudo systemctl enable fail2ban
sudo systemctl restart fail2ban

# 3. Strict UFW Firewall (Zero-Trust OT Allowlist)
sudo ufw --force reset
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw logging medium

# Management interface (enp0s3): SSH & OpenPLC Admin UI only via host port-forward
sudo ufw allow in on enp0s3 to any port 22 proto tcp comment 'SSH Mgmt only'
sudo ufw allow in on enp0s3 to any port 8080 proto tcp comment 'OpenPLC UI Mgmt only'

# Isolated OT interface (enp0s8): ONLY VM1 SCADA (10.10.50.10) may access Modbus TCP 502
sudo ufw allow in on enp0s8 from 10.10.50.10 to any port 502 proto tcp comment 'Allow SCADA VM1 Modbus TCP'

# Explicit deny + log on OT interface for unauthorized Modbus, OpenPLC UI, and SSH
sudo ufw deny in on enp0s8 log to any port 502 proto tcp comment 'Block unauthorized OT Modbus'
sudo ufw deny in on enp0s8 log to any port 8080 proto tcp comment 'Block OT OpenPLC UI'
sudo ufw deny in on enp0s8 log to any port 22 proto tcp comment 'Block OT SSH'

sudo ufw --force enable

# 4. Install & Start ICS IDS & Modbus Watchdog
sudo mkdir -p /opt/ics_ids
sudo cp /tmp/ics_security/ics_ids_monitor.py /opt/ics_ids/ics_ids_monitor.py
sudo chmod 755 /opt/ics_ids/ics_ids_monitor.py
sudo touch /var/log/ics_ids_alerts.jsonl
sudo chmod 644 /var/log/ics_ids_alerts.jsonl

sudo tee /etc/systemd/system/ics-ids-monitor.service >/dev/null <<'UNIT'
[Unit]
Description=ICS Intrusion Detection & Modbus Watchdog (VM2 PLC)
After=network.target openplc.service ufw.service

[Service]
Type=simple
ExecStart=/opt/ics_factory/venv/bin/python /opt/ics_ids/ics_ids_monitor.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

sudo systemctl daemon-reload
sudo systemctl enable ics-ids-monitor
sudo systemctl restart ics-ids-monitor
sleep 2

echo "=== [VM2: ics-plc-vm] Hardening Verification ==="
sudo ufw status verbose
sudo fail2ban-client status sshd
sudo systemctl is-active ics-ids-monitor
