#!/usr/bin/env bash
set -euo pipefail

echo "=== [VM3: ics-kali-vm] Applying Host Firewall & SSH Hardening ==="

sudo tee /etc/ssh/sshd_config.d/99-ics-hardening.conf >/dev/null <<'EOF'
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
MaxAuthTries 3
X11Forwarding no
EOF
sudo sshd -t && sudo systemctl reload ssh

sudo ufw --force reset
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw logging low
sudo ufw allow in on eth0 to any port 22 proto tcp comment 'SSH Mgmt only'
sudo ufw deny in on eth1 to any port 22 proto tcp comment 'Block OT SSH'
sudo ufw --force enable

echo "=== [VM3: ics-kali-vm] Hardening Verification ==="
sudo ufw status verbose
