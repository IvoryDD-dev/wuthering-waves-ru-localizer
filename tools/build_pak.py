#!/usr/bin/env python3
"""Build a WuWa v12 pak matching the layout of working community mod paks."""
import argparse, struct, hashlib
from pathlib import Path
MOUNT = "../../../"           # matches working mod pak
SEED = 0                      # matches working mod pak

PAK_MAGIC = 0x5A6F12E1
FOOTER_SIZE = 221
OUT_BITFIELD = 0xE0000000     # 32-bit sizes, no compression, no encryption

def sha1(b): return hashlib.sha1(b).digest()

def encode_bitfield(out_bits):
    return (
        ((out_bits & 0x3F) << 16)
        | ((out_bits >> 6) & 0xFFFF)
        | (((out_bits >> 22) & 1) << 28)
        | (((out_bits >> 23) & 0x3F) << 22)
        | (((out_bits & 0x60000000) << 1) & 0xC0000000)
        | (((out_bits >> 31) & 1) << 29)
    ) & 0xFFFFFFFF

def fnv64_path(path, seed):
    h = (0xCBF29CE484222325 + seed) & 0xFFFFFFFFFFFFFFFF
    for b in path.lower().encode("utf-16le"):
        h ^= b
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h

def fstring(s):
    if not s: return struct.pack("<i", 0)
    b = s.encode("utf-8") + b"\x00"
    return struct.pack("<i", len(b)) + b

def build(root: Path, out: Path):
    files = []
    for p in sorted(root.rglob("*")):
        if p.is_file():
            files.append((p.relative_to(root).as_posix(), p.read_bytes()))
    if not files: raise SystemExit("no files")
    print(f"packing {len(files)} files, {sum(len(d) for _,d in files)/1e6:.1f} MB")

    # data area: 53-byte header + raw data, aligned 16
    data = bytearray()
    raw_bf = encode_bitfield(OUT_BITFIELD)
    entries = []  # (path, offset, encoded_entry)
    for rel, blob in files:
        off = len(data)
        eb = struct.pack("<IBII", raw_bf, 0, len(blob), off)
        # on-disk file header is the classic 53-byte UE layout (same as working mods)
        hdr = (struct.pack("<QQQI", 0, len(blob), len(blob), 0)
               + sha1(blob)
               + struct.pack("<BI", 0, 0))
        data.extend(hdr)
        data.extend(blob)
        while len(data) % 16: data.append(0)
        entries.append((rel, off, eb))

    # encoded entries
    encoded = bytearray()
    offsets = []
    for rel, off, eb in entries:
        offsets.append(len(encoded))
        encoded.extend(eb)

    # path hash index
    phi = bytearray()
    phi.extend(struct.pack("<I", len(entries)))
    for (rel, off, eb), eo in zip(entries, offsets):
        phi.extend(struct.pack("<QI", fnv64_path(rel, SEED), eo))
    phi.extend(struct.pack("<I", 0))

    # full directory index: include every parent directory, files only in leaf
    dirs = {"/": {}}
    for (rel, off, eb), eo in zip(entries, offsets):
        parts = rel.split("/")
        for i in range(len(parts) - 1):          # all parent directories
            dirs.setdefault("/".join(parts[:i+1]) + "/", {})
        leaf = "/".join(parts[:-1]) + "/"         # file lives in its parent
        dirs[leaf][parts[-1]] = eo
    fdi = bytearray()
    fdi.extend(struct.pack("<I", len(dirs)))
    for d in sorted(dirs):
        fdi.extend(fstring(d))
        fdi.extend(struct.pack("<I", len(dirs[d])))
        for fn in sorted(dirs[d]):
            fdi.extend(fstring(fn))
            fdi.extend(struct.pack("<I", dirs[d][fn]))

    index_off = len(data)
    before = (4 + len(MOUNT.encode()) + 1 + 8 + 4 + 4 + 8 + 8 + 20
              + 4 + 8 + 8 + 20 + 4 + len(encoded) + 4)
    phi_off = index_off + before
    fdi_off = phi_off + len(phi)

    index = bytearray()
    index.extend(fstring(MOUNT))
    index.extend(struct.pack("<I", len(entries)))
    index.extend(struct.pack("<Q", SEED))
    index.extend(struct.pack("<I", 1))
    index.extend(struct.pack("<Q", phi_off))
    index.extend(struct.pack("<Q", len(phi)))
    index.extend(sha1(bytes(phi)))
    index.extend(struct.pack("<I", 1))
    index.extend(struct.pack("<Q", fdi_off))
    index.extend(struct.pack("<Q", len(fdi)))
    index.extend(sha1(bytes(fdi)))
    index.extend(struct.pack("<I", len(encoded)))
    index.extend(encoded)
    index.extend(struct.pack("<I", 0))
    assert len(index) == before, (len(index), before)

    footer = bytearray(FOOTER_SIZE)
    footer[16] = 0
    struct.pack_into("<I", footer, 17, PAK_MAGIC)
    struct.pack_into("<I", footer, 21, 12)
    struct.pack_into("<Q", footer, 25, index_off)
    struct.pack_into("<Q", footer, 33, len(index))
    footer[41:61] = sha1(bytes(index))
    footer[61:66] = b"None\x00"

    data.extend(index); data.extend(phi); data.extend(fdi); data.extend(footer)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    print(f"wrote {out} ({len(data)/1e6:.1f} MB)")
    print("dirs", len(dirs), "index", index_off, len(index), "phi", phi_off, len(phi), "fdi", fdi_off, len(fdi))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True, help="Root directory to pack (e.g. patch_out)")
    ap.add_argument("--out", required=True, help="Output .pak path")
    args = ap.parse_args()
    build(Path(args.root), Path(args.out))
