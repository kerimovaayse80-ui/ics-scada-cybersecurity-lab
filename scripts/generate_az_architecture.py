#!/usr/bin/env python3
"""
Generates a detailed Azerbaijani ICS Architecture, VM Sizing, IP, MAC, and Port Diagram (PNG).
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUT_FILES = [
    PROJECT_DIR / "docs" / "ics_arxitektura_ve_vm_olculeri_AZ.png",
    PROJECT_DIR / "evidence" / "screenshots" / "ics_arxitektura_ve_vm_olculeri_AZ.png",
]


def draw_vm_card(ax, x, y, w, h, title, subtitle, lines, edge, fill, hdr_bg):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.01,rounding_size=0.016",
        linewidth=2.0, edgecolor=edge, facecolor=fill, zorder=2
    ))
    ax.add_patch(FancyBboxPatch(
        (x, y + h - 0.088), w, 0.088,
        boxstyle="round,pad=0.01,rounding_size=0.016",
        linewidth=0, facecolor=hdr_bg, zorder=3
    ))
    ax.text(x + w / 2, y + h - 0.028, title, color="white", fontsize=10.5,
            fontweight="bold", ha="center", va="center", zorder=4)
    ax.text(x + w / 2, y + h - 0.064, subtitle, color="#e2e8f0", fontsize=8.3,
            ha="center", va="center", zorder=4)

    y_cur = y + h - 0.103
    for lbl, val, vcol in lines:
        ax.text(x + 0.012, y_cur, lbl, color="#94a3b8", fontsize=8.0,
                fontweight="bold", ha="left", va="top", family="monospace", zorder=4)
        ax.text(x + 0.072, y_cur, val, color=vcol, fontsize=8.0,
                ha="left", va="top", family="monospace", zorder=4)
        y_cur -= 0.0315


def main():
    fig, ax = plt.subplots(figsize=(16, 10), dpi=170)
    fig.patch.set_facecolor("#0b1120")
    ax.set_facecolor("#0b1120")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Title
    ax.text(0.5, 0.965, "ICS SİMULYASİYA VƏ KİBERTƏHLÜKƏSİZLİK ARXİTEKTURASI (VM ÖLÇÜLƏRİ, IP VƏ PORTLAR)",
            color="#38bdf8", fontsize=14.5, fontweight="bold", ha="center", va="center")
    ax.text(0.5, 0.933, "Oracle VirtualBox 7.2.22  |  Cəmi 3 VM: 6 GB RAM, 4 vCPU, ~10.5 GB Faktiki Disk  |  İzolyasiya Olunmuş OT Şəbəkəsi: 10.10.50.0/24",
            color="#94a3b8", fontsize=9.5, ha="center", va="center")

    # TOP BOX: Windows Host & NAT Port Forwarding
    ax.add_patch(FancyBboxPatch(
        (0.03, 0.775), 0.94, 0.125,
        boxstyle="round,pad=0.01,rounding_size=0.014",
        linewidth=1.8, edgecolor="#475569", facecolor="#111827", zorder=1
    ))
    ax.text(0.5, 0.875, "WINDOWS 11 HOST KOMPÜTER (Intel i7-1355U 10-Core | 16 GB RAM | VirtualBox 7.2 | Adapter 1: NAT Localhost Port Forwarding)",
            color="#f8fafc", fontsize=9.5, fontweight="bold", ha="center", va="center")
    ax.text(0.165, 0.822, "VM1 Host Portları (127.0.0.1):\n• :2211 -> :22   (SSH Ed25519)\n• :8443 -> :443  (HTTPS SCADA)\n• :1880 -> :1880 (Node-RED)",
            color="#38bdf8", fontsize=8.0, family="monospace", ha="center", va="center")
    ax.text(0.50, 0.822, "VM2 Host Portları (127.0.0.1):\n• :2212 -> :22   (SSH Ed25519)\n• :8080 -> :8080 (OpenPLC UI)\n• :502  -> YALNIZ OT ŞƏBƏKƏDƏ!",
            color="#4ade80", fontsize=8.0, family="monospace", ha="center", va="center")
    ax.text(0.835, 0.822, "VM3 Host Portları (127.0.0.1):\n• :2213 -> :22   (SSH Ed25519)\n• OT NIC: Promiscuous SPAN\n• Nmap / Wireshark / TShark",
            color="#fb7185", fontsize=8.0, family="monospace", ha="center", va="center")

    # VM1 Card
    draw_vm_card(
        ax, 0.03, 0.215, 0.265, 0.495,
        "VM1: ics-scada-vm",
        "SCADA Server & HMI (Level 2)",
        [
            ("OS:",     "Ubuntu 24.04.5 LTS (BIOS)",   "#e2e8f0"),
            ("CPU:",    "1 vCPU | VRAM: 16 MB",        "#e2e8f0"),
            ("RAM:",    "2048 MB (istifadə ~438 MB)",  "#38bdf8"),
            ("Disk:",   "10 GB VMDK (faktiki 3.72 GB)","#38bdf8"),
            ("NIC 1:",  "enp0s3 NAT (10.0.2.15/24)",   "#cbd5e1"),
            ("MAC 1:",  "08:00:27:aa:10:01 (82540EM)", "#94a3b8"),
            ("NIC 2:",  "enp0s8 OT -> 10.10.50.10/24", "#4ade80"),
            ("MAC 2:",  "08:00:27:aa:10:02 (intnet)",  "#94a3b8"),
            ("Portlar:","443(TLS), 1880(Node-RED), 22","#fbbf24"),
            ("Servis:", "Node-RED v4.1 + Dashboard",   "#e2e8f0"),
            ("Müdafiə:","Nginx TLS + bcrypt + Fail2Ban","#4ade80"),
            ("UFW OT:", "1880/443/22 DENY+LOG (enp0s8)","#f87171"),
        ],
        edge="#0284c7", fill="#0f172a", hdr_bg="#0369a1"
    )

    # VM2 Card
    draw_vm_card(
        ax, 0.3675, 0.215, 0.265, 0.495,
        "VM2: ics-plc-vm",
        "OpenPLC v3 + Zavod Simulyatoru (L0-L1)",
        [
            ("OS:",     "Ubuntu 24.04.5 LTS (BIOS)",   "#e2e8f0"),
            ("CPU:",    "1 vCPU | VRAM: 16 MB",        "#e2e8f0"),
            ("RAM:",    "2048 MB (istifadə ~548 MB)",  "#38bdf8"),
            ("Disk:",   "10 GB VMDK (faktiki 3.37 GB)","#38bdf8"),
            ("NIC 1:",  "enp0s3 NAT (10.0.2.15/24)",   "#cbd5e1"),
            ("MAC 1:",  "08:00:27:bb:20:01 (82540EM)", "#94a3b8"),
            ("NIC 2:",  "enp0s8 OT -> 10.10.50.20/24", "#4ade80"),
            ("MAC 2:",  "08:00:27:bb:20:02 (intnet)",  "#94a3b8"),
            ("Portlar:","502(Modbus), 8080(UI), 22",   "#fbbf24"),
            ("Servis:", "OpenPLC v3 + Physics + IDS",  "#e2e8f0"),
            ("UFW OK:", "YALNIZ 10.10.50.10 -> :502",  "#4ade80"),
            ("UFW OT:", "Digər 502/8080/22 DENY+LOG",  "#f87171"),
        ],
        edge="#10b981", fill="#0f172a", hdr_bg="#047857"
    )

    # VM3 Card
    draw_vm_card(
        ax, 0.705, 0.215, 0.265, 0.495,
        "VM3: ics-kali-vm",
        "Kibertəhlükəsizlik & Audit Stansiyası (L3)",
        [
            ("OS:",     "Kali Linux 2026.3 (BIOS)",    "#e2e8f0"),
            ("CPU:",    "2 vCPU | VRAM: 16 MB",        "#e2e8f0"),
            ("RAM:",    "2048 MB (istifadə ~327 MB)",  "#38bdf8"),
            ("Disk:",   "25 GB VDI (faktiki 3.43 GB)", "#38bdf8"),
            ("NIC 1:",  "eth0 NAT (10.0.2.15/24)",     "#cbd5e1"),
            ("MAC 1:",  "08:00:27:cc:30:01 (virtio)",  "#94a3b8"),
            ("NIC 2:",  "eth1 OT -> 10.10.50.30/24",   "#4ade80"),
            ("MAC 2:",  "08:00:27:cc:30:02 (PROMISC)", "#fbbf24"),
            ("Portlar:","22(SSH Mgmt) | OT Inbound: 0","#fbbf24"),
            ("Alətlər:","Nmap 7.991 + modbus-discover","#e2e8f0"),
            ("Analiz:", "Wireshark/TShark 4.6 + pcap", "#e2e8f0"),
            ("UFW:",    "Default Deny + SSH eth0 only","#4ade80"),
        ],
        edge="#f43f5e", fill="#0f172a", hdr_bg="#be123c"
    )

    # Host <-> VM Management NAT Arrows
    for cx in [0.1625, 0.50, 0.8375]:
        ax.annotate("", xy=(cx, 0.72), xytext=(cx, 0.768),
                    arrowprops=dict(arrowstyle="<->", color="#64748b", lw=1.8, ls="--"))
        ax.text(cx + 0.008, 0.744, "NAT (Adapter 1)", color="#94a3b8", fontsize=7.3, va="center")

    # Allowed SCADA <-> PLC Arrow
    ax.annotate("", xy=(0.358, 0.45), xytext=(0.305, 0.45),
                arrowprops=dict(arrowstyle="<->", color="#22c55e", lw=3.0))
    ax.text(0.3312, 0.525, "Modbus TCP\n:502\nİCAZƏLİ", color="#4ade80", fontsize=7.5,
            fontweight="bold", ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#052e16", edgecolor="#22c55e"))

    # Blocked Kali -> PLC Arrow
    ax.annotate("", xy=(0.642, 0.45), xytext=(0.695, 0.45),
                arrowprops=dict(arrowstyle="->", color="#ef4444", lw=2.8, ls=":"))
    ax.text(0.6688, 0.525, "502/8080/22\nBLOKLANDI\n+ IDS Alert", color="#fca5a5", fontsize=7.3,
            fontweight="bold", ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#450a0a", edgecolor="#ef4444"))

    # BOTTOM BOX: Isolated Internal Network Bus
    ax.add_patch(FancyBboxPatch(
        (0.03, 0.04), 0.94, 0.115,
        boxstyle="round,pad=0.01,rounding_size=0.014",
        linewidth=2.0, edgecolor="#22c55e", facecolor="#052e16", zorder=1
    ))
    ax.text(0.5, 0.122, "İZOLYASİYA OLUNMUŞ VIRTUALBOX INTERNAL NETWORK: ics-ot-net  (Subnet: 10.10.50.0/24 — İnternet Gateway YOXDUR)",
            color="#4ade80", fontsize=10.3, fontweight="bold", ha="center", va="center")
    ax.text(0.5, 0.075, "Adapter 2 (L2 Virtual Switch):  VM1 = 10.10.50.10   <--->   VM2 = 10.10.50.20   |   VM3 = 10.10.50.30 (Passiv SPAN + Audit — Bütün İcazəsiz Portlar Filtered)",
            color="#bbf7d0", fontsize=8.3, family="monospace", ha="center", va="center")

    # OT Bus vertical connectors
    for cx, col, lbl in [
        (0.1625, "#38bdf8", "10.10.50.10"),
        (0.50,   "#4ade80", "10.10.50.20"),
        (0.8375, "#fb7185", "10.10.50.30"),
    ]:
        ax.annotate("", xy=(cx, 0.163), xytext=(cx, 0.207),
                    arrowprops=dict(arrowstyle="<->", color=col, lw=2.4))
        ax.text(cx + 0.01, 0.185, lbl, color=col, fontsize=7.8, fontweight="bold", family="monospace", va="center")

    plt.tight_layout(pad=0.25)
    for out in OUT_FILES:
        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=170, facecolor=fig.get_facecolor())
        print(f"[OK] Saved: {out}")


if __name__ == "__main__":
    main()
