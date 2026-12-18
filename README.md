<div align="center">

# Industrial Control Systems (ICS) Simulation & Cybersecurity Lab

**End-to-End 3-VM OT/SCADA/PLC Simulation, Modbus TCP Process Control & Zero-Trust Cybersecurity Testbed**

[![VirtualBox](https://img.shields.io/badge/VirtualBox-7.2.22-183A61?style=for-the-badge&logo=virtualbox&logoColor=white)](https://www.virtualbox.org/)
[![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04.5_LTS-E95420?style=for-the-badge&logo=ubuntu&logoColor=white)](https://ubuntu.com/)
[![Kali Linux](https://img.shields.io/badge/Kali_Linux-2026.3-557C94?style=for-the-badge&logo=kalilinux&logoColor=white)](https://www.kali.org/)
[![OpenPLC](https://img.shields.io/badge/OpenPLC-Runtime_v3-047857?style=for-the-badge)](https://autonomylogic.com/)
[![Node-RED](https://img.shields.io/badge/Node--RED-v4.1.18-8F0000?style=for-the-badge&logo=nodered&logoColor=white)](https://nodered.org/)
[![Tests](https://img.shields.io/badge/Automated_Verification-11%2F11_PASSED-16A34A?style=for-the-badge)](docs/TEST_REPORT.md)

</div>

---

## Project Overview

This project builds and verifies a complete, live **Industrial Control Systems (ICS)** and **Operational Technology (OT) Cybersecurity** laboratory inside **Oracle VirtualBox** using **exactly three isolated virtual machines** aligned with the **Purdue Model (Levels 0–3)**, **IEC 62443**, and **NIST SP 800-82**.

Rather than a theoretical design, all three virtual machines run real industrial software communicating over **Modbus TCP (port 502)** on a dedicated air-gapped VirtualBox Internal Network (`ics-ot-net`, `10.10.50.0/24`):

- **VM1 (`ics-scada-vm` — SCADA / HMI Server):** Runs **Node-RED v4.1.18** with a real-time dark-themed industrial dashboard (gauges, trend charts, motor/fan/setpoint/E-STOP controls, audit event log, and an **HTML5 Web Audio audible control-room siren**), secured behind an **Nginx TLS 1.2/1.3 HTTPS reverse proxy** and **bcrypt authentication**.
- **VM2 (`ics-plc-vm` — PLC Simulator & Simulated Factory):** Compiles and executes genuine **IEC 61131-3 Structured Text** (`factory_control.st`) inside **OpenPLC Runtime v3** on a 50 ms scan cycle, paired with a continuous Python **Factory Physics Simulator** (`factory_physics.py`) modeling reactor temperature, vessel pressure, motor RPM, cooling hysteresis, and safety interlocks, plus a real-time **ICS IDS Monitor** (`ics-ids-monitor.py`).
- **VM3 (`ics-kali-vm` — Cybersecurity Audit Workstation):** Runs **Kali GNU/Linux Rolling 2026.3** with **Nmap 7.991** (`modbus-discover.nse`), **Wireshark / TShark 4.6.10**, `tcpdump`, and `pymodbus` in promiscuous SPAN mode to conduct **Baseline (Unsecured) vs. Hardened (Zero-Trust)** security audits with full `.pcap` and scan evidence.

---

## System & Security Architecture

<p align="center">
  <img src="docs/ics_architecture_diagram.png" alt="ICS Simulation & Cybersecurity Architecture" width="96%"/>
</p>

### Virtual Machine & Network Inventory

| VM | Hostname | OS | Sizing (vCPU / RAM / Actual Disk) | Isolated OT Network (`ics-ot-net`) | Host Management Port Forwards (`127.0.0.1`) | Role & Stack |
|---|---|---|---|---|---|---|
| **VM1** | `ics-scada-vm` | Ubuntu 24.04.5 LTS | 1 vCPU · 2 GB RAM · 3.72 GB | `10.10.50.10/24` (`enp0s8`) | SSH `:2211`, HTTPS SCADA `:8443 -> 443`, Node-RED `:1880` | Node-RED v4.1.18, Dashboard v3.6.6, Modbus TCP Client, Nginx TLS, bcrypt Auth, UFW, Fail2Ban |
| **VM2** | `ics-plc-vm` | Ubuntu 24.04.5 LTS | 1 vCPU · 2 GB RAM · 3.37 GB | `10.10.50.20/24` (`enp0s8`) | SSH `:2212`, OpenPLC Admin `:8080` *(Modbus `:502` OT-only)* | OpenPLC Runtime v3 (`factory_control.st`), `ics-factory-physics`, `ics-ids-monitor`, UFW, Fail2Ban |
| **VM3** | `ics-kali-vm` | Kali Linux 2026.3 | 2 vCPU · 2 GB RAM · 3.43 GB | `10.10.50.30/24` (`eth1`, Promiscuous SPAN) | SSH `:2213` | Nmap 7.991 (`modbus-discover`), Wireshark/TShark 4.6.10, `tcpdump`, `pymodbus`, `scapy`, UFW |

---

## Live SCADA Dashboard & Industrial Process Showcase

<p align="center">
  <img src="evidence/screenshots/04_scada_dashboard_hardened_https.png" alt="Hardened HTTPS SCADA Dashboard" width="94%"/>
</p>

### Simulated Factory Physics & PLC Safety Interlocks
OpenPLC Runtime v3 executes [`plc/factory_control.st`](plc/factory_control.st) every **50 ms** alongside [`plc/factory_physics.py`](plc/factory_physics.py):

- **Drive Motor & Coupled Physics:** Starting the Drive Motor ramps speed to ~`2400 RPM`, raising reactor temperature and coupled vessel pressure dynamically.
- **Auto-Cooling Hysteresis:** Automatically engages the cooling fan at `70%` when Temperature reaches the setpoint (default `65.0 °C`) and disengages at `Setpoint - 5.0 °C` to prevent actuator chatter; supports manual override (`85%`).
- **Warning Alarms (`SYSTEM_STATE = 2`):** Triggers `ALARM_HIGH_TEMP` (`≥ 80.0 °C`) and `ALARM_HIGH_PRES` (`≥ 220.0 kPa`, adjustable via SCADA slider) with audible double-beep alerts.
- **Emergency Safety Interlock (`SYSTEM_STATE = 3`):** Triggered immediately on operator **E-STOP**, Temperature `≥ 95.0 °C`, or Pressure `≥ 260.0 kPa` — halts the motor, forces the cooling fan to `100%`, sounds a two-tone **Web Audio industrial siren**, and latches the alarm until conditions are safe and an operator clicks **RELEASE** + **RESET**.

<details>
<summary><strong>Click to expand: Modbus TCP Register & Coil Map (%QX0.0–%QX1.0, %QW0–%QW7)</strong></summary>

| Type | OpenPLC Addr | Modbus Addr | PLC Tag | Function |
|---|---|---|---|---|
| Coil (FC01/05) | `%QX0.0` | `0` | `MOTOR_CMD` | Operator Motor Start/Stop command |
| Coil (FC01) | `%QX0.1` | `1` | `MOTOR_RUNNING` | Interlocked Drive Motor running output |
| Coil (FC01/05) | `%QX0.2` | `2` | `FAN_MANUAL_CMD` | Operator Manual Cooling Fan override |
| Coil (FC01) | `%QX0.3` | `3` | `COOLING_FAN_ON` | Actual Cooling Fan output |
| Coil (FC01/05) | `%QX0.4` | `4` | `ESTOP_CMD` | Emergency Stop command |
| Coil (FC01) | `%QX0.5` | `5` | `ALARM_HIGH_TEMP` | High Temperature Alarm (≥ 80.0 °C) |
| Coil (FC01) | `%QX0.6` | `6` | `ALARM_HIGH_PRES` | High Pressure Alarm (≥ Pressure Limit) |
| Coil (FC01) | `%QX0.7` | `7` | `ALARM_EMERGENCY` | Latched Emergency Safety Trip |
| Coil (FC01/05) | `%QX1.0` | `8` | `ALARM_RESET_CMD` | Safe Alarm Reset command |
| Holding Reg (FC03) | `%QW0` | `HR0` | `TEMP_SENSOR` | Reactor Temperature (×10, e.g., `619` = `61.9 °C`) |
| Holding Reg (FC03) | `%QW1` | `HR1` | `PRESS_SENSOR` | Vessel Pressure (×10, e.g., `2089` = `208.9 kPa`) |
| Holding Reg (FC03) | `%QW2` | `HR2` | `MOTOR_RPM` | Drive Motor Speed (`0`–`3000 RPM`) |
| Holding Reg (FC03) | `%QW3` | `HR3` | `SYSTEM_STATE` | `0=IDLE`, `1=RUNNING`, `2=WARNING`, `3=EMERGENCY_TRIP` |
| Holding Reg (FC03/06) | `%QW4` | `HR4` | `TEMP_SETPOINT` | Auto-cooling setpoint (×10, default `650` = `65.0 °C`) |
| Holding Reg (FC03/06) | `%QW5` | `HR5` | `PRESS_LIMIT` | Pressure alarm limit (×10, default `2200` = `220.0 kPa`) |
| Holding Reg (FC03) | `%QW6` | `HR6` | `FAN_SPEED_PCT` | Cooling fan duty cycle (`0`–`100%`) |
| Holding Reg (FC03) | `%QW7` | `HR7` | `HEARTBEAT_CNT` | Rolling 50 ms PLC scan heartbeat counter |

</details>

<details>
<summary><strong>Click to view: Node-RED Flow Architecture & OpenPLC Runtime v3 Web UI</strong></summary>

<p align="center">
  <img src="evidence/screenshots/02_nodered_flows.png" alt="Node-RED SCADA Flows" width="48%"/>
  <img src="evidence/screenshots/03_openplc_webui.png" alt="OpenPLC Web UI" width="48%"/>
</p>

</details>

---

## Cybersecurity Audit: Baseline vs. Hardened Results

All assessments were executed from **VM3 (`ics-kali-vm`, `10.10.50.30`)** against **VM1 (`10.10.50.10`)** and **VM2 (`10.10.50.20`)**. Full Nmap scans, Wireshark `.pcap` files, and IDS alerts are archived in [`evidence/`](evidence/).

| Security Vector (Tested from Kali `10.10.50.30`) | Baseline (Before Hardening) | Hardened (After Hardening) | Defense-in-Depth Control |
|---|---|---|---|
| **PLC Modbus TCP (`10.10.50.20:502`)** | **EXPOSED (`open`)** — Unauthenticated read returned live telemetry (`65.0 °C`, `2409 RPM`) | **BLOCKED (`filtered`)** — Connection timed out; IDS alerted | Zero-Trust UFW allowlist: `ALLOW enp0s8 from 10.10.50.10 to port 502` + `DENY LOG` all other OT hosts |
| **OpenPLC Web UI (`10.10.50.20:8080`)** | **EXPOSED (`open`, HTTP 200)** on OT LAN | **BLOCKED (`filtered`)** on OT LAN | UFW restricts `:8080` strictly to management NIC (`enp0s3`) |
| **SCADA UI & REST API (`10.10.50.10:1880 / :443`)** | **EXPOSED (`open`, HTTP 200)** — Unauthenticated cleartext HTTP | **BLOCKED (`filtered`)** on OT LAN · **TLS 1.2/1.3 + `HTTP 401` Auth** on Mgmt | Nginx HTTPS reverse proxy (RSA-2048 X.509) + Node-RED `adminAuth` & `httpNodeAuth` (bcrypt) |
| **OT Interface SSH (`:22` on VM1 & VM2)** | **EXPOSED (`open`)** across OT segment | **BLOCKED (`filtered`)** on OT LAN · Key-Only Auth + Fail2Ban | `PasswordAuthentication no`, `PermitRootLogin no`, Ed25519 keys, Fail2Ban `sshd` jail |
| **Legitimate SCADA ↔ PLC Polling** | Active (`36` Modbus/TCP frames in [`ics_ot_baseline.pcap`](evidence/pcap/ics_ot_baseline.pcap)) | **100% Uninterrupted** (`44` Modbus/TCP frames in [`ics_ot_hardened.pcap`](evidence/pcap/ics_ot_hardened.pcap)) | Source-IP Zero-Trust allowlist preserves operational availability |
| **Intrusion Detection (VM2 IDS)** | None | **Active (`ics-ids-monitor.service`)** — `66` `HIGH`-severity `FW_INTRUSION_BLOCK` JSONL alerts | Real-time kernel UFW log parser + PLC anomaly watchdog ([`vm2_ics_ids_alerts.jsonl`](evidence/scans/vm2_ics_ids_alerts.jsonl)) |

---

## Automated Verification Suite (`11 / 11 PASSED`)

Running [`scripts/verify_all.py`](scripts/verify_all.py) validates the entire live stack end-to-end (full results in [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md) and [`evidence/scans/verify_all_results.json`](evidence/scans/verify_all_results.json)):

- `T01` — Exactly 3 VirtualBox VMs registered and running (`ics-scada-vm`, `ics-plc-vm`, `ics-kali-vm`)
- `T02` — Static isolated OT subnet IPs verified (`10.10.50.10`, `10.10.50.20`, `10.10.50.30`)
- `T03` — Core daemons (`nodered`, `nginx`, `openplc`, `ics-factory-physics`, `ics-ids-monitor`, `fail2ban`, `ufw`, `nmap`, `tshark`) active
- `T04` — SCADA HTTPS TLS + bcrypt authentication (`HTTP 401` unauthenticated / `HTTP 200` authenticated)
- `T05` — Live SCADA ↔ OpenPLC Modbus TCP telemetry & advancing 50 ms PLC heartbeat
- `T06` — SCADA Motor Start & real-time RPM/Temperature/Pressure physics response
- `T07` — Cooling Fan Manual Override (`85%` duty cycle)
- `T08` — Emergency Stop (`E-STOP`) safety interlock (`Motor=False`, `Fan=100%`, `State=3`)
- `T09` — Safe E-Stop release, alarm reset & plant recovery (`State=1`)
- `T10` — Zero-Trust OT firewall blocking unauthorized Kali probes (`:502`, `:8080`, `:1880` all blocked)
- `T11` — VM2 ICS IDS intrusion detection logging (`66` `FW_INTRUSION_BLOCK` alerts recorded)

---

## Repository Structure

```text
ICS_Cybersecurity_Project/
├── README.md
├── plc/
│   ├── factory_control.st                 # IEC 61131-3 Structured Text PLC program (OpenPLC v3)
│   └── factory_physics.py                 # Real-time thermal, pressure & motor RPM simulator
├── scada/
│   ├── flows.json                         # Node-RED SCADA dashboard, Modbus polling, REST API & Web Audio siren
│   └── settings_baseline.js               # Baseline Node-RED settings template
├── security/
│   ├── ics_security_audit.sh              # Kali Nmap + tcpdump/tshark + access-control audit runner
│   ├── verify_modbus_access.py            # Read-only OT exposure & firewall compliance verifier
│   ├── ics_ids_monitor.py                 # VM2 UFW intrusion & Modbus anomaly watchdog daemon
│   ├── harden_vm1_scada.sh                # VM1 bcrypt auth, Nginx TLS proxy, UFW, SSH, Fail2Ban
│   ├── harden_vm2_plc.sh                  # VM2 Zero-Trust OT UFW allowlist, SSH, Fail2Ban, IDS
│   └── harden_vm3_kali.sh                 # VM3 UFW & SSH hardening
├── scripts/
│   ├── provision_ics_vms.ps1              # Automated 3-VM VirtualBox provisioning script
│   ├── make_seed_iso.py                   # Cloud-init NoCloud ISO generator
│   ├── setup_scada_vm1.sh                 # VM1 Node-RED + Dashboard + Modbus installer
│   ├── setup_plc_vm2.sh                   # VM2 OpenPLC v3 + Factory Physics installer
│   ├── setup_kali_vm3.sh                  # VM3 Nmap + Wireshark/tshark + Python installer
│   ├── verify_all.py                      # 11-test end-to-end automated verification suite
│   ├── capture_scada_screenshots.py       # Headless browser screenshot capture tool
│   └── generate_ics_diagram.py            # Architecture diagram generator
├── configs/                               # Exported live UFW, Netplan, Nginx TLS & systemd configs
├── evidence/
│   ├── pcap/                              # Wireshark captures (ics_ot_baseline.pcap, ics_ot_hardened.pcap)
│   ├── scans/                             # Nmap scans, tshark dissections, IDS JSONL alerts, test JSON
│   └── screenshots/                       # Live SCADA dashboard, Node-RED flows, OpenPLC UI, diagrams
└── docs/
    ├── PROJECT_REPORT.md                  # Full technical engineering report
    ├── SECURITY_ASSESSMENT.md             # Baseline vs. Hardened cybersecurity report
    ├── TEST_REPORT.md                     # 11/11 verification test matrix
    ├── ics_architecture_diagram.png       # English architecture diagram
    ├── ics_arxitektura_ve_vm_olculeri_AZ.png          # Azerbaijani full specs & port diagram
    ├── ICS_Project_Guide_and_Teacher_Presentation.pdf # Presentation guide (EN — PDF & DOCX)
    └── ICS_Texniki_Bilikler_ve_Izah_AZ.pdf            # Technical deep-dive guide (AZ — PDF & DOCX)
```

---

## Documentation & Reports

- [Full Technical Report (Markdown)](docs/PROJECT_REPORT.md)
- [Cybersecurity Assessment — Baseline vs. Hardened (Markdown)](docs/SECURITY_ASSESSMENT.md)
- [End-to-End Test Report — 11/11 Passed (Markdown)](docs/TEST_REPORT.md)
- [Project Guide & Presentation Deck (PDF)](docs/ICS_Project_Guide_and_Teacher_Presentation.pdf) · [(Word `.docx`)](docs/ICS_Project_Guide_and_Teacher_Presentation.docx)
- [Technical Deep-Dive Guide — Azerbaijani (PDF)](docs/ICS_Texniki_Bilikler_ve_Izah_AZ.pdf) · [(Word `.docx`)](docs/ICS_Texniki_Bilikler_ve_Izah_AZ.docx)
