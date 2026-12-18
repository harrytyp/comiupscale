#!/usr/bin/env python3
"""Tests fuer scripts/make_launcher_sicht.py mit temporaeren Fixture-Dumps.

Aufruf: python3 tests/test_make_launcher_sicht.py
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "make_launcher_sicht.py"

spec = importlib.util.spec_from_file_location("make_launcher_sicht", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def quoted(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
    )
    return f'"{escaped}"'


def dump_text(entries: list[tuple[int, list[str]]]) -> str:
    if not entries:
        return ""
    return "\n".join("\t".join([str(idx), *fields]) for idx, fields in entries) + "\n"


def version_fixture_lines(message: str, rows: list[dict]) -> str:
    entries: list[tuple[int, list[str]]] = [
        (0, ["key=state-message", f"text={quoted(message)}"])
    ]
    next_idx = 1
    for row in rows:
        index = row["index"]
        entries.append(
            (
                next_idx,
                [f"key=version-row-{index}", f"text={quoted(row['row_text'])}"],
            )
        )
        next_idx += 1
        entries.append(
            (
                next_idx,
                [f"key=version-meta-{index}", f"text={quoted(row['meta'])}"],
            )
        )
        next_idx += 1
        if row.get("installed"):
            entries.append(
                (
                    next_idx,
                    [
                        "key=version-installed",
                        f"path={quoted(f'/store/version-item-{index}/bin')}",
                    ],
                )
            )
            next_idx += 1
        if row.get("selected"):
            entries.append(
                (
                    next_idx,
                    [
                        "key=version-selected",
                        f"path={quoted(f'/store/version-item-{index}/bin')}",
                    ],
                )
            )
            next_idx += 1
        if row.get("unavailable") is not None:
            entries.append(
                (
                    next_idx,
                    [
                        "key=version-unavailable",
                        f"path={quoted(f'/store/version-item-{index}/bin')}",
                        f"text={quoted(row['unavailable'])}",
                    ],
                )
            )
            next_idx += 1
    return dump_text(entries)


def engine_fixture_lines(message: str, rows: list[dict]) -> str:
    entries: list[tuple[int, list[str]]] = [
        (0, ["key=state-message", f"text={quoted(message)}"])
    ]
    next_idx = 1
    for row in rows:
        index = row["index"]
        entries.append(
            (
                next_idx,
                [f"key=engine-row-{index}", f"text={quoted(row['row_text'])}"],
            )
        )
        next_idx += 1
        entries.append(
            (
                next_idx,
                [f"key=engine-meta-{index}", f"text={quoted(row['meta'])}"],
            )
        )
        next_idx += 1
        if row.get("installed"):
            entries.append(
                (
                    next_idx,
                    [
                        "key=engine-installed",
                        f"path={quoted(f'/store/engine-item-{index}/engine')}",
                    ],
                )
            )
            next_idx += 1
        if row.get("selected"):
            entries.append(
                (
                    next_idx,
                    [
                        "key=engine-selected",
                        f"path={quoted(f'/store/engine-item-{index}/engine')}",
                    ],
                )
            )
            next_idx += 1
        if row.get("unavailable") is not None:
            entries.append(
                (
                    next_idx,
                    [
                        "key=engine-unavailable",
                        f"path={quoted(f'/store/engine-item-{index}/engine')}",
                        f"text={quoted(row['unavailable'])}",
                    ],
                )
            )
            next_idx += 1
    return dump_text(entries)


class MakeLauncherSichtTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def write_dump(self, name: str, content: str) -> dict:
        path = self.tmp / name
        path.write_text(content, encoding="utf-8")
        return mod.parse_dump(path)

    def write_delta(self, lines: list[str]) -> dict:
        path = self.tmp / "delta.txt"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return mod.parse_delta(path)

    def write_build_fixtures(self, target: Path) -> None:
        (target / "versions-success.txt").write_text(
            version_fixture_lines(
                'Start <bereit> "ok"',
                [
                    {
                        "index": 1,
                        "row_text": "1.9.0 · 2026-01-01 · 100 Bytes · Basis & <Alt>",
                        "meta": "Notizen: https://example.invalid/1.9.0",
                    },
                    {
                        "index": 2,
                        "row_text": "1.10.0 · 2026-02-02 · 200 Bytes · Basis+HD",
                        "meta": "Notizen: https://example.invalid/1.10.0",
                        "installed": True,
                        "selected": True,
                        "unavailable": 'nicht "wählbar" <&>',
                    },
                ],
            ),
            encoding="utf-8",
        )
        (target / "versions-disabled.txt").write_text(
            version_fixture_lines(
                "Gesperrt <1.0.6>",
                [
                    {
                        "index": 1,
                        "row_text": "1.0.6 · 2026-01-01 · 50 Bytes · Alt",
                        "meta": "Notizen: https://example.invalid/1.0.6",
                    }
                ],
            ),
            encoding="utf-8",
        )
        (target / "engine-success.txt").write_text(
            engine_fixture_lines(
                "Engine <ok>",
                [
                    {
                        "index": 1,
                        "row_text": "v2.3.1 · 2026-03-03 · linux/win",
                        "meta": "Notizen: https://example.invalid/v231",
                        "installed": True,
                        "selected": True,
                    },
                    {
                        "index": 2,
                        "row_text": "v2.2.0 · 2026-02-02 · win/mac",
                        "meta": "Notizen: https://example.invalid/v220",
                        "unavailable": 'kein <linux> & "alt"',
                    },
                ],
            ),
            encoding="utf-8",
        )
        (target / "engine-disabled.txt").write_text(
            engine_fixture_lines(
                "Engine deaktiviert",
                [
                    {
                        "index": 1,
                        "row_text": "v0.0.70 · 2026-01-01 · win/mac",
                        "meta": "Notizen: https://example.invalid/v070",
                    }
                ],
            ),
            encoding="utf-8",
        )
        (target / "delta.txt").write_text(
            "\n".join(
                [
                    "DELTA\t1.9.0\tupdate\tkeine",
                    "DELTA\t1.10.0\tupdate\tpkg_a.zip,pkg_b<&>.zip",
                ]
            )
            + "\n",
            encoding="utf-8",
        )

    def test_parse_dump_keeps_only_valid_tab_entries(self) -> None:
        content = dump_text(
            [
                (0, ["key=alpha", "text=hi", "bare"]),
                (7, ["key=beta", "text=zwei"]),
            ]
        )
        content += "ohne tab\n1\tkey=zu-kurz\n"
        path = self.tmp / "dump.txt"
        path.write_text(content, encoding="utf-8")

        result = mod.parse_dump(path)

        self.assertIs(result["path"], path)
        self.assertEqual(len(result["entries"]), 2)
        first, second = result["entries"]
        self.assertEqual(first["index"], "0")
        self.assertEqual(first["key"], "alpha")
        self.assertEqual(first["text"], "hi")
        self.assertIs(first["bare"], True)
        self.assertEqual(second["index"], "7")
        self.assertEqual(second["key"], "beta")
        self.assertEqual(second["text"], "zwei")

    def test_unquote_resolves_quotes_and_escapes(self) -> None:
        self.assertEqual(mod.unquote('"hello"'), "hello")
        self.assertEqual(mod.unquote(r'"a \"b\""'), 'a "b"')
        self.assertEqual(mod.unquote(r'"line\nnext"'), "line\nnext")
        self.assertEqual(mod.unquote(r'"cr\rx"'), "cr\rx")
        self.assertEqual(mod.unquote(r'"back\\slash"'), "back\\slash")
        self.assertEqual(mod.unquote('  "mit Rand"  '), "mit Rand")

    def test_unquote_leaves_plain_text(self) -> None:
        self.assertEqual(mod.unquote("  plain text  "), "plain text")
        self.assertEqual(mod.unquote("ohne Quotes"), "ohne Quotes")

    def test_by_key_first_match_and_text_of_quotes(self) -> None:
        dump = {
            "path": Path("/tmp/fake"),
            "entries": [
                {"key": "k", "text": '"erster \\"Treffer\\""'},
                {"key": "k", "text": "zweiter"},
                {"key": "andere", "text": "x"},
            ],
        }

        self.assertIs(mod.by_key(dump, "k"), dump["entries"][0])
        self.assertIsNone(mod.by_key(dump, "fehlt"))
        self.assertEqual(mod.text_of(dump, "k"), 'erster "Treffer"')

    def test_text_of_missing_key_raises_system_exit(self) -> None:
        dump = {"path": Path("/tmp/fake"), "entries": []}
        with self.assertRaises(SystemExit):
            mod.text_of(dump, "state-message")

    def test_indexed_keys_sorts_numbers_and_ignores_suffix(self) -> None:
        dump = self.write_dump(
            "keys.txt",
            dump_text(
                [
                    (0, ["key=prefix1", "text=a"]),
                    (1, ["key=prefix10", "text=b"]),
                    (2, ["key=prefix2", "text=c"]),
                    (3, ["key=prefixX", "text=d"]),
                    (4, ["key=prefix", "text=e"]),
                    (5, ["key=other3", "text=f"]),
                ]
            ),
        )

        self.assertEqual(mod.indexed_keys(dump, "prefix"), [1, 2, 10])

    def test_parse_versions_valid_fixture(self) -> None:
        dump = self.write_dump(
            "versions.txt",
            version_fixture_lines(
                "Bereit",
                [
                    {
                        "index": 1,
                        "row_text": "1.0.10 · 2026-11-18 · 10696 Bytes · Basis+HD",
                        "meta": "Size 10696, Notizen: https://example.invalid/notes",
                        "installed": True,
                        "selected": True,
                        "unavailable": 'nicht "wählbar" & alt',
                    },
                    {
                        "index": 2,
                        "row_text": "1.0.11 · 2026-12-10 · 4822034 Bytes · Nur HD",
                        "meta": "Notizen: https://example.invalid/notes2",
                    },
                ],
            ),
        )

        message, rows = mod.parse_versions(dump)

        self.assertEqual(message, "Bereit")
        self.assertEqual(len(rows), 2)
        first = rows[0]
        self.assertEqual(first["version"], "1.0.10")
        self.assertEqual(first["date"], "2026-11-18")
        self.assertEqual(first["size"], "10696")
        self.assertEqual(first["components"], "Basis+HD")
        self.assertEqual(first["notes_url"], "https://example.invalid/notes")
        self.assertTrue(first["installed"])
        self.assertTrue(first["selected"])
        self.assertEqual(first["unavailable"], 'nicht "wählbar" & alt')
        self.assertEqual(
            first["meta"], "Size 10696, Notizen: https://example.invalid/notes"
        )
        second = rows[1]
        self.assertFalse(second["installed"])
        self.assertFalse(second["selected"])
        self.assertIsNone(second["unavailable"])

    def test_parse_versions_rejects_wrong_part_count(self) -> None:
        dump = self.write_dump(
            "versions-bad-parts.txt",
            version_fixture_lines(
                "Bereit",
                [
                    {
                        "index": 1,
                        "row_text": "1.0.10 · 2026-11-18 · 10696 Bytes",
                        "meta": "Notizen: https://example.invalid/notes",
                    }
                ],
            ),
        )
        with self.assertRaises(SystemExit):
            mod.parse_versions(dump)

    def test_parse_versions_rejects_missing_bytes_suffix(self) -> None:
        dump = self.write_dump(
            "versions-bad-size.txt",
            version_fixture_lines(
                "Bereit",
                [
                    {
                        "index": 1,
                        "row_text": "1.0.10 · 2026-11-18 · 10696 KB · Basis+HD",
                        "meta": "Notizen: https://example.invalid/notes",
                    }
                ],
            ),
        )
        with self.assertRaises(SystemExit):
            mod.parse_versions(dump)

    def test_parse_versions_rejects_missing_notes_url(self) -> None:
        dump = self.write_dump(
            "versions-bad-notes.txt",
            version_fixture_lines(
                "Bereit",
                [
                    {
                        "index": 1,
                        "row_text": "1.0.10 · 2026-11-18 · 10696 Bytes · Basis+HD",
                        "meta": "keine Notizen vorhanden",
                    }
                ],
            ),
        )
        with self.assertRaises(SystemExit):
            mod.parse_versions(dump)

    def test_parse_versions_requires_rows(self) -> None:
        dump = self.write_dump(
            "versions-empty.txt",
            version_fixture_lines("Nur Meldung", []),
        )
        with self.assertRaises(SystemExit):
            mod.parse_versions(dump)

    def test_parse_engine_valid_fixture(self) -> None:
        dump = self.write_dump(
            "engines.txt",
            engine_fixture_lines(
                "Engine bereit",
                [
                    {
                        "index": 2,
                        "row_text": "v0.0.75 · 2026-11-25 · linux/win/mac",
                        "meta": "Notizen: https://example.invalid/engine",
                        "installed": True,
                        "selected": True,
                        "unavailable": 'blockiert & "weg"',
                    },
                    {
                        "index": 5,
                        "row_text": "v0.0.50 · 2026-07-14 · linux",
                        "meta": "Notizen: https://example.invalid/engine50",
                    },
                ],
            ),
        )

        message, rows = mod.parse_engine(dump)

        self.assertEqual(message, "Engine bereit")
        self.assertEqual(len(rows), 2)
        first = rows[0]
        self.assertEqual(first["version"], "v0.0.75")
        self.assertEqual(first["date"], "2026-11-25")
        self.assertEqual(first["platforms"], ["linux", "win", "mac"])
        self.assertEqual(first["platforms_text"], "linux/win/mac")
        self.assertEqual(first["notes_url"], "https://example.invalid/engine")
        self.assertTrue(first["installed"])
        self.assertTrue(first["selected"])
        self.assertEqual(first["unavailable"], 'blockiert & "weg"')
        second = rows[1]
        self.assertFalse(second["installed"])
        self.assertFalse(second["selected"])
        self.assertIsNone(second["unavailable"])

    def test_parse_engine_rejects_errors(self) -> None:
        cases = {
            "falsche Teilezahl": engine_fixture_lines(
                "ok",
                [
                    {
                        "index": 1,
                        "row_text": "v0.0.75 · 2026-11-25",
                        "meta": "Notizen: https://example.invalid/e",
                    }
                ],
            ),
            "fehlende Notizen-URL": engine_fixture_lines(
                "ok",
                [
                    {
                        "index": 1,
                        "row_text": "v0.0.75 · 2026-11-25 · linux/win",
                        "meta": "ohne URL",
                    }
                ],
            ),
            "keine Zeilen": engine_fixture_lines("ok", []),
        }
        for name, content in cases.items():
            with self.subTest(name=name):
                dump = self.write_dump(f"engines-{len(name)}.txt", content)
                with self.assertRaises(SystemExit):
                    mod.parse_engine(dump)

    def test_parse_delta_keine_and_package_list(self) -> None:
        result = self.write_delta(
            [
                "DELTA\t1.0.10\tupdate\tkeine",
                "DELTA\t1.0.11\tupdate\thd_a.zip,hd_b.zip",
                "",
                "DELTA\t1.0.6\tdowngrade\told.zip",
            ]
        )

        self.assertEqual(
            result["1.0.10"],
            {"kind": "update", "packages": [], "payload": "keine"},
        )
        self.assertEqual(
            result["1.0.11"],
            {
                "kind": "update",
                "packages": ["hd_a.zip", "hd_b.zip"],
                "payload": "hd_a.zip,hd_b.zip",
            },
        )
        self.assertEqual(
            result["1.0.6"],
            {"kind": "downgrade", "packages": ["old.zip"], "payload": "old.zip"},
        )

    def test_parse_delta_rejects_invalid_lines(self) -> None:
        for name, line in {
            "zu wenige Felder": "DELTA\t1.0.10\tupdate",
            "falsches Praefix": "ANDERES\t1.0.10\tupdate\tkeine",
        }.items():
            with self.subTest(name=name):
                path = self.tmp / "delta-bad.txt"
                path.write_text(line + "\n", encoding="utf-8")
                with self.assertRaises(SystemExit):
                    mod.parse_delta(path)

    def test_sort_keys_compare_numerically(self) -> None:
        self.assertGreater(mod.version_sort_key("1.10"), mod.version_sort_key("1.9"))
        self.assertEqual(mod.version_sort_key("1.2.3"), (1, 2, 3))
        self.assertEqual(mod.engine_sort_key("v2.3.1"), (2, 3, 1))
        self.assertGreater(mod.engine_sort_key("v2.10.0"), mod.engine_sort_key("v2.9.9"))

    def test_delta_cell_all_kinds_and_escapes(self) -> None:
        error = mod.delta_cell(
            {"kind": "error", "packages": [], "payload": "<gesperrt & x>"}
        )
        self.assertIn("gesperrt:", error)
        self.assertIn("&lt;gesperrt &amp; x&gt;", error)

        none = mod.delta_cell({"kind": "update", "packages": [], "payload": "keine"})
        self.assertEqual(none, '<span class="ok">keine</span>')

        update = mod.delta_cell(
            {
                "kind": "update",
                "packages": ["pkg_a.zip", "pkg<&>.zip"],
                "payload": "pkg_a.zip,pkg<&>.zip",
            }
        )
        self.assertIn("<code>pkg_a.zip</code>", update)
        self.assertIn("<code>pkg&lt;&amp;&gt;.zip</code>", update)
        self.assertIn("(update)", update)

        downgrade = mod.delta_cell(
            {"kind": "downgrade", "packages": ["old.zip"], "payload": "old.zip"}
        )
        self.assertIn("volles Rezept:", downgrade)
        self.assertIn("<code>old.zip</code>", downgrade)
        self.assertIn("(downgrade)", downgrade)

    def test_status_cell_all_states_and_escapes(self) -> None:
        installed = mod.status_cell(
            {"installed": True, "selected": False, "unavailable": None}
        )
        self.assertIn("installiert", installed)

        selected = mod.status_cell(
            {"installed": False, "selected": True, "unavailable": None}
        )
        self.assertIn("gewählt", selected)

        unavailable = mod.status_cell(
            {
                "installed": False,
                "selected": False,
                "unavailable": 'weg & <"x">',
            }
        )
        self.assertIn("&lt;", unavailable)
        self.assertIn("&amp;", unavailable)
        self.assertIn("&quot;x&quot;", unavailable)

        default = mod.status_cell(
            {"installed": False, "selected": False, "unavailable": None}
        )
        self.assertIn("auswählbar", default)

    def test_engine_status_cell_all_states_and_missing_linux(self) -> None:
        installed = mod.engine_status_cell(
            {
                "installed": True,
                "selected": False,
                "platforms": ["linux"],
                "unavailable": None,
            }
        )
        self.assertIn("installiert", installed)

        selected = mod.engine_status_cell(
            {
                "installed": False,
                "selected": True,
                "platforms": ["linux"],
                "unavailable": None,
            }
        )
        self.assertIn("gewählt", selected)

        missing_linux = mod.engine_status_cell(
            {
                "installed": False,
                "selected": False,
                "platforms": ["win", "mac"],
                "unavailable": "<kein & linux>",
            }
        )
        self.assertIn("nicht auswählbar: kein Asset fuer linux", missing_linux)
        self.assertIn("&lt;kein &amp; linux&gt;", missing_linux)

        missing_linux_default = mod.engine_status_cell(
            {
                "installed": False,
                "selected": False,
                "platforms": ["win"],
                "unavailable": None,
            }
        )
        self.assertIn("(nicht auswählbar)", missing_linux_default)

        present_unavailable = mod.engine_status_cell(
            {
                "installed": False,
                "selected": False,
                "platforms": ["linux"],
                "unavailable": "cap & <x>",
            }
        )
        self.assertIn("cap &amp; &lt;x&gt;", present_unavailable)

        default = mod.engine_status_cell(
            {
                "installed": False,
                "selected": False,
                "platforms": ["linux"],
                "unavailable": None,
            }
        )
        self.assertIn("auswählbar", default)

    def test_build_html_uses_temp_fixtures_and_escapes(self) -> None:
        self.write_build_fixtures(self.tmp)

        with patch.object(mod, "OUT", self.tmp), patch.object(mod, "DUMPS", self.tmp):
            html_text = mod.build_html()

        self.assertIn("<strong>1.10.0</strong>", html_text)
        self.assertIn("2026-02-02", html_text)
        self.assertIn("<code>pkg_a.zip</code>", html_text)
        self.assertIn("<code>pkg_b&lt;&amp;&gt;.zip</code>", html_text)
        self.assertIn("Basis &amp; &lt;Alt&gt;", html_text)
        self.assertIn("Start &lt;bereit&gt; &quot;ok&quot;", html_text)
        self.assertIn('nicht &quot;wählbar&quot; &lt;&amp;&gt;', html_text)
        self.assertIn("<strong>v2.3.1</strong>", html_text)
        self.assertIn("https://example.invalid/v231", html_text)
        self.assertIn("linux/win", html_text)
        self.assertIn("kein &lt;linux&gt; &amp; &quot;alt&quot;", html_text)
        self.assertIn("Gesperrt &lt;1.0.6&gt;", html_text)
        self.assertIn("Engine deaktiviert", html_text)
        self.assertLess(
            html_text.index("<strong>1.9.0</strong>"),
            html_text.index("<strong>1.10.0</strong>"),
        )
        self.assertLess(
            html_text.index("<strong>v2.3.1</strong>"),
            html_text.index("<strong>v2.2.0</strong>"),
        )

    def test_main_writes_html_into_patched_out_dir(self) -> None:
        self.write_build_fixtures(self.tmp)
        stdout = io.StringIO()

        with patch.object(mod, "OUT", self.tmp), patch.object(
            mod, "DUMPS", self.tmp
        ), contextlib.redirect_stdout(stdout):
            rc = mod.main()

        self.assertEqual(rc, 0)
        target = self.tmp / "index.html"
        self.assertTrue(target.is_file())
        html_text = target.read_text(encoding="utf-8")
        self.assertIn("<strong>1.10.0</strong>", html_text)
        self.assertIn("wrote ", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
