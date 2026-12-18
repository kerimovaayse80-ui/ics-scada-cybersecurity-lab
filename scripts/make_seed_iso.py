"""
Pure-Python ISO9660 + Joliet (Level 3) image generator for cloud-init NoCloud seed ISOs.
Creates a valid CD-ROM image with volume label 'cidata' containing user-data, meta-data,
and network-config with exact lowercase filenames preserved via Joliet SVD.
No external binaries (genisoimage/mkisofs) required on Windows.
"""

import argparse
import os
import struct
import time

SECTOR_SIZE = 2048


def both16(val: int) -> bytes:
    return struct.pack("<H", val) + struct.pack(">H", val)


def both32(val: int) -> bytes:
    return struct.pack("<I", val) + struct.pack(">I", val)


def iso_datetime_7() -> bytes:
    t = time.gmtime()
    return struct.pack(
        "BBBBBBB",
        t.tm_year - 1900,
        t.tm_mon,
        t.tm_mday,
        t.tm_hour,
        t.tm_min,
        t.tm_sec,
        0,
    )


def iso_datetime_17() -> bytes:
    t = time.gmtime()
    return f"{t.tm_year:04d}{t.tm_mon:02d}{t.tm_mday:02d}{t.tm_hour:02d}{t.tm_min:02d}{t.tm_sec:02d}00".encode("ascii") + b"\x00"


def pad_sector(data: bytes) -> bytes:
    rem = len(data) % SECTOR_SIZE
    return data if rem == 0 else data + b"\x00" * (SECTOR_SIZE - rem)


def make_dir_record(identifier: bytes, lba: int, size: int, is_dir: bool) -> bytes:
    rec = bytearray()
    rec.append(0)  # placeholder for length
    rec.append(0)  # extended attribute length
    rec.extend(both32(lba))
    rec.extend(both32(size))
    rec.extend(iso_datetime_7())
    rec.append(0x02 if is_dir else 0x00)
    rec.append(0)  # file unit size
    rec.append(0)  # interleave gap
    rec.extend(both16(1))  # volume sequence number
    rec.append(len(identifier))
    rec.extend(identifier)
    if len(rec) % 2 == 1:
        rec.append(0)
    rec[0] = len(rec)
    return bytes(rec)


def iso9660_name(name: str) -> bytes:
    clean = "".join(c.upper() if c.isalnum() else "_" for c in name)[:30]
    return (clean + ";1").encode("ascii")


def joliet_name(name: str) -> bytes:
    return (name + ";1").encode("utf-16-be")


def make_path_table(root_lba: int, little_endian: bool) -> bytes:
    fmt_lba = "<I" if little_endian else ">I"
    fmt_parent = "<H" if little_endian else ">H"
    entry = struct.pack("BB", 1, 0) + struct.pack(fmt_lba, root_lba) + struct.pack(fmt_parent, 1) + b"\x00\x00"
    return entry


def build_volume_descriptor(
    vd_type: int,
    volume_id: str,
    total_sectors: int,
    pt_size: int,
    l_pt_lba: int,
    m_pt_lba: int,
    root_record: bytes,
    joliet: bool = False,
) -> bytes:
    vd = bytearray(SECTOR_SIZE)
    vd[0] = vd_type
    vd[1:6] = b"CD001"
    vd[6] = 1  # version
    if joliet:
        sys_id = "LINUX".encode("utf-16-be")[:32].ljust(32, b"\x00")
        vol_id = volume_id.encode("utf-16-be")[:32].ljust(32, b"\x00")
        vd[8:40] = sys_id
        vd[40:72] = vol_id
        # Joliet UCS-2 Level 3 escape sequence
        vd[88:91] = b"%/E"
    else:
        vd[8:40] = b"LINUX".ljust(32, b" ")
        vd[40:72] = volume_id.encode("ascii")[:32].ljust(32, b" ")

    vd[80:88] = both32(total_sectors)
    vd[120:124] = both16(1)  # volume set size
    vd[124:128] = both16(1)  # volume sequence number
    vd[128:132] = both16(SECTOR_SIZE)
    vd[132:140] = both32(pt_size)
    vd[140:144] = struct.pack("<I", l_pt_lba)
    vd[148:152] = struct.pack(">I", m_pt_lba)
    vd[156 : 156 + len(root_record)] = root_record
    vd[813:830] = iso_datetime_17()
    vd[830:847] = iso_datetime_17()
    vd[881] = 1  # file structure version
    return bytes(vd)


def create_seed_iso(output_path: str, files: dict[str, bytes], volume_id: str = "cidata") -> None:
    """
    Layout (sector indices):
      0..15 : System area (zeros)
      16    : Primary Volume Descriptor (ISO9660)
      17    : Supplementary Volume Descriptor (Joliet)
      18    : Volume Descriptor Set Terminator
      19    : ISO9660 L-Path Table
      20    : ISO9660 M-Path Table
      21    : Joliet L-Path Table
      22    : Joliet M-Path Table
      23    : ISO9660 Root Directory
      24    : Joliet Root Directory
      25+   : File contents
    """
    iso_root_lba = 23
    jol_root_lba = 24

    file_entries = []
    next_lba = 25
    for fname, content in sorted(files.items()):
        sectors_needed = max(1, (len(content) + SECTOR_SIZE - 1) // SECTOR_SIZE)
        file_entries.append((fname, content, next_lba, len(content)))
        next_lba += sectors_needed
    total_sectors = next_lba

    # Build directory contents (first pass with fixed 1-sector root dirs)
    def build_root_dir(lba: int, use_joliet: bool) -> bytes:
        buf = bytearray()
        buf.extend(make_dir_record(b"\x00", lba, SECTOR_SIZE, True))
        buf.extend(make_dir_record(b"\x01", lba, SECTOR_SIZE, True))
        for fname, _, flba, fsize in file_entries:
            ident = joliet_name(fname) if use_joliet else iso9660_name(fname)
            buf.extend(make_dir_record(ident, flba, fsize, False))
        assert len(buf) <= SECTOR_SIZE, "Too many entries for single-sector root directory"
        return pad_sector(bytes(buf))

    iso_root_dir = build_root_dir(iso_root_lba, False)
    jol_root_dir = build_root_dir(jol_root_lba, True)

    iso_root_rec = make_dir_record(b"\x00", iso_root_lba, SECTOR_SIZE, True)
    jol_root_rec = make_dir_record(b"\x00", jol_root_lba, SECTOR_SIZE, True)

    iso_l_pt = make_path_table(iso_root_lba, True)
    iso_m_pt = make_path_table(iso_root_lba, False)
    jol_l_pt = make_path_table(jol_root_lba, True)
    jol_m_pt = make_path_table(jol_root_lba, False)

    pvd = build_volume_descriptor(1, volume_id, total_sectors, len(iso_l_pt), 19, 20, iso_root_rec, joliet=False)
    svd = build_volume_descriptor(2, volume_id, total_sectors, len(jol_l_pt), 21, 22, jol_root_rec, joliet=True)

    term = bytearray(SECTOR_SIZE)
    term[0] = 255
    term[1:6] = b"CD001"
    term[6] = 1

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(b"\x00" * (16 * SECTOR_SIZE))
        f.write(pvd)
        f.write(svd)
        f.write(bytes(term))
        f.write(pad_sector(iso_l_pt))
        f.write(pad_sector(iso_m_pt))
        f.write(pad_sector(jol_l_pt))
        f.write(pad_sector(jol_m_pt))
        f.write(iso_root_dir)
        f.write(jol_root_dir)
        for _, content, _, _ in file_entries:
            f.write(pad_sector(content) if content else b"\x00" * SECTOR_SIZE)


def main():
    parser = argparse.ArgumentParser(description="Create cloud-init NoCloud seed ISO (cidata)")
    parser.add_argument("--output", required=True, help="Output .iso path")
    parser.add_argument("--user-data", required=True, help="Path to user-data YAML")
    parser.add_argument("--meta-data", required=True, help="Path to meta-data YAML")
    parser.add_argument("--network-config", required=False, help="Path to network-config YAML")
    parser.add_argument("--label", default="cidata", help="ISO Volume ID (default: cidata)")
    args = parser.parse_args()

    files = {}
    with open(args.user_data, "rb") as fh:
        files["user-data"] = fh.read()
    with open(args.meta_data, "rb") as fh:
        files["meta-data"] = fh.read()
    if args.network_config:
        with open(args.network_config, "rb") as fh:
            files["network-config"] = fh.read()

    create_seed_iso(args.output, files, volume_id=args.label)
    print(f"Created cloud-init seed ISO: {args.output} ({os.path.getsize(args.output)} bytes)")


if __name__ == "__main__":
    main()
