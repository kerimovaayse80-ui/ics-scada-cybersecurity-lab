# ICS Cybersecurity Assessment Report (Baseline vs. Hardened)

**Audit Workstation:** VM3 `ics-kali-vm` (Kali GNU/Linux Rolling 2026.3, `10.10.50.30/24`, `eth1` promiscuous)  
**Target OT Network:** Isolated VirtualBox Internal Network `ics-ot-net` (`10.10.50.0/24`)  
**Targets Audited:**
- **VM1 `ics-scada-vm` (`10.10.50.10`)** — Ubuntu 24.04.5 LTS, Node-RED SCADA HMI
- **VM2 `ics-plc-vm` (`10.10.50.20`)** — Ubuntu 24.04.5 LTS, OpenPLC Runtime v3 & Modbus TCP

---

## 1. Executive Comparison: Baseline vs. Hardened Posture

| Security Check (from VM3 `10.10.50.30`) | Baseline (Before Hardening) | Hardened (After Hardening) | Control Implemented |
|---|---|---|---|
| **PLC Modbus TCP (`10.10.50.20:502`)** | **EXPOSED (`open`)** — Unauthenticated read succeeded (`65.0 °C`, `211.0 kPa`, `2409 RPM`) | **BLOCKED (`filtered`)** — Connection timed out; logged by IDS | UFW OT allowlist (`allow in on enp0s8 from 10.10.50.10 to any port 502`) + explicit `deny log` |
| **OpenPLC Web UI (`10.10.50.20:8080`)** | **EXPOSED (`open`, HTTP 200)** — Werkzeug/OpenPLC admin login reachable from OT LAN | **BLOCKED (`filtered`)** — Completely isolated from OT LAN | UFW restricts `8080/tcp` strictly to management NIC (`enp0s3`) |
| **SCADA Node-RED UI (`10.10.50.10:1880/ui/`)** | **EXPOSED (`open`, HTTP 200)** — Unauthenticated HMI control over cleartext HTTP | **BLOCKED (`filtered`) on OT LAN** + **HTTP 401 Auth + HTTPS TLS** on Mgmt NIC | Node-RED `adminAuth` + `httpNodeAuth` (bcrypt), Nginx TLS 1.2/1.3 reverse proxy (`:443`), UFW OT deny |
| **SCADA REST API (`10.10.50.10:1880/api/scada/status`)** | **EXPOSED (`open`, HTTP 200)** — Full process state readable without credentials | **BLOCKED (`filtered`) on OT LAN** + **HTTP 401** unauthenticated on Mgmt | `httpNodeAuth` + Nginx TLS + UFW |
| **OT Interface SSH (`:22` on `10.10.50.10` & `.20`)** | **EXPOSED (`open`)** — OpenSSH 9.6p1 reachable across OT segment | **BLOCKED (`filtered`)** — SSH restricted to management NIC (`enp0s3`) only | UFW OT deny + `PasswordAuthentication no`, `PermitRootLogin no`, Fail2Ban `sshd` jail |
| **Legitimate SCADA ↔ PLC Polling (`10.10.50.10 -> .20:502`)** | Active (36 Modbus/TCP frames captured in 10s) | **Uninterrupted** (44 Modbus/TCP frames captured in 12s) | Zero-trust source-IP allowlist preserves operational availability |
| **Intrusion Detection & Alerting** | None | **Active (`ics-ids-monitor.service`)** — Real-time JSONL alerts on every blocked OT probe | Kernel UFW logging (`medium`) + Python IDS daemon (`/var/log/ics_ids_alerts.jsonl`) |

---

## 2. Phase A — Baseline Findings (Before Hardening)

### 2.1 Nmap Service & Modbus Discovery (`evidence/scans/nmap_baseline.txt`)
```text
Nmap scan report for 10.10.50.10 (ics-scada-vm)
PORT     STATE  SERVICE       VERSION
22/tcp   open   ssh           OpenSSH 9.6p1 Ubuntu 3ubuntu13.20
1880/tcp open   vsat-control? (Node-RED HTTP 200 OK, unauthenticated)

Nmap scan report for 10.10.50.20 (ics-plc-vm)
PORT     STATE  SERVICE      VERSION
22/tcp   open   ssh          OpenSSH 9.6p1 Ubuntu 3ubuntu13.20
502/tcp  open   modbus       Modbus TCP
| modbus-discover:
|   sid 0x1:
|_    error: ILLEGAL FUNCTION
8080/tcp open   http         Werkzeug httpd 2.3.7 (Python 3.12.3)
```

### 2.2 Wireshark / `tshark` Passive OT Protocol Inspection (`evidence/pcap/ics_ot_baseline.pcap`)
Because native Modbus TCP carries **no built-in encryption or authentication**, passive capture on VM3's promiscuous interface (`eth1`) revealed cleartext polling every second:
```text
1  0.000000  10.10.50.10 → 10.10.50.20  Modbus/TCP 78  Query: Trans: 172; Unit: 1, Func: 3: Read Holding Registers
2  0.001569  10.10.50.20 → 10.10.50.10  Modbus/TCP 91  Response: Trans: 172; Unit: 1, Func: 3: Read Holding Registers
4  0.146621  10.10.50.10 → 10.10.50.20  Modbus/TCP 78  Query: Trans: 173; Unit: 1, Func: 1: Read Coils
5  0.148904  10.10.50.20 → 10.10.50.10  Modbus/TCP 77  Response: Trans: 173; Unit: 1, Func: 1: Read Coils
```
Protocol hierarchy confirmed 54 frames captured (36 `mbtcp`/`modbus` frames, 2,916 bytes).

### 2.3 Baseline Access Exposure (`evidence/scans/access_verify_baseline.json`)
From VM3 (`10.10.50.30`), unauthenticated Modbus TCP read succeeded directly against `10.10.50.20:502`, returning live reactor telemetry (`temp_c: 65.0`, `press_kpa: 211.0`, `motor_rpm: 2409`, `cooling_fan_on: true`, `fan_speed_pct: 70`), confirming that any rogue host on a flat OT network could inspect or manipulate PLC state without network segmentation.

---

## 3. Phase B — Implemented Defense-in-Depth Controls

1. **Zero-Trust Host Firewalls (UFW) on All 3 VMs:**
   - **VM2 (`ics-plc-vm`)**: Default deny incoming; `allow in on enp0s8 from 10.10.50.10 to any port 502 proto tcp`; explicit `deny in on enp0s8 log` on ports `502`, `8080`, `22`. Management access (`22`, `8080`) bound solely to `enp0s3`.
   - **VM1 (`ics-scada-vm`)**: Default deny incoming; explicit `deny in on enp0s8 log` on ports `1880`, `443`, `22` (SCADA initiates outbound Modbus connections only). Management access (`22`, `443`, `1880`) bound to `enp0s3`.
   - **VM3 (`ics-kali-vm`)**: Default deny incoming; SSH allowed only on management NIC `eth0`.
2. **Encrypted & Authenticated SCADA HMI (VM1):**
   - **Nginx TLS 1.2/1.3 Reverse Proxy** (`443/tcp`, forwarded to host `8443`) with RSA-2048 X.509 certificate, `Strict-Transport-Security`, `X-Frame-Options`, `X-Content-Type-Options`, and WebSocket upgrade for live Socket.IO dashboard updates.
   - **Node-RED Credential Enforcement:** `adminAuth` and `httpNodeAuth` enabled with bcrypt-hashed credentials (`401 Unauthorized` without valid credentials; `200 OK` when authenticated).
3. **Host Hardening & Brute-Force Protection:**
   - OpenSSH hardened on all 3 VMs (`/etc/ssh/sshd_config.d/99-ics-hardening.conf`: `PermitRootLogin no`, `PasswordAuthentication no`, `MaxAuthTries 3`).
   - **Fail2Ban** enabled and active (`sshd` jail: 3 max retries, 1-hour ban) on VM1 and VM2.
4. **ICS Intrusion Detection & Modbus Watchdog (`ics-ids-monitor.service` on VM2):**
   - Continuously tails kernel UFW logs (`/var/log/ufw.log`) and polls local OpenPLC safety states, emitting structured JSONL alerts to `/var/log/ics_ids_alerts.jsonl` on unauthorized OT probes (`FW_INTRUSION_BLOCK`), emergency interlock trips (`PLC_SAFETY_TRIP`), or out-of-bounds setpoint anomalies (`MODBUS_ANOMALY`).

---

## 4. Phase C — Post-Hardening Verification

### 4.1 Hardened Nmap Scan (`evidence/scans/nmap_hardened.txt`)
```text
Nmap scan report for 10.10.50.10 (ics-scada-vm)
PORT     STATE    SERVICE
22/tcp   filtered ssh
443/tcp  filtered https
502/tcp  filtered mbap
1880/tcp filtered vsat-control
8080/tcp filtered http-proxy

Nmap scan report for 10.10.50.20 (ics-plc-vm)
PORT     STATE    SERVICE
22/tcp   filtered ssh
443/tcp  filtered https
502/tcp  filtered mbap
1880/tcp filtered vsat-control
8080/tcp filtered http-proxy
```

### 4.2 Real-Time IDS Intrusion Alerts (`evidence/scans/vm2_ics_ids_alerts.jsonl`)
Every blocked probe from Kali (`10.10.50.30`) triggered immediate structured IDS alerts on VM2:
```json
{"timestamp_utc": "2026-12-15T16:29:47.760024+00:00", "host": "ics-plc-vm", "category": "FW_INTRUSION_BLOCK", "severity": "HIGH", "message": "Blocked unauthorized TCP probe from 10.10.50.30 to port 502 on enp0s8", "meta": {"src_ip": "10.10.50.30", "dst_ip": "10.10.50.20", "dst_port": 502, "interface": "enp0s8"}}
{"timestamp_utc": "2026-12-15T16:29:53.775782+00:00", "host": "ics-plc-vm", "category": "FW_INTRUSION_BLOCK", "severity": "HIGH", "message": "Blocked unauthorized TCP probe from 10.10.50.30 to port 8080 on enp0s8", "meta": {"src_ip": "10.10.50.30", "dst_ip": "10.10.50.20", "dst_port": 8080, "interface": "enp0s8"}}
```

### 4.3 Residual Risk & Production Recommendations
Because Modbus TCP (`502/tcp`) itself transmits cleartext on `ics-ot-net` (`10.10.50.0/24`), a passive tap on the shared L2 segment can still observe SCADA↔PLC telemetry (`ics_ot_hardened.pcap`). In production OT networks, this is mitigated by deploying **Modbus/TCP Security (TLS on port 802)** or an **IPsec/WireGuard tunnel** between SCADA and PLC plus managed-switch port security (802.1X / MAC locking / dedicated VLANs).
