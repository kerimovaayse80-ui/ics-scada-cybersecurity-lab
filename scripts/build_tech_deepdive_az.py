#!/usr/bin/env python3
"""
Generates a comprehensive Azerbaijani Technical Deep-Dive Guide (.docx + .pdf)
explaining every technology, protocol, tool, and cybersecurity mechanism used
in the ICS Simulation & Cybersecurity Project (What it is, Why we used it,
and How it works technically in our lab).
"""

from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

PROJECT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = PROJECT_DIR / "docs"
DOCX_PATH = DOCS_DIR / "ICS_Texniki_Bilikler_ve_Izah_AZ.docx"
PDF_PATH = DOCS_DIR / "ICS_Texniki_Bilikler_ve_Izah_AZ.pdf"

NAVY = RGBColor(15, 23, 42)
BLUE = RGBColor(2, 132, 199)
DARK = RGBColor(30, 41, 59)
MUTED = RGBColor(100, 116, 139)


def set_cell_bg(cell, hex_color: str):
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def set_cell_margins(cell, top=75, bottom=75, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, color="CBD5E1"):
    table._tbl.tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f"</w:tblBorders>"
    ))


def add_h(doc, text: str, level: int = 1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(13 if level == 1 else 9)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Calibri"
    if level == 1:
        r.font.size = Pt(15)
        r.font.color.rgb = NAVY
        p._p.get_or_add_pPr().append(parse_xml(
            f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="3" w:color="0284C7"/></w:pBdr>'
        ))
    else:
        r.font.size = Pt(11.8)
        r.font.color.rgb = BLUE
    return p


def add_p(doc, text: str, bold_prefix: str = "", space_after: int = 4):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = "Calibri"
        rb.font.size = Pt(10.2)
        rb.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.2)
    r.font.color.rgb = DARK
    return p


def add_card(doc, title: str, what: str, why: str, how: str):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    cell = tbl.cell(0, 0)
    set_cell_bg(cell, "F8FAFC")
    set_cell_margins(cell, top=95, bottom=95, left=140, right=130)
    cell._tc.get_or_add_tcPr().append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="0284C7"/>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f"</w:tcBorders>"
    ))

    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_after = Pt(4)
    rt = p0.add_run(title)
    rt.bold = True
    rt.font.name = "Calibri"
    rt.font.size = Pt(11)
    rt.font.color.rgb = NAVY

    for lbl, txt in [("Nədir? ", what), ("Niyə istifadə etdik? ", why), ("Layihəmizdə texniki tətbiqi: ", how)]:
        p = cell.add_paragraph()
        p.paragraph_format.space_after = Pt(2.5)
        p.paragraph_format.line_spacing = 1.12
        rl = p.add_run(lbl)
        rl.bold = True
        rl.font.name = "Calibri"
        rl.font.size = Pt(9.8)
        rl.font.color.rgb = BLUE
        rv = p.add_run(txt)
        rv.font.name = "Calibri"
        rv.font.size = Pt(9.8)
        rv.font.color.rgb = DARK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(3)


def add_table(doc, headers, rows, widths=None):
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)
    for j, h in enumerate(headers):
        c = tbl.cell(0, j)
        set_cell_bg(c, "0F172A")
        set_cell_margins(c, top=80, bottom=80, left=95, right=95)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Calibri"
        r.font.size = Pt(9.3)
        r.font.color.rgb = RGBColor(255, 255, 255)
    for i, rdata in enumerate(rows):
        bg = "F8FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(rdata):
            c = tbl.cell(i + 1, j)
            set_cell_bg(c, bg)
            set_cell_margins(c, top=65, bottom=65, left=95, right=95)
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            r = p.add_run(val)
            r.font.name = "Calibri"
            r.font.size = Pt(9.1)
            r.font.color.rgb = NAVY if j == 0 else DARK
            if j == 0:
                r.bold = True
    if widths:
        for row in tbl.rows:
            for idx, w in enumerate(widths):
                row.cells[idx].width = Inches(w)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def build_docx():
    doc = docx.Document()
    for s in doc.sections:
        s.top_margin = Inches(0.65)
        s.bottom_margin = Inches(0.65)
        s.left_margin = Inches(0.7)
        s.right_margin = Inches(0.7)

    # Banner
    b = doc.add_table(rows=1, cols=1)
    b.alignment = WD_TABLE_ALIGNMENT.CENTER
    bc = b.cell(0, 0)
    set_cell_bg(bc, "0F172A")
    set_cell_margins(bc, top=220, bottom=220, left=200, right=200)
    p1 = bc.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.space_after = Pt(5)
    r1 = p1.add_run("ICS SİMULYASİYA VƏ KİBERTƏHLÜKƏSİZLİK LAYİHƏSİ\nƏTRAFLI TEXNİKİ BİLİKLƏR VƏ İZAHAT BƏLƏDÇİSİ")
    r1.bold = True
    r1.font.name = "Calibri"
    r1.font.size = Pt(18)
    r1.font.color.rgb = RGBColor(56, 189, 248)

    p2 = bc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_after = Pt(0)
    r2 = p2.add_run("İstifadə etdiyimiz bütün texnologiyalar, protokollar və kibertəhlükəsizlik mexanizmləri: Nədir, Niyə seçdik və Necə işləyir?")
    r2.font.name = "Calibri"
    r2.font.size = Pt(10.8)
    r2.font.color.rgb = RGBColor(226, 232, 240)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)

    # =========================================================================
    # 1. PURDUE MODELİ VƏ ICS / OT ARXİTEKTURASI
    # =========================================================================
    add_h(doc, "1. Sənaye İdarəetmə Sistemləri (ICS / OT) və Purdue Modeli", 1)
    add_p(
        doc,
        "Sənaye İdarəetmə Sistemləri (ICS — Industrial Control Systems) zavodlar, elektrik stansiyaları, neft-qaz kəmərləri "
        "və su təmizləmə qurğularında fiziki avadanlıqları idarə edən kompüter şəbəkələridir. Adi ofis şəbəkələrindən (IT) "
        "fərqli olaraq, əməliyyat texnologiyalarında (OT — Operational Technology) əsas prioritet təkcə məlumatın məxfiliyi "
        "deyil, həm də fiziki təhlükəsizlik (Safety) və fasiləsiz işləmədir (Availability). Beynəlxalq IEC 62443 və NIST SP 800-82 "
        "standartları sənaye şəbəkələrini Purdue Modeli üzrə səviyyələrə bölür:",
    )
    add_table(
        doc,
        ["Purdue Səviyyəsi", "Real Zavodda Rolu", "Bizim Layihədə Qarşılığı"],
        [
            ["Level 0 (Fiziki Proses)", "Temperatur, təzyiq sensorları, elektrik mühərriki, soyuducu fan", "factory_physics.py — real vaxtda istilik, təzyiq (kPa) və mühərrik RPM dinamikasını hesablayan fizika mühərriki (VM2)"],
            ["Level 1 (Əsas İdarəetmə / PLC)", "Sensorları oxuyan və aktüatorlara əmr verən PLC cihazı", "OpenPLC Runtime v3 (VM2 — 10.10.50.20) və factory_control.st IEC 61131-3 proqramı (50 ms skan dövrü)"],
            ["Level 2 (SCADA / HMI)", "Operatorun zavodu izlədiyi və idarə etdiyi mərkəzi ekran", "Node-RED SCADA Dashboard (VM1 — 10.10.50.10) — canlı qrafiklər, açarlar, E-STOP və xəbərdarlıq jurnalı"],
            ["Level 3 (Təhlükəsizlik və Monitorinq)", "OT şəbəkə auditi, trafik analizi və hücum aşkarlama (IDS)", "Kali Linux 2026.3 (VM3 — 10.10.50.30, Nmap/Wireshark) + VM2-də işləyən ics-ids-monitor xidməti"],
        ],
        widths=[1.45, 2.3, 3.35],
    )

    # =========================================================================
    # 2. VİRTUALİZASİYA VƏ ŞƏBƏKƏ TEXNOLOGİYALARI
    # =========================================================================
    add_h(doc, "2. Virtualizasiya, Şəbəkə İzolyasiyası və Avtomatlaşdırma", 1)

    add_card(
        doc,
        "2.1 Oracle VirtualBox 7.2 (Type-2 Hypervisor)",
        "Bir fiziki kompüterin daxilində eyni anda bir neçə tam müstəqil əməliyyat sistemini (Virtual Maşın — VM) işlətməyə imkan verən virtualizasiya platformasıdır.",
        "Real PLC aparatları (Siemens, Allen-Bradley) minlərlə dollar dəyərindədir. VirtualBox bizə tək noutbukda tam 3 ayrı sənaye serverini (SCADA, PLC, Kali) real IP və şəbəkə kartları ilə qurmağa imkan verdi.",
        "VBoxManage CLI vasitəsilə provision_ics_vms.ps1 skripti ilə 3 VM (ics-scada-vm, ics-plc-vm, ics-kali-vm) yaradıldı. Ubuntu 24.04 VM-ləri Windows 11 WHPX/NEM sabitliyi üçün 1 vCPU + 2048 MB RAM, Kali VM isə 2 vCPU + 2048 MB RAM ilə konfiqurasiya edildi.",
    )

    add_card(
        doc,
        "2.2 VirtualBox Internal Network (ics-ot-net) vs. NAT Adapter",
        "Internal Network (intnet) yalnız virtual maşınlar arasında işləyən, host kompüterdən və xarici internetdən tam təcrid olunmuş Layer-2 virtual switch-dir. NAT isə internetə çıxış və hostdan port-forwarding üçün istifadə olunur.",
        "Əgər Bridged rejimindən istifadə etsəydik, PLC-nin qorunmasız Modbus 502 portu ev/universitet Wi-Fi şəbəkəsinə açılardı. Internal Network real zavoddakı izolyasiya olunmuş OT şəbəkəsini (10.10.50.0/24) yaradır.",
        "Hər VM-də 2 şəbəkə kartı var: Adapter 1 (NAT — yalnız 127.0.0.1 localhost üzərindən SSH 2211/2212/2213 və HTTPS 8443/8080 idarəetməsi üçün) və Adapter 2 (Internal Network 'ics-ot-net' — statik 10.10.50.10, .20, .30 IP-ləri). VM3-də əlavə olaraq Promiscuous Mode (allow-all) aktivləşdirilib ki, Wireshark OT trafikini passiv izləyə bilsin.",
    )

    add_card(
        doc,
        "2.3 Cloud-Init & NoCloud Seed ISO (make_seed_iso.py)",
        "Linux bulud (cloud) imiclərini ilk açılışda avtomatik konfiqurasiya edən (istifadəçi, SSH açarı, hostname, statik IP) sənaye standartı avtomatlaşdırma alətidir.",
        "Əl ilə ISO quraşdırmaq saatlarla vaxt aparır və səhv ehtimalı yaradır. Cloud-Init + Ubuntu Cloud OVA və Kali GenericCloud imici ilə 3 VM-i bir neçə dəqiqədə, az disk yeri tutaraq (C: diskində 14.8 GB boş yer qalmaqla) hazır etdik.",
        "make_seed_iso.py skripti hər VM üçün user-data, meta-data və network-config fayllarından ISO-9660 'cidata' diski yaradır. Kali 2026.3 imici isə Python axını ilə birbaşa dinamik VDI-yə çevrilərək (cəmi 1.18 GB disk istifadəsi) quraşdırılıb.",
    )

    # =========================================================================
    # 3. SƏNAYE İDARƏETMƏ PROQRAMLARI VƏ PROTOKOLLARI
    # =========================================================================
    add_h(doc, "3. PLC, Modbus TCP, Fizika Simulyatoru və SCADA Texnologiyaları", 1)

    add_card(
        doc,
        "3.1 OpenPLC Runtime v3, matiec (iec2c) və IEC 61131-3 Structured Text",
        "OpenPLC — real sənaye PLC-lərinin iş prinsipini tam dəstəkləyən açıq mənbəli (open-source) PLC platformasıdır. IEC 61131-3 beynəlxalq PLC proqramlaşdırma standartıdır; Structured Text (ST) onun Pascal-a bənzər mətn əsaslı dilidir.",
        "Sadəcə Python ilə saxta server yazmaq əvəzinə, real sənaye mühəndislərinin istifadə etdiyi OpenPLC Runtime və IEC 61131-3 ST dilini seçdik ki, PLC məntiqi (50 ms scan cycle, safety interlocks) tam real olsun.",
        "VM2-də OpenPLC v3 mənbə koddan kompilyasiya olundu. Yazdığımız factory_control.st faylı matiec (iec2c) kompilyatoru ilə C koduna çevrilərək openplc binarına bağlandı. 50 ms intervalla çalışır, %QX0.0–%QX1.0 (Coils) və %QW0–%QW7 (Holding Registers) ünvanlarını idarə edir.",
    )

    add_card(
        doc,
        "3.2 Modbus TCP Protokolu (TCP Port 502)",
        "1979-cu ildə Modicon tərəfindən yaradılan və TCP/IP üzərindən (port 502) işləyən dünyanın ən geniş yayılmış sənaye kommunikasiya protokoludur. Client/Server (Master/Slave) modeli ilə işləyir.",
        "Həm real zavodların böyük əksəriyyətində istifadə olunduğuna görə, həm də standart halda şifrələmə və autentifikasiya olmadığı üçün ICS kibertəhlükəsizlik risklərini göstərmək üçün ideal protokoldur.",
        "Layihəmizdə 4 əsas Modbus Funksiya Kodu (Function Code) istifadə edilir: FC01 (Read Coils — avadanlıq/alarm bitlərini oxumaq), FC03 (Read Holding Registers — temperatur, təzyiq, RPM oxumaq), FC05 (Write Single Coil — Mühərrik, Fan, E-STOP əmrləri), FC06 (Write Single Register — Temperatur və Təzyiq limitlərini dəyişmək). Bütün bunlar 7 baytlıq MBAP başlığı + PDU strukturunda göndərilir.",
    )

    add_card(
        doc,
        "3.3 Factory Physics Simulator (Python, pymodbus, Histerezis Məntiqi)",
        "OpenPLC-nin çıxış siqnallarını (Mühərrik və Fan) oxuyaraq real fiziki prosesi (istilik artımı, soyuma, qaz təzyiqi, fırlanma sürəti) riyazi tənliklərlə modelləşdirən Python xidmətidir.",
        "PLC təkbaşına yalnız məntiq işlədir; real zavodda ona bağlı fiziki cihazlar olur. Fizika simulyatoru olmadan temperatur və təzyiq sabit qalardı. Histerezis (65 °C-də aç, 60 °C-də bağla) isə soyuducu fanın tez-tez yanıb-sönüb sıradan çıxmasının qarşısını alır.",
        "VM2-də ics-factory-physics.service (systemd daemon) kimi arxa planda hər 0.5 saniyədən bir 127.0.0.1:502 üzərindən OpenPLC ilə əlaqə saxlayır. Mühərrik işləyəndə RPM 2400-ə qalxır, temperatur yüksəlir; fan açıldıqda aktiv soyutma başlayır; E-STOP basıldıqda təzyiq sürətlə düşür.",
    )

    add_card(
        doc,
        "3.4 Node-RED v4.1.18, Node.js 20 LTS, Dashboard və WebSocket (Socket.IO)",
        "Node-RED — axın əsaslı (flow-based) proqramlaşdırma mühitidir. Node-RED Dashboard isə brauzerdə real vaxtda yenilənən SCADA/HMI panelləri yaratmaq üçün istifadə olunan moduldur.",
        "Node-RED sənayedə IIoT və SCADA prototipləri üçün standart alətdir. node-red-contrib-modbus plugini ilə Modbus TCP sorğularını vizual bloklarla qurmaq və Socket.IO (WebSocket) vasitəsilə brauzerdə səhifəni yeniləmədən canlı qrafik göstərmək mümkündür.",
        "VM1-də nodered.service kimi çalışır. flows.json faylı hər 1 saniyədə VM2-dən (10.10.50.20:502) HR0..HR7 və Coil 0..8 oxuyur, qrafik/ölçü cihazlarına ötürür, həmçinin avtomatik testlər üçün /api/scada/status və /api/scada/control REST API-lərini təqdim edir.",
    )

    # =========================================================================
    # 4. KİBERTƏHLÜKƏSİZLİK ALƏTLƏRİ VƏ MÜDAFİƏ MEXANİZMLƏRİ
    # =========================================================================
    doc.add_page_break()
    add_h(doc, "4. Kibertəhlükəsizlik Audit və Müdafiə Texnologiyaları (Defense-in-Depth)", 1)
    add_p(
        doc,
        "Kibertəhlükəsizlikdə 'Dərin Müdafiə' (Defense-in-Depth) prinsipi bir qoruma qatı sıradan çıxsa belə digər qatların "
        "sistemi qoruması deməkdir. Layihəmizdə həm audit (VM3 Kali), həm də 5 müdafiə qatı (Şəbəkə, Nəqliyyat/TLS, "
        "Tətbiq/Autentifikasiya, Host/SSH+Fail2Ban, Monitorinq/IDS) tətbiq edilib:",
    )

    add_card(
        doc,
        "4.1 Kali Linux 2026.3, Nmap 7.991 və modbus-discover.nse",
        "Kali Linux təhlükəsizlik testləri üçün xüsusi hazırlanmış Debian əsaslı Linux paylanmasıdır. Nmap (Network Mapper) şəbəkədəki aktiv cihazları, açıq portları və servis versiyalarını aşkar edən standart skanerdir.",
        "Hücumçunun gözü ilə OT şəbəkəmizdə hansı zəifliklərin göründüyünü yoxlamaq (Baseline Audit) və təhlükəsizlik tədbirlərindən sonra həmin portların bağlandığını sübut etmək (Hardened Verification) üçün istifadə etdik.",
        "nmap -sT -sV -Pn -p 22,443,502,1880,8080 --script modbus-discover əmri ilə 10.10.50.10 və .20 skan edildi. Əvvəl bütün servislər 'open' görünürdü; UFW tətbiqindən sonra bütün portlar 'filtered' (firewall tərəfindən süzülmüş) oldu.",
    )

    add_card(
        doc,
        "4.2 Wireshark / TShark 4.6.10 & tcpdump (Promiscuous Mode / .pcap)",
        "Şəbəkə kartından keçən paketləri bayt-bayt tutan (tcpdump/dumpcap) və Modbus kimi protokolları oxunaqlı şəkildə açan (Wireshark/TShark dissector) şəbəkə analizatorlarıdır.",
        "Modbus TCP-nin açıq mətnlə (cleartext) ötürüldüyünü vizual və sübutlu göstərmək, həmçinin müdafiədən sonra SCADA↔PLC əlaqəsinin kəsilmədiyini paket səviyyəsində təsdiqləmək üçün istifadə edildi.",
        "VM3-də eth1 promiscuous rejimdə ics_ot_baseline.pcap (54 paket / 36 Modbus kadrı) və ics_ot_hardened.pcap (67 paket / 44 Modbus kadrı) fayllarını tutdu. TShark bu paketlərdə 'Func: 3 Read Holding Registers' və 'Func: 1 Read Coils' sorğularını dəqiq deşifrə etdi.",
    )

    add_card(
        doc,
        "4.3 UFW (Uncomplicated Firewall) və Zero-Trust OT Allowlist",
        "Linux nüvəsinin (kernel) netfilter/iptables/nftables paket süzmə mexanizmini idarə edən host firewall-udur. Zero-Trust prinsipi: 'Heç kimə güvənmə, yalnız icazə veriləni burax (Default Deny)'.",
        "Modbus protokolunun özündə parol olmadığı üçün PLC-ni (502/tcp) qorumağın ən effektiv yolu yalnız rəsmi SCADA serverinin IP ünvanına icazə verib, bütün digər OT cihazlarını bloklamaqdır.",
        "VM2-də 'ufw default deny incoming' təyin edildi və OT interfeysində (enp0s8) YALNIZ 'from 10.10.50.10 to any port 502 proto tcp' icazəli edildi. Kali-nin (10.10.50.30) 502, 8080 və 22 portlarına bütün cəhdləri 'deny log' qaydası ilə bloklanıb jurnala yazılır.",
    )

    add_card(
        doc,
        "4.4 Nginx HTTPS Reverse Proxy (TLS 1.2/1.3) & Node-RED bcrypt Autentifikasiya",
        "Nginx yüksək performanslı veb-server və əks-proksidir (Reverse Proxy). TLS (Transport Layer Security) brauzerlə server arasındakı trafiki şifrələyir. bcrypt isə parolları tək istiqamətli və duzlu (salted) heşləyən kriptoqrafik alqoritmdir.",
        "Əvvəlcə Node-RED 1880 portunda şifrəsiz HTTP və parolsuz işləyirdi — istənilən şəxs zavodun E-STOP düyməsini basa bilərdi. Nginx TLS trafiki şifrələyir, bcrypt isə parolun düz mətn kimi saxlanmasının qarşısını alır.",
        "VM1-də OpenSSL ilə RSA-2048 X.509 sertifikat (/etc/nginx/ssl/scada.crt) yaradıldı, Nginx 443 portunda (hostda 8443) TLS 1.2/1.3 + HSTS/X-Frame-Options başlıqları və WebSocket dəstəyi ilə quruldu. Node-RED-də adminAuth və httpNodeAuth aktivləşdirildi (parolsuz sorğu -> HTTP 401, parolla -> HTTP 200).",
    )

    add_card(
        doc,
        "4.5 OpenSSH Hardening (Ed25519) & Fail2Ban",
        "SSH serverlərə təhlükəsiz uzaqdan qoşulma protokoludur; Ed25519 müasir elliptik əyri kriptoqrafiyasıdır. Fail2Ban isə sistem loqlarını izləyərək ardıcıl səhv giriş (brute-force) edən IP-ləri avtomatik bloklayan (ban) təhlükəsizlik xidmətidir.",
        "Sənaye serverlərinə parolla SSH hücumları (brute-force) ən geniş yayılmış təhdidlərdəndir. Açar əsaslı giriş + root qadağası + Fail2Ban bu vektoru bağlayır.",
        "Bütün 3 VM-də 99-ics-hardening.conf ilə PermitRootLogin no, PasswordAuthentication no, MaxAuthTries 3 tətbiq edildi, yalnız ics_lab_ed25519 açarı qəbul olunur. VM1 və VM2-də Fail2Ban sshd jail (3 səhv cəhd -> 1 saat ban) aktivdir.",
    )

    add_card(
        doc,
        "4.6 Xüsusi ICS IDS & Modbus Watchdog (ics-ids-monitor.py)",
        "IDS (Intrusion Detection System — Hücum Aşkarlama Sistemi) şəbəkə və ya sistem hadisələrini izləyərək icazəsiz cəhdləri və anomaliyaları qeydə alan təhlükəsizlik proqramıdır.",
        "Firewall hücumu bloklayır, amma administratorun bundan xəbəri olmalıdır (Visibility). Xüsusi ICS IDS həm firewall bloklarını, həm də PLC-də baş verən kritik qəza/setpoint anomaliyalarını real vaxtda qeydə alır.",
        "VM2-də ics-ids-monitor.service kimi çalışır: /var/log/ufw.log faylını izləyir və Kali-dən (10.10.50.30) gələn hər bloklanmış cəhdi /var/log/ics_ids_alerts.jsonl faylına JSON formatında yazır (sınaq zamanı 66 ədəd HIGH səviyyəli FW_INTRUSION_BLOCK xəbərdarlığı qeydə alınıb).",
    )

    # =========================================================================
    # 5. XÜLASƏ CƏDVƏLİ (BÜTÜN TEXNOLOGİYALAR BİR BAXIŞDA)
    # =========================================================================
    add_h(doc, "5. Qısa Xülasə: Portlar, Protokollar və Qoruma Səviyyəsi", 1)
    add_table(
        doc,
        ["Port / Protokol", "VM / Servis", "Funksiyası", "Tətbiq Olunan Qoruma"],
        [
            ["502 / TCP (Modbus)", "VM2 — OpenPLC v3", "SCADA <-> PLC sensor/aktüator mübadiləsi", "UFW: Yalnız 10.10.50.10 icazəli; digərləri DENY + IDS Alert"],
            ["443 / TCP (HTTPS)", "VM1 — Nginx TLS Proxy", "Şifrələnmiş SCADA HMI girişi (host :8443)", "TLS 1.2/1.3 + RSA-2048 + bcrypt Auth + OT-dən DENY"],
            ["1880 / TCP (HTTP)", "VM1 — Node-RED", "SCADA Dashboard & Flow Editor mühərriki", "bcrypt adminAuth/httpNodeAuth + OT interfeysindən DENY"],
            ["8080 / TCP (HTTP)", "VM2 — OpenPLC Web UI", "PLC proqram yükləmə və monitorinq paneli", "OT interfeysindən (enp0s8) tam DENY; yalnız Mgmt NIC"],
            ["22 / TCP (SSH)", "VM1, VM2, VM3", "Sistem inzibatçılığı və avtomatlaşdırma", "Ed25519 Key-Only + PermitRootLogin no + Fail2Ban + OT DENY"],
        ],
        widths=[1.4, 1.45, 2.0, 2.25],
    )

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    doc.save(str(DOCX_PATH))
    print(f"[OK] Saved AZ Word guide: {DOCX_PATH} ({DOCX_PATH.stat().st_size} bytes)")


def export_pdf():
    import win32com.client
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        d = word.Documents.Open(str(DOCX_PATH), ReadOnly=True)
        d.SaveAs(str(PDF_PATH), FileFormat=17)
        d.Close(False)
        print(f"[OK] Exported AZ PDF guide: {PDF_PATH} ({PDF_PATH.stat().st_size} bytes)")
    finally:
        word.Quit()


if __name__ == "__main__":
    build_docx()
    export_pdf()
