# ICS Simulation & Cybersecurity Project — End-to-End Verification Test Report

**Test Runner:** `scripts/verify_all.py`  
**Raw JSON Output:** `evidence/scans/verify_all_results.json`  
**Execution Date:** December 15, 2026 (UTC)  
**Overall Result:** **11 / 11 PASSED (100%)**

---

## Automated Verification Matrix

| Test ID | Test Case | Expected Behavior | Verified Live Output | Status |
|---|---|---|---|---|
| **T01** | VirtualBox 3-VM Inventory & State | Exactly 3 registered & running VMs | `Registered=3, Running=['ics-kali-vm', 'ics-plc-vm', 'ics-scada-vm']` | **PASS** |
| **T02** | Isolated OT Subnet Static IPs | Static `10.10.50.10/.20/.30` on `ics-ot-net` | `{"ics-scada-vm": true, "ics-plc-vm": true, "ics-kali-vm": true}` | **PASS** |
| **T03** | Services, OpenPLC, Node-RED, Wireshark/Nmap & UFW | All core daemons & firewalls active on all 3 VMs | `VM1=0, VM2=0, VM3=0` (`nodered`, `nginx`, `openplc`, `ics-factory-physics`, `ics-ids-monitor`, `fail2ban`, `ufw` active; `nmap`/`tshark` verified) | **PASS** |
| **T04** | SCADA HTTPS TLS + Credential Authentication | Unauthenticated HTTPS returns `401`; valid credentials return `200` | `Unauthenticated HTTP=401, Authenticated HTTP=200` | **PASS** |
| **T05** | Live SCADA ↔ OpenPLC Modbus TCP Telemetry | Advancing PLC heartbeat & live sensor values over `10.10.50.20:502` | `Heartbeat 15545 -> 15585, Temp=62.0 °C, Press=208.8 kPa` | **PASS** |
| **T06** | SCADA Motor Start & Factory Physics | Motor runs (`>1200 RPM`), raising reactor temperature & vessel pressure | `Motor=True, RPM=2413, Temp=64.9 °C, Press=211.1 kPa` | **PASS** |
| **T07** | Cooling Fan Manual Override Control | Manual override coil engages cooling fan at `85%` duty | `Fan=True, FanSpeed=85%` | **PASS** |
| **T08** | Emergency Stop (E-STOP) Safety Interlock | E-Stop trips `ALARM_EMERGENCY`, stops motor, forces `100%` cooling (`State=3`) | `Emergency=True, Motor=False, Fan=100%, State=3` | **PASS** |
| **T09** | Safe E-Stop Release, Alarm Reset & Recovery | Releasing E-Stop & resetting alarm allows safe motor restart (`State=1`) | `Emergency=False, Motor=True, State=1` | **PASS** |
| **T10** | Zero-Trust OT Firewall Blocking Kali Probes | Unauthorized TCP/Modbus/HTTP probes from `10.10.50.30` blocked | `502_blocked=True, 8080_blocked=True, 1880_blocked=True` | **PASS** |
| **T11** | ICS IDS Firewall Intrusion Alert Detection | VM2 `ics-ids-monitor` logs blocked unauthorized OT probes | `Recorded 66 FW_INTRUSION_BLOCK alerts in /var/log/ics_ids_alerts.jsonl` | **PASS** |

---

## Visual & Packet Evidence Artifacts
- **Architecture Diagram:** `docs/ics_architecture_diagram.png`
- **Live SCADA Dashboard (Baseline):** `evidence/screenshots/01_scada_dashboard_live.png`
- **Node-RED Flow Workspace:** `evidence/screenshots/02_nodered_flows.png`
- **OpenPLC Web Interface:** `evidence/screenshots/03_openplc_webui.png`
- **Hardened HTTPS SCADA Dashboard (Live Running & Audit Events):** `evidence/screenshots/04_scada_dashboard_hardened_https.png`
- **Baseline Modbus TCP Packet Capture:** `evidence/pcap/ics_ot_baseline.pcap` (54 frames / 36 Modbus TCP frames)
- **Hardened Modbus TCP Packet Capture:** `evidence/pcap/ics_ot_hardened.pcap` (67 frames / 44 Modbus TCP frames)
- **Nmap Baseline vs. Hardened Scans:** `evidence/scans/nmap_baseline.txt`, `evidence/scans/nmap_hardened.txt`
- **VM2 IDS Intrusion Log:** `evidence/scans/vm2_ics_ids_alerts.jsonl`
