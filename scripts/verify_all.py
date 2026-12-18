#!/usr/bin/env python3
"""
End-to-End Automated Verification Suite for the ICS Simulation & Cybersecurity Project.
Verifies VirtualBox infrastructure, all 3 VMs, OpenPLC + Factory Physics,
authenticated HTTPS Node-RED SCADA controls, and Zero-Trust OT cybersecurity isolation.
"""

import base64
import json
import os
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

VBOX = r"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"
SSH_KEY = str(Path.home() / ".ssh" / "ics_lab_ed25519")
CRED_FILE = Path.home() / ".ics_lab_cache" / "ics_credentials.json"
PROJECT_DIR = Path(__file__).resolve().parent.parent
RESULT_PATH = PROJECT_DIR / "evidence" / "scans" / "verify_all_results.json"

creds = json.loads(CRED_FILE.read_text(encoding="utf-8-sig"))
SCADA_USER = creds["scada_user"]
SCADA_PASS = creds["scada_password"]

ssl_ctx = ssl._create_unverified_context()
auth_header = "Basic " + base64.b64encode(f"{SCADA_USER}:{SCADA_PASS}".encode()).decode()

results = []


def record(test_id: str, name: str, passed: bool, detail: str):
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {test_id} - {name}: {detail}")
    results.append({"id": test_id, "name": name, "passed": passed, "detail": detail})


def ssh_run(port: int, cmd: str, timeout: int = 25) -> tuple[int, str]:
    p = subprocess.run(
        [
            "ssh", "-i", SSH_KEY,
            "-o", "StrictHostKeyChecking=no",
            "-o", "UserKnownHostsFile=NUL",
            "-o", "LogLevel=ERROR",
            "-o", "BatchMode=yes",
            "-o", "ConnectTimeout=8",
            "-p", str(port),
            "icsadmin@127.0.0.1",
            cmd,
        ],
        capture_output=True, text=True, timeout=timeout,
    )
    return p.returncode, p.stdout.strip()


def scada_request(path: str, method: str = "GET", body: dict | None = None, auth: bool = True) -> tuple[int, str]:
    url = f"https://127.0.0.1:8443{path}"
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"}
    if auth:
        headers["Authorization"] = auth_header
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, context=ssl_ctx, timeout=8) as r:
            return r.status, r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


def main():
    print("=" * 72)
    print(" ICS SIMULATION & CYBERSECURITY PROJECT - AUTOMATED VERIFICATION SUITE")
    print("=" * 72)

    # T01: Exactly 3 VirtualBox VMs registered and running
    p_all = subprocess.run([VBOX, "list", "vms"], capture_output=True, text=True)
    p_run = subprocess.run([VBOX, "list", "runningvms"], capture_output=True, text=True)
    all_lines = [l for l in p_all.stdout.splitlines() if l.strip()]
    run_lines = [l for l in p_run.stdout.splitlines() if l.strip()]
    expected = {"ics-scada-vm", "ics-plc-vm", "ics-kali-vm"}
    found_run = {l.split('"')[1] for l in run_lines if '"' in l}
    record(
        "T01", "VirtualBox 3-VM Inventory & State",
        len(all_lines) == 3 and found_run == expected,
        f"Registered={len(all_lines)}, Running={sorted(found_run)}",
    )

    # T02: Isolated Internal Network 'ics-ot-net' & Static OT IPs
    ip_checks = {}
    for name, port, expected_ip in [
        ("ics-scada-vm", 2211, "10.10.50.10"),
        ("ics-plc-vm", 2212, "10.10.50.20"),
        ("ics-kali-vm", 2213, "10.10.50.30"),
    ]:
        rc, out = ssh_run(port, "ip -4 -br addr")
        ip_checks[name] = expected_ip in out
    record(
        "T02", "Isolated OT Subnet Static IPs (10.10.50.0/24)",
        all(ip_checks.values()),
        json.dumps(ip_checks),
    )

    # T03: Core ICS Services Active on VM1, VM2, VM3
    rc1, s1 = ssh_run(2211, "systemctl is-active nodered nginx fail2ban && sudo ufw status | head -n 1")
    rc2, s2 = ssh_run(2212, "systemctl is-active openplc ics-factory-physics ics-ids-monitor fail2ban && sudo ufw status | head -n 1")
    rc3, s3 = ssh_run(2213, "nmap --version | head -n 1 && tshark --version | head -n 1 && sudo ufw status | head -n 1")
    svc_ok = (rc1 == 0 and rc2 == 0 and rc3 == 0 and "Status: active" in s1 and "Status: active" in s2 and "Status: active" in s3)
    record("T03", "All Services, OpenPLC, Node-RED, Wireshark/Nmap & UFW Active", svc_ok, f"VM1={rc1}, VM2={rc2}, VM3={rc3}")

    # T04: HTTPS TLS & Authentication Enforcement on SCADA
    code_unauth, _ = scada_request("/api/scada/status", auth=False)
    code_auth, body_auth = scada_request("/api/scada/status", auth=True)
    record(
        "T04", "SCADA HTTPS TLS + Credential Authentication",
        code_unauth == 401 and code_auth == 200,
        f"Unauthenticated HTTP={code_unauth} (expect 401), Authenticated HTTP={code_auth} (expect 200)",
    )

    # T05: Live SCADA -> OpenPLC Modbus Polling & Heartbeat Progression
    st1 = json.loads(body_auth)
    hb1 = st1["registers"]["heartbeat"]
    time.sleep(2.5)
    _, b2 = scada_request("/api/scada/status", auth=True)
    st2 = json.loads(b2)
    hb2 = st2["registers"]["heartbeat"]
    record(
        "T05", "Live SCADA <-> OpenPLC Modbus TCP Telemetry",
        hb2 != hb1 and st2["registers"]["temp_c"] >= 20.0,
        f"Heartbeat {hb1} -> {hb2}, Temp={st2['registers']['temp_c']}C, Press={st2['registers']['press_kpa']}kPa",
    )

    # T06: Motor Start Control + Thermal/Pressure/RPM Physics Response
    scada_request("/api/scada/control", method="POST", body={"action": "estop", "value": False})
    time.sleep(1.0)
    scada_request("/api/scada/control", method="POST", body={"action": "alarm_reset", "value": True})
    time.sleep(1.5)
    scada_request("/api/scada/control", method="POST", body={"action": "fan_manual", "value": False})
    scada_request("/api/scada/control", method="POST", body={"action": "temp_setpoint", "value": 65.0})
    scada_request("/api/scada/control", method="POST", body={"action": "motor", "value": True})
    time.sleep(5.0)
    _, b_run = scada_request("/api/scada/status", auth=True)
    st_run = json.loads(b_run)
    motor_ok = st_run["coils"]["motor_running"] is True and st_run["registers"]["motor_rpm"] > 1200
    record(
        "T06", "SCADA Motor Start & Simulated Factory Physics",
        motor_ok,
        f"Motor={st_run['coils']['motor_running']}, RPM={st_run['registers']['motor_rpm']}, Temp={st_run['registers']['temp_c']}C, Press={st_run['registers']['press_kpa']}kPa",
    )

    # T07: Cooling Fan Manual Override Control
    scada_request("/api/scada/control", method="POST", body={"action": "fan_manual", "value": True})
    time.sleep(2.5)
    _, b_fan = scada_request("/api/scada/status", auth=True)
    st_fan = json.loads(b_fan)
    fan_ok = st_fan["coils"]["cooling_fan"] is True and st_fan["registers"]["fan_speed_pct"] >= 85
    record(
        "T07", "Cooling Fan Manual Override Control",
        fan_ok,
        f"Fan={st_fan['coils']['cooling_fan']}, FanSpeed={st_fan['registers']['fan_speed_pct']}%",
    )

    # T08: Emergency Stop (E-STOP) Safety Interlock Verification
    scada_request("/api/scada/control", method="POST", body={"action": "estop", "value": True})
    time.sleep(2.5)
    _, b_emg = scada_request("/api/scada/status", auth=True)
    st_emg = json.loads(b_emg)
    emg_ok = (
        st_emg["coils"]["alarm_emergency"] is True
        and st_emg["coils"]["motor_running"] is False
        and st_emg["coils"]["cooling_fan"] is True
        and st_emg["registers"]["fan_speed_pct"] == 100
        and st_emg["registers"]["system_state"] == 3
    )
    record(
        "T08", "Emergency Stop (E-STOP) Safety Interlock & Forced 100% Cooling",
        emg_ok,
        f"Emergency={st_emg['coils']['alarm_emergency']}, Motor={st_emg['coils']['motor_running']}, Fan={st_emg['registers']['fan_speed_pct']}%, State={st_emg['registers']['system_state']}",
    )

    # T09: Safe Alarm Reset & Return to Normal Running Operation
    scada_request("/api/scada/control", method="POST", body={"action": "estop", "value": False})
    scada_request("/api/scada/control", method="POST", body={"action": "fan_manual", "value": False})
    time.sleep(2.0)
    scada_request("/api/scada/control", method="POST", body={"action": "alarm_reset", "value": True})
    time.sleep(2.0)
    scada_request("/api/scada/control", method="POST", body={"action": "motor", "value": True})
    time.sleep(3.5)
    _, b_rec = scada_request("/api/scada/status", auth=True)
    st_rec = json.loads(b_rec)
    rec_ok = st_rec["coils"]["alarm_emergency"] is False and st_rec["coils"]["motor_running"] is True
    record(
        "T09", "Safe E-Stop Release, Alarm Reset & Plant Recovery",
        rec_ok,
        f"Emergency={st_rec['coils']['alarm_emergency']}, Motor={st_rec['coils']['motor_running']}, State={st_rec['registers']['system_state']}",
    )

    # T10: Zero-Trust Firewall Enforcement from Kali VM3 (10.10.50.30)
    rc_k, out_k = ssh_run(2213, "/opt/ics_security/venv/bin/python /opt/ics_security/scripts/verify_modbus_access.py verify 2>/dev/null", timeout=45)
    start_i, end_i = out_k.find("{"), out_k.rfind("}")
    kali_json = json.loads(out_k[start_i:end_i + 1]) if (rc_k == 0 and start_i != -1 and end_i > start_i) else {}
    chk = kali_json.get("checks", {})
    blocked_ok = (
        chk.get("plc_modbus_502_tcp", {}).get("reachable") is False
        and chk.get("plc_modbus_502_read", {}).get("accessible") is False
        and chk.get("plc_openplc_ui_8080", {}).get("reachable") is False
        and chk.get("scada_nodered_1880_ui", {}).get("reachable") is False
    )
    record(
        "T10", "Zero-Trust OT Firewall Blocking Unauthorized Kali Probes",
        blocked_ok,
        f"502_blocked={not chk.get('plc_modbus_502_tcp', {}).get('reachable', True)}, 8080_blocked={not chk.get('plc_openplc_ui_8080', {}).get('reachable', True)}, 1880_blocked={not chk.get('scada_nodered_1880_ui', {}).get('reachable', True)}",
    )

    # T11: IDS Alert Logging on VM2 PLC
    time.sleep(2.5)
    rc_ids, out_ids = ssh_run(2212, "grep -c 'FW_INTRUSION_BLOCK' /var/log/ics_ids_alerts.jsonl || echo 0")
    alert_count = int(out_ids.splitlines()[-1].strip()) if out_ids else 0
    record(
        "T11", "ICS IDS Firewall Intrusion Alert Detection on VM2",
        alert_count > 0,
        f"Recorded {alert_count} FW_INTRUSION_BLOCK alerts in /var/log/ics_ids_alerts.jsonl",
    )

    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    print("=" * 72)
    print(f" SUMMARY: {passed}/{total} TESTS PASSED")
    print("=" * 72)

    RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULT_PATH.write_text(
        json.dumps(
            {
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "passed": passed,
                "total": total,
                "tests": results,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
