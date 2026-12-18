#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

echo "=== [VM3: ics-kali-vm] Updating Kali Rolling repos & installing cybersecurity tools ==="
sudo apt-get update -y
echo "wireshark-common wireshark-common/install-setuid boolean true" | sudo debconf-set-selections
sudo apt-get install -y \
  nmap wireshark tshark tcpdump netcat-openbsd curl jq iputils-ping dnsutils \
  ufw python3 python3-pip python3-venv python3-scapy

sudo usermod -aG wireshark icsadmin || true

echo "=== [VM3: ics-kali-vm] Creating ICS Security Python venv (pymodbus + scapy) ==="
sudo mkdir -p /opt/ics_security
sudo chown -R icsadmin:icsadmin /opt/ics_security
if [ ! -d /opt/ics_security/venv ]; then
  python3 -m venv /opt/ics_security/venv
fi
/opt/ics_security/venv/bin/pip install --upgrade pip
/opt/ics_security/venv/bin/pip install "pymodbus>=3.6,<4.0" scapy requests

mkdir -p /home/icsadmin/ics_audit/{pcap,scans}

echo "=== [VM3: ics-kali-vm] Verification ==="
cat /etc/os-release | grep -E '^(PRETTY_NAME|ID)='
nmap --version | head -n 2
tshark --version | head -n 2
wireshark --version | head -n 2 || true
ls -la /usr/share/nmap/scripts/modbus-discover.nse || true
echo "VM3 Kali setup complete!"
