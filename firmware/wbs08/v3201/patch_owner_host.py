#!/usr/bin/env python3
"""Patch a WBS08 (Body Scan) stock v3201 image with the BLE owner-host extension.

This applies both parts of the change:
  - the picotls server-certificate verifier bypass from patch_tls.py; and
  - WPP command 0x170, the stock WPP dispatcher and restricted-gate hooks, the
    in-code host-builder hook and the URL-scheme hook.

The application is expanded by 4096 zero bytes at its end, the injected module
is linked at VA 0xcd2f4 (the start of the expansion), and the image reports
version 102. The patcher repairs the container CRCs and writes the output image.

Build the module first with build.sh (requires arm-none-eabi-gcc, ld, objcopy
and nm):

    sh build.sh
    python3 patch_owner_host.py wbs08_3201_stock.bin wbs08_3201_owner_host.bin

No vendor bytes are embedded here: the patcher edits a stock image you supply.
The addresses and hook bytes are specific to the pinned stock v3201 image.
Nothing here has been tried on a real Body Scan.
"""
from __future__ import annotations

import hashlib
import struct
import subprocess
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODULE_BIN = HERE / "owner_host.bin"
MODULE_ELF = HERE / "owner_host.elf"

STOCK_SHA256 = "35eb494c028cb98df81d72a12e0df1f00890d1807287b41e36993829e4e1b784"
STOCK_SIZE = 1325892
OUTPUT_SHA256 = "44941d076b45172a712d1ecc323afa62d61a48afd518a46cf618a1edd213a885"
NEW_VERSION = 102

APP_BASE = 0x4000
APP_FILE = 0x84
APP_SIZE = 0xC92F4
EXPANSION_AT = APP_FILE + APP_SIZE              # 0xc9378, end of the stock application
EXPANSION_SIZE = 4096
NEW_APP_SIZE = APP_SIZE + EXPANSION_SIZE
NEW_OUTPUT_SIZE = STOCK_SIZE + EXPANSION_SIZE

TLS_BYTE_AT = 0x25E3C                # VA 0x29db8: str r3 -> str r1
WPP_HOOK_AT = 0x458E4                # VA 0x49860: bl 0x4a948
GATE_AT = 0x45918                    # VA 0x49894: restricted WPP command gate
HOST_HOOK_AT = 0x49320               # VA 0x4d29c: bl 0x3596c (host builder)
SCHEME_HOOK_AT = 0x49324             # VA 0x4d2a0: scheme choice and snprintf setup
OLD_RUNTIME_VERSION_AT = 0xC9374     # VA 0xcd2f0, last word of the stock application
NEW_RUNTIME_VERSION_AT = APP_FILE + NEW_APP_SIZE - 4  # 0xca374, VA 0xce2f0


def crc(data: bytes) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF


def u32(data: bytes, at: int) -> int:
    return struct.unpack_from("<I", data, at)[0]


def put32(data: bytearray, at: int, value: int) -> None:
    struct.pack_into("<I", data, at, value & 0xFFFFFFFF)


def thumb_branch(source: int, target: int, kind: str) -> bytes:
    diff = target - (source + 4)
    if diff & 1:
        raise ValueError(f"unaligned {kind} target")
    offset = diff & 0x1FFFFFF
    s = (offset >> 24) & 1
    i1 = (offset >> 23) & 1
    i2 = (offset >> 22) & 1
    # T4 stores J1 = NOT(I1 XOR S), J2 = NOT(I2 XOR S).
    j1 = i1 ^ s ^ 1
    j2 = i2 ^ s ^ 1
    imm10 = (offset >> 12) & 0x3FF
    imm11 = (offset >> 1) & 0x7FF
    first = 0xF000 | (s << 10) | imm10
    second = (0xD000 if kind == "BL" else 0x9000) | (j1 << 13) | (j2 << 11) | imm11
    return struct.pack("<HH", first, second)


def module_symbols() -> dict[str, int]:
    wanted = {
        "wbs08_wpp_hook",
        "wbs08_restricted_gate",
        "wbs08_restricted_continue",
        "wbs08_host_build",
        "wbs08_scheme_entry",
    }
    try:
        listing = subprocess.check_output(
            ["arm-none-eabi-nm", "-n", str(MODULE_ELF)], text=True
        )
    except FileNotFoundError as error:
        raise SystemExit("arm-none-eabi-nm not found; install the ARM toolchain and run build.sh") from error
    found = {}
    for line in listing.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[2] in wanted:
            found[parts[2]] = int(parts[0], 16)
    missing = wanted - found.keys()
    if missing:
        raise SystemExit(f"missing symbols in {MODULE_ELF}: {sorted(missing)}")
    return found


def patch(stock: bytes, module: bytes, symbols: dict[str, int]) -> bytes:
    if len(stock) != STOCK_SIZE or hashlib.sha256(stock).hexdigest() != STOCK_SHA256:
        raise SystemExit("stock image is not the expected WBS08 3201 image")
    if not module:
        raise SystemExit("owner_host.bin is empty; run build.sh first")
    if len(module) > EXPANSION_SIZE - 4:
        raise SystemExit("module is larger than the expansion minus its version word")

    # The known-correct encoding of a stock BL (VA 0xcd8e4 to 0xcd524).
    if thumb_branch(0xCD8E4, 0xCD524, "BL") != bytes.fromhex("fff71efe"):
        raise SystemExit("Thumb BL encoder self-check failed")

    def va(file_offset: int) -> int:
        return APP_BASE + file_offset - APP_FILE

    wpp_hook = thumb_branch(va(WPP_HOOK_AT), symbols["wbs08_wpp_hook"], "BL")
    gate = (
        thumb_branch(va(GATE_AT), symbols["wbs08_restricted_gate"], "BL")
        + struct.pack("<H", 0x2800)   # cmp r0, #0
        + struct.pack("<H", 0xD0DD)   # beq.n 0x49858
    )
    host_hook = thumb_branch(va(HOST_HOOK_AT), symbols["wbs08_host_build"], "BL")
    scheme = thumb_branch(va(SCHEME_HOOK_AT), symbols["wbs08_scheme_entry"], "B.W") + (
        struct.pack("<H", 0xBF00) * 9
    )
    if len(gate) != 8 or len(scheme) != 22:
        raise SystemExit("hook patch length mismatch")

    out = bytearray(stock[:EXPANSION_AT] + b"\0" * EXPANSION_SIZE + stock[EXPANSION_AT:])
    out[TLS_BYTE_AT] = 0x41
    out[WPP_HOOK_AT : WPP_HOOK_AT + 4] = wpp_hook
    out[GATE_AT : GATE_AT + 8] = gate
    out[HOST_HOOK_AT : HOST_HOOK_AT + 4] = host_hook
    out[SCHEME_HOOK_AT : SCHEME_HOOK_AT + 22] = scheme
    put32(out, OLD_RUNTIME_VERSION_AT, NEW_VERSION)
    out[EXPANSION_AT : EXPANSION_AT + len(module)] = module
    put32(out, NEW_RUNTIME_VERSION_AT, NEW_VERSION)

    new_app_crc = crc(out[APP_FILE : APP_FILE + NEW_APP_SIZE])
    put32(out, 0x00, NEW_OUTPUT_SIZE)
    put32(out, 0x08, NEW_VERSION)
    put32(out, 0x10, NEW_APP_SIZE)
    put32(out, 0x14, new_app_crc)
    put32(out, 0x38, NEW_APP_SIZE)
    put32(out, 0x3C, new_app_crc)
    put32(out, 0x40, NEW_VERSION)
    put32(out, 0x48, u32(out, 0x48) + EXPANSION_SIZE)
    put32(out, 0x5C, u32(out, 0x5C) + EXPANSION_SIZE)
    put32(out, 0x70, u32(out, 0x70) + EXPANSION_SIZE)
    put32(out, 0x28, crc(out[:0x28]))
    put32(out, 0x80, crc(out[0x2C:0x80]))
    put32(out, len(out) - 4, crc(out[:-4]))
    return bytes(out)


def main(argv: list[str]) -> None:
    if len(argv) != 3:
        raise SystemExit("usage: patch_owner_host.py <stock.bin> <out.bin>")
    if not MODULE_BIN.exists() or not MODULE_ELF.exists():
        raise SystemExit("owner_host.bin/.elf missing; run `sh build.sh` first")
    stock = Path(argv[1]).read_bytes()
    result = patch(stock, MODULE_BIN.read_bytes(), module_symbols())
    digest = hashlib.sha256(result).hexdigest()
    Path(argv[2]).write_bytes(result)
    print(f"wrote {argv[2]} ({len(result)} bytes) sha256 {digest}")
    if digest != OUTPUT_SHA256:
        print(
            "warning: output hash differs from the pinned patched image; "
            "the module or toolchain differs",
            file=sys.stderr,
        )


if __name__ == "__main__":
    main(sys.argv)
