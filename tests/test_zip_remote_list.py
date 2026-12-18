#!/usr/bin/env python3
import os
import struct
import sys
import unittest
from unittest import mock

SCRIPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import zip_remote_list as z


def cd_entry(name, extra=b"", comment=b"", prefix=b"PK\x01\x02"):
    if isinstance(name, str):
        name = name.encode("utf-8")
    nlen, xlen, clen = len(name), len(extra), len(comment)
    head = struct.pack(
        "<4s6HIIIHHH",
        prefix,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        nlen,
        xlen,
        clen,
    )
    return head + b"\x00" * 12 + name + extra + comment


def eocd(cd_size, cd_offset, extra=b""):
    rec = struct.pack(
        "<4s4H2IH",
        z.EOCD,
        0,
        0,
        0,
        0,
        cd_size,
        cd_offset,
        0,
    )
    return rec + extra


def locator(z64_offset):
    return struct.pack("<4sIQI", z.ZIP64_LOCATOR, 0, z64_offset, 1)


def z64_eocd(cd_size, cd_offset, prefix=z.ZIP64_EOCD):
    buf = bytearray(56)
    buf[0:4] = prefix
    struct.pack_into("<QQ", buf, 40, cd_size, cd_offset)
    return bytes(buf)


class FakeResponse:
    def __init__(self, body=b"", status=206, headers=None):
        self._body = body
        self.status = status
        self.headers = headers if headers is not None else {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return self._body


class EntriesTest(unittest.TestCase):
    def test_two_entries_in_order(self):
        cd = cd_entry("alpha.txt") + cd_entry("beta.txt")
        self.assertEqual(z.entries(cd), ["alpha.txt", "beta.txt"])

    def test_third_block_with_wrong_prefix_ignored(self):
        cd = (
            cd_entry("alpha.txt")
            + cd_entry("beta.txt")
            + cd_entry("gamma.txt", prefix=b"XX\x01\x02")
        )
        self.assertEqual(z.entries(cd), ["alpha.txt", "beta.txt"])

    def test_invalid_utf8_replaced(self):
        cd = cd_entry(b"bad\xff.txt")
        self.assertEqual(z.entries(cd), ["bad\ufffd.txt"])

    def test_extra_and_comment_skipped(self):
        cd = (
            cd_entry("first.bin", extra=b"EXTRADATA", comment=b"COMMENT")
            + cd_entry("second.bin")
        )
        self.assertEqual(z.entries(cd), ["first.bin", "second.bin"])

    def test_buffer_shorter_than_46_returns_empty(self):
        self.assertEqual(z.entries(b"PK\x01\x02" + b"\x00" * 30), [])


class CentralDirectoryTest(unittest.TestCase):
    def test_simple_eocd_returns_second_fetch(self):
        size = 1000
        tail = eocd(5, 12) + b"\x00" * (44 - 22)
        tail_start = max(0, size - 65557)
        with mock.patch.object(z, "fetch", side_effect=[tail, b"CDATA"]) as fetch:
            self.assertEqual(z.central_directory("http://example.invalid/x.zip", size), b"CDATA")
        self.assertEqual(fetch.call_args_list[0], mock.call("http://example.invalid/x.zip", tail_start, size - 1))
        self.assertEqual(fetch.call_args_list[1], mock.call("http://example.invalid/x.zip", 12, 12 + 5 - 1))

    def test_tail_start_clamped_for_small_size(self):
        size = 100
        tail = eocd(0, 0)
        with mock.patch.object(z, "fetch", side_effect=[tail, b""]) as fetch:
            self.assertEqual(z.central_directory("http://example.invalid/x.zip", size), b"")
        self.assertEqual(fetch.call_args_list[0], mock.call("http://example.invalid/x.zip", 0, 99))

    def test_missing_eocd_raises(self):
        with mock.patch.object(z, "fetch", return_value=b"no end record here"):
            with self.assertRaisesRegex(RuntimeError, "EOCD nicht gefunden"):
                z.central_directory("http://example.invalid/x.zip", 100)

    def test_zip64_without_locator_raises(self):
        tail = eocd(0xFFFFFFFF, 0xFFFFFFFF)
        with mock.patch.object(z, "fetch", return_value=tail):
            with self.assertRaisesRegex(RuntimeError, "ZIP64-Locator nicht gefunden"):
                z.central_directory("http://example.invalid/x.zip", 100)

    def test_zip64_path_uses_record(self):
        z64_off = 111
        tail = locator(z64_off) + eocd(0xFFFFFFFF, 0xFFFFFFFF)
        record = z64_eocd(7, 222)
        with mock.patch.object(z, "fetch", side_effect=[tail, record, b"ZIPPED"]) as fetch:
            self.assertEqual(z.central_directory("http://example.invalid/x.zip", 100), b"ZIPPED")
        self.assertEqual(fetch.call_args_list[1], mock.call("http://example.invalid/x.zip", z64_off, z64_off + 55))
        self.assertEqual(fetch.call_args_list[2], mock.call("http://example.invalid/x.zip", 222, 222 + 7 - 1))

    def test_zip64_bad_prefix_raises(self):
        tail = locator(111) + eocd(0xFFFFFFFF, 0xFFFFFFFF)
        record = z64_eocd(7, 222, prefix=b"BAD!")
        with mock.patch.object(z, "fetch", side_effect=[tail, record]):
            with self.assertRaisesRegex(RuntimeError, "ZIP64-EOCD nicht gefunden"):
                z.central_directory("http://example.invalid/x.zip", 100)


class RemoteSizeTest(unittest.TestCase):
    def test_returns_int_content_length(self):
        resp = FakeResponse(headers={"Content-Length": "1234"})
        with mock.patch.object(z.urllib.request, "urlopen", return_value=resp):
            self.assertEqual(z.remote_size("http://example.invalid/x.zip"), 1234)

    def test_missing_content_length_raises(self):
        resp = FakeResponse(headers={})
        with mock.patch.object(z.urllib.request, "urlopen", return_value=resp):
            with self.assertRaisesRegex(RuntimeError, "Content-Length fehlt"):
                z.remote_size("http://example.invalid/x.zip")


class FetchTest(unittest.TestCase):
    def test_status_200_with_start_positive_raises(self):
        resp = FakeResponse(body=b"whole file", status=200)
        with mock.patch.object(z.urllib.request, "urlopen", return_value=resp):
            with self.assertRaisesRegex(RuntimeError, "Server ignoriert Range"):
                z.fetch("http://example.invalid/x.zip", 10, 20)

    def test_status_200_with_start_zero_allowed(self):
        resp = FakeResponse(body=b"head", status=200)
        with mock.patch.object(z.urllib.request, "urlopen", return_value=resp):
            self.assertEqual(z.fetch("http://example.invalid/x.zip", 0, 3), b"head")

    def test_range_header_and_body(self):
        resp = FakeResponse(body=b"part", status=206)
        with mock.patch.object(z.urllib.request, "urlopen", return_value=resp) as urlopen:
            self.assertEqual(z.fetch("http://example.invalid/x.zip", 5, 8), b"part")
        req = urlopen.call_args[0][0]
        self.assertEqual(req.get_header("Range"), "bytes=5-8")


if __name__ == "__main__":
    unittest.main(verbosity=2)
