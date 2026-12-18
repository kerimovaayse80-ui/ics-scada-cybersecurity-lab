#!/usr/bin/env python3
"""
Simulated Industrial Factory Physics Plant for OpenPLC v3.
Connects to local OpenPLC Modbus TCP server (127.0.0.1:502) and updates
temperature, pressure, and motor RPM registers based on live PLC actuator outputs.
"""

import logging
import math
import random
import signal
import sys
import time
from pymodbus.client import ModbusTcpClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [FACTORY-PHYSICS] %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("factory_physics")

MODBUS_HOST = "127.0.0.1"
MODBUS_PORT = 502
DT = 0.5  # seconds per simulation tick

running = True


def handle_sig(signum, frame):
    global running
    log.info("Received signal %s, shutting down simulator...", signum)
    running = False


signal.signal(signal.SIGTERM, handle_sig)
signal.signal(signal.SIGINT, handle_sig)


def main():
    temp_c = 25.0
    press_kpa = 101.3
    rpm = 0.0
    tick = 0

    client = ModbusTcpClient(MODBUS_HOST, port=MODBUS_PORT, timeout=2.0)

    log.info("Starting Factory Physics Simulator targeting OpenPLC at %s:%d", MODBUS_HOST, MODBUS_PORT)

    while running:
        try:
            if not client.connected:
                if not client.connect():
                    log.warning("Waiting for OpenPLC Modbus TCP server at %s:%d...", MODBUS_HOST, MODBUS_PORT)
                    time.sleep(2.0)
                    continue
                log.info("Connected to OpenPLC Modbus TCP server.")

            # Read PLC outputs: Coils 0..8 and Holding Registers 0..7
            coils_res = client.read_coils(address=0, count=9)
            regs_res = client.read_holding_registers(address=0, count=8)

            if coils_res.isError() or regs_res.isError():
                log.warning("Modbus read error; reconnecting...")
                client.close()
                time.sleep(1.0)
                continue

            coils = coils_res.bits
            regs = regs_res.registers

            motor_running = bool(coils[1])
            cooling_fan_on = bool(coils[3])
            alarm_emergency = bool(coils[7])
            fan_speed_pct = max(0, min(100, int(regs[6])))

            # 1. Motor RPM dynamics
            target_rpm = 2400.0 if motor_running else 0.0
            rpm += (target_rpm - rpm) * (0.35 if motor_running else 0.45)
            if motor_running:
                rpm_meas = max(0.0, rpm + random.uniform(-14.0, 14.0))
            else:
                rpm_meas = 0.0 if rpm < 15.0 else rpm

            # 2. Thermal dynamics (deg C)
            ambient_c = 24.5
            load_fraction = rpm / 2400.0
            # Heat added by motor + industrial reactor load
            heat_gain = (2.15 * load_fraction) * DT
            # Natural passive cooling toward ambient
            passive_loss = 0.025 * (temp_c - ambient_c) * DT
            # Active forced-air cooling when fan is ON
            fan_factor = (fan_speed_pct / 100.0) if cooling_fan_on else 0.0
            active_cool = (3.35 * fan_factor * max(0.25, (temp_c - ambient_c) / 45.0)) * DT

            temp_c = temp_c + heat_gain - passive_loss - active_cool + random.uniform(-0.08, 0.08)
            temp_c = max(20.0, min(125.0, temp_c))

            # 3. Vessel Pressure dynamics (kPa) - coupled to temperature and motor pump head
            target_press = 101.3 + (temp_c - 24.5) * 1.45 + (load_fraction * 52.0)
            if alarm_emergency:
                # Emergency relief valve opens slightly faster
                press_kpa += (target_press - press_kpa) * 0.40
            else:
                press_kpa += (target_press - press_kpa) * 0.28
            press_kpa = max(95.0, min(320.0, press_kpa + random.uniform(-0.35, 0.35)))

            # Convert to scaled 16-bit integer Modbus registers
            temp_reg = int(round(temp_c * 10.0))
            press_reg = int(round(press_kpa * 10.0))
            rpm_reg = int(round(rpm_meas))

            write_res = client.write_registers(address=0, values=[temp_reg, press_reg, rpm_reg])
            if write_res.isError():
                log.warning("Modbus write error; reconnecting...")
                client.close()
                time.sleep(1.0)
                continue

            tick += 1
            if tick % 20 == 0:
                log.info(
                    "Temp=%.1fC Press=%.1fkPa RPM=%d Motor=%s Fan=%s(%d%%) State=%d Emg=%s",
                    temp_c,
                    press_kpa,
                    rpm_reg,
                    "ON" if motor_running else "OFF",
                    "ON" if cooling_fan_on else "OFF",
                    fan_speed_pct,
                    regs[3],
                    "TRIP" if alarm_emergency else "OK",
                )

        except Exception as exc:
            log.error("Simulation loop error: %s", exc)
            try:
                client.close()
            except Exception:
                pass
            time.sleep(1.5)

        time.sleep(DT)

    client.close()
    log.info("Factory Physics Simulator stopped cleanly.")


if __name__ == "__main__":
    main()
