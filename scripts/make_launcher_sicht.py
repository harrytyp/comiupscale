#!/usr/bin/env python3
"""Erzeugt die Sichtpruefung HTML fuer Task 3.7 aus Dumps und delta.txt."""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "launcher" / "phase37"
DUMPS = OUT / "dumps"


def parse_dump(path: Path) -> dict:
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if "\t" not in line:
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        fields = {"index": parts[0]}
        for part in parts[1:]:
            if "=" in part:
                key, value = part.split("=", 1)
                fields[key] = value
            else:
                fields[part] = True
        entries.append(fields)
    return {"path": path, "entries": entries}


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        value = value[1:-1]
    return (
        value.replace('\\"', '"')
        .replace("\\n", "\n")
        .replace("\\r", "\r")
        .replace("\\\\", "\\")
    )


def by_key(dump: dict, key: str) -> dict | None:
    for entry in dump["entries"]:
        if entry.get("key") == key:
            return entry
    return None


def text_of(dump: dict, key: str) -> str:
    entry = by_key(dump, key)
    if entry is None:
        raise SystemExit(f"missing key {key} in {dump['path']}")
    return unquote(entry.get("text", ""))


def indexed_keys(dump: dict, prefix: str) -> list[int]:
    pattern = re.compile(rf"^{re.escape(prefix)}(\d+)$")
    found = set()
    for entry in dump["entries"]:
        key = entry.get("key")
        if not key:
            continue
        match = pattern.match(key)
        if match:
            found.add(int(match.group(1)))
    return sorted(found)


def parse_versions(dump: dict) -> tuple[str, list[dict]]:
    message = text_of(dump, "state-message")
    rows = []
    for index in indexed_keys(dump, "version-row-"):
        row_text = text_of(dump, f"version-row-{index}")
        parts = [part.strip() for part in row_text.split(" · ")]
        if len(parts) != 4:
            raise SystemExit(f"unexpected version row: {row_text!r}")
        version, date, size_text, components = parts
        if not size_text.endswith(" Bytes"):
            raise SystemExit(f"unexpected size field: {size_text!r}")
        size = size_text[: -len(" Bytes")]
        meta = text_of(dump, f"version-meta-{index}")
        match = re.search(r"Notizen:\s*(\S+)", meta)
        if not match:
            raise SystemExit(f"missing notes URL in: {meta!r}")
        notes_url = match.group(1)
        installed = by_key(dump, "version-installed") is not None and any(
            entry.get("key") == "version-installed"
            and entry.get("path", "").find(f"version-item-{index}/") >= 0
            for entry in dump["entries"]
        )
        selected = any(
            entry.get("key") == "version-selected"
            and entry.get("path", "").find(f"version-item-{index}/") >= 0
            for entry in dump["entries"]
        )
        unavailable = None
        for entry in dump["entries"]:
            if (
                entry.get("key") == "version-unavailable"
                and f"version-item-{index}/" in entry.get("path", "")
            ):
                unavailable = unquote(entry.get("text", ""))
        rows.append(
            {
                "version": version,
                "date": date,
                "size": size,
                "components": components,
                "notes_url": notes_url,
                "installed": installed,
                "selected": selected,
                "unavailable": unavailable,
                "meta": meta,
            }
        )
    if not rows:
        raise SystemExit(f"no version rows in {dump['path']}")
    return message, rows


def parse_engine(dump: dict) -> tuple[str, list[dict]]:
    message = text_of(dump, "state-message")
    rows = []
    for index in indexed_keys(dump, "engine-row-"):
        row_text = text_of(dump, f"engine-row-{index}")
        parts = [part.strip() for part in row_text.split(" · ")]
        if len(parts) != 3:
            raise SystemExit(f"unexpected engine row: {row_text!r}")
        version, date, platforms = parts
        meta = text_of(dump, f"engine-meta-{index}")
        match = re.search(r"Notizen:\s*(\S+)", meta)
        if not match:
            raise SystemExit(f"missing notes URL in: {meta!r}")
        notes_url = match.group(1)
        installed = any(
            entry.get("key") == "engine-installed"
            and f"engine-item-{index}/" in entry.get("path", "")
            for entry in dump["entries"]
        )
        selected = any(
            entry.get("key") == "engine-selected"
            and f"engine-item-{index}/" in entry.get("path", "")
            for entry in dump["entries"]
        )
        unavailable = None
        for entry in dump["entries"]:
            if (
                entry.get("key") == "engine-unavailable"
                and f"engine-item-{index}/" in entry.get("path", "")
            ):
                unavailable = unquote(entry.get("text", ""))
        rows.append(
            {
                "version": version,
                "date": date,
                "platforms": platforms.split("/"),
                "platforms_text": platforms,
                "notes_url": notes_url,
                "installed": installed,
                "selected": selected,
                "unavailable": unavailable,
            }
        )
    if not rows:
        raise SystemExit(f"no engine rows in {dump['path']}")
    return message, rows


def parse_delta(path: Path) -> dict[str, dict]:
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) != 4 or parts[0] != "DELTA":
            raise SystemExit(f"unexpected delta line: {line!r}")
        _, version, kind, payload = parts
        packages = [] if payload == "keine" else payload.split(",")
        result[version] = {"kind": kind, "packages": packages, "payload": payload}
    return result


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def version_sort_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def engine_sort_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.lstrip("v").split("."))


def delta_cell(entry: dict) -> str:
    kind = entry["kind"]
    if kind == "error":
        return f'<span class="warn">gesperrt: {esc(entry["payload"])}</span>'
    if not entry["packages"]:
        return '<span class="ok">keine</span>'
    names = ", ".join(f"<code>{esc(name)}</code>" for name in entry["packages"])
    if kind == "update":
        return f"{names} <span class=\"sub\">({esc(kind)})</span>"
    if kind == "downgrade":
        return f"volles Rezept: {names} <span class=\"sub\">({esc(kind)})</span>"
    return f"{names} <span class=\"sub\">({esc(kind)})</span>"


def status_cell(row: dict) -> str:
    labels = []
    if row["installed"]:
        labels.append('<span class="ok">installiert</span>')
    if row["selected"]:
        labels.append('<span class="ok">gewählt</span>')
    if row["unavailable"]:
        labels.append(f'<span class="warn">{esc(row["unavailable"])}</span>')
    if not labels:
        labels.append('<span class="sub">auswählbar</span>')
    return "<br>".join(labels)


def engine_status_cell(row: dict) -> str:
    labels = []
    if row["installed"]:
        labels.append('<span class="ok">installiert</span>')
    if row["selected"]:
        labels.append('<span class="ok">gewählt</span>')
    if "linux" not in row["platforms"]:
        extra = row["unavailable"] or "nicht auswählbar"
        labels.append(
            f'<span class="warn">nicht auswählbar: kein Asset fuer linux '
            f'({esc(extra)})</span>'
        )
    elif row["unavailable"]:
        labels.append(f'<span class="warn">{esc(row["unavailable"])}</span>')
    if not labels:
        labels.append('<span class="sub">auswählbar</span>')
    return "<br>".join(labels)


def build_html() -> str:
    v_message, versions = parse_versions(parse_dump(DUMPS / "versions-success.txt"))
    vd_message, _ = parse_versions(parse_dump(DUMPS / "versions-disabled.txt"))
    e_message, engines = parse_engine(parse_dump(DUMPS / "engine-success.txt"))
    ed_message, _ = parse_engine(parse_dump(DUMPS / "engine-disabled.txt"))
    deltas = parse_delta(OUT / "delta.txt")

    versions_sorted = sorted(versions, key=lambda row: version_sort_key(row["version"]))
    engines_sorted = sorted(
        engines, key=lambda row: engine_sort_key(row["version"]), reverse=True
    )

    version_rows_html = []
    for row in versions_sorted:
        version = row["version"]
        if version not in deltas:
            raise SystemExit(f"missing delta entry for {version}")
        version_rows_html.append(
            "  <tr>\n"
            f'    <td><strong>{esc(version)}</strong></td>\n'
            f'    <td>{esc(row["date"])}</td>\n'
            f'    <td>{esc(row["size"])}</td>\n'
            f'    <td>{esc(row["components"])}</td>\n'
            f'    <td>{status_cell(row)}</td>\n'
            f'    <td>Delta: {delta_cell(deltas[version])}</td>\n'
            "  </tr>"
        )

    engine_rows_html = []
    for row in engines_sorted:
        engine_rows_html.append(
            "  <tr>\n"
            f'    <td><strong>{esc(row["version"])}</strong></td>\n'
            f'    <td>{esc(row["date"])}</td>\n'
            f'    <td><a href="{esc(row["notes_url"])}"><code>{esc(row["notes_url"])}</code></a></td>\n'
            f'    <td>{esc(row["platforms_text"])}</td>\n'
            f'    <td>{engine_status_cell(row)}</td>\n'
            "  </tr>"
        )

    def figure(name: str, alt: str, caption: str) -> str:
        return (
            "  <figure>\n"
            f'    <img src="bilder/{esc(name)}" alt="{esc(alt)}">\n'
            f"    <figcaption>{caption}</figcaption>\n"
            "  </figure>"
        )

    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>COMI Launcher: Sichtpruefung Versionsbildschirm (3.7)</title>
<style>
  :root {{
    color-scheme: light;
    --bg: #f5efe2;
    --paper: #fffaf0;
    --ink: #2b2118;
    --muted: #6b5b4a;
    --line: #d6c6ad;
    --accent: #125b6b;
    --ok: #1f6b3a;
    --warn: #8a4b12;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 0 1rem 3rem;
    background: var(--bg);
    color: var(--ink);
    font-family: "DejaVu Sans", "Liberation Sans", system-ui, -apple-system, "Segoe UI", sans-serif;
    line-height: 1.55;
  }}
  main {{ max-width: 1120px; margin: 0 auto; }}
  header {{
    margin: 1.5rem 0 1rem;
    padding: 1.25rem 1.5rem;
    background: var(--paper);
    border: 1px solid var(--line);
    border-radius: 10px;
  }}
  h1 {{ margin: 0 0 .35rem; font-size: 1.65rem; }}
  h2 {{ margin: 2rem 0 .6rem; font-size: 1.25rem; border-bottom: 2px solid var(--line); padding-bottom: .25rem; }}
  h3 {{ margin: 1.3rem 0 .4rem; font-size: 1.05rem; }}
  p {{ margin: .45rem 0; }}
  .sub {{ color: var(--muted); }}
  .ok {{ color: var(--ok); font-weight: 700; }}
  .warn {{ color: var(--warn); font-weight: 700; }}
  .grid2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 1rem; align-items: start; }}
  figure {{ margin: 1rem 0 1.4rem; padding: .75rem; background: var(--paper); border: 1px solid var(--line); border-radius: 8px; }}
  figure img {{ max-width: 100%; height: auto; display: block; border: 1px solid var(--line); }}
  figcaption {{ margin-top: .5rem; color: var(--muted); font-size: .9rem; }}
  table {{ width: 100%; border-collapse: collapse; background: var(--paper); margin: .7rem 0 1rem; font-size: .9rem; }}
  th, td {{ border: 1px solid var(--line); padding: .45rem .55rem; text-align: left; vertical-align: top; }}
  th {{ background: #eadfca; }}
  code {{ font-family: "DejaVu Sans Mono", "Liberation Mono", monospace; font-size: .9em; }}
  a {{ color: var(--accent); }}
  .note {{ background: #fdf3d9; border-left: 4px solid var(--warn); padding: .65rem .85rem; margin: .8rem 0; }}
  footer {{ margin-top: 2rem; padding-top: .8rem; border-top: 1px solid var(--line); color: var(--muted); font-size: .86rem; }}
</style>
</head>
<body>
<main>
<header>
  <h1>COMI Launcher: Sichtpruefung Versionsbildschirm</h1>
  <p class="sub">Auftrag Task 3.7 (<code>docs/LAUNCHER_PLAN.md:334-336</code>) &middot; Branch <code>launcher-sicht</code> &middot; Basis <code>origin/main</code> <code>3abaa6f7</code> &middot; 2026-12-16</p>
  <p>Die Tabellenwerte stammen aus den echten Baumdumps (<code>--dump-tree --page versions --state success</code> und <code>--page engine</code>) und der Delta-Liste aus <code>delta_packages()</code> (<code>launcher/src/services/catalog.rs:715</code>, installiert 1.0.10, keine Marker). Erzeugt von <code>scripts/make_launcher_sicht.py</code>.</p>
</header>

<h2>1. HD-Versionen</h2>
<p>Statusmeldung aus dem Success-Dump: <em>{esc(v_message)}</em>. Disabled-Dump: <em>{esc(vd_message)}</em>.</p>
<table>
  <tr><th>Version</th><th>Datum</th><th>Groesse (Bytes)</th><th>Bausteine</th><th>Status</th><th>Delta</th></tr>
{chr(10).join(version_rows_html)}
</table>

<div class="grid2">
{figure("versions-success-640x400.png", "Versionsbildschirm success 640x400", "Versionen, Zustand <code>success</code>, 640&times;400.")}
{figure("versions-success-1280x800.png", "Versionsbildschirm success 1280x800", "Versionen, Zustand <code>success</code>, 1280&times;800.")}
{figure("versions-disabled-640x400.png", "Versionsbildschirm disabled 640x400", "Versionen, Zustand <code>disabled</code> (Sperrgrund 1.0.6), 640&times;400.")}
</div>

<h2>2. Engine-Builds</h2>
<p>Statusmeldung aus dem Success-Dump: <em>{esc(e_message)}</em>. Disabled-Dump: <em>{esc(ed_message)}</em>.</p>
<table>
  <tr><th>Version</th><th>Datum</th><th>Notes-URL</th><th>Plattformen</th><th>Status</th></tr>
{chr(10).join(engine_rows_html)}
</table>

<div class="grid2">
{figure("engine-success-640x400.png", "Engine-Builds success 640x400", "Engine-Builds, Zustand <code>success</code>, 640&times;400.")}
{figure("engine-success-1280x800.png", "Engine-Builds success 1280x800", "Engine-Builds, Zustand <code>success</code>, 1280&times;800.")}
</div>

<p class="note"><strong>Hinweis aus dem Dump:</strong> Der Demo-Screen markiert <code>v0.0.75</code> als <code>installiert</code> und <code>gewählt</code>; der Auftragstext nennt <code>v0.0.74</code> als installiert. In <code>launcher/src/screens.rs:905-910</code> ist fuer beide Rollen <code>v0.0.75</code> fest verdrahtet; die Tabelle gibt den echten Dump wieder. <code>v0.0.50</code> hat laut Demo-Katalog ein Linux-Asset und ist auswaehlbar; nur <code>v0.0.70</code> hat kein Linux-Asset.</p>

<p>Belege: <a href="dumps/versions-success.txt">versions-success.txt</a>, <a href="dumps/versions-disabled.txt">versions-disabled.txt</a>, <a href="dumps/engine-success.txt">engine-success.txt</a>, <a href="dumps/engine-disabled.txt">engine-disabled.txt</a>, <a href="delta.txt">delta.txt</a>.</p>

<footer>
Alle Bild- und Belegpfade sind relativ zu dieser Datei; keine externen Schriften. Erzeugt im Auftrag COMI Launcher Task 3.7.
</footer>
</main>
</body>
</html>
"""


def main() -> int:
    html_text = build_html()
    target = OUT / "index.html"
    target.write_text(html_text, encoding="utf-8")
    print(f"wrote {target} ({len(html_text)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
