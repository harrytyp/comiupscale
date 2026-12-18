#!/usr/bin/env python3
"""Selbsttest fuer die Parsing- und Sortierregeln in scripts/make_launcher_sicht.py.

Aufruf:  venv/bin/python3 tests/test_launcher_sicht_parser.py
Braucht nur die Standardbibliothek; build_html/main werden nicht ausgefuehrt.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import make_launcher_sicht as sight  # noqa: E402


def dump_with_lines(lines):
    tmp = tempfile.TemporaryDirectory()
    path = Path(tmp.name) / "dump.txt"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return tmp, sight.parse_dump(path)


def dump_from_entries(entries):
    return {"path": Path("/tmp/dump.txt"), "entries": entries}


class ParseDumpTest(unittest.TestCase):
    def test_parse_dump_valid_lines_skips_lines_without_tab_and_bare_flag(self):
        tmp, dump = dump_with_lines(
            [
                '0\tkey=state-message\ttext="Bereit"\tflag',
                "key=ignored-no-tab",
                "1\tkey=version-row-2" + "\t" + "text=1.0.10",
                "2\tonly-index-and-key",
            ]
        )
        self.addCleanup(tmp.cleanup)
        self.assertEqual(dump["path"], Path(tmp.name) / "dump.txt")
        self.assertEqual(len(dump["entries"]), 2)
        first, second = dump["entries"]
        self.assertEqual(
            first,
            {
                "index": "0",
                "key": "state-message",
                "text": '"Bereit"',
                "flag": True,
            },
        )
        self.assertEqual(second["index"], "1")
        self.assertEqual(second["key"], "version-row-2")
        self.assertEqual(second["text"], "1.0.10")


class UnquoteAndLookupTest(unittest.TestCase):
    def test_unquote_strips_quotes_and_whitespace(self):
        self.assertEqual(sight.unquote('  "Hallo Welt"  '), "Hallo Welt")
        self.assertEqual(sight.unquote("  ohne Quotes  "), "ohne Quotes")
        self.assertEqual(sight.unquote('"'), '"')

    def test_unquote_escapes(self):
        self.assertEqual(sight.unquote(r'"a\"b\nc\r\\d"'), 'a"b\nc\r\\d')

    def test_by_key_finds_entry_and_returns_none_for_missing_key(self):
        dump = dump_from_entries(
            [
                {"index": "0", "key": "eins", "text": "A"},
                {"index": "1", "key": "zwei", "text": "B"},
            ]
        )
        self.assertEqual(sight.by_key(dump, "zwei")["text"], "B")
        self.assertIsNone(sight.by_key(dump, "fehlt"))

    def test_text_of_unquotes_and_missing_key_raises_system_exit(self):
        dump = dump_from_entries(
            [
                {"index": "0", "key": "state-message", "text": '"Bereit"'},
                {"index": "1", "key": "leer"},
            ]
        )
        self.assertEqual(sight.text_of(dump, "state-message"), "Bereit")
        self.assertEqual(sight.text_of(dump, "leer"), "")
        with self.assertRaises(SystemExit):
            sight.text_of(dump, "fehlt")


class IndexedKeysTest(unittest.TestCase):
    def test_indexed_keys_sorted_ignores_foreign_prefixes_and_dedupes(self):
        dump = dump_from_entries(
            [
                {"key": "version-row-10"},
                {"key": "version-row-2"},
                {"key": "version-row-2"},
                {"key": "version-row-x"},
                {"key": "other-row-3"},
                {"key": "prefix-version-row-4"},
                {"key": "version-row-"},
                {"index": "0"},
            ]
        )
        self.assertEqual(sight.indexed_keys(dump, "version-row-"), [2, 10])


VERSION_DUMP_LINES = [
    '0\tkey=state-message\ttext="Bereit"',
    "1\tkey=version-row-2\ttext=1.0.10 · 2026-01-02 · 123456 Bytes · Basis + HD",
    '2\tkey=version-meta-2\ttext="Notizen: https://example.invalid/notes"',
    "3\tkey=version-installed\tpath=tree/version-item-2/state",
    "4\tkey=version-selected\tpath=tree/version-item-2/state",
    '5\tkey=version-unavailable\tpath=tree/version-item-2/state\ttext="gesperrt\\nGrund"',
]


class ParseVersionsTest(unittest.TestCase):
    def test_parse_versions_full_row(self):
        tmp, dump = dump_with_lines(VERSION_DUMP_LINES)
        self.addCleanup(tmp.cleanup)
        message, rows = sight.parse_versions(dump)
        self.assertEqual(message, "Bereit")
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["version"], "1.0.10")
        self.assertEqual(row["date"], "2026-01-02")
        self.assertEqual(row["size"], "123456")
        self.assertEqual(row["components"], "Basis + HD")
        self.assertEqual(row["notes_url"], "https://example.invalid/notes")
        self.assertTrue(row["installed"])
        self.assertTrue(row["selected"])
        self.assertEqual(row["unavailable"], "gesperrt\nGrund")
        self.assertEqual(row["meta"], "Notizen: https://example.invalid/notes")

    def test_parse_versions_wrong_field_count_raises_system_exit(self):
        lines = [
            '0\tkey=state-message\ttext="Bereit"',
            "1\tkey=version-row-1\ttext=1.0.10 · 2026-01-02 · 123456 Bytes",
            '2\tkey=version-meta-1\ttext="Notizen: https://example.invalid/notes"',
        ]
        tmp, dump = dump_with_lines(lines)
        self.addCleanup(tmp.cleanup)
        with self.assertRaises(SystemExit):
            sight.parse_versions(dump)

    def test_parse_versions_missing_notes_url_raises_system_exit(self):
        lines = [
            '0\tkey=state-message\ttext="Bereit"',
            "1\tkey=version-row-1\ttext=1.0.10 · 2026-01-02 · 123456 Bytes · Basis",
            '2\tkey=version-meta-1\ttext="keine Quellenangabe"',
        ]
        tmp, dump = dump_with_lines(lines)
        self.addCleanup(tmp.cleanup)
        with self.assertRaises(SystemExit):
            sight.parse_versions(dump)

    def test_parse_versions_without_rows_raises_system_exit(self):
        tmp, dump = dump_with_lines(['0\tkey=state-message\ttext="Leer"'])
        self.addCleanup(tmp.cleanup)
        with self.assertRaises(SystemExit):
            sight.parse_versions(dump)


class ParseEngineTest(unittest.TestCase):
    def test_parse_engine_row_and_platforms(self):
        tmp, dump = dump_with_lines(
            [
                '0\tkey=state-message\ttext="Engine bereit"',
                "1\tkey=engine-row-3\ttext=v0.0.75 · 2026-02-03 · linux/macos",
                '2\tkey=engine-meta-3\ttext="Notizen: https://example.invalid/engine"',
                "3\tkey=engine-installed\tpath=tree/engine-item-3/state",
                "4\tkey=engine-selected\tpath=tree/engine-item-3/state",
                '5\tkey=engine-unavailable\tpath=tree/engine-item-3/state\ttext="Hinweis"',
            ]
        )
        self.addCleanup(tmp.cleanup)
        message, rows = sight.parse_engine(dump)
        self.assertEqual(message, "Engine bereit")
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["version"], "v0.0.75")
        self.assertEqual(row["date"], "2026-02-03")
        self.assertEqual(row["platforms"], ["linux", "macos"])
        self.assertEqual(row["platforms_text"], "linux/macos")
        self.assertEqual(row["notes_url"], "https://example.invalid/engine")
        self.assertTrue(row["installed"])
        self.assertTrue(row["selected"])
        self.assertEqual(row["unavailable"], "Hinweis")


class ParseDeltaTest(unittest.TestCase):
    def test_parse_delta_packages_and_keine(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "delta.txt"
            path.write_text(
                "\n".join(
                    [
                        "",
                        "DELTA\t1.0.10\tupdate\tpaket-a,paket-b",
                        "DELTA\t1.0.6\tdowngrade\tkeine",
                        "   ",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            delta = sight.parse_delta(path)
        self.assertEqual(
            delta["1.0.10"],
            {"kind": "update", "packages": ["paket-a", "paket-b"], "payload": "paket-a,paket-b"},
        )
        self.assertEqual(
            delta["1.0.6"],
            {"kind": "downgrade", "packages": [], "payload": "keine"},
        )

    def test_parse_delta_invalid_line_raises_system_exit(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "delta.txt"
            path.write_text("DELTA\t1.0.10\tupdate\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                sight.parse_delta(path)


class EscAndSortTest(unittest.TestCase):
    def test_esc_escapes_special_characters(self):
        self.assertEqual(
            sight.esc('<a & "b" \'c\'>'),
            "&lt;a &amp; &quot;b&quot; &#x27;c&#x27;&gt;",
        )

    def test_version_sort_key_numeric_parts(self):
        self.assertGreater(
            sight.version_sort_key("1.0.10"), sight.version_sort_key("1.0.9")
        )
        self.assertLess(
            sight.version_sort_key("0.0.9"), sight.version_sort_key("0.0.10")
        )
        self.assertEqual(sight.version_sort_key("1.2.3"), (1, 2, 3))

    def test_engine_sort_key_strips_v_and_compares_numerically(self):
        self.assertEqual(sight.engine_sort_key("v0.0.75"), (0, 0, 75))
        self.assertLess(sight.engine_sort_key("v0.0.9"), sight.engine_sort_key("v0.0.10"))
        self.assertEqual(sight.engine_sort_key("0.0.50"), sight.engine_sort_key("v0.0.50"))


class CellTest(unittest.TestCase):
    def test_delta_cell_examples(self):
        self.assertEqual(
            sight.delta_cell({"kind": "error", "packages": [], "payload": "a<b"}),
            '<span class="warn">gesperrt: a&lt;b</span>',
        )
        self.assertEqual(
            sight.delta_cell({"kind": "update", "packages": [], "payload": "keine"}),
            '<span class="ok">keine</span>',
        )
        self.assertEqual(
            sight.delta_cell({"kind": "update", "packages": ["a", "b"], "payload": "a,b"}),
            '<code>a</code>, <code>b</code> <span class="sub">(update)</span>',
        )
        self.assertEqual(
            sight.delta_cell({"kind": "downgrade", "packages": ["a"], "payload": "a"}),
            'volles Rezept: <code>a</code> <span class="sub">(downgrade)</span>',
        )

    def test_status_cell_examples(self):
        self.assertEqual(
            sight.status_cell(
                {"installed": True, "selected": False, "unavailable": None}
            ),
            '<span class="ok">installiert</span>',
        )
        self.assertEqual(
            sight.status_cell(
                {"installed": False, "selected": True, "unavailable": None}
            ),
            '<span class="ok">gewählt</span>',
        )
        self.assertEqual(
            sight.status_cell(
                {"installed": True, "selected": True, "unavailable": "a<b"}
            ),
            '<span class="ok">installiert</span><br>'
            '<span class="ok">gewählt</span><br>'
            '<span class="warn">a&lt;b</span>',
        )
        self.assertEqual(
            sight.status_cell(
                {"installed": False, "selected": False, "unavailable": None}
            ),
            '<span class="sub">auswählbar</span>',
        )


if __name__ == "__main__":
    unittest.main()
