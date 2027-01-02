# WBS08 Body Scan (stock 3201)

Reverse-engineering notes and firmware patchers for the Withings **Body Scan
(WBS08)**, stock firmware v3201, so a patched scale syncs to a server the owner
runs instead of Withings. This follows the same approach as `firmware/wbs13`.

**Not tested on real hardware.** Flashing firmware can brick a scale. These are
static-analysis notes and byte patchers; no WBS08 has been flashed.

## Stock image

| Field | Value |
| --- | --- |
| Version | 3201 |
| Size | 1,325,892 bytes |
| SHA-256 | `35eb494c028cb98df81d72a12e0df1f00890d1807287b41e36993829e4e1b784` |

No vendor image is included here. Supply your own dump.

## Container

A 44-byte outer preamble, an 88-byte inner header at `0x2C`, four 20-byte
section records at `0x30 + 20*i`, and a whole-file trailer CRC at `n-4`:

- preamble: total size at `0x00`, format `1` at `0x04`, app version at `0x08`,
  app start (`0x84`) at `0x0C`, app size at `0x10`, app CRC at `0x14`, preamble
  CRC over `[0, 0x28)` at `0x28`;
- inner header: `0x0001`/`0x0050` at `0x2C`/`0x2E`, CRC over `[0x2C, 0x80)` at
  `0x80`;
- section records `<kind:u16, length:u16=16, start:u32, size:u32, crc32:u32,
  version:u32>`, kinds `1` application, `4` bootloader, `13` Wi-Fi, `14`
  Broadcom Bluetooth;
- the application section starts at file `0x84`; app-relative address R maps to
  file offset `0x84 + (R - 0x4000)`.

## TLS and the TLS-only patch

The stock TLS stack is **picotls**, TLS 1.3, Ed25519-only in the ClientHello,
ChaCha20-Poly1305, and it verifies the server against a single compiled-in
self-signed Ed25519 model CA (`CN=WBS08`, at file `0xC84BA`, 230 bytes), not a
public root store.

The server-certificate verifier is installed by the function at application VA
`0x29db4`: `str r3,[r0,#0x24]` (VA `0x29db8`, encoding `0x6243`) stores the
verifier descriptor into TLS-context slot `+0x24` — the `verify_certificate`
callback picotls checks. The wrapper (`FUN_00029d40`) returns `0x2a` when the
certificate count is zero and otherwise calls the chain body (`FUN_00029c78`);
its diagnostics are `[verify_cert] origin CA`/`redir CA` and `[CRTVFY] ...`.
The installer's only caller is the HTTPS-init at `0x6b564`, where `r1` is `0`
(`movs r1,#0` at `0x6b55e`) and the next instruction is the client-identity
initializer (`bl 0x7f83c`).

`patch_tls.py` nulls the callback with one in-place edit — `str r3,[r0,#0x24]`
(`0x6243`) becomes `str r1,[r0,#0x24]` (`0x6241`), and `r1` is `0` at the call
site — exactly the WBS13 `context[0x24/4] = 0`. picotls then skips server
verification. The scheme writer and record-reader cap are left alone: present a
single Ed25519 leaf and the Ed25519-only ClientHello negotiates within the small
record budget. **TLS is then encrypted but not authenticated.**

| Output | Version | Size | SHA-256 |
| --- | ---: | ---: | --- |
| `patch_tls.py` (TLS only) | 3201 | 1,325,892 | `92a7fb4a5d93be6145e215278a8667ceb61070ee6e600b456de69192fa7d4789` |
| `patch_owner_host.py` (TLS + owner host) | 102 | 1,329,988 | `44941d076b45172a712d1ecc323afa62d61a48df518a46cf618a1edd213a885` |

## BLE owner-host extension

Stock WBS08 formats its cloud host in code (`wbs08-bs%s.withings.net` by the
host builder at VA `0x3596c`) and has no owner-settable host item. The
`patch_owner_host.py` patch includes the TLS bypass above and adds the same
owner-host protocol over Bluetooth (WPP command `0x170`) that YOW's WBS13
firmware exposes. It is **unverified on hardware**.

- **Expansion and version.** 4096 zero bytes are inserted at the end of the
  stock application (file `0xc9378`, app-relative `0xc92f4`). The application
  grows from `0xc92f4` to `0xca2f4` (828,148 bytes), and the following sections
  and their record starts shift by 4096 bytes. The module is linked at VA
  `0xcd2f4`, the start of the expansion, and must stay within 4092 bytes because
  the last four bytes of the expansion are the version word. The output is
  1,329,988 bytes. It reports version **102** (below stock 3201), so that an
  A/B bootloader that selects the lower-version valid bank picks the patched
  bank over a stock one; WBS08 bank selection has not been traced on hardware.
- **WPP dispatcher hook.** The stock helper-chain call at VA `0x49860` (file
  `0x458e4`) is replaced by a BL to `wbs08_wpp_hook`. Command `0x170` is handled
  by `wbs08_wpp_handle`; every other command jumps to the stock helper at
  `0x4a948`.
- **Restricted command gate.** The stock restricted state accepts only
  commands `0x101`, `0x128` and `0x155`. The eight bytes at VA `0x49894` (file
  `0x45918`) are replaced with a call to `wbs08_restricted_gate`, a test of its
  result and the stock branch. The helper allows `0x155` and `0x170` and refuses
  the rest as before.
- **Owner-host command.** `wbs08_wpp_handle` implements the WBS13
  `owner_protocol` v1 operations: 0 reads the stored host, 1 writes the whole
  host, 2 starts a staged write (transfer id, mode, total length), 3 writes a
  staged chunk (id, offset, length, up to six bytes), 4 commits the staged host,
  and 5 reads a slice. Mode 0 is HTTP and 1 is HTTPS. Host names are 1 to 48
  lowercase ASCII letters, digits, hyphens and dots; labels are non-empty and do
  not start or end with a hyphen; no port is accepted.
- **Reply callback.** The reply state is placed in the stock WPP area at
  `base + 0x360` (the WPP context is `base + 0x358`). The callback is installed
  at `ctx + 0x190`; it builds the `0x170` reply with the stock reply initializer
  (`FUN_00084d1c`) and reply helper (`FUN_00048c54`, flag 1), carrying the
  operation, status, mode, host length and up to 48 host bytes.
- **Host and scheme hooks.** The stock host-builder call at VA `0x4d29c` (file
  `0x49320`) is replaced by `wbs08_host_build`. When that call is mode 1 and a
  valid owner record is stored, it copies the owner host into the output buffer
  and reports success; otherwise it calls the stock builder unchanged. The
  scheme choice inside the URL builder at VA `0x4d2a0`..`0x4d2b5` (file
  `0x49324`) becomes a branch to `wbs08_scheme_entry`, which selects
  `https://%s/%s` or `http://%s/%s` from the stored transport, falls back to the
  stock argument when no valid record exists, and continues to the stock
  `snprintf` call.
- **Storage.** The owner record is DBLIB item `0x1f0` and the staging record is
  item `0x1f1`; both are 72-byte records with a 32-bit magic (`YOW1` and `STG1`),
  a transfer id/transport/length header and a 64-byte host field. The module
  reads with `FUN_0007fba0`, updates with `FUN_0002ab70` and creates with
  `FUN_0002ab14` (update then create). The stock image does not name either item
  id; they are assumed free and not verified on a device.
- **Deviation from OpenThings.** The OpenThings patches gate writes with a
  setup-window `write_allowed` check. This module does not replicate that gate:
  a write is accepted whenever the dispatcher reaches `0x170` (the stock
  restricted gate still applies, with `0x170` added). Whether the gate matters
  on this firmware is untested.

## Build

`patch_tls.py` edits file offset `0x25e3c`, repairs the application-section
CRC (`0x14` and `0x3c`), the inner-header CRC (`0x80`), the preamble CRC (`0x28`)
and the trailer CRC (`n-4`), and prints the output SHA-256:

```sh
python3 patch_tls.py wbs08_3201_stock.bin wbs08_3201_patched.bin
```

The owner-host patch builds a small Thumb module from `owner_host.c` and
`hooks.S`, linked by `link.ld` at `0xcd2f4`, and applies it together with the
TLS bypass. It requires `arm-none-eabi-gcc`, `arm-none-eabi-ld`,
`arm-none-eabi-objcopy` and `arm-none-eabi-nm`:

```sh
sh build.sh
python3 patch_owner_host.py wbs08_3201_stock.bin wbs08_3201_owner_host.bin
```

`build.sh` checks the module fits in 4092 bytes and prints its symbols.
`patch_owner_host.py` reads the hook symbol addresses from the linked ELF,
expands the application, applies the hooks and version word, repairs every CRC
and prints the output SHA-256. The expected output is 1,329,988 bytes with
SHA-256 `44941d076b45172a712d1ecc323afa62d61a48df518a46cf618a1edd213a885`.
A different toolchain can change the module addresses and therefore the output
hash; the script warns when the output differs from this pin.

## Server

Point the patched scale at a host that serves the Withings scale protocol over
TLS 1.3 with an **Ed25519** leaf. [DexaFix](https://github.com/trueforge-org/dexafix)
ships the TLS-only image as its `WBS08/3201/df1` recipe and the owner-host image
as `WBS08/3201/df2`, and issues a per-model Ed25519 certificate for it. With the
TLS-only patch the host is still the compiled-in Withings template, so reach
the server by name redirection. With the owner-host patch the host and scheme
are set over the owner (BLE) protocol.
