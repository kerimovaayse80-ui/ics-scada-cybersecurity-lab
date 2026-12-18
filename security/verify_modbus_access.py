#!/usr/bin/env python3
"""
Defensive ICS Access-Control & Exposure Verification Tool (run from VM3 Kali).
Verifies whether unauthorized network access from VM3 (10.10.50.30) to VM2 PLC
(10.10.50.20:502, 8080) and VM1 SCADA (10.10.50.10:1880) is exposed (baseline)
or properly blocked/authenticated (hardened). Read-only checks only.
"""

import json
import socket
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pymodbus.client import ModbusTcpClient

PLC_IP = "10.10.50.20"
SCADA_IP = "10.10.50.10"


def check_tcp(host: str, port: int, timeout: float = 3.0) -> dict:
    t0 = time.time()
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        ms = round((time.time() - t0) * 1000, 1)
        s.close()
        return {"reachable": True, "latency_ms": ms, "detail": "TCP handshake succeeded"}
    except socket.timeout:
        return {"reachable": False, "latency_ms": round((time.time() - t0) * 1000, 1), "detail": "Timeout (filtered by firewall)"}
    except ConnectionRefusedError:
        return {"reachable": False, "latency_ms": round((time.time() - t0) * 1000, 1), "detail": "Connection refused"}
    except Exception as exc:
        return {"reachable": False, "latency_ms": round((time.time() - t0) * 1000, 1), "detail": str(exc)}


def check_modbus_readonly(host: str, port: int = 502) -> dict:
    client = ModbusTcpClient(host, port=port, timeout=3.0)
    try:
        if not client.connect():
            return {"accessible": False, "detail": "Modbus TCP connection blocked/unreachable"}
        regs = client.read_holding_registers(address=0, count=8)
        coils = client.read_coils(address=0, count=9)
        client.close()
        if regs.isError() or coils.isError():
            return {"accessible": False, "detail": "Modbus read error"}
        r = regs.registers
        c = coils.bits[:9]
        return {
            "accessible": True,
            "detail": "UNAUTHENTICATED Modbus TCP read succeeded (baseline exposure)",
            "snapshot": {
                "temp_c": round(r[0] / 10.0, 1),
                "press_kpa": round(r[1] / 10.0, 1),
                "motor_rpm": r[2],
                "system_state": r[3],
                "temp_setpoint_c": round(r[4] / 10.0, 1),
                "press_limit_kpa": round(r[5] / 10.0, 1),
                "fan_speed_pct": r[6],
                "heartbeat": r[7],
                "motor_running": bool(c[1]),
                "cooling_fan_on": bool(c[3]),
                "alarm_emergency": bool(c[7]),
            },
        }
    except Exception as exc:
        return {"accessible": False, "detail": f"Blocked: {exc}"}


def check_http(url: str, timeout: float = 3.0) -> dict:
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"reachable": True, "status_code": resp.status, "detail": f"HTTP {resp.status} (unauthenticated access)"}
    except urllib.error.HTTPError as he:
        return {"reachable": True, "status_code": he.code, "detail": f"HTTP {he.code} (authentication enforced)" if he.code == 401 else f"HTTP {he.code}"}
    except Exception as exc:
        return {"reachable": False, "status_code": None, "detail": f"Blocked/Unreachable: {exc}"}


def main():
    phase = sys.argv[1] if len(sys.argv) > 1 else "baseline"
    report = {
        "phase": phase,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "source_host": "ics-kali-vm (10.10.50.30)",
        "checks": {
            "plc_modbus_502_tcp": check_tcp(PLC_IP, 502),
            "plc_modbus_502_read": check_modbus_readonly(PLC_IP, 502),
            "plc_openplc_ui_8080": check_http(f"http://{PLC_IP}:8080/login"),
            "scada_nodered_1880_ui": check_http(f"http://{SCADA_IP}:1880/ui/"),
            "scada_nodered_1880_api": check_http(f"http://{SCADA_IP}:1880/api/scada/status"),
            "plc_ssh_22_ot": check_tcp(PLC_IP, 22),
            "scada_ssh_22_ot": check_tcp(SCADA_IP, 22),
        },
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
