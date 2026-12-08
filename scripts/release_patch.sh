#!/usr/bin/env bash
# Ein Textur-Update veroeffentlichen: Aenderungspaket bauen, hochladen, Manifest fortschreiben.
#
# Aufruf:
#   bash scripts/release_patch.sh <version> --notiz "Kurztext" -- <datei> [<datei> ...]
#   bash scripts/release_patch.sh <version> --nur-bauen -- <datei> ...
#
# <version>  Tag des Releases, Form hd_assets_vX.Y.Z
# <datei>    Pfad relativ zu release/linux/hd, z.B. costumes/LFLF_0013_AKOS_0063_aframe_9.png
#
# Ablauf: Patch bauen -> Release anlegen (oder ergaenzen) -> Asset hochladen ->
# Zeile in scripts/patches_manifest.txt schreiben -> Groesse und Pruefsumme ausgeben.
# Das Skript laedt NIE ein ganzes Pack hoch; das ist genau der Zweck.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)
DIST=${DIST:-/opt/data/dist}
VERSION=${1:?Version angeben, z.B. hd_assets_v1.0.10}
shift
NOTIZ=""
NUR_BAUEN=0
DATEIEN=()
while [ $# -gt 0 ]; do
  case "$1" in
    --notiz) NOTIZ=$2; shift 2 ;;
    --nur-bauen) NUR_BAUEN=1; shift ;;
    --) shift; while [ $# -gt 0 ]; do DATEIEN+=("$1"); shift; done ;;
    *) DATEIEN+=("$1"); shift ;;
  esac
done
[ ${#DATEIEN[@]} -gt 0 ] || { echo "Keine Dateien angegeben." >&2; exit 2; }
case "$VERSION" in hd_assets_v*) ;; *) echo "Version muss mit hd_assets_v beginnen." >&2; exit 2 ;; esac

for f in "${DATEIEN[@]}"; do
  [ -f "$REPO/release/linux/hd/$f" ] || { echo "Fehlt: $f" >&2; exit 2; }
done

ZIP="$DIST/${VERSION}.zip"
mkdir -p "$DIST"
echo "== Aenderungspaket bauen (${#DATEIEN[@]} Dateien)"
AUSGABE=$("$REPO/.venv-upscale/bin/python" "$REPO/scripts/make_patch.py" "$ZIP" "${DATEIEN[@]}")
echo "$AUSGABE"
SUMME=$(printf '%s\n' "$AUSGABE" | awk '/^sha256:/{print $2}')
GROESSE=$(stat -c%s "$ZIP")

if [ "$NUR_BAUEN" -eq 1 ]; then
  echo "== nur gebaut, nichts hochgeladen"
  echo "   Datei:   $ZIP"
  echo "   Groesse: $GROESSE"
  echo "   sha256:  $SUMME"
  exit 0
fi

echo "== Release $VERSION"
if gh release view "$VERSION" --repo harrytyp/comiupscale >/dev/null 2>&1; then
  gh release upload "$VERSION" "$ZIP" --repo harrytyp/comiupscale --clobber
else
  gh release create "$VERSION" --repo harrytyp/comiupscale \
     --title "HD assets ${VERSION#hd_assets_}" \
     --notes "${NOTIZ:-Texture change package}" "$ZIP"
fi

echo "== Manifest fortschreiben"
ZEILE="$VERSION|$(basename "$ZIP")|https://github.com/harrytyp/comiupscale/releases/download/$VERSION/$(basename "$ZIP")|$GROESSE|$SUMME"
if ! grep -q "^$VERSION|" "$REPO/scripts/patches_manifest.txt"; then
  printf '%s\n' "$ZEILE" >> "$REPO/scripts/patches_manifest.txt"
  echo "   eingetragen"
else
  echo "   Zeile fuer $VERSION existiert schon, bitte von Hand auf $GROESSE / $SUMME ziehen"
fi
echo
echo "Naechster Schritt (Pflicht): in ein leeres Ziel pruefen"
echo "  T=\$(mktemp -d) && bash scripts/install.sh --aktualisieren --ziel \"\$T\""
echo "  danach Pruefsummen der getauschten Dateien vergleichen"
printf '%s\n' "$ZEILE"
