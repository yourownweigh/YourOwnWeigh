#!/usr/bin/env python3
"""Patch a WBS08 (Body Scan) stock firmware image so the scale accepts a
self-hosted server's TLS certificate, the way YourOwnWeigh does for the WBS13.

It clears the stock picotls server-certificate verifier by nulling the
verify_certificate callback slot at TLS-context offset 0x24. The verifier
installer at application VA 0x29db8 stores the verifier descriptor with
`str r3,[r0,#0x24]` (encoding 0x6243). This changes that one store to
`str r1,[r0,#0x24]` (0x6241); r1 is 0 at the installer's only caller
(the HTTPS-init at 0x6b564, `movs r1,#0` at 0x6b55e), so ctx+0x24 becomes 0
and picotls skips server-certificate verification. TLS is then encrypted but
not authenticated, as on every YourOwnWeigh HTTPS scale.

No vendor bytes are embedded here: the patcher edits a stock image you supply
and repairs the container CRCs. Present a single Ed25519 leaf from the server;
the stock ClientHello offers Ed25519 only and the record stays small, so no
scheme-writer or record-cap change is needed.

Verified to turn the stock v3201 image
  sha256 35eb494c028cb98df81d72a12e0df1f00890d1807287b41e36993829e4e1b784
into
  sha256 92a7fb4a5d93be6145e215278a8667ceb61070ee6e600b456de69192fa7d4789
"""
import hashlib
import struct
import sys
import zlib

STOCK_SHA256 = "35eb494c028cb98df81d72a12e0df1f00890d1807287b41e36993829e4e1b784"
PATCHED_SHA256 = "92a7fb4a5d93be6145e215278a8667ceb61070ee6e600b456de69192fa7d4789"
APP_BASE = 0x4000              # application link base
APP_START = 0x84              # application section file offset
VERIFY_INSTALLER_VA = 0x29DB8  # `str r3,[r0,#0x24]`


def crc(b: bytes) -> int:
    return zlib.crc32(b) & 0xFFFFFFFF


def patch(data: bytearray) -> bytearray:
    n = len(data)
    off = APP_START + (VERIFY_INSTALLER_VA - APP_BASE)  # 0x25e3c
    insn = struct.unpack_from("<H", data, off)[0]
    if insn != 0x6243:
        raise SystemExit(f"unexpected instruction 0x{insn:04x} at 0x{off:x}; not a stock v3201 image")
    struct.pack_into("<H", data, off, 0x6241)  # str r3 -> str r1 (r1 == 0 at the call site)
    # The edit is inside the application section, so repair every CRC it feeds.
    app_size = struct.unpack_from("<I", data, 0x10)[0]
    app_crc = crc(data[APP_START:APP_START + app_size])
    struct.pack_into("<I", data, 0x14, app_crc)             # preamble application CRC
    struct.pack_into("<I", data, 0x3C, app_crc)             # application section record CRC
    struct.pack_into("<I", data, 0x80, crc(data[0x2C:0x80]))  # inner header CRC
    struct.pack_into("<I", data, 0x28, crc(data[0:0x28]))     # preamble CRC
    struct.pack_into("<I", data, n - 4, crc(data[0:n - 4]))   # whole-file trailer CRC
    return data


def main(argv):
    if len(argv) != 3:
        raise SystemExit("usage: patch_tls.py <stock.bin> <out.bin>")
    data = bytearray(open(argv[1], "rb").read())
    if hashlib.sha256(data).hexdigest() != STOCK_SHA256:
        print("warning: input is not the known stock v3201 image", file=sys.stderr)
    out = patch(data)
    h = hashlib.sha256(out).hexdigest()
    open(argv[2], "wb").write(out)
    print(f"wrote {argv[2]} ({len(out)} bytes) sha256 {h}")
    if h != PATCHED_SHA256:
        print("warning: output hash differs from the pinned patched image", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
