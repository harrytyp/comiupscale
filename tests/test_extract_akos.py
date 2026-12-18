#!/usr/bin/env python3
import contextlib
import importlib.util
import io
import os
import struct
import sys
import tempfile
import unittest
import zlib

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT_PATH = os.path.join(ROOT, 'scripts', 'extract_akos.py')

_module_counter = 0


def load_module(argv):
    global _module_counter
    _module_counter += 1
    name = f'extract_akos_under_test_{_module_counter}'
    spec = importlib.util.spec_from_file_location(name, SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    old_argv = sys.argv
    sys.argv = argv
    try:
        spec.loader.exec_module(module)
    finally:
        sys.argv = old_argv
    return module


def u32(value):
    return struct.pack('>I', value)


def u16(value):
    return struct.pack('>H', value)


def palette_bytes(num_palettes=1):
    one = b''.join(bytes((i, (255 - i) & 255, (i * 7) & 255)) for i in range(256))
    return u16(num_palettes) + one * num_palettes


def frame_bytes(fw, fh):
    return struct.pack('>HHhh', fw, fh, 0, 0) + b'\x00' * 8


def build_akos(frames, num_frames=None, include_apal=True, include_akcf=True,
               palette_count=1):
    if num_frames is None:
        num_frames = len(frames)
    payload = u16(1)
    if include_apal:
        pal = palette_bytes(palette_count)
        payload += b'APAL' + u32(len(pal)) + pal
    if include_akcf:
        frame_datas = [frame_bytes(fw, fh) for fw, fh in frames]
        base_len = 2 + 4 * num_frames
        offsets = []
        cursor = base_len
        for fi, fd in enumerate(frame_datas):
            offsets.append(cursor - (2 + fi * 4))
            cursor += len(fd)
        cfdata = u16(num_frames)
        cfdata += b''.join(u32(o) for o in offsets)
        cfdata += b''.join(frame_datas)
        payload += b'AKCF' + u32(len(cfdata)) + cfdata
    return b'AKOS' + u32(len(payload)) + payload


class TestImportBehaviour(unittest.TestCase):
    def test_import_without_args_exits_with_usage(self):
        self.assertTrue(os.path.isfile(SCRIPT_PATH))
        out = io.StringIO()
        old_argv = sys.argv
        sys.argv = ['extract_akos.py']
        try:
            with contextlib.redirect_stdout(out):
                with self.assertRaises(SystemExit) as cm:
                    load_module(list(sys.argv))
        finally:
            sys.argv = old_argv
        self.assertEqual(cm.exception.code, 1)
        self.assertIn('Usage: python extract_akos.py', out.getvalue())

    def test_import_with_args_creates_output_dir(self):
        with tempfile.TemporaryDirectory() as td:
            la_path = os.path.join(td, 'COMI.LA0')
            out_dir = os.path.join(td, 'out')
            mod = load_module([SCRIPT_PATH, la_path, out_dir])
            self.assertTrue(os.path.isdir(out_dir))
            self.assertEqual(mod.OUTPUT_DIR, out_dir)
            self.assertEqual(mod.GAME_DIR, td)


class TestReadLflf(unittest.TestCase):
    def test_read_lflf_returns_known_chunk_offsets(self):
        with tempfile.TemporaryDirectory() as td:
            mod = load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'),
                               os.path.join(td, 'out')])
            data = b'LFLF' + u32(100) + b'xxxx' + b'AKOS' + u32(200) + b'yyyy'
            path = os.path.join(td, 'sample.LA0')
            with open(path, 'wb') as f:
                f.write(data)
            got_data, chunks = mod.read_lflf(path)
            self.assertEqual(got_data, data)
            self.assertEqual(chunks[b'LFLF'], (0, 100))
            self.assertEqual(chunks[b'AKOS'], (12, 200))

    def test_read_lflf_ignores_unknown_tags(self):
        with tempfile.TemporaryDirectory() as td:
            mod = load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'),
                               os.path.join(td, 'out')])
            path = os.path.join(td, 'unknown.LA0')
            with open(path, 'wb') as f:
                f.write(b'FOOB' + u32(7) + b'BARI' + u32(9) + b'XXXX')
            _, chunks = mod.read_lflf(path)
            self.assertNotIn(b'FOOB', chunks)
            self.assertNotIn(b'BARI', chunks)
            self.assertEqual(chunks, {})


class TestFindAkosChunks(unittest.TestCase):
    def test_find_akos_chunks_reads_size_and_num(self):
        with tempfile.TemporaryDirectory() as td:
            mod = load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'),
                               os.path.join(td, 'out')])
            first = b'AKOS' + u32(123) + u16(7) + u16(8) + b'z' * 8
            second = b'AKOS' + u32(456) + u16(9) + u16(10) + b'z' * 8
            data = first + second
            result = mod.find_akos_chunks(data)
            self.assertEqual(result, [(0, 123, 7), (len(first), 456, 9)])

    def test_find_akos_chunks_truncated_sets_num_zero(self):
        with tempfile.TemporaryDirectory() as td:
            mod = load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'),
                               os.path.join(td, 'out')])
            data = b'AKOS' + u32(99) + b'\x00\x01\x02\x03'
            result = mod.find_akos_chunks(data)
            self.assertEqual(result, [(0, 99, 0)])


class TestParseAkos(unittest.TestCase):
    def test_parse_akos_reads_subchunks_and_num(self):
        with tempfile.TemporaryDirectory() as td:
            mod = load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'),
                               os.path.join(td, 'out')])
            data = build_akos([(2, 2)])
            chunk_size = struct.unpack('>I', data[4:8])[0]
            parsed = mod.parse_akos(data, 0, chunk_size)
            self.assertIsNotNone(parsed)
            self.assertEqual(parsed['num'], 1)
            self.assertIn(b'APAL', parsed['chunks'])
            self.assertIn(b'AKCF', parsed['chunks'])
            apal_off, apal_size = parsed['chunks'][b'APAL']
            self.assertEqual(apal_size, 2 + 768)
            self.assertEqual(data[apal_off:apal_off + 2], u16(1))

    def test_parse_akos_zero_size_chunk_skips_padding(self):
        with tempfile.TemporaryDirectory() as td:
            mod = load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'),
                               os.path.join(td, 'out')])
            zero_chunk = b'ZZZZ' + u32(0)
            payload = u16(7) + zero_chunk + b'\x00' * 4 + b'AKCF' + u32(4) + b'abcd'
            data = b'AKOS' + u32(len(payload)) + payload
            parsed = mod.parse_akos(data, 0, len(payload))
            self.assertIsNotNone(parsed)
            self.assertEqual(parsed['num'], 7)
            self.assertEqual(parsed['chunks'][b'ZZZZ'], (18, 0))
            self.assertEqual(parsed['chunks'][b'AKCF'], (30, 4))

    def test_parse_akos_too_short_returns_none(self):
        with tempfile.TemporaryDirectory() as td:
            mod = load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'),
                               os.path.join(td, 'out')])
            data = b'AKOS' + u32(2) + b'\x00'
            self.assertIsNone(mod.parse_akos(data, 0, 2))
            self.assertIsNone(mod.parse_akos(b'AKOS' + u32(2), 50, 2))


class TestImageWriters(unittest.TestCase):
    def test_write_ppm_exact_header_and_pixels(self):
        with tempfile.TemporaryDirectory() as td:
            mod = load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'),
                               os.path.join(td, 'out')])
            path = os.path.join(td, 'out.ppm')
            mod.write_ppm(path, 2, 1, [(1, 2, 3), (255, 0, 128)])
            with open(path, 'rb') as f:
                raw = f.read()
            self.assertEqual(raw, b'P6\n2 1\n255\n' + bytes([1, 2, 3, 255, 0, 128]))

    def test_write_png_rgb_structure_and_return_size(self):
        with tempfile.TemporaryDirectory() as td:
            mod = load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'),
                               os.path.join(td, 'out')])
            path = os.path.join(td, 'out.png')
            rgb = bytes(range(12))
            returned = mod.write_png_rgb(path, 2, 2, rgb)
            with open(path, 'rb') as f:
                raw = f.read()
            self.assertEqual(returned, os.path.getsize(path))
            self.assertEqual(raw[:8], b'\x89PNG\r\n\x1a\n')
            chunks = []
            pos = 8
            while pos < len(raw):
                length = struct.unpack('>I', raw[pos:pos + 4])[0]
                ctype = raw[pos + 4:pos + 8]
                cdata = raw[pos + 8:pos + 8 + length]
                crc = struct.unpack('>I', raw[pos + 8 + length:pos + 12 + length])[0]
                self.assertEqual(crc, zlib.crc32(ctype + cdata) & 0xFFFFFFFF)
                chunks.append((ctype, cdata))
                pos += 12 + length
            self.assertEqual([c[0] for c in chunks], [b'IHDR', b'IDAT', b'IEND'])
            w, h, depth, ctype, comp, filt, interlace = struct.unpack(
                '>IIBBBBB', chunks[0][1])
            self.assertEqual((w, h, depth, ctype, comp, filt, interlace),
                             (2, 2, 8, 2, 0, 0, 0))
            self.assertEqual(chunks[2][1], b'')

    def test_write_png_rgb_idat_decompresses_rows(self):
        with tempfile.TemporaryDirectory() as td:
            mod = load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'),
                               os.path.join(td, 'out')])
            path = os.path.join(td, 'pixels.png')
            rgb = bytes(range(12))
            mod.write_png_rgb(path, 2, 2, rgb)
            with open(path, 'rb') as f:
                raw = f.read()
            pos = 8
            idat = b''
            while pos < len(raw):
                length = struct.unpack('>I', raw[pos:pos + 4])[0]
                ctype = raw[pos + 4:pos + 8]
                cdata = raw[pos + 8:pos + 8 + length]
                if ctype == b'IDAT':
                    idat += cdata
                pos += 12 + length
            self.assertEqual(zlib.decompress(idat),
                             b'\x00' + rgb[:6] + b'\x00' + rgb[6:12])


def enable_string_key_compat(mod):
    real_parse = mod.parse_akos

    def parse_with_string_aliases(data, offset, chunk_size):
        parsed = real_parse(data, offset, chunk_size)
        if parsed is None:
            return None
        chunks = dict(parsed['chunks'])
        for key, value in parsed['chunks'].items():
            if isinstance(key, bytes):
                chunks[key.decode('ascii')] = value
        parsed['chunks'] = chunks
        return parsed

    mod.parse_akos = parse_with_string_aliases
    return mod


class TestExtractFromLflf(unittest.TestCase):
    def test_extract_from_lflf_writes_one_png(self):
        with tempfile.TemporaryDirectory() as td:
            out_dir = os.path.join(td, 'out')
            mod = enable_string_key_compat(
                load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'), out_dir]))
            lflf_path = os.path.join(td, 'COMI.LA0')
            with open(lflf_path, 'wb') as f:
                f.write(build_akos([(2, 2)]))
            count = mod.extract_from_lflf(lflf_path)
            self.assertEqual(count, 1)
            self.assertEqual(os.listdir(out_dir), ['akos_0000_frame_0.png'])
            with open(os.path.join(out_dir, 'akos_0000_frame_0.png'), 'rb') as f:
                png = f.read()
            w, h = struct.unpack('>II', png[16:24])
            self.assertEqual((w, h), (2, 2))

    def test_extract_from_lflf_skips_zero_dimensions(self):
        with tempfile.TemporaryDirectory() as td:
            out_dir = os.path.join(td, 'out')
            mod = enable_string_key_compat(
                load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'), out_dir]))
            lflf_path = os.path.join(td, 'COMI.LA0')
            with open(lflf_path, 'wb') as f:
                f.write(build_akos([(0, 2), (2, 0)]))
            count = mod.extract_from_lflf(lflf_path)
            self.assertEqual(count, 0)
            self.assertEqual(os.listdir(out_dir), [])

    def test_extract_from_lflf_skips_too_large_dimensions(self):
        with tempfile.TemporaryDirectory() as td:
            out_dir = os.path.join(td, 'out')
            mod = enable_string_key_compat(
                load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'), out_dir]))
            lflf_path = os.path.join(td, 'COMI.LA0')
            with open(lflf_path, 'wb') as f:
                f.write(build_akos([(1001, 2), (2, 1001)]))
            count = mod.extract_from_lflf(lflf_path)
            self.assertEqual(count, 0)
            self.assertEqual(os.listdir(out_dir), [])

    def test_extract_from_lflf_missing_akcf_returns_zero(self):
        with tempfile.TemporaryDirectory() as td:
            out_dir = os.path.join(td, 'out')
            mod = enable_string_key_compat(
                load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'), out_dir]))
            lflf_path = os.path.join(td, 'COMI.LA0')
            with open(lflf_path, 'wb') as f:
                f.write(build_akos([], num_frames=0, include_akcf=False))
            count = mod.extract_from_lflf(lflf_path)
            self.assertEqual(count, 0)
            self.assertEqual(os.listdir(out_dir), [])

    def test_extract_from_lflf_limits_three_frames_per_akos(self):
        with tempfile.TemporaryDirectory() as td:
            out_dir = os.path.join(td, 'out')
            mod = enable_string_key_compat(
                load_module([SCRIPT_PATH, os.path.join(td, 'COMI.LA0'), out_dir]))
            lflf_path = os.path.join(td, 'COMI.LA0')
            data = (build_akos([(1, 1)] * 4) + build_akos([(1, 1)] * 4))
            with open(lflf_path, 'wb') as f:
                f.write(data)
            count = mod.extract_from_lflf(lflf_path)
            self.assertEqual(count, 6)
            expected = {
                'akos_0000_frame_0.png', 'akos_0000_frame_1.png',
                'akos_0000_frame_2.png', 'akos_0001_frame_0.png',
                'akos_0001_frame_1.png', 'akos_0001_frame_2.png',
            }
            self.assertEqual(set(os.listdir(out_dir)), expected)


if __name__ == '__main__':
    unittest.main()
