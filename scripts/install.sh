#!/usr/bin/env bash
# Deprecated: Der Nutzerweg ist der Launcher (`launcher/`).
# Dieses Skript bleibt als Entwickler-Wrapper erhalten und wird nicht mehr
# als Nutzerweg gepflegt.
# Richtet eine lauffaehige Installation ein.
#
#   bash scripts/install.sh --ziel ~/COMI-HD --spiel /pfad/zu/den/COMI-Dateien
#
# Kopiert Engine, Startskript und HD-Assets. Die Spieldaten werden NICHT mitgeliefert, sie
# kommen aus der eigenen Kopie des Spiels (COMI.LA0, COMI.LA1, COMI.LA2 im selben Ordner).
#
# Bestehende Installation pruefen bzw. nur Fehlendes nachholen:
#
#   bash scripts/install.sh --pruefen --ziel ~/COMI-HD
#   bash scripts/install.sh --holen   --ziel ~/COMI-HD
#   bash scripts/install.sh --holen   --trocken --ziel ~/COMI-HD
#
# --holen liest scripts/assets_manifest.txt und laedt nur Pakete, die einen fehlenden
# Baustein enthalten. --trocken zeigt den Plan, ohne etwas herunterzuladen.
#
# --aktualisieren holt nur das Texturpaket neu (Hintergruende, Objekte, Ebenen, Fonts),
# auch wenn schon Dateien liegen. Kostueme, Videos und Musik bleiben unangetastet.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MANIFEST="$ROOT/scripts/assets_manifest.txt"
ZIEL=""
SPIEL=""
OHNE_HD=0
PRUEFEN=0
HOLEN=0
TROCKEN=0
AKTUALISIEREN=0

while [ $# -gt 0 ]; do
    case "$1" in
        --ziel)    ZIEL="$2"; shift 2 ;;
        --spiel)   SPIEL="$2"; shift 2 ;;
        --ohne-hd) OHNE_HD=1; shift ;;
        --pruefen) PRUEFEN=1; shift ;;
        --holen)   HOLEN=1; shift ;;
        --trocken) TROCKEN=1; shift ;;
        --aktualisieren) AKTUALISIEREN=1; HOLEN=1; shift ;;
        *) echo "unbekannt: $1"; exit 2 ;;
    esac
done

[ -n "$ZIEL" ] || { echo "Bitte --ziel angeben."; exit 2; }

FEHLT=0
MISSING=()
QUIET=0

melde() {
    [ "$QUIET" -eq 0 ] && printf '%-6s %s\n' "$1" "$2"
    return 0
}

vermerke_fehlt() {
    FEHLT=$((FEHLT + 1))
    MISSING+=("$1")
}

pruefe_datei() { # key label pfad
    if [ -f "$3" ]; then melde ok "$2"; else melde fehlt "$2"; vermerke_fehlt "$1"; fi
}

pruefe_ordner() { # key label pfad
    if [ -d "$3" ] && [ -n "$(find "$3" -mindepth 1 -maxdepth 1 -print -quit 2>/dev/null)" ]; then
        melde ok "$2"
    else
        melde fehlt "$2"
        vermerke_fehlt "$1"
    fi
}

pruefe_spieldaten() {
    local f da=1
    for f in COMI.LA0 COMI.LA1 COMI.LA2; do
        if [ ! -f "$ZIEL/game/$f" ] && [ ! -f "$ZIEL/game/$(printf '%s' "$f" | tr 'A-Z' 'a-z')" ]; then
            da=0
        fi
    done
    if [ "$da" -eq 1 ]; then melde ok "Spieldaten (game/COMI.LA0..LA2)";
    else melde fehlt "Spieldaten (game/COMI.LA0..LA2)"; vermerke_fehlt game; fi
}

pruefe_alles() {
    FEHLT=0
    MISSING=()
    pruefe_datei  engine       "Engine (scummvm)"              "$ZIEL/scummvm"
    pruefe_ordner backgrounds  "Hintergruende (hd/backgrounds)" "$ZIEL/hd/backgrounds"
    pruefe_ordner objects      "Objekte (hd/objects)"           "$ZIEL/hd/objects"
    pruefe_ordner objects_layers "Layer (hd/objects_layers)"    "$ZIEL/hd/objects_layers"
    pruefe_ordner fonts        "Fonts (hd/fonts)"              "$ZIEL/hd/fonts"
    pruefe_ordner costumes     "Kostueme (hd/costumes)"         "$ZIEL/hd/costumes"
    pruefe_ordner audio        "Audio (hd/audio)"              "$ZIEL/hd/audio"
    pruefe_spieldaten
    if [ "$QUIET" -eq 0 ]; then
        printf 'fehlt: %d\n' "$FEHLT"
    fi
}

baustein_noetig() { # baustein
    local b="$1" m
    for m in "${MISSING[@]}"; do
        [ "$m" = "$b" ] && return 0
    done
    return 1
}

baustein_erledigt() { # baustein: aus MISSING entfernen
    local b="$1" rest=() m
    for m in "${MISSING[@]}"; do
        [ "$m" = "$b" ] || rest+=("$m")
    done
    MISSING=("${rest[@]}")
    return 0
}

lade_paket() { # version datei url groesse
    local version="$1" datei="$2" url="$3" groesse="$4"
    local ablage="$ZIEL/.downloads"
    local zip="$ablage/$datei" ist
    mkdir -p "$ablage"
    if [ -f "$zip" ] && [ "$(stat -c%s "$zip" 2>/dev/null || echo 0)" -eq "$groesse" ]; then
        echo "  schon geladen: $zip"
    else
        echo "  lade $url"
        if command -v curl >/dev/null 2>&1; then
            curl -fL --retry 3 -o "$zip.part" "$url"
        else
            wget -q -O "$zip.part" "$url"
        fi
        mv -f "$zip.part" "$zip"
    fi
    ist="$(stat -c%s "$zip" 2>/dev/null || echo 0)"
    if [ "$ist" -ne "$groesse" ]; then
        echo "  WARNUNG: $datei hat $ist Bytes, erwartet $groesse" >&2
        return 1
    fi
    echo "  entpacke nach $ZIEL"
    if command -v unzip >/dev/null 2>&1; then
        unzip -q -o "$zip" -d "$ZIEL"
    else
        python3 -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$zip" "$ZIEL"
    fi
}

hole_pakete() {
    [ -f "$MANIFEST" ] || { echo "Manifest fehlt: $MANIFEST" >&2; return 2; }
    local version datei url groesse bausteine noetig b geplant=0

    # Ein Baustein kann aus mehreren Paketen kommen (Kostueme liegen in drei Teilen).
    # Deshalb zaehlen, wie viele Zeilen ihn liefern, und erst nach dem letzten als erledigt
    # vermerken. Vorher galt ein Baustein nach dem ersten Paket als versorgt.
    declare -A PROVIDERS=()
    local v d u g bs comps0 x
    while IFS='|' read -r v d u g bs; do
        case "$v" in ''|\#*) continue ;; esac
        IFS=',' read -r -a comps0 <<< "$bs"
        for x in "${comps0[@]}"; do
            PROVIDERS[$x]=$(( ${PROVIDERS[$x]:-0} + 1 ))
        done
    done < "$MANIFEST"
    while IFS='|' read -r version datei url groesse bausteine; do
        case "$version" in ''|\#*) continue ;; esac
        noetig=0
        local comps=()
        IFS=',' read -r -a comps <<< "$bausteine"
        if [ "$AKTUALISIEREN" -eq 1 ]; then
            # Nur die Texturteile neu holen; Kostueme sind eigene Pakete und bleiben liegen.
            for b in "${comps[@]}"; do
                case "$b" in
                    backgrounds|objects|objects_layers|fonts) noetig=1 ;;
                esac
            done
        else
            for b in "${comps[@]}"; do
                baustein_noetig "$b" && noetig=1
            done
        fi
        [ "$noetig" -eq 1 ] || continue
        geplant=$((geplant + 1))
        if [ "$TROCKEN" -eq 1 ]; then
            echo "  wuerde holen: $datei ($version, $groesse Bytes) fuer $bausteine"
            echo "    $url"
        else
            echo "== $datei ($version) fuer $bausteine"
            lade_paket "$version" "$datei" "$url" "$groesse" || return 1
        fi
        for b in "${comps[@]}"; do
            PROVIDERS[$b]=$(( ${PROVIDERS[$b]:-1} - 1 ))
            [ "${PROVIDERS[$b]}" -le 0 ] && baustein_erledigt "$b"
        done
    done < "$MANIFEST"
    if [ "$geplant" -eq 0 ]; then
        echo "  Keine Manifest-Pakete noetig."
    elif [ "$TROCKEN" -eq 1 ]; then
        echo "  --trocken: $geplant Paket(e) geplant, nichts heruntergeladen."
    fi
    local m rest=()
    for m in "${MISSING[@]}"; do
        case "$m" in
            engine|game|audio) rest+=("$m") ;;
        esac
    done
    for m in "${rest[@]}"; do
        case "$m" in
            engine) echo "  Engine nicht im Manifest: release/linux/scummvm bereitstellen." ;;
            game)   echo "  Spieldaten nicht im Manifest: COMI.LA0..LA2 aus der eigenen Kopie kopieren." ;;
            audio)  echo "  Audio nicht im Manifest: optionaler Soundtrack, siehe docs/CD_QUALITY_MUSIC.md." ;;
        esac
    done
    return 0
}

if [ "$PRUEFEN" -eq 1 ] || [ "$HOLEN" -eq 1 ]; then
    if [ "$HOLEN" -eq 1 ]; then
        QUIET=1
        pruefe_alles
        QUIET=0
        # Grosse Pakete nur holen, wenn etwas fehlt. --aktualisieren heisst: nichts Grosses
        # nachladen, nur die Aenderungspakete anwenden (das ist der Sinn des Updaters).
        if [ "$FEHLT" -eq 0 ]; then
            echo "Alle Bausteine vorhanden."
        elif [ "$AKTUALISIEREN" -eq 1 ]; then
            echo "Fehlende Bausteine werden bei --aktualisieren nicht nachgeladen."
        else
            hole_pakete
        fi
        # Kleine Aenderungen kommen als eigene Pakete dazu (scripts/patches_manifest.txt).
        # Sie werden IMMER angewendet, auch wenn sonst alles vorhanden ist; angewendete
        # Pakete stehen in <ziel>/hd/.patches und werden nicht zweimal geladen.
        if [ -f "$ROOT/scripts/patches_manifest.txt" ]; then
            echo "== Aenderungspakete"
            bash "$ROOT/scripts/patch_apply.sh" "$ZIEL/hd" "$ROOT/scripts/patches_manifest.txt" \
                 $([ "$TROCKEN" -eq 1 ] && echo --trocken) || exit 1
        fi
        echo "== Pruefung nach dem Holen"
        pruefe_alles
        exit $([ "$FEHLT" -eq 0 ] && echo 0 || echo 1)
    fi
    pruefe_alles
    exit $([ "$FEHLT" -eq 0 ] && echo 0 || echo 1)
fi

[ -n "$SPIEL" ] || { echo "Bitte --spiel angeben (Ordner mit COMI.LA0)."; exit 2; }
[ -f "$SPIEL/COMI.LA0" ] || { echo "In $SPIEL fehlt COMI.LA0."; exit 2; }

mkdir -p "$ZIEL/game" "$ZIEL/hd"
echo "== Spieldaten"
for f in COMI.LA0 COMI.LA1 COMI.LA2 comi.la0 comi.la1 comi.la2; do
    [ -f "$SPIEL/$f" ] && cp -f "$SPIEL/$f" "$ZIEL/game/" && echo "  $f"
done

echo "== Engine"
cp -f "$ROOT/release/linux/scummvm" "$ZIEL/"
cp -f "$ROOT/release/linux/scummvm_video.ini" "$ZIEL/"
cp -f "$ROOT/release/linux/start_comi_hd.sh" "$ZIEL/"
chmod +x "$ZIEL/scummvm" "$ZIEL/start_comi_hd.sh"

if [ "$OHNE_HD" -eq 0 ]; then
    echo "== HD-Assets"
    if [ -d "$ROOT/release/linux/hd" ]; then
        cp -a "$ROOT/release/linux/hd/." "$ZIEL/hd/"
        echo "  aus release/linux/hd kopiert ($(find "$ZIEL/hd" -type f | wc -l) Dateien)"
    else
        echo "  release/linux/hd fehlt; Packs muessen von Hand entpackt werden:" >&2
        echo "    unzip hd_assets_part1.zip -d \"$ZIEL\"" >&2
    fi
fi

echo "== Pruefung"
"$ZIEL/scummvm" --version | head -1
[ -f "$ZIEL/game/COMI.LA0" ] && echo "  Spieldaten vollstaendig"
[ -d "$ZIEL/hd/backgrounds" ] && echo "  HD-Hintergruende: $(ls "$ZIEL/hd/backgrounds" | wc -l)"

cat <<HINWEIS

Fertig. Starten mit:
    cd "$ZIEL" && ./start_comi_hd.sh

Eigene HD-Upscales: Bilder nach "$ZIEL/hd" legen und vorher pruefen mit
    python3 "$ROOT/scripts/validate_hd_mod.py" --dir "$ZIEL/hd"

Fehlende Bausteine spaeter pruefen und nachholen:
    bash "$ROOT/scripts/install.sh" --pruefen --ziel "$ZIEL"
    bash "$ROOT/scripts/install.sh" --holen --ziel "$ZIEL"
HINWEIS
