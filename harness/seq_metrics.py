#!/usr/bin/env python3
"""Misst Flimmern und Streifen-Versatz aus einer h/r-Bildfolge.

Aufruf: python3 harness/seq_metrics.py <run-ordner>

Liest h*.ppm/r*.ppm direkt aus <run-ordner> oder aus <run-ordner>/seq und
schreibt <run-ordner>/seq_metrics.csv und seq_metrics.json. Die Rechnung steht
ausschliesslich in harness/bildfolge.py (Luma-Definition, Streifensuche); dieses
Skript ist nur ein Wrapper um bildfolge.werte_aus mit den gewohnten Pfaden.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bildfolge import MAX_VERSATZ, werte_aus  # noqa: E402


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Aufruf: seq_metrics.py <run-ordner>")
    run_dir = os.path.abspath(sys.argv[1])
    werte_aus(
        run_dir,
        MAX_VERSATZ,
        os.path.join(run_dir, "seq_metrics.csv"),
        os.path.join(run_dir, "seq_metrics.json"),
    )


if __name__ == "__main__":
    main()
