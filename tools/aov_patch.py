#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
aov_patch.py — Công cụ patch IPA BeruXBoss / AOV (license no-key + integrity fix)

Lệnh:
  python3 aov_patch.py info   <input.ipa>
  python3 aov_patch.py patch  <input.ipa> <output.ipa>
  python3 aov_patch.py verify <patched.ipa>

- Chỉ sửa đúng 1 file binary trong .app: 3 điểm code trong __TEXT + 1 khối
  hằng số 80 byte trong __const (để hash __text mới khớp -> qua integrity check
  và khóa AES sinh ra giống bản gốc).
- Không cần lief / capstone / unicorn. Chỉ dùng thư viện chuẩn Python 3.8+.

Khi build app thay đổi (hash binary không khớp), script sẽ dừng và báo
"BUILD_CHUA_HO_TRO" — không patch bừa.
"""

import argparse
import hashlib
import json
import os
import plistlib
import shutil
import struct
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
CFG_PATH = os.path.join(HERE, "patch_config.json")


# ----------------------------------------------------------------------------
# Mach-O 64-bit (ARM64) parser tối giản
# ----------------------------------------------------------------------------
class MachO:
    def __init__(self, data: bytes):
        self.data = data
        magic = struct.unpack_from("<I", data, 0)[0]
        if magic != 0xFEEDFACF:
            raise ValueError("Không phải Mach-O 64-bit (magic=%08x)" % magic)
        self.ncmds = struct.unpack_from("<I", data, 16)[0]
        self.segments = []
        self.sections = {}
        self.symtab = None
        self._parse_load_commands()

    def _parse_load_commands(self):
        d = self.data
        off = 32
        for _ in range(self.ncmds):
            cmd, sz = struct.unpack_from("<II", d, off)
            if sz == 0:
                break
            if cmd == 0x19:  # LC_SEGMENT_64
                name = d[off + 8:off + 24].rstrip(b"\0").decode("latin1")
                vmaddr, vmsize, fileoff, filesize = struct.unpack_from("<QQQQ", d, off + 24)
                nsects = struct.unpack_from("<I", d, off + 64)[0]
                p = off + 72
                for _i in range(nsects):
                    sectname = d[p:p + 16].rstrip(b"\0").decode("latin1")
                    segname = d[p + 16:p + 32].rstrip(b"\0").decode("latin1")
                    addr, size = struct.unpack_from("<QQ", d, p + 32)
                    soff = struct.unpack_from("<I", d, p + 48)[0]
                    self.sections[sectname] = {
                        "seg": segname, "va": addr, "size": size, "off": soff,
                    }
                    p += 80
                self.segments.append({
                    "name": name, "va": vmaddr, "size": vmsize,
                    "off": fileoff, "filesize": filesize,
                })
            elif cmd == 0x2:  # LC_SYMTAB
                self.symtab = struct.unpack_from("<IIII", d, off + 8)
            off += sz

    def va2off(self, va):
        for s in self.segments:
            if s["va"] <= va < s["va"] + s["size"]:
                o = s["off"] + (va - s["va"])
                if o < len(self.data):
                    return o
        return None

    def symbols(self):
        """Trả về dict {tên: va} từ LC_SYMTAB (nếu còn)"""
        out = {}
        if not self.symtab:
            return out
        symoff, nsyms, stroff, strsize = self.symtab
        d = self.data
        for i in range(nsyms):
            o = symoff + i * 16
            if o + 16 > len(d):
                break
            n_strx, n_type, n_sect, n_desc, n_value = struct.unpack_from("<IBBHQ", d, o)
            if n_value == 0 or n_sect == 0:
                continue
            e = d.find(b"\0", stroff + n_strx)
            if e < 0:
                continue
            try:
                name = d[stroff + n_strx:e].decode("utf-8", "replace")
            except Exception:
                continue
            out[name] = n_value
        return out


# ----------------------------------------------------------------------------
# IPA helpers
# ----------------------------------------------------------------------------
def inspect_ipa(path):
    """Trả về (info_dict, binary_entry_name, binary_bytes)"""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        app_dirs = sorted({n.split("/")[0] + "/" + n.split("/")[1]
                           for n in names if n.startswith("Payload/") and ".app/" in n})
        if not app_dirs:
            raise ValueError("IPA không có Payload/*.app")
        app_dir = app_dirs[0] + "/"
        plist_name = app_dir + "Info.plist"
        if plist_name not in names:
            raise ValueError("Thiếu %s" % plist_name)
        info = plistlib.loads(z.read(plist_name))
        exe = info.get("CFBundleExecutable", "PatchAOV")
        bin_name = app_dir + exe
        if bin_name not in names:
            raise ValueError("Thiếu binary %s" % bin_name)
        return info, bin_name, z.read(bin_name)


def rewrite_ipa(src, dst, bin_name, new_bin):
    """Copy IPA và thay đúng 1 entry binary (giữ nguyên entry khác, giữ deflate)."""
    with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(dst, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == bin_name:
                data = new_bin
            # giữ nén; IPA không yêu cầu align
            zi = zipfile.ZipInfo(item.filename, date_time=item.date_time)
            zi.compress_type = item.compress_type
            zi.external_attr = item.external_attr
            zi.internal_attr = item.internal_attr
            zi.create_system = item.create_system
            zout.writestr(zi, data)
    return dst


# ----------------------------------------------------------------------------
# Core patch
# ----------------------------------------------------------------------------
def load_cfg():
    with open(CFG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def apply_patches(bin_bytes, cfg):
    """Áp danh sách patch lên binary bytes. Trả về (new_bytes, báo_cáo)."""
    mo = MachO(bin_bytes)
    d = bytearray(bin_bytes)
    report = []

    for p in cfg["patches"]:
        va = int(p["va"], 16) if isinstance(p["va"], str) else int(p["va"])
        o = mo.va2off(va)
        if o is None:
            raise ValueError("Không map được VA %s" % hex(va))
        new = bytes.fromhex(p["bytes"])
        old = bytes.fromhex(p["orig_bytes"])
        cur = bytes(d[o:o + len(new)])
        if cur == new:
            report.append("skip (đã patch): %s @ %s" % (p["name"], hex(va)))
            continue
        if cur != old:
            raise ValueError(
                "Bytes tại %s (%s) không khớp bản gốc — build khác. "
                "BUILD_CHUA_HO_TRO" % (hex(va), p["name"]))
        d[o:o + len(new)] = new
        report.append("patched: %s @ %s (%d byte)" % (p["name"], hex(va), len(new)))

    # Khối hằng số __const: XOR mask để hash __text mới khớp + khóa AES chuẩn
    cb = cfg["const_block"]
    va = int(cb["va"], 16) if isinstance(cb["va"], str) else int(cb["va"])
    xor = bytes.fromhex(cb["xor_hex"])
    orig = bytes.fromhex(cb["orig_hex"])
    want = bytes.fromhex(cb["patched_hex"])
    o = mo.va2off(va)
    if o is None:
        raise ValueError("Không map được VA khối const %s" % hex(va))
    cur = bytes(d[o:o + len(xor)])
    if cur == want:
        report.append("skip (đã patch): const block @ %s" % hex(va))
    elif cur == orig:
        for i in range(len(xor)):
            d[o + i] ^= xor[i]
        report.append("patched: const block @ %s (%d byte)" % (hex(va), len(xor)))
    else:
        raise ValueError(
            "Khối const tại %s không khớp bản gốc — build khác. BUILD_CHUA_HO_TRO"
            % hex(va))

    return bytes(d), report


def cmd_info(args):
    info, bin_name, bin_bytes = inspect_ipa(args.ipa)
    cfg = load_cfg()
    sha = hashlib.sha256(bin_bytes).hexdigest()
    print("IPA        :", args.ipa)
    print("Bundle ID  :", info.get("CFBundleIdentifier"))
    print("Tên        :", info.get("CFBundleDisplayName") or info.get("CFBundleName"))
    print("Version    :", info.get("CFBundleShortVersionString"),
          "(%s)" % info.get("CFBundleVersion"))
    print("Min iOS    :", info.get("MinimumOSVersion"))
    print("Binary     :", bin_name, "(%d bytes)" % len(bin_bytes))
    print("SHA256     :", sha)
    supported = sha == cfg["source"]["binary_sha256"]
    print("Build hỗ trợ:", "CÓ (%s)" % cfg["source"]["label"] if supported
          else "KHÔNG — gửi IPA này cho Zaka để patch bản mới")
    if not supported:
        try:
            mo = MachO(bin_bytes)
            syms = mo.symbols()
            keys = ["_apiclient_is_activated", "_apiclient_paid",
                    "_apiclient_get_key", "_apiclient_get_udid"]
            print("Symbol quan tâm:")
            for k in keys:
                if k in syms:
                    print("  %-28s 0x%x" % (k, syms[k]))
        except Exception as e:
            print("  (không đọc được symtab: %s)" % e)


def cmd_patch(args):
    info, bin_name, bin_bytes = inspect_ipa(args.ipa)
    cfg = load_cfg()
    sha = hashlib.sha256(bin_bytes).hexdigest()
    if sha == cfg["source"]["patched_binary_sha256"]:
        print("IPA này ĐÃ được patch rồi. Chép thẳng:")
        shutil.copyfile(args.ipa, args.output)
        print("  ->", args.output)
        return 0
    if sha != cfg["source"]["binary_sha256"]:
        print("BUILD_CHUA_HO_TRO")
        print("  SHA256 binary: %s" % sha)
        print("  SHA256 mong đợi: %s" % cfg["source"]["binary_sha256"])
        print("  -> Bản này là build khác. Gửi IPA qua cho Zaka để patch/cập nhật script.")
        return 2

    new_bin, report = apply_patches(bin_bytes, cfg)

    tmp = args.output + ".tmp"
    rewrite_ipa(args.ipa, tmp, bin_name, new_bin)
    os.replace(tmp, args.output)

    # Verify lại sau khi đóng gói
    _info2, _bn2, b2 = inspect_ipa(args.output)
    sha2 = hashlib.sha256(b2).hexdigest()
    ok = sha2 == cfg["source"]["patched_binary_sha256"]
    print("PATCH OK" if ok else "PATCH WARNING: sha sau patch không khớp mong đợi")
    print("  binary sha256:", sha2)
    for line in report:
        print("  -", line)
    print("  ->", args.output)
    return 0 if ok else 3


def cmd_verify(args):
    info, bin_name, bin_bytes = inspect_ipa(args.ipa)
    cfg = load_cfg()
    sha = hashlib.sha256(bin_bytes).hexdigest()
    ok = sha == cfg["source"]["patched_binary_sha256"]
    print("Bundle ID :", info.get("CFBundleIdentifier"))
    print("binary sha:", sha)
    print("KẾT QUẢ   :", "PASS — đúng bản đã patch (build %s)" % cfg["source"]["label"]
          if ok else "KHÔNG PHẢI bản patch đã biết")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="Patch IPA BeruXBoss (AOV) — no-key")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("info", help="xem thông tin + build có hỗ trợ không")
    p.add_argument("ipa")
    p.set_defaults(func=cmd_info)

    p = sub.add_parser("patch", help="patch IPA gốc -> IPA mới")
    p.add_argument("ipa")
    p.add_argument("output")
    p.set_defaults(func=cmd_patch)

    p = sub.add_parser("verify", help="kiểm tra IPA đã patch")
    p.add_argument("ipa")
    p.set_defaults(func=cmd_verify)

    args = ap.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
