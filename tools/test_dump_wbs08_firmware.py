"""Synthetic WBS08 backup tests; no serial connection or vendor image needed."""

import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zlib

import dump_wbs08_firmware as dump
from dump_wbs08_firmware import HEADER_SIZE, TRAILER_SIZE


def make_slot(number, base, components):
    end = HEADER_SIZE
    parts = []
    for name, size, version in components:
        crc = zlib.crc32(bytes([0xAB]) * size)
        parts.append(dict(name=name, offset=end, size=size, version=version, crc32=crc))
        end += size
    return dict(slot=number, base=base, end=end, components=parts), end + TRAILER_SIZE


def read_from(source):
    def read(port, address, size, *unused):
        offset = address - 0x18000
        return source[offset:offset + size]
    return read


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.slot, self.size = make_slot(1, 0x18000, (
            ("app", 0x2000, 1311),
            ("bootloader", 0x1000, 2),
            ("wifi2", 0x800, 1),
            ("bluetooth2", 0x400, 0),
        ))
        header = bytearray(HEADER_SIZE)
        struct.pack_into("<II", header, 0, self.size, 1)
        struct.pack_into("<I", header, 0x28, zlib.crc32(bytes(header[:0x28])))
        payload = b"".join(bytes([0xAB]) * part["size"] for part in self.slot["components"])
        body = bytes(header) + payload
        self.source = body + struct.pack("<I", zlib.crc32(body))
        self.assertEqual(len(self.source), self.size)

    def test_complete_image_verifies_components_and_container(self):
        digest, known = dump.verify_image(self.source, self.slot)
        self.assertEqual(len(digest), 64)
        self.assertTrue(known)

    def test_component_crc_failure_never_publishes(self):
        for part in self.slot["components"]:
            with self.subTest(component=part["name"]):
                damaged = bytearray(self.source)
                damaged[part["offset"]] ^= 1
                with self.assertRaisesRegex(dump.DumpError, "CRC mismatch"):
                    dump.verify_image(bytes(damaged), self.slot)

    def test_whole_image_crc_failure_never_publishes(self):
        damaged = bytearray(self.source)
        damaged[-1] ^= 1
        with self.assertRaisesRegex(dump.DumpError, "whole-image CRC mismatch"):
            dump.verify_image(bytes(damaged), self.slot)

    def test_short_image_and_bad_header_are_rejected(self):
        with self.assertRaises(dump.DumpError):
            dump.verify_image(self.source[:HEADER_SIZE - 1], self.slot)
        bad = bytearray(self.source)
        bad[84] ^= 1
        with self.assertRaises(dump.DumpError):
            dump.verify_image(bytes(bad), self.slot)

    def test_dump_state_parses_the_wbs08_layout(self):
        slot2, size2 = make_slot(2, 0x20C000, (
            ("app", 0x2000, 1311),
            ("bootloader", 0x1000, 2),
            ("wifi2", 0x800, 1),
            ("bluetooth2", 0x400, 0),
        ))
        lines = [f"Firmware 1 addr=0x{self.slot['base']:X}:".encode()]
        for part in self.slot["components"]:
            lines.append(f"{part['name']}.offset=0x{part['offset']:X}".encode())
            lines.append(f"{part['name']}.size=0x{part['size']:X}".encode())
            lines.append(f"{part['name']}.version={part['version']}".encode())
            lines.append(f"{part['name']}.crc=0x{part['crc32']:08X}".encode())
            lines.append(f"{part['name']} crc is valid=yes".encode())
        lines.append(f"Firmware 2 addr=0x{slot2['base']:X}:".encode())
        for part in slot2["components"]:
            lines.append(f"{part['name']}.offset=0x{part['offset']:X}".encode())
            lines.append(f"{part['name']}.size=0x{part['size']:X}".encode())
            lines.append(f"{part['name']}.version={part['version']}".encode())
            lines.append(f"{part['name']}.crc=0x{part['crc32']:08X}".encode())
            lines.append(f"{part['name']} crc is valid=yes".encode())
        lines.append(b"")
        reply = b"\r\n".join(lines) + b"\r\nshell>"
        slots = dump.parse_state(reply)
        self.assertEqual([s["slot"] for s in slots], [1, 2])
        self.assertEqual(slots[0]["components"][0]["name"], "app")
        self.assertEqual(slots[1]["base"], slot2["base"])

    def test_parse_state_refuses_unknown_layout(self):
        reply = b"Firmware 1 addr=0x00018000:\r\napp.offset=0x84\r\nshell>"
        with self.assertRaises(dump.DumpError):
            dump.parse_state(reply)

    def test_resume_after_failure_verifies_and_publishes(self):
        args = argparse.Namespace(gap_ms=0, timeout=1, chunk=512, retries=2)
        calls = []

        def read(port, address, size, *unused):
            calls.append((address, size))
            offset = address - 0x18000
            if len(calls) == 3:
                raise dump.DumpError("timed out waiting for shell prompt")
            return self.source[offset:offset + size]

        with tempfile.TemporaryDirectory() as temp, \
                patch.object(dump, "read_dump", side_effect=read), redirect_stdout(io.StringIO()):
            directory = Path(temp)
            name = f"wbs08_fw{self.slot['slot']}_v1311.bin"
            with self.assertRaises(dump.DumpError):
                dump.dump_slot(None, directory, self.slot, args)
            partial = directory / (name + ".part")
            self.assertEqual(partial.read_bytes(), self.source[:512])
            self.assertFalse((directory / name).exists())
            result = dump.dump_slot(None, directory, self.slot, args)
            self.assertEqual(Path(result["file"]).read_bytes(), self.source)
            self.assertFalse(partial.exists())
            self.assertEqual(calls.count((0x18000, 512)), 2)

    def test_crc_failure_keeps_partial_never_publishes_bin(self):
        damaged = bytearray(self.source)
        damaged[-1] ^= 1
        args = argparse.Namespace(gap_ms=0, timeout=1, chunk=512, retries=2)
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(dump, "read_dump", side_effect=read_from(bytes(damaged))), redirect_stdout(io.StringIO()):
            directory = Path(temp)
            name = f"wbs08_fw{self.slot['slot']}_v1311.bin"
            with self.assertRaisesRegex(dump.DumpError, "whole-image CRC mismatch"):
                dump.dump_slot(None, directory, self.slot, args)
            self.assertFalse((directory / name).exists())
            self.assertTrue((directory / (name + ".part")).exists())

    def test_resume_when_metadata_exists_without_partial(self):
        args = argparse.Namespace(gap_ms=0, timeout=1, chunk=512, retries=2)
        identity = dict(model="WBS08", base=self.slot["base"], size=self.size,
                        header=self.source[:dump.HEADER_SIZE].hex(), chunk=args.chunk,
                        components=self.slot["components"])
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(dump, "read_dump", side_effect=read_from(self.source)), redirect_stdout(io.StringIO()):
            directory = Path(temp)
            name = f"wbs08_fw{self.slot['slot']}_v1311.bin"
            metadata = directory / (name + ".part.json")
            metadata.write_text(json.dumps(dict(identity, base=0x20C000)))
            with patch.object(dump, "read_dump", return_value=self.source[:dump.HEADER_SIZE]), \
                    self.assertRaisesRegex(dump.DumpError, "parameters/header differ"):
                dump.dump_slot(None, directory, self.slot, args)
            self.assertFalse((directory / (name + ".part")).exists())

    def test_resume_refuses_partial_without_metadata(self):
        args = argparse.Namespace(gap_ms=0, timeout=1, chunk=512, retries=2)
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(dump, "read_dump", side_effect=read_from(self.source)), redirect_stdout(io.StringIO()):
            directory = Path(temp)
            name = f"wbs08_fw{self.slot['slot']}_v1311.bin"
            partial = directory / (name + ".part")
            partial.write_bytes(self.source[:128])
            with self.assertRaisesRegex(dump.DumpError, "no metadata"):
                dump.dump_slot(None, directory, self.slot, args)


if __name__ == "__main__":
    unittest.main()
