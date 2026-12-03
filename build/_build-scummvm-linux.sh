#!/usr/bin/env bash
# ============================================================
# Build ScummVM HD Fork for the current host (Linux or macOS)
# Output: build/out/scummvm (Linux/macOS) or build/out/scummvm.exe (MSYS2)
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/_common.sh"

# Ensure output dir
mkdir -p "$BUILD_DIR/out"

# ── Ziel hart bestimmen ─────────────────────────────────
# build-all.sh gibt das Ziel explizit mit. Ohne Argument wird es aus dem echten uname-Wert
# abgeleitet: Darwin ist macOS, Linux ist Linux, MSYS2/MinGW ist Windows. Es gibt keinen
# stillen Fallback auf Linux mehr.
if [ -n "${COMI_NATIVE_TARGET:-}" ]; then
    BUILD_TARGET="$COMI_NATIVE_TARGET"
else
    case "$(uname -s)" in
        Darwin)                 BUILD_TARGET="macos" ;;
        Linux)                  BUILD_TARGET="linux" ;;
        MINGW*|MSYS*|CYGWIN*)   BUILD_TARGET="windows" ;;
        *) err "Unbekanntes Host-System: $(uname -s)"; exit 1 ;;
    esac
    case "${MSYSTEM:-}" in MINGW*|MSYS*|UCRT*) BUILD_TARGET="windows" ;; esac
fi

# Harte Zielpruefung: ein macOS-Ziel auf Linux (oder umgekehrt) darf nie still einen
# falschen Build erzeugen. Genau diese stille Annahme liess den macOS-Job "Linux" melden.
case "$BUILD_TARGET" in
    macos)
        [ "$(uname -s)" = "Darwin" ] || { err "Ziel 'macos' auf $(uname -s): braucht Darwin."; exit 1; } ;;
    linux)
        [ "$(uname -s)" = "Linux" ] || { err "Ziel 'linux' auf $(uname -s): braucht Linux."; exit 1; } ;;
    windows)
        [ -n "${MSYSTEM:-}" ] || { err "Ziel 'windows' braucht MSYS2/MinGW (MSYSTEM)."; exit 1; } ;;
    *)
        err "Unbekanntes Build-Ziel: $BUILD_TARGET"; exit 1 ;;
esac

case "$BUILD_TARGET" in
    macos)   TARGET_LABEL="macOS" ;;
    linux)   TARGET_LABEL="Linux" ;;
    windows) TARGET_LABEL="Windows" ;;
esac

# macOS-Toolchain: Apple clang (17 und auch LLVM 19) deutet
#   Common::FSNode a(Common::Path(namedFiles[it->_key]));
# in engines/scumm/hd_asset_manager.cpp als Funktionsdeklaration (Most Vexing Parse) und
# bricht mit "member reference base type ... is not a structure or union" ab. Der Quellcode
# in engines/ darf in diesem Auftrag nicht geaendert werden. Die macOS-Runner bringen
# Homebrew-GCC mit, das die Zeile als Variable akzeptiert. Deshalb hier bewusst GCC waehlen
# und bei fehlendem GCC klar abbrechen, statt wieder still mit clang zu scheitern.
if [ "$BUILD_TARGET" = "macos" ]; then
    MAC_GCC=""
    for cand in gcc-15 gcc-14 gcc-13; do
        version="${cand#gcc-}"
        if command -v "$cand" >/dev/null 2>&1 && command -v "g++-$version" >/dev/null 2>&1; then
            MAC_GCC="$cand"
            break
        fi
    done
    if [ -z "$MAC_GCC" ]; then
        err "Kein Homebrew-GCC (gcc-13/14/15) gefunden."
        err "Apple clang scheitert an engines/scumm/hd_asset_manager.cpp:114 (Most Vexing Parse)."
        exit 1
    fi
    export CC="$MAC_GCC"
    export CXX="g++-${MAC_GCC#gcc-}"
    info "macOS-Toolchain: $CC / $CXX (Apple clang lehnt hd_asset_manager.cpp:114 ab)"
fi

# Check if already built and up to date
if [ "$BUILD_TARGET" = "windows" ]; then
    SCUMMVM_LINUX="$BUILD_DIR/out/scummvm.exe"
else
    SCUMMVM_LINUX="$BUILD_DIR/out/scummvm"
fi
if [ -f "$SCUMMVM_LINUX" ]; then
    info "$TARGET_LABEL binary already exists at $SCUMMVM_LINUX"
    info "Remove it to rebuild, or run: make -C $BUILD_DIR_LINUX"
    exit 0
fi

# Create build directory in fork
# MSYS2: im Quellbaum bauen. Out-of-tree schreibt configure einen Makefile, der auf
# /d/a/.../scummvm/fork/Makefile zeigt, und Windows-make findet diesen Pfad nicht.
if [ "$BUILD_TARGET" = "windows" ]; then
    BUILD_DIR_LINUX="$FORK_DIR"
else
    BUILD_DIR_LINUX="$FORK_DIR/build-linux"
fi
mkdir -p "$BUILD_DIR_LINUX"

# Build or find SDL2
if [ -f "$SDL2_NATIVE_DIR/bin/sdl2-config" ]; then
    export SDL_CONFIG="$SDL2_NATIVE_DIR/bin/sdl2-config"
    export PATH="$SDL2_NATIVE_DIR/bin:$PATH"
    info "Using locally built SDL2 from $SDL2_NATIVE_DIR"
elif command -v sdl2-config &>/dev/null; then
    info "Using system SDL2: $(sdl2-config --version)"
else
    err "SDL2 not found! Build SDL2 first with _build-sdl2-native.sh"
    err "Or install system SDL2: sudo apt install libsdl2-dev"
    exit 1
fi

# ── Build libpng + zlib natively (if not already) ────────
NATIVE_PREFIX="$INSTALL_DIR/native-prefix"
# zlib und libpng: liegen die Quellen nicht vor (Linux laedt sie nicht herunter), werden die
# Systembibliotheken benutzt. Vorher brach der Build hier mit "No such file or directory" ab,
# obwohl zlib1g-dev und libpng-dev installiert waren.
if [ ! -d "$DEPS_DIR/zlib-1.3.1" ] || [ ! -d "$DEPS_DIR/libpng-1.6.44" ]; then
    info "zlib/libpng sources not present, using system libraries"
    export PKG_CONFIG_PATH="/usr/lib/x86_64-linux-gnu/pkgconfig:/usr/lib/pkgconfig:${PKG_CONFIG_PATH:-}"
elif [ ! -f "$NATIVE_PREFIX/lib/libpng16.a" ] || [ ! -f "$NATIVE_PREFIX/lib/libz.a" ]; then
    info "Building zlib natively..."
    cd "$DEPS_DIR/zlib-1.3.1"
    CC=gcc CXX=g++ ./configure --prefix="$NATIVE_PREFIX" --static 2>&1 | tail -3
    make -j$(ncores) 2>&1 | tail -3
    make install 2>&1 | tail -3

    info "Building libpng natively..."
    cd "$DEPS_DIR/libpng-1.6.44"
    CC=gcc CXX=g++ LDFLAGS="-L$NATIVE_PREFIX/lib" CPPFLAGS="-I$NATIVE_PREFIX/include" \
        ./configure --prefix="$NATIVE_PREFIX" --enable-static --disable-shared 2>&1 | tail -3
    make -j$(ncores) 2>&1 | tail -3
    make install 2>&1 | tail -3

    ok "libpng + zlib built natively"
fi
# Das selbst gebaute SDL2 liegt in einem eigenen Prefix. Ohne diese beiden Pfade scheitert der
# Test-Link von configure auf macOS an fehlenden Symbolen und meldet "Checking for SDL... no"
# (Linux faellt zurueck auf die Systembibliothek und merkt es nicht).
export CPPFLAGS="-I$SDL2_NATIVE_DIR/include -I$SDL2_NATIVE_DIR/include/SDL2 -I$NATIVE_PREFIX/include"
export LDFLAGS="-L$SDL2_NATIVE_DIR/lib -L$NATIVE_PREFIX/lib"
export PKG_CONFIG_PATH="$NATIVE_PREFIX/lib/pkgconfig"

# macOS: Homebrew-SDL2 benutzen. Der lokale SDL2-Bau laesst sich dort nicht durch den
# Configure-Test von ScummVM bringen ("Checking for SDL... no"), die Brew-Fassung schon.
if [ "$BUILD_TARGET" = "macos" ] && command -v brew >/dev/null 2>&1; then
    SDL2_NATIVE_DIR="$(brew --prefix sdl2)"
    export CPPFLAGS="-I$SDL2_NATIVE_DIR/include -I$SDL2_NATIVE_DIR/include/SDL2"
    export LDFLAGS="-L$SDL2_NATIVE_DIR/lib"
    export SDL_CONFIG="$SDL2_NATIVE_DIR/bin/sdl2-config"
    export PKG_CONFIG_PATH="$SDL2_NATIVE_DIR/lib/pkgconfig:$PKG_CONFIG_PATH"
    info "Using Homebrew SDL2: $SDL2_NATIVE_DIR"
fi

cd "$BUILD_DIR_LINUX"

# Welches Ziel steht in einer vorhandenen config.mk? macOS setzt MACOSX = 1, Windows
# WIN32 = 1, alles andere ist der POSIX/Linux-Zweig.
configured_target() {
    if grep -qE "^MACOSX = 1" config.mk 2>/dev/null; then
        echo "macos"
    elif grep -qE "^WIN32 = 1" config.mk 2>/dev/null; then
        echo "windows"
    else
        echo "linux"
    fi
}

configure_scummvm() {
    info "Configuring ScummVM for $TARGET_LABEL..."
# --with-sdl-prefix: ohne diese Angabe findet configure das selbst gebaute SDL2 nicht und
#   faellt auf "Checking for SDL... no" zurueck. --enable-engine braucht den Bindestrich:
#   "scumm_7_8" wird stillschweigend ignoriert, dann fehlt genau der Engine-Teil fuer COMI.
    # --disable-jpeg: COMI braucht kein JPEG (HD-Texturen sind PNG). Ohne den Schalter haengt das
    # Binary an libjpeg.so.8 aus dem Build-System, eine SONAME, die Debian so nicht hat -
    # das Spiel startet dort dann nicht.
    # Achtung: keine Kommentarzeilen zwischen die mit \ fortgesetzten Argumente schreiben,
    # das beendet den Befehl und endet in "command not found" (Exit 127).
    # --enable-static: ScummVM holt SDL dann ueber "sdl2-config --static-libs", also aus der
    # selbst gebauten libSDL2.a. Ohne das haengt das Linux-Binary an libSDL2-2.0.so.0 und
    # startet nur, wo das Paket installiert ist. Auf macOS ist es umgekehrt (Brew-SDL2, dynamic).
    STATIC_OPT=""
    if [ "$BUILD_TARGET" = "linux" ]; then STATIC_OPT="--enable-static"; fi
    "$FORK_DIR/configure" \
        $STATIC_OPT \
        --opengl-mode=gl \
        --enable-verbose-build \
        --disable-nasm \
        --disable-all-engines \
        --enable-engine=scumm,scumm-7-8 \
        --with-sdl-prefix="$SDL2_NATIVE_DIR" \
        --disable-jpeg \
        --with-png-prefix="$NATIVE_PREFIX" \
        --with-zlib-prefix="$NATIVE_PREFIX" \
        2>&1 | tail -5

    # Verify scumm_7_8 is enabled
    if ! grep -q "ENABLE_SCUMM_7_8 = 1" config.mk 2>/dev/null; then
        err "SCUMM v7-8 engine not enabled! Check configure flags."
        err "Hint: use --enable-engine=scumm,scumm-7-8 (hyphen, not underscore)"
        exit 1
    fi
    # Verify PNG support (anchored: the commented '# USE_PNG = 1' line must NOT count).
    if ! grep -qE "^USE_PNG = 1" config.mk 2>/dev/null; then
        err "PNG support not enabled in config.mk — HD textures would be missing."
        exit 1
    fi
    # Hard target check: configure must have selected the platform we asked for.
    CFG_TARGET="$(configured_target)"
    if [ "$CFG_TARGET" != "$BUILD_TARGET" ]; then
        err "configure erzeugte ein '$CFG_TARGET'-Ziel, erwartet war '$BUILD_TARGET'."
        err "config.mk: $BUILD_DIR_LINUX/config.mk"
        exit 1
    fi
    ok "ScummVM configured for $TARGET_LABEL"
}

NEED_CONFIGURE=0
if [ ! -f "config.mk" ]; then
    NEED_CONFIGURE=1
else
    CFG_TARGET="$(configured_target)"
    if [ "$CFG_TARGET" != "$BUILD_TARGET" ]; then
        warn "config.mk ist fuer '$CFG_TARGET', gebaut werden soll '$BUILD_TARGET' — neu konfigurieren."
        NEED_CONFIGURE=1
    elif ! grep -qE "^USE_PNG = 1" config.mk 2>/dev/null; then
        warn "PNG support not enabled in config.mk — reconfiguring."
        NEED_CONFIGURE=1
    fi
fi

if [ "$NEED_CONFIGURE" = 1 ]; then
    # Unter MSYS2 wird im Quellbaum gebaut; dort ist Makefile die eingecheckte Datei und
    # darf nicht geloescht werden. Nur out-of-tree (Linux/macOS) erzeugt configure sie neu.
    if [ "$BUILD_TARGET" = "windows" ]; then
        rm -f config.mk config.h config.log
    else
        rm -f config.mk config.h config.log Makefile
    fi
    configure_scummvm
else
    info "Already configured for $TARGET_LABEL — reusing config.mk"
fi

info "Building ScummVM ($TARGET_LABEL)..."
# Vollstaendiges Log mitschreiben: "| tail -5" verschluckt bei einem Link-Fehler genau die
# Zeile mit der Ursache (auf MSYS2 war im CI nichts mehr zu sehen ausser "exit code 2").
# Bei einem Fehlschlag werden die Zeilen mit error:/Error gezeigt, nicht die letzten 30.
report_make_errors() {
    local log="$1"
    local hits
    hits="$(grep -nE 'error:|Error|fatal error:|undefined reference|collect2:|ld: ' "$log" || true)"
    err "make failed — Fehlerzeilen aus $log:"
    if [ -n "$hits" ]; then
        printf '%s\n' "$hits" | tail -80
    else
        warn "Keine Zeile mit error:/Error gefunden; letzte 40 Zeilen zur Orientierung:"
        tail -40 "$log"
    fi
}
if ! make -j$(ncores) > "$BUILD_DIR_LINUX/make.log" 2>&1; then
    report_make_errors "$BUILD_DIR_LINUX/make.log"
    exit 1
fi
tail -5 "$BUILD_DIR_LINUX/make.log"

# Check result
if [ ! -f "scummvm" ]; then
    err "Build failed — scummvm binary not found"
    exit 1
fi

# Verify static SDL2: the released Linux binary must be self-contained
# (sdl2-config --libs returns -Bstatic flags). Dynamic SDL2 means desktop
# users need a matching system SDL2 — we ship static instead.
# NOTE: grep -c, not grep -q (pipefail + SIGPIPE issue, see windows script).
# Dynamisches SDL2 ist kein Fehler, solange die Bibliothek im Build-Baum liegt und per rpath
# gefunden wird: dann laeuft das Binary ohne systemweite Installation. Vorher brach der Build
# hier ab, obwohl er erfolgreich kompiliert hatte.
if [ "$(ldd scummvm 2>/dev/null | grep -c libSDL2)" -ne 0 ]; then
    if ldd scummvm 2>/dev/null | grep libSDL2 | grep -q "$SDL2_NATIVE_DIR"; then
        warn "Binary links SDL2 from $SDL2_NATIVE_DIR (rpath), that is fine for local use"
    else
        warn "Binary links system SDL2, users need the same package installed"
    fi
fi
ok "$TARGET_LABEL binary built: $(ls -lh scummvm | awk '{print $5}')"

# Copy to output. Unter MSYS2 heisst das Ergebnis scummvm.exe, das Skript hat aber bisher
# immer "scummvm" kopiert — deshalb fand der Strip die Datei nicht.
BIN_SRC=scummvm
[ -f scummvm.exe ] && BIN_SRC=scummvm.exe
cp "$BIN_SRC" "$SCUMMVM_LINUX"

# Strip
info "Stripping binary..."
strip "$SCUMMVM_LINUX" || warn "strip fehlgeschlagen, Binary bleibt ungestrippt"

ok "$TARGET_LABEL binary: $SCUMMVM_LINUX ($(du -h "$SCUMMVM_LINUX" | cut -f1))"
