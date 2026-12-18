# Industrial Control Systems (ICS) Simulation & Cybersecurity Project — Technical Report

**Date:** December 15, 2026  
**Workspace:** `c:\Users\Ayshe\Desktop\Cloud_Task_Manager_Project\ICS_Cybersecurity_Project`  
**Hypervisor:** Oracle VirtualBox 7.2.22 on Windows 11 Home  

---

## 1. Project Overview & Objectives
This project implements a complete, live Industrial Control Systems (ICS) simulation and cybersecurity testbed using **Oracle VirtualBox** and **exactly three virtual machines**:
1. **VM1 (`ics-scada-vm`)**: Ubuntu 24.04.5 LTS SCADA Server & HMI powered by **Node-RED**, **Node-RED Dashboard**, **Modbus TCP client**, **Nginx TLS reverse proxy**, **UFW**, and **Fail2Ban**.
2. **VM2 (`ics-plc-vm`)**: Ubuntu 24.04.5 LTS PLC Simulator running **OpenPLC Runtime v3** with a compiled **IEC 61131-3 Structured Text** factory control program (`factory_control.st`), **Modbus TCP server (port 502)**, a continuous **Factory Physics Simulator** (`factory_physics.py`), and an **ICS Intrusion Detection Monitor** (`ics-ids-monitor.py`).
3. **VM3 (`ics-kali-vm`)**: Kali GNU/Linux Rolling (2026.3) Cybersecurity Assessment Workstation equipped with **Nmap 7.991** (`modbus-discover.nse`), **Wireshark & TShark 4.6.10**, `tcpdump`, Python (`pymodbus`, `scapy`), and promiscuous passive monitoring on the isolated OT LAN.

---

## 2. System & Network Architecture

![ICS Architecture Diagram](ics_architecture_diagram.png)

### 2.1 Dual-Plane Network Isolation (Purdue Model Alignment)
Each VM has two network interfaces:
- **Adapter 2 — Isolated OT Internal Network (`ics-ot-net`, `10.10.50.0/24`)**:
  - Pure VirtualBox Internal Network (`intnet`) with **no external gateway, no NAT, and no host routing**.
  - Static addressing:
    - `10.10.50.10/24` — VM1 `ics-scada-vm` (`enp0s8`, MAC `08:00:27:aa:10:02`)
    - `10.10.50.20/24` — VM2 `ics-plc-vm` (`enp0s8`, MAC `08:00:27:bb:20:02`)
    - `10.10.50.30/24` — VM3 `ics-kali-vm` (`eth1`, MAC `08:00:27:cc:30:02`, `--nicpromisc2 allow-all`)
- **Adapter 1 — Management NAT Interface (`10.0.2.15/24`)**:
  - Localhost-bound port forwarding (`127.0.0.1` only) for operator workstation administration and web dashboards:
    - SSH (Key-Auth Only): `127.0.0.1:2211` (VM1), `127.0.0.1:2212` (VM2), `127.0.0.1:2213` (VM3)
    - Secured SCADA HTTPS Dashboard: `https://127.0.0.1:8443/ui/` (proxying VM1 `443 -> 127.0.0.1:1880`)
    - OpenPLC Web Admin Interface: `http://127.0.0.1:8080/`

### 2.2 Resource & Disk Utilization
Prior to provisioning, the two previous project VMs (`cloud-app-vm` and `cloud-db-vm`) were cleanly powered off and deleted, recovering **9.24 GB** of disk space. Using Ubuntu 24.04 cloud images for VM1/VM2 and streaming the official Kali Linux 2026.3 `genericcloud` image directly into a dynamic VirtualBox VDI kept total footprint efficient, leaving **14.84 GB free** on `C:` with all 3 VMs running concurrently.

---

## 3. Simulated Factory Process & OpenPLC Implementation (VM2)

### 3.1 IEC 61131-3 Structured Text PLC Program (`plc/factory_control.st`)
Compiled directly with OpenPLC v3's `matiec` (`iec2c`) compiler and running natively in OpenPLC Runtime v3 on a **50 ms scan cycle** (`T#50ms`):
- **Sensors (Holding Registers `%QW0..%QW2`)**:
  - Reactor Temperature (`TEMP_SENSOR`, 0.1 °C scale)
  - Vessel Pressure (`PRESS_SENSOR`, 0.1 kPa scale)
  - Drive Motor Speed (`MOTOR_RPM`, 0–3000 RPM)
- **Actuators & Operator Controls (Coils `%QX0.0..%QX1.0`)**:
  - Drive Motor Start/Stop (`MOTOR_CMD` → interlocked `MOTOR_RUNNING`)
  - Cooling Fan Auto/Manual (`FAN_MANUAL_CMD` → `COOLING_FAN_ON` + variable `FAN_SPEED_PCT` 0/70/85/100%)
  - Emergency Stop (`ESTOP_CMD`) & Alarm Reset (`ALARM_RESET_CMD`)
- **Industrial Safety Interlocks**:
  - **Auto-Cooling Hysteresis:** Engages cooling fan at `70%` when `Temperature >= Setpoint` (default `65.0 °C`) and disengages when `Temperature <= Setpoint - 5.0 °C`.
  - **Warning Alarms:** Latches `ALARM_HIGH_TEMP` at `≥ 80.0 °C` and `ALARM_HIGH_PRES` at `≥ PRESS_LIMIT` (default `220.0 kPa`), transitioning `SYSTEM_STATE` to `2 (WARNING)`.
  - **Critical Emergency Trip (`SYSTEM_STATE = 3`):** Triggered immediately upon `ESTOP_CMD`, `Temperature ≥ 95.0 °C`, or `Pressure ≥ 260.0 kPa` — halts the drive motor, forces cooling fan to `100%`, and prevents restart until conditions return to safe limits and an operator explicitly triggers `ALARM_RESET_CMD`.
  - **PLC Heartbeat (`HEARTBEAT_CNT`):** Increments on every 50 ms scan cycle so SCADA can detect PLC lockups or communication loss.

### 3.2 Continuous Factory Physics Simulator (`plc/factory_physics.py`)
Runs as a managed systemd daemon (`ics-factory-physics.service`) polling OpenPLC actuator coils at `127.0.0.1:502` every `0.5s` and updating temperature, vessel pressure, and motor RPM using coupled thermal/pump-head equations with realistic sensor jitter.

---

## 4. SCADA Server & Live HMI Dashboard (VM1)

Deployed via **Node-RED v4.1.18** (`nodered.service`) with `node-red-dashboard` v3.6.6 and `node-red-contrib-modbus`:
- Polls OpenPLC (`10.10.50.20:502`) every 1 second for Holding Registers `0..7` (FC03) and Coils `0..8` (FC01).
- Provides four dark-themed industrial HMI panels at `/ui/`:
  1. **Live Process Telemetry (Sensors):** Reactor Temperature gauge (`°C`), Vessel Pressure gauge (`kPa`), Drive Motor Speed wave gauge (`RPM`), and live multi-series Thermal & Pressure Trend Chart.
  2. **Plant Status & Safety Interlocks:** Color-coded operating state banner (`IDLE` / `NORMAL RUNNING` / `PROCESS WARNING` / `EMERGENCY TRIP`), Motor & Cooling Fan status cards, active Setpoints, PLC link indicator, and live scan heartbeat counter.
  3. **Operator Equipment Controls:** Drive Motor Power switch, Cooling Fan Manual Override switch, Auto-Cool Setpoint slider (`40–90 °C`), Pressure Limit slider (`160–250 kPa`), **E-STOP**, **RELEASE**, and **RESET** controls.
  4. **Live Alarms & Audit Event Log:** Real-time `HIGH TEMP`, `HIGH PRESS`, and `E-STOP / TRIP` indicators plus a timestamped UTC audit feed of every state transition and interlock event.
- Exposes authenticated REST endpoints (`/api/scada/status` and `/api/scada/control`) for automated integration testing.

![Hardened HTTPS SCADA Dashboard](../evidence/screenshots/04_scada_dashboard_hardened_https.png)

---

## 5. Cybersecurity Implementation & Verification Summary
A full **Baseline (Unprotected) vs. Hardened (Zero-Trust)** cybersecurity assessment was conducted from Kali VM3 (`10.10.50.30`). Full outputs, Nmap XML/text logs, and Wireshark `.pcap` files are archived in `evidence/` and detailed in [`SECURITY_ASSESSMENT.md`](SECURITY_ASSESSMENT.md):
- **Before Hardening:** Kali Nmap discovered open `502/tcp` (Modbus TCP), `8080/tcp` (OpenPLC), `1880/tcp` (unauthenticated Node-RED), and `22/tcp` on the OT LAN; unauthenticated Modbus reads succeeded directly from `10.10.50.30`.
- **Hardening Controls Applied:**
  - Strict UFW Zero-Trust OT firewalls on all 3 VMs (VM2 permits `502/tcp` on `enp0s8` **exclusively** from `10.10.50.10`; all other OT inbound ports denied and logged).
  - Node-RED `adminAuth` + `httpNodeAuth` (bcrypt) behind an **Nginx TLS 1.2/1.3 HTTPS reverse proxy** (`443/tcp`).
  - OpenSSH key-only authentication + **Fail2Ban** `sshd` jails on VM1 & VM2.
  - Real-time **ICS IDS Monitor (`ics-ids-monitor.service`)** on VM2 logging every blocked OT probe to `/var/log/ics_ids_alerts.jsonl`.
- **After Hardening:** Every scanned port (`22`, `443`, `502`, `1880`, `8080`) on VM1 and VM2 reported `filtered` from VM3; all unauthorized TCP/HTTP/Modbus checks timed out and triggered `HIGH`-severity `FW_INTRUSION_BLOCK` IDS alerts, while legitimate SCADA↔PLC Modbus traffic continued uninterrupted (44 Modbus/TCP frames captured in `ics_ot_hardened.pcap`).

---

## 6. Verification Summary
All 11 automated end-to-end tests in `scripts/verify_all.py` passed (`11/11 PASS`), confirming VM infrastructure, isolated static networking, OpenPLC & Node-RED services, HTTPS TLS + authentication enforcement, live motor/fan/E-Stop/recovery physics loops, Zero-Trust OT firewall blocking, and VM2 IDS intrusion alert detection. See [`TEST_REPORT.md`](TEST_REPORT.md) for the complete test matrix.
