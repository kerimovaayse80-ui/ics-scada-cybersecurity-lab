#!/usr/bin/env python3
"""
Generates a polished Word (.docx) and PDF (.pdf) Student Project Explanation
& Teacher Presentation Guide for the ICS Simulation & Cybersecurity Project.
"""

import os
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

PROJECT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = PROJECT_DIR / "docs"
SHOT_DIR = PROJECT_DIR / "evidence" / "screenshots"

DOCX_PATH = DOCS_DIR / "ICS_Project_Guide_and_Teacher_Presentation.docx"
PDF_PATH = DOCS_DIR / "ICS_Project_Guide_and_Teacher_Presentation.pdf"

NAVY = RGBColor(15, 23, 42)
BLUE = RGBColor(2, 132, 199)
DARK_TEXT = RGBColor(30, 41, 59)
MUTED = RGBColor(100, 116, 139)
GREEN = RGBColor(21, 128, 61)


def set_cell_bg(cell, hex_color: str):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, color="CBD5E1"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def add_heading_styled(doc, text: str, level: int = 1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.bold = True
    run.font.name = "Calibri"
    if level == 1:
        run.font.size = Pt(16)
        run.font.color.rgb = NAVY
        pPr = p._p.get_or_add_pPr()
        pBdr = parse_xml(
            f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="3" w:color="0284C7"/></w:pBdr>'
        )
        pPr.append(pBdr)
    else:
        run.font.size = Pt(12.5)
        run.font.color.rgb = BLUE
    return p


def add_body(doc, text: str, bold_prefix: str = "", space_after: int = 5):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = "Calibri"
        rb.font.size = Pt(10.5)
        rb.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.5)
    r.font.color.rgb = DARK_TEXT
    return p


def add_bullet(doc, bold_prefix: str, text: str):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.12
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = "Calibri"
        rb.font.size = Pt(10.2)
        rb.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.2)
    r.font.color.rgb = DARK_TEXT
    return p


def add_callout(doc, title: str, lines: list[str], bg_hex="EFF6FF", border_hex="0284C7"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    trPr = tbl.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))
    cell = tbl.cell(0, 0)
    set_cell_bg(cell, bg_hex)
    set_cell_margins(cell, top=110, bottom=110, left=160, right=140)
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_hex}"/>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f"</w:tcBorders>"
    )
    tcPr.append(borders)
    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_after = Pt(4)
    rt = p0.add_run(title)
    rt.bold = True
    rt.font.name = "Calibri"
    rt.font.size = Pt(10.5)
    rt.font.color.rgb = NAVY
    for i, line in enumerate(lines):
        p = cell.add_paragraph()
        p.paragraph_format.space_after = Pt(2 if i < len(lines) - 1 else 0)
        p.paragraph_format.line_spacing = 1.12
        r = p.add_run(line)
        r.font.name = "Calibri"
        r.font.size = Pt(10)
        r.font.color.rgb = DARK_TEXT
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_styled_table(doc, headers: list[str], rows: list[list[str]], col_widths=None):
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)
    for j, h in enumerate(headers):
        cell = tbl.cell(0, j)
        set_cell_bg(cell, "0F172A")
        set_cell_margins(cell, top=90, bottom=90, left=100, right=100)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Calibri"
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(255, 255, 255)
    for i, row_data in enumerate(rows):
        bg = "F8FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row_data):
            cell = tbl.cell(i + 1, j)
            set_cell_bg(cell, bg)
            set_cell_margins(cell, top=70, bottom=70, left=100, right=100)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            r = p.add_run(val)
            r.font.name = "Calibri"
            r.font.size = Pt(9.2)
            r.font.color.rgb = DARK_TEXT
            if j == 0:
                r.bold = True
                r.font.color.rgb = NAVY
    if col_widths:
        for row in tbl.rows:
            for idx, w in enumerate(col_widths):
                row.cells[idx].width = Inches(w)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)
    return tbl


def add_figure(doc, img_path: Path, caption: str, width_in: float = 6.3):
    if not img_path.exists():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    run.add_picture(str(img_path), width=Inches(width_in))
    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_after = Pt(8)
    rc = pc.add_run(caption)
    rc.italic = True
    rc.font.name = "Calibri"
    rc.font.size = Pt(9)
    rc.font.color.rgb = MUTED


def build_docx():
    doc = docx.Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.7)
        sec.bottom_margin = Inches(0.7)
        sec.left_margin = Inches(0.75)
        sec.right_margin = Inches(0.75)

    # =========================================================================
    # COVER BANNER
    # =========================================================================
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bcell = banner.cell(0, 0)
    set_cell_bg(bcell, "0F172A")
    set_cell_margins(bcell, top=260, bottom=260, left=220, right=220)
    bp1 = bcell.paragraphs[0]
    bp1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    bp1.paragraph_format.space_after = Pt(6)
    r1 = bp1.add_run("INDUSTRIAL CONTROL SYSTEMS (ICS)\nSIMULATION & CYBERSECURITY PROJECT")
    r1.bold = True
    r1.font.name = "Calibri"
    r1.font.size = Pt(21)
    r1.font.color.rgb = RGBColor(56, 189, 248)

    bp2 = bcell.add_paragraph()
    bp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    bp2.paragraph_format.space_after = Pt(0)
    r2 = bp2.add_run("Complete Project Explanation, Technology Rationale, Final Results & Teacher Presentation Guide")
    r2.font.name = "Calibri"
    r2.font.size = Pt(11.5)
    r2.font.color.rgb = RGBColor(226, 232, 240)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(6)

    add_styled_table(
        doc,
        ["Project Parameter", "Implemented Specification"],
        [
            ["Hypervisor & Topology", "Oracle VirtualBox 7.2 — Exactly 3 Virtual Machines on Isolated OT Network (ics-ot-net: 10.10.50.0/24)"],
            ["VM1 — SCADA Server", "ics-scada-vm (Ubuntu 24.04.5 LTS, 10.10.50.10) — Node-RED v4.1.18, Dashboard, Nginx TLS HTTPS, UFW, Fail2Ban"],
            ["VM2 — PLC & Factory", "ics-plc-vm (Ubuntu 24.04.5 LTS, 10.10.50.20) — OpenPLC Runtime v3 (Modbus TCP :502), Physics Plant, IDS Monitor"],
            ["VM3 — Cybersecurity", "ics-kali-vm (Kali GNU/Linux 2026.3, 10.10.50.30) — Nmap 7.991, Wireshark/TShark 4.6.10, tcpdump, pymodbus"],
            ["Verification Result", "11 / 11 Automated End-to-End Tests PASSED (100%) — Live & Verified on December 15, 2026"],
            ["Project Folder", r"C:\Users\Ayshe\Desktop\Cloud_Task_Manager_Project\ICS_Cybersecurity_Project"],
        ],
        col_widths=[1.9, 5.1],
    )

    # =========================================================================
    # SECTION 1: WHAT IS THIS PROJECT?
    # =========================================================================
    add_heading_styled(doc, "1. What Is This Project? (Simple Explanation)", level=1)
    add_body(
        doc,
        "In the real world, factories, power grids, oil refineries, and water treatment plants are controlled by "
        "Industrial Control Systems (ICS). These systems consist of two main layers: field controllers called PLCs "
        "(Programmable Logic Controllers) that directly read sensors and switch motors or fans on and off, and a central "
        "control room called SCADA (Supervisory Control and Data Acquisition) where human operators monitor live gauges "
        "and control factory machinery.",
    )
    add_body(
        doc,
        "In this project, we built a complete, working miniature smart factory and cybersecurity laboratory right on this "
        "computer using Oracle VirtualBox and exactly three isolated virtual machines. Instead of just drawing diagrams or "
        "writing theory, all three machines actually run live, talk to each other using the real industrial Modbus TCP "
        "protocol, simulate realistic thermal and pressure physics, and undergo real before-and-after cybersecurity testing.",
    )
    add_figure(
        doc,
        DOCS_DIR / "ics_architecture_diagram.png",
        "Figure 1: Complete 3-VM ICS Simulation & Zero-Trust Cybersecurity Architecture (Purdue Model Levels 1–3).",
        width_in=6.5,
    )

    # =========================================================================
    # SECTION 2: WHAT WE USED AND WHY
    # =========================================================================
    add_heading_styled(doc, "2. What Tools & Technologies We Used — and WHY", level=1)
    add_body(
        doc,
        "Every software component in this lab was chosen to mirror real industrial engineering and OT (Operational Technology) "
        "cybersecurity standards:",
    )
    add_styled_table(
        doc,
        ["Component / Tool", "Where It Runs", "Why We Used It"],
        [
            ["Oracle VirtualBox + Internal Network (ics-ot-net)", "Windows 11 Host", "Isolates all three VMs on a private virtual Ethernet switch (10.10.50.0/24) with no external routing — mimicking an air-gapped factory OT LAN."],
            ["Ubuntu 24.04.5 LTS Server", "VM1 & VM2", "Stable, lightweight Linux server OS ideal for running SCADA web services, compiling OpenPLC v3, and enforcing UFW/Fail2Ban security."],
            ["OpenPLC Runtime v3 + IEC 61131-3 ST (factory_control.st)", "VM2 (10.10.50.20)", "A real open-source PLC runtime supporting standard industrial Structured Text (ST) programming and native Modbus TCP on port 502."],
            ["Factory Physics Simulator (factory_physics.py)", "VM2 (10.10.50.20)", "Continuously simulates realistic heat generation, vessel pressure buildup, motor RPM, and forced-air cooling so sensors respond live to PLC actions."],
            ["Node-RED v4.1 + Dashboard + Modbus Nodes", "VM1 (10.10.50.10)", "Industry-popular IIoT/SCADA platform that polls VM2 over Modbus TCP every 1 second and renders live gauges, trend charts, controls, and alarms."],
            ["Kali Linux 2026.3 + Nmap + Wireshark / TShark", "VM3 (10.10.50.30)", "Industry-standard security auditing OS used to discover exposed industrial services (modbus-discover), capture live Modbus packets (.pcap), and verify firewalls."],
            ["UFW Firewall + Nginx TLS + bcrypt Auth + Fail2Ban + ICS IDS", "VM1, VM2, VM3", "Implements Defense-in-Depth (IEC 62443 / NIST 800-82): blocks unauthorized OT access to Modbus :502, encrypts & authenticates SCADA, and logs intrusion probes."],
        ],
        col_widths=[1.75, 1.35, 3.9],
    )

    # =========================================================================
    # SECTION 3: HOW THE SIMULATED FACTORY WORKS
    # =========================================================================
    add_heading_styled(doc, "3. How the Simulated Factory & PLC Safety Logic Work", level=1)
    add_body(
        doc,
        "Our simulated factory represents an industrial reactor/motor assembly controlled by OpenPLC (running factory_control.st "
        "every 50 milliseconds). When the operator turns ON the Drive Motor from the SCADA dashboard, RPM ramps up to ~2400 RPM, "
        "heat builds up inside the reactor, and vessel pressure rises proportionally:",
    )
    add_bullet(doc, "Auto-Cooling Control: ", "When Temperature reaches the setpoint (default 65.0 °C), the PLC automatically turns ON the Cooling Fan at 70% speed and cools until 60.0 °C (hysteresis prevents rapid on/off chatter).")
    add_bullet(doc, "Manual Cooling Override: ", "The operator can manually force the Cooling Fan ON at 85% speed from the SCADA dashboard.")
    add_bullet(doc, "Warning Alarms (State 2): ", "High Temperature Alarm triggers at >= 80.0 °C; High Pressure Alarm triggers at >= 220.0 kPa (adjustable via slider).")
    add_bullet(doc, "Critical Emergency Safety Interlock (State 3): ", "If the operator presses E-STOP, OR Temperature reaches >= 95.0 °C, OR Pressure reaches >= 260.0 kPa, the PLC immediately halts the Drive Motor, forces the Cooling Fan to 100%, and latches ALARM_EMERGENCY. The motor cannot restart until conditions are safe and the operator presses RELEASE and RESET.")

    add_styled_table(
        doc,
        ["Modbus Type", "Address", "PLC Tag", "Function in Simulated Factory"],
        [
            ["Coil (FC01/05)", "0–1 (%QX0.0–0.1)", "MOTOR_CMD / MOTOR_RUNNING", "Operator Start/Stop command & interlocked motor running output"],
            ["Coil (FC01/05)", "2–3 (%QX0.2–0.3)", "FAN_MANUAL_CMD / COOLING_FAN_ON", "Manual fan override & active cooling fan state"],
            ["Coil (FC01/05)", "4, 8 (%QX0.4, 1.0)", "ESTOP_CMD / ALARM_RESET_CMD", "Emergency Stop trigger & safe alarm reset command"],
            ["Coil (FC01)", "5–7 (%QX0.5–0.7)", "ALARM_HIGH_TEMP / PRES / EMERG", "Warning alarms & latched master safety interlock trip"],
            ["Holding Reg (FC03)", "HR0–HR2 (%QW0–2)", "TEMP / PRESS / MOTOR_RPM", "Live reactor temp (x10 °C), vessel pressure (x10 kPa), motor RPM"],
            ["Holding Reg (FC03/06)", "HR3–HR7 (%QW3–7)", "STATE / SETPOINTS / FAN% / HB", "Operating state (0–3), temp/pressure setpoints, fan %, PLC heartbeat"],
        ],
        col_widths=[1.35, 1.35, 1.9, 2.4],
    )

    add_figure(
        doc,
        SHOT_DIR / "02_nodered_flows.png",
        "Figure 2: Node-RED SCADA Flow Architecture on VM1 (Modbus TCP Read/Write nodes active every 1 second).",
        width_in=6.1,
    )

    # =========================================================================
    # SECTION 4: WHAT IT GAVE US IN THE END (FINAL RESULTS)
    # =========================================================================
    add_heading_styled(doc, "4. What This Project Gave Us in the End (Final Results)", level=1)
    add_body(
        doc,
        "At the end of the build, we achieved both a fully functional live factory control system AND measurable, "
        "scientifically verified cybersecurity improvement proven through Before vs. After testing from Kali Linux (VM3):",
    )
    add_styled_table(
        doc,
        ["Security / Functional Check", "BEFORE Hardening (Baseline)", "AFTER Hardening (Final Result)"],
        [
            ["Kali Access to PLC Modbus (:502)", "EXPOSED (open) — Kali read live temp (65.0 °C) & RPM (2409) without password", "BLOCKED (filtered) — UFW allows ONLY VM1 (10.10.50.10) to reach port 502"],
            ["Kali Access to OpenPLC Admin (:8080)", "EXPOSED (open, HTTP 200) on OT LAN", "BLOCKED (filtered) on OT LAN — restricted to host management NIC only"],
            ["Kali Access to SCADA UI (:1880 / :443)", "EXPOSED (open, HTTP 200) — unauthenticated control over cleartext HTTP", "BLOCKED on OT LAN + Encrypted HTTPS TLS (:443) + bcrypt Login (HTTP 401 without password)"],
            ["SSH on OT Network (:22)", "EXPOSED (open) on both VM1 and VM2", "BLOCKED (filtered) on OT LAN + Key-Only Auth + Fail2Ban brute-force protection"],
            ["Legitimate SCADA <-> PLC Polling", "Working (36 Modbus/TCP frames in 10s)", "100% Uninterrupted (44 Modbus/TCP frames captured in 12s while Kali was blocked)"],
            ["Intrusion Detection (VM2 IDS)", "None — probes went unnoticed", "Active (ics-ids-monitor) — Logged 66 HIGH-severity FW_INTRUSION_BLOCK JSONL alerts"],
            ["Automated End-to-End Verification", "Not yet hardened", "11 / 11 Tests PASSED (100%) via scripts/verify_all.py"],
        ],
        col_widths=[1.85, 2.45, 2.7],
    )

    add_figure(
        doc,
        SHOT_DIR / "04_scada_dashboard_hardened_https.png",
        "Figure 3: Final Hardened HTTPS SCADA Dashboard showing live thermal/pressure curves, E-Stop test recovery, and audit events.",
        width_in=6.3,
    )

    # =========================================================================
    # SECTION 5: STEP-BY-STEP GUIDE — WHAT TO SHOW & SAY TO THE TEACHER
    # =========================================================================
    doc.add_page_break()
    add_heading_styled(doc, "5. What to Show the Teacher & Exact Spoken Script (5-Minute Demo)", level=1)
    add_body(
        doc,
        "Follow these 6 simple steps in order during your presentation. Read or paraphrase the blue 'What to Say' boxes "
        "so you sound clear, confident, and deeply knowledgeable:",
    )

    # Login cheat box
    add_callout(
        doc,
        "QUICK LOGIN CHEAT SHEET (KEEP HANDY DURING DEMO)",
        [
            "• Secured SCADA Dashboard (HTTPS):  https://127.0.0.1:8443/ui/   (or http://127.0.0.1:1880/ui/)",
            "  Username:  scadaadmin     |     Password:  Scada!2026#Control",
            "• OpenPLC Web Interface (VM2):      http://127.0.0.1:8080/",
            "  Username:  openplc        |     Password:  openplc",
            "• Note on Chrome HTTPS Warning: Click 'Advanced' -> 'Proceed to 127.0.0.1' (or type 'thisisunsafe').",
            "• Live Automated Verification Command (PowerShell inside ICS_Cybersecurity_Project):  python .\\scripts\\verify_all.py",
        ],
        bg_hex="F0FDF4",
        border_hex="16A34A",
    )

    steps = [
        (
            "Step 1 — Show Oracle VirtualBox Manager (3 Isolated VMs)",
            "Open Oracle VirtualBox Manager and point to the 3 running VMs: ics-scada-vm, ics-plc-vm, and ics-kali-vm. "
            "Optionally open Settings -> Network -> Adapter 2 on any VM to show 'Internal Network: ics-ot-net'.",
            "\"Here is our VirtualBox infrastructure with exactly three virtual machines connected on an isolated OT internal "
            "network called ics-ot-net using subnet 10.10.50.0/24. VM1 is our Ubuntu SCADA server at .10, VM2 is our Ubuntu "
            "OpenPLC simulator at .20, and VM3 is our Kali Linux cybersecurity workstation at .30. Because Adapter 2 is an "
            "isolated VirtualBox Internal Network, OT traffic cannot leak to the outside internet.\""
        ),
        (
            "Step 2 — Show the Live Secured SCADA Dashboard & Controls",
            "Open https://127.0.0.1:8443/ui/ in Chrome. Click Advanced -> Proceed, then log in as scadaadmin / Scada!2026#Control. "
            "Point to the live Reactor Temperature gauge, Vessel Pressure gauge, Drive Motor RPM, real-time Trend Chart, and Scan Heartbeat.",
            "\"Notice two security controls right away: first, SCADA is encrypted over HTTPS TLS via an Nginx reverse proxy "
            "(Chrome warns only because it is a self-signed lab certificate, not a public website), and second, it enforces "
            "bcrypt credential authentication so unauthenticated users get HTTP 401. Inside the dashboard, Node-RED polls "
            "OpenPLC on VM2 over Modbus TCP port 502 every second. You can see the live temperature, pressure, RPM, and "
            "incrementing PLC scan heartbeat.\""
        ),
        (
            "Step 3 — Live Interactive Factory & Safety Interlock Demo",
            "1) Toggle 'Cooling Fan Manual Override' ON (fan speed jumps to 85%). 2) Click the red 'E-STOP' button -> watch "
            "state turn red 'EMERGENCY TRIP', motor drop to 0 RPM, fan force to 100%, and a CRIT alert appear in the Audit Log. "
            "3) Click 'RELEASE', then 'RESET', then turn 'Drive Motor Power' back ON to show safe recovery.",
            "\"Now I will demonstrate real bidirectional control and safety interlocks. When I press E-STOP, Node-RED writes "
            "Modbus Coil 4 to VM2. Our IEC 61131-3 Structured Text program inside OpenPLC immediately trips the safety interlock, "
            "kills the motor, forces the cooling fan to 100%, and prevents restart until conditions are safe and an operator "
            "explicitly releases E-Stop and resets the alarm.\""
        ),
        (
            "Step 4 — Show OpenPLC Runtime v3 on VM2",
            "Open http://127.0.0.1:8080/ (login: openplc / openplc). Click 'Programs' to show 'Factory Thermal & Pressure Control' "
            "(factory_control.st) and 'Monitoring' to show live changing coils and registers.",
            "\"This is the real OpenPLC Runtime v3 running on VM2. It compiled our IEC 61131-3 Structured Text code into native "
            "Linux C code, runs on a 50-millisecond PLC scan cycle, and exposes Modbus TCP on port 502. Alongside it, our Python "
            "Factory Physics Simulator daemon continuously updates temperature, pressure, and RPM based on the PLC outputs.\""
        ),
        (
            "Step 5 — Show Cybersecurity Evidence (Before vs. After Hardening)",
            "Open ICS_Cybersecurity_Project\\docs\\SECURITY_ASSESSMENT.md (or evidence\\scans\\nmap_baseline.txt vs nmap_hardened.txt, "
            "evidence\\pcap\\ics_ot_baseline.pcap, and evidence\\scans\\vm2_ics_ids_alerts.jsonl).",
            "\"From our Kali Linux workstation (VM3), we ran a full baseline audit before hardening. Nmap found ports 502, 8080, "
            "1880, and 22 wide open, Kali could read PLC registers without any password, and Wireshark/tshark captured cleartext "
            "Modbus frames. Then we hardened all three VMs using Zero-Trust UFW allowlists—allowing ONLY VM1 (10.10.50.10) to "
            "talk to VM2 port 502—plus HTTPS TLS, bcrypt authentication, SSH key-only auth, Fail2Ban, and a custom IDS monitor. "
            "After hardening, every port scanned from Kali shows 'filtered', every blocked probe triggers a HIGH-severity JSONL "
            "alert on VM2, and legitimate SCADA-to-PLC polling continues with zero interruption.\""
        ),
        (
            "Step 6 — Run the Live 11-Test Automated Verification Suite",
            "Open PowerShell in C:\\Users\\Ayshe\\Desktop\\Cloud_Task_Manager_Project\\ICS_Cybersecurity_Project and run:\n"
            "python .\\scripts\\verify_all.py",
            "\"Finally, to prove everything is verified end-to-end live right now, I will run our automated verification suite. "
            "It tests all 3 VMs, OT IP isolation, all services, HTTPS 401/200 auth, live Modbus heartbeat, motor physics, fan "
            "override, E-Stop safety interlock, recovery, Kali firewall blocking, and IDS alerts—passing 11 out of 11 tests.\""
        ),
    ]

    for title, action, script in steps:
        add_heading_styled(doc, title, level=2)
        add_body(doc, action, bold_prefix="Action to Perform: ", space_after=3)
        add_callout(doc, "What to Say to the Teacher:", [script], bg_hex="EFF6FF", border_hex="0284C7")

    # =========================================================================
    # SECTION 6: LIKELY TEACHER QUESTIONS & BEST ANSWERS
    # =========================================================================
    doc.add_page_break()
    add_heading_styled(doc, "6. Likely Teacher Questions & Ready-to-Use Answers (Q&A)", level=1)
    qas = [
        (
            "Q1: Why is Modbus TCP insecure by default?",
            "Modbus TCP was designed in 1979/1999 for speed and simplicity inside closed factories. It has zero built-in "
            "authentication, zero encryption, and zero integrity checks—meaning any host that can reach TCP port 502 can read "
            "sensors or write dangerous commands to actuators unless protected by network segmentation and firewalls."
        ),
        (
            "Q2: How did you block Kali Linux without breaking communication between SCADA and OpenPLC?",
            "We implemented a source-IP Zero-Trust allowlist in UFW on VM2's OT interface (enp0s8): only 10.10.50.10 (VM1 SCADA) "
            "is permitted to connect to port 502/tcp. All other sources on the OT network—including Kali at 10.10.50.30—hit our "
            "explicit 'deny log' rule, dropping the packets and logging them to our IDS."
        ),
        (
            "Q3: Why did Chrome show 'Your connection is not private' on port 8443?",
            "Because we generated a local self-signed X.509 RSA-2048 TLS certificate on VM1 for our isolated lab IP (127.0.0.1 / "
            "10.10.50.10). Browsers only auto-trust certificates signed by public internet Certificate Authorities, so the warning "
            "actually proves TLS encryption is active—and in a real enterprise plant, an internal Private CA certificate is "
            "installed on operator workstations to remove the warning."
        ),
        (
            "Q4: How do you prove the PLC is really running industrial logic and not fake random numbers?",
            "We compiled genuine IEC 61131-3 Structured Text code (factory_control.st) inside OpenPLC Runtime v3. You can see "
            "the live compiled program inside OpenPLC Web UI (:8080), inspect the 50 ms scan heartbeat incrementing on the SCADA "
            "dashboard, and trigger E-STOP to watch the PLC's own safety interlock immediately kill the motor and force 100% cooling."
        ),
        (
            "Q5: Since Modbus TCP is still cleartext between VM1 and VM2, how would you secure it in a real factory?",
            "In our Security Assessment report, we explicitly documented that residual risk: a passive tap on the L2 switch "
            "could still see cleartext Modbus frames (as shown in ics_ot_hardened.pcap). In production OT environments, this is "
            "mitigated using Modbus/TCP Security (TLS on port 802) or an IPsec/WireGuard VPN tunnel between SCADA and PLC, plus "
            "managed-switch port security (802.1X / MAC locking / dedicated VLANs)."
        ),
        (
            "Q6: Where are all the project files, scripts, packet captures, and reports saved?",
            "Everything is stored cleanly inside C:\\Users\\Ayshe\\Desktop\\Cloud_Task_Manager_Project\\ICS_Cybersecurity_Project "
            "in organized folders: plc/, scada/, security/, scripts/, configs/, evidence/ (screenshots, .pcap, Nmap scans, IDS "
            "logs), and docs/ (full Markdown reports, architecture diagram, and this Word/PDF guide)."
        ),
    ]
    for q, a in qas:
        add_body(doc, "", bold_prefix=q, space_after=1)
        add_body(doc, a, space_after=6)

    # Save DOCX
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    doc.save(str(DOCX_PATH))
    print(f"[OK] Saved Word document: {DOCX_PATH} ({DOCX_PATH.stat().st_size} bytes)")


def convert_to_pdf():
    import win32com.client
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        doc = word.Documents.Open(str(DOCX_PATH), ReadOnly=True)
        # 17 = wdFormatPDF
        doc.SaveAs(str(PDF_PATH), FileFormat=17)
        doc.Close(False)
        print(f"[OK] Exported PDF document: {PDF_PATH} ({PDF_PATH.stat().st_size} bytes)")
    finally:
        word.Quit()


if __name__ == "__main__":
    build_docx()
    convert_to_pdf()
