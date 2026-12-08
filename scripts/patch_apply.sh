#!/usr/bin/env bash
# Wendet kleine Aenderungspakete auf eine vorhandene Installation an.
#
# Ein Aenderungspaket ist ein ZIP mit demselben Aufbau wie das HD-Verzeichnis
# (hd/... ) plus einer Datei SHA256SUMS im Wurzelverzeichnis. Es enthaelt nur die
# Dateien, die sich gegenueber dem vorigen Stand geaendert haben.
#
# Aufruf: patch_apply.sh <ziel-hd-verzeichnis> <manifest> [--trocken]
# Manifestzeilen: Version | Dateiname | URL | Groesse | sha256
set -u
ZIEL=$1
MANIFEST=$2
TROCKEN=${3:-}
MARKER="$ZIEL/.patches"
mkdir -p "$ZIEL"
touch "$MARKER"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
angewendet=0
while IFS='|' read -r version datei url groesse summe; do
  case "$version" in ''|\#*) continue ;; esac
  if grep -qxF "$datei" "$MARKER" 2>/dev/null; then
    continue
  fi
  if [ "$TROCKEN" = "--trocken" ]; then
    echo "  wuerde anwenden: $datei ($version, $groesse Bytes)"
    continue
  fi
  echo "== Aenderungspaket $datei ($version)"
  if ! curl -fsSL "$url" -o "$WORK/$datei"; then
    echo "  Download fehlgeschlagen: $url" >&2
    exit 1
  fi
  ist=$(sha256sum "$WORK/$datei" | cut -d' ' -f1)
  if [ -n "${summe:-}" ] && [ "$ist" != "$summe" ]; then
    echo "  Pruefsumme passt nicht (ist $ist, soll $summe)" >&2
    exit 1
  fi
  if ! unzip -q -o "$WORK/$datei" -d "$WORK/x"; then
    echo "  ZIP nicht lesbar" >&2
    exit 1
  fi
  if [ -f "$WORK/x/SHA256SUMS" ]; then
    if ! (cd "$WORK/x" && sha256sum -c SHA256SUMS --quiet); then
      echo "  Dateipruefsummen im Paket stimmen nicht" >&2
      exit 1
    fi
  fi
  # Inhalte uebernehmen: hd/... -> ZIEL/...
  (cd "$WORK/x" && find . -type f ! -name SHA256SUMS -print0 | while IFS= read -r -d '' f; do
      rel=${f#./}
      rel=${rel#hd/}
      mkdir -p "$ZIEL/$(dirname "$rel")"
      cp -f "$f" "$ZIEL/$rel"
   done)
  echo "$datei" >> "$MARKER"
  angewendet=$((angewendet + 1))
done < "$MANIFEST"
[ "$TROCKEN" = "--trocken" ] || echo "  Aenderungspakete angewendet: $angewendet"
