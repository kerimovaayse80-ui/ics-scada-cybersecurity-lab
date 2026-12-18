#!/usr/bin/env python3
"""
Lightweight ICS Intrusion Detection & Modbus Watchdog Daemon (VM2: ics-plc-vm).
1. Tails kernel UFW firewall logs (/var/log/ufw.log) to detect unauthorized OT probes
   (e.g., blocked TCP/502, 8080, 22 attempts on OT interface enp0s8).
2. Polls local OpenPLC Modbus registers to detect abnormal process events / emergency trips.
Writes structured JSONL security alerts to /var/log/ics_ids_alerts.jsonl.
"""

import json
import os
import re
import signal
import sys
import time
from datetime import datetime, timezone
from pymodbus.client import ModbusTcpClient

ALERT_LOG = "/var/log/ics_ids_alerts.jsonl"
UFW_LOG = "/var/log/ufw.log"
running = True


def stop_handler(signum, frame):
    global running
    running = False


signal.signal(signal.SIGTERM, stop_handler)
signal.signal(signal.SIGINT, stop_handler)


def emit_alert(category: str, severity: str, message: str, meta: dict):
    entry = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "host": "ics-plc-vm",
        "category": category,
        "severity": severity,
        "message": message,
        "meta": meta,
    }
    line = json.dumps(entry)
    print(line, flush=True)
    try:
        with open(ALERT_LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def parse_ufw_line(line: str):
    if "[UFW BLOCK]" not in line:
        return
    src = re.search(r"SRC=([0-9.]+)", line)
    dst = re.search(r"DST=([0-9.]+)", line)
    dpt = re.search(r"DPT=(\d+)", line)
    iface = re.search(r"IN=(\S+)", line)
    proto = re.search(r"PROTO=(\S+)", line)
    if not (src and dpt):
        return
    src_ip = src.group(1)
    dst_port = int(dpt.group(1))
    in_if = iface.group(1) if iface else "unknown"
    sev = "HIGH" if dst_port in (502, 8080, 22) else "MEDIUM"
    emit_alert(
        category="FW_INTRUSION_BLOCK",
        severity=sev,
        message=f"Blocked unauthorized {proto.group(1) if proto else 'TCP'} probe from {src_ip} to port {dst_port} on {in_if}",
        meta={"src_ip": src_ip, "dst_ip": dst.group(1) if dst else "", "dst_port": dst_port, "interface": in_if},
    )


def main():
    emit_alert("IDS_STARTUP", "INFO", "ICS IDS & Modbus Watchdog started on ics-plc-vm", {"ot_ip": "10.10.50.20"})
    ufw_pos = 0
    if os.path.exists(UFW_LOG):
        ufw_pos = os.path.getsize(UFW_LOG)

    client = ModbusTcpClient("127.0.0.1", port=502, timeout=2.0)
    last_emg = False
    last_sp_alert = 0.0

    while running:
        # 1. Inspect new UFW block lines
        try:
            if os.path.exists(UFW_LOG):
                size = os.path.getsize(UFW_LOG)
                if size < ufw_pos:
                    ufw_pos = 0
                if size > ufw_pos:
                    with open(UFW_LOG, "r", encoding="utf-8", errors="ignore") as f:
                        f.seek(ufw_pos)
                        for line in f:
                            parse_ufw_line(line)
                        ufw_pos = f.tell()
        except Exception:
            pass

        # 2. Check PLC Modbus process integrity
        try:
            if not client.connected:
                client.connect()
            if client.connected:
                regs = client.read_holding_registers(address=0, count=8)
                coils = client.read_coils(address=0, count=9)
                if not regs.isError() and not coils.isError():
                    r = regs.registers
                    c = coils.bits
                    temp_sp = r[4] / 10.0
                    emg = bool(c[7])
                    if emg and not last_emg:
                        emit_alert(
                            "PLC_SAFETY_TRIP",
                            "CRITICAL",
                            f"Emergency safety interlock tripped (Temp={r[0]/10.0:.1f}C, Press={r[1]/10.0:.1f}kPa)",
                            {"temp_c": r[0] / 10.0, "press_kpa": r[1] / 10.0},
                        )
                    last_emg = emg
                    if (temp_sp < 35.0 or temp_sp > 92.0) and (time.time() - last_sp_alert > 30):
                        emit_alert(
                            "MODBUS_ANOMALY",
                            "HIGH",
                            f"Out-of-bounds temperature setpoint detected: {temp_sp:.1f}C",
                            {"temp_setpoint_c": temp_sp},
                        )
                        last_sp_alert = time.time()
        except Exception:
            pass

        time.sleep(1.5)

    client.close()


if __name__ == "__main__":
    main()
