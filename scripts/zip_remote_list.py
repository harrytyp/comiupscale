#!/usr/bin/env python3
"""Listet Eintraege eines entfernten ZIP, ohne das Archiv zu laden.

Liest per HTTP-Range nur das ZIP-Zentralverzeichnis (plus EOCD/ZIP64-Record am
Dateiende). Aufruf:

    python3 scripts/zip_remote_list.py <url> [--filter fonts]

Es werden nur Bytes im Bereich des Zentralverzeichnisses geladen, nie das
ganze Archiv.
"""
import argparse
import struct
import sys
import urllib.request

EOCD = b"PK\x05\x06"
ZIP64_LOCATOR = b"PK\x06\x07"
ZIP64_EOCD = b"PK\x06\x08"


def fetch(url, start, end):
    req = urllib.request.Request(url, headers={"Range": "bytes=%d-%d" % (start, end)})
    with urllib.request.urlopen(req, timeout=60) as resp:
        if resp.status == 200 and start > 0:
            raise RuntimeError("Server ignoriert Range; Abbruch statt Voll-Download")
        return resp.read()


def remote_size(url):
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as resp:
        size = resp.headers.get("Content-Length")
    if not size:
        raise RuntimeError("Content-Length fehlt")
    return int(size)


def central_directory(url, size):
    tail_start = max(0, size - 65557)
    tail = fetch(url, tail_start, size - 1)
    pos = tail.rfind(EOCD)
    if pos < 0:
        raise RuntimeError("EOCD nicht gefunden")
    cd_size, cd_offset = struct.unpack_from("<II", tail, pos + 12)
    if cd_size == 0xFFFFFFFF or cd_offset == 0xFFFFFFFF:
        loc = tail.rfind(ZIP64_LOCATOR, 0, pos)
        if loc < 0:
            raise RuntimeError("ZIP64-Locator nicht gefunden")
        (z64_offset,) = struct.unpack_from("<Q", tail, loc + 8)
        z64 = fetch(url, z64_offset, z64_offset + 55)
        if not z64.startswith(ZIP64_EOCD):
            raise RuntimeError("ZIP64-EOCD nicht gefunden")
        cd_size, cd_offset = struct.unpack_from("<QQ", z64, 40)
    return fetch(url, cd_offset, cd_offset + cd_size - 1)


def entries(cd):
    names, pos = [], 0
    while pos + 46 <= len(cd) and cd[pos:pos + 4] == b"PK\x01\x02":
        nlen, xlen, clen = struct.unpack_from("<HHH", cd, pos + 28)
        raw = cd[pos + 46:pos + 46 + nlen]
        names.append(raw.decode("utf-8", "replace"))
        pos += 46 + nlen + xlen + clen
    return names


def main():
    ap = argparse.ArgumentParser(description="ZIP-Zentralverzeichnis per HTTP-Range lesen")
    ap.add_argument("url")
    ap.add_argument("--filter", default=None, help="nur Eintraege mit diesem Teilstring")
    args = ap.parse_args()

    size = remote_size(args.url)
    names = entries(central_directory(args.url, size))
    print("Datei: %s" % args.url)
    print("Groesse: %d Bytes" % size)
    print("Eintraege: %d" % len(names))
    if args.filter:
        hits = [n for n in names if args.filter.lower() in n.lower()]
        print("Treffer fuer %r: %d" % (args.filter, len(hits)))
        for n in hits:
            print(n)
    else:
        for n in names:
            print(n)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit("Fehler: %s" % exc)
