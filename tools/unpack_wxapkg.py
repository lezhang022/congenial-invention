#!/usr/bin/env python3
"""Unpack a WeChat mini-program .wxapkg file.

Supported formats:
  - Mobile (Android/iOS): plain V1 package, starts with magic byte 0xBE.
  - PC WeChat: encrypted package, starts with ASCII "V1MMWX". Requires the
    mini-program wxid (e.g. "wx1234abcd5678ef90") passed via --wxid. Needs
    pycryptodome: pip install pycryptodome

Usage:
    python3 unpack_wxapkg.py PKG.wxapkg [-o OUTDIR] [--wxid wx...]

If -o is omitted, output goes to <pkg>_unpacked/ next to the input file.

Notes:
  - A mini-program may ship several .wxapkg files (one main + N subpackages).
    Unpack each one into its own dir, then use merge_subpackages.py.
  - This tool only extracts raw files. To get readable .wxml/.wxss/.js you
    still need a separate de-obfuscation pass (the app ships compiled JS +
    a single app-service.js / page-frame.html bundle).
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path


HEADER_SIZE = 14  # 0xBE + 3*uint32 + 0xED
FIRST_MAGIC = 0xBE
LAST_MAGIC = 0xED
PC_PREFIX = b"V1MMWX"


def decrypt_pc(data: bytes, wxid: str) -> bytes:
    """Decrypt a PC WeChat wxapkg.

    Algorithm (reverse-engineered from PC WeChat and widely documented):
      - Strip the 6-byte ASCII prefix "V1MMWX".
      - Derive a 32-byte key via PBKDF2-HMAC-SHA1(wxid, salt=b"saltiest",
        iterations=1000, dkLen=32). AES-128-CBC uses key[:16] implicitly
        (pycryptodome selects by key length).
      - Decrypt the first 1024 bytes of the payload with AES-CBC, iv is the
        literal ASCII "the iv: 16 bytes".
      - XOR every byte after the AES block with a single-byte key derived
        from wxid (0x66 if wxid shorter than 2 chars, else ord(wxid[-2])).
      - The final plaintext = aes_out[:1023] + xor_out.
    """
    try:
        from Crypto.Cipher import AES
        from Crypto.Hash import SHA1
        from Crypto.Protocol.KDF import PBKDF2
    except ImportError:
        sys.exit("PC decryption needs pycryptodome:  pip install pycryptodome")

    if not data.startswith(PC_PREFIX):
        return data

    salt = b"saltiest"
    iv = b"the iv: 16 bytes"
    key = PBKDF2(
        wxid.encode(),
        salt,
        dkLen=32,
        count=1000,
        hmac_hash_module=SHA1,
    )
    cipher = AES.new(key[:16], AES.MODE_CBC, iv)
    head = cipher.decrypt(data[6 : 6 + 1024])

    xor_byte = ord(wxid[-2]) if len(wxid) >= 2 else 0x66
    tail = bytes(b ^ xor_byte for b in data[6 + 1024 :])
    return head[:1023] + tail


def parse_and_extract(data: bytes, outdir: Path) -> list[tuple[str, int]]:
    if len(data) < HEADER_SIZE + 4:
        raise ValueError("file is too small to be a wxapkg")
    if data[0] != FIRST_MAGIC:
        raise ValueError(
            f"bad first magic byte: 0x{data[0]:02X} (expected 0x{FIRST_MAGIC:02X}); "
            "file may be encrypted or corrupted"
        )
    if data[13] != LAST_MAGIC:
        raise ValueError(
            f"bad last magic byte: 0x{data[13]:02X} (expected 0x{LAST_MAGIC:02X})"
        )

    _info1, index_len, body_len = struct.unpack(">III", data[1:13])
    file_count = struct.unpack(">I", data[14:18])[0]

    pos = 18
    entries = []
    for _ in range(file_count):
        (name_len,) = struct.unpack(">I", data[pos : pos + 4])
        pos += 4
        name = data[pos : pos + name_len].decode("utf-8", errors="replace")
        pos += name_len
        file_off, file_sz = struct.unpack(">II", data[pos : pos + 8])
        pos += 8
        entries.append((name, file_off, file_sz))

    outdir.mkdir(parents=True, exist_ok=True)
    extracted: list[tuple[str, int]] = []
    for name, off, sz in entries:
        rel = name.lstrip("/")
        dst = outdir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data[off : off + sz])
        extracted.append((rel, sz))

    # Sanity check (not fatal): reported lengths should line up.
    expected_total = 18 + index_len - 4 + body_len
    if len(data) < expected_total:
        print(
            f"warning: file size {len(data)} < index({index_len}) + body({body_len})",
            file=sys.stderr,
        )
    return extracted


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pkg", type=Path, help="path to .wxapkg")
    ap.add_argument("-o", "--outdir", type=Path, help="output directory")
    ap.add_argument(
        "--wxid",
        help="mini-program wxid (wx...), required for PC WeChat packages",
    )
    ap.add_argument("-q", "--quiet", action="store_true")
    args = ap.parse_args()

    data = args.pkg.read_bytes()
    if data.startswith(PC_PREFIX):
        if not args.wxid:
            sys.exit(
                f"{args.pkg} is a PC-encrypted wxapkg (V1MMWX prefix); "
                "re-run with --wxid wx..."
            )
        data = decrypt_pc(data, args.wxid)

    outdir = args.outdir or args.pkg.with_name(args.pkg.stem + "_unpacked")
    entries = parse_and_extract(data, outdir)

    if not args.quiet:
        for rel, sz in entries:
            print(f"  {sz:>10d}  {rel}")
    print(f"extracted {len(entries)} files -> {outdir}", file=sys.stderr)


if __name__ == "__main__":
    main()
