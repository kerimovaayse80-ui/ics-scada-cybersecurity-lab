#!/usr/bin/env python3
"""Generate a clean Purdue-model ICS Architecture & Network Security Diagram (PNG)."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUT_FILES = [
    PROJECT_DIR / "docs" / "ics_architecture_diagram.png",
    PROJECT_DIR / "evidence" / "screenshots" / "ics_architecture_diagram.png",
]


def draw_box(ax, x, y, w, h, title, lines, edge, fill, title_bg):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.012,rounding_size=0.018",
        linewidth=2.0, edgecolor=edge, facecolor=fill, zorder=2
    )
    ax.add_patch(box)
    hdr = FancyBboxPatch(
        (x, y + h - 0.075), w, 0.075,
        boxstyle="round,pad=0.012,rounding_size=0.018",
        linewidth=0, facecolor=title_bg, zorder=3
    )
    ax.add_patch(hdr)
    ax.text(x + w / 2, y + h - 0.037, title, color="white", fontsize=10.0,
            fontweight="bold", ha="center", va="center", zorder=4)
    y_cur = y + h - 0.105
    for line in lines:
        ax.text(x + 0.015, y_cur, line, color="#e2e8f0", fontsize=8.3,
                ha="left", va="top", family="monospace", zorder=4)
        y_cur -= 0.041


def main():
    fig, ax = plt.subplots(figsize=(15, 9), dpi=160)
    fig.patch.set_facecolor("#0b1120")
    ax.set_facecolor("#0b1120")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Title Banner
    ax.text(0.5, 0.96, "INDUSTRIAL CONTROL SYSTEMS (ICS) SIMULATION & CYBERSECURITY ARCHITECTURE",
            color="#38bdf8", fontsize=15, fontweight="bold", ha="center", va="center")
    ax.text(0.5, 0.925, "Oracle VirtualBox 7.2  |  3-VM Isolated OT Internal Network (ics-ot-net: 10.10.50.0/24)  |  Purdue Model L1-L3",
            color="#94a3b8", fontsize=10, ha="center", va="center")

    # Host Workstation Band (Top)
    host_box = FancyBboxPatch(
        (0.04, 0.78), 0.92, 0.105,
        boxstyle="round,pad=0.015,rounding_size=0.015",
        linewidth=1.5, edgecolor="#475569", facecolor="#111827", zorder=1
    )
    ax.add_patch(host_box)
    ax.text(0.5, 0.855, "WINDOWS 11 HOST WORKSTATION (Oracle VirtualBox Hypervisor - Localhost-Only Management NAT Port Forwards)",
            color="#cbd5e1", fontsize=9.5, fontweight="bold", ha="center", va="center")
    ax.text(0.5, 0.812, "SSH Key Auth Only: 127.0.0.1:2211 (VM1) | 2212 (VM2) | 2213 (VM3)    •    SCADA HTTPS UI: https://127.0.0.1:8443/ui    •    OpenPLC Admin: http://127.0.0.1:8080",
            color="#38bdf8", fontsize=8.5, family="monospace", ha="center", va="center")

    # Isolated OT LAN Bus (Bottom)
    lan_box = FancyBboxPatch(
        (0.04, 0.05), 0.92, 0.11,
        boxstyle="round,pad=0.015,rounding_size=0.015",
        linewidth=2.0, edgecolor="#22c55e", facecolor="#052e16", zorder=1
    )
    ax.add_patch(lan_box)
    ax.text(0.5, 0.125, "ISOLATED VIRTUALBOX INTERNAL NETWORK: ics-ot-net  (Subnet 10.10.50.0/24 - No External Gateway / L2 Isolated)",
            color="#4ade80", fontsize=10.5, fontweight="bold", ha="center", va="center")
    ax.text(0.5, 0.082, "Zero-Trust OT Policy: Only VM1 (10.10.50.10) -> VM2 (10.10.50.20:502/tcp) ALLOWED  |  All Unauthorized Probes from VM3 (10.10.50.30) BLOCKED & LOGGED",
            color="#bbf7d0", fontsize=8.5, family="monospace", ha="center", va="center")

    # VM1: SCADA Server
    draw_box(
        ax, 0.04, 0.25, 0.25, 0.45,
        "VM1: ics-scada-vm (SCADA / HMI)",
        [
            "OS:    Ubuntu 24.04.5 LTS",
            "OT:    10.10.50.10/24 (enp0s8)",
            "App:   Node-RED + Dashboard",
            "TLS:   Nginx HTTPS Proxy :443",
            "Auth:  adminAuth + httpNodeAuth",
            "Sec:   UFW + Fail2Ban + Key SSH",
            "Role:  Live Gauges, Charts,",
            "       Motor/Fan/E-Stop Control",
        ],
        edge="#0284c7", fill="#0f172a", title_bg="#0369a1"
    )

    # VM2: PLC Simulator
    draw_box(
        ax, 0.375, 0.25, 0.25, 0.45,
        "VM2: ics-plc-vm (PLC + Factory)",
        [
            "OS:    Ubuntu 24.04.5 LTS",
            "OT:    10.10.50.20/24 (enp0s8)",
            "PLC:   OpenPLC Runtime v3 (ST)",
            "Proto: Modbus TCP Server :502",
            "Plant: Temp, Pressure, RPM Sim",
            "Safe:  High-T/P & E-Stop Trip",
            "IDS:   ics-ids-monitor Daemon",
            "Sec:   Allow 10.10.50.10 -> 502",
        ],
        edge="#10b981", fill="#0f172a", title_bg="#047857"
    )

    # VM3: Kali Cybersecurity Workstation
    draw_box(
        ax, 0.71, 0.25, 0.25, 0.45,
        "VM3: ics-kali-vm (Cybersecurity)",
        [
            "OS:    Kali GNU/Linux 2026.3",
            "OT:    10.10.50.30/24 (eth1)",
            "NIC:   Promiscuous SPAN Monitor",
            "Tools: Nmap + modbus-discover",
            "       Wireshark/tshark/tcpdump",
            "       Python pymodbus / scapy",
            "Sec:   UFW + SSH Key Hardening",
            "Role:  Baseline vs Hardened Lab",
        ],
        edge="#f43f5e", fill="#0f172a", title_bg="#be123c"
    )

    # Management links (Host -> VMs)
    for cx in [0.165, 0.50, 0.835]:
        ax.annotate("", xy=(cx, 0.715), xytext=(cx, 0.772),
                    arrowprops=dict(arrowstyle="<->", color="#64748b", lw=1.6, ls="--"))

    # OT LAN vertical links (VMs -> ics-ot-net)
    for cx, col in [(0.165, "#38bdf8"), (0.50, "#4ade80"), (0.835, "#fb7185")]:
        ax.annotate("", xy=(cx, 0.168), xytext=(cx, 0.238),
                    arrowprops=dict(arrowstyle="<->", color=col, lw=2.2))

    # Allowed SCADA <-> PLC Modbus arrow
    ax.annotate("", xy=(0.362, 0.44), xytext=(0.303, 0.44),
                arrowprops=dict(arrowstyle="<->", color="#4ade80", lw=2.8))
    ax.text(0.3325, 0.515, "Modbus TCP\n:502\nALLOWED", color="#4ade80", fontsize=7.5,
            fontweight="bold", ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#052e16", edgecolor="#22c55e"))

    # Blocked Kali -> PLC arrow
    ax.annotate("", xy=(0.638, 0.44), xytext=(0.697, 0.44),
                arrowprops=dict(arrowstyle="->", color="#ef4444", lw=2.5, ls=":"))
    ax.text(0.6675, 0.515, "Probes\n:502 / :8080\nBLOCKED", color="#fca5a5", fontsize=7.5,
            fontweight="bold", ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#450a0a", edgecolor="#ef4444"))

    plt.tight_layout(pad=0.3)
    for out in OUT_FILES:
        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=160, facecolor=fig.get_facecolor())
        print(f"Saved architecture diagram: {out}")


if __name__ == "__main__":
    main()
