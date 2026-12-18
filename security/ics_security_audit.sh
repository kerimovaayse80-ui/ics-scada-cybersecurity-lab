#!/usr/bin/env bash
set -euo pipefail

PHASE="${1:-baseline}"
OUT_DIR="/home/icsadmin/ics_audit"
SCAN_DIR="${OUT_DIR}/scans"
PCAP_DIR="${OUT_DIR}/pcap"
mkdir -p "${SCAN_DIR}" "${PCAP_DIR}"

echo "================================================================"
echo " ICS CYBERSECURITY AUDIT - PHASE: ${PHASE^^}"
echo " Source: ics-kali-vm (10.10.50.30) | OT Subnet: 10.10.50.0/24"
echo "================================================================"

echo "[1/4] Running Nmap service & Modbus TCP discovery scan..."
sudo nmap -sT -sV -Pn -p 22,443,502,1880,8080 --script modbus-discover \
  --max-retries 2 --host-timeout 45s \
  -oN "${SCAN_DIR}/nmap_${PHASE}.txt" \
  -oX "${SCAN_DIR}/nmap_${PHASE}.xml" \
  10.10.50.10 10.10.50.20

cat "${SCAN_DIR}/nmap_${PHASE}.txt"

echo ""
echo "[2/4] Capturing passive OT network traffic on eth1 (12s) with tcpdump/tshark..."
TMP_PCAP="/tmp/ics_ot_${PHASE}.pcap"
PCAP_FILE="${PCAP_DIR}/ics_ot_${PHASE}.pcap"
sudo rm -f "${TMP_PCAP}"
sudo timeout 12 tcpdump -i eth1 -n "host 10.10.50.20 or host 10.10.50.10" -w "${TMP_PCAP}" >/dev/null 2>&1 || true
sudo cp "${TMP_PCAP}" "${PCAP_FILE}"
sudo chown icsadmin:icsadmin "${PCAP_FILE}" || true

echo "[3/4] Dissecting captured Modbus TCP packets via tshark..."
tshark -r "${PCAP_FILE}" -Y "modbus or mbtcp" -c 25 > "${SCAN_DIR}/tshark_modbus_${PHASE}.txt" 2>/dev/null || true
tshark -r "${PCAP_FILE}" -q -z io,phs > "${SCAN_DIR}/tshark_hierarchy_${PHASE}.txt" 2>/dev/null || true

echo "--- Sample Modbus TCP frames (${PHASE}) ---"
head -n 15 "${SCAN_DIR}/tshark_modbus_${PHASE}.txt" || true
echo "--- Protocol Hierarchy (${PHASE}) ---"
cat "${SCAN_DIR}/tshark_hierarchy_${PHASE}.txt" || true

echo ""
echo "[4/4] Running Python Access-Control & Exposure Verification..."
/opt/ics_security/venv/bin/python /tmp/ics_security/verify_modbus_access.py "${PHASE}" \
  | tee "${SCAN_DIR}/access_verify_${PHASE}.json"

echo ""
echo "Audit (${PHASE}) completed! Artifacts saved to ${OUT_DIR}"
