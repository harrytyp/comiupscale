# BEFUND HD_ENV – Debug-Variablen beenden den Fork stumm

**Ergebnis:** Kein Fehler im ScummVM-Fork. Die Repro-Befehle rufen `env` auf. In dieser
Umgebung liegt `/opt/data/home/.local/bin` vor `/usr/bin` im `PATH`, und dort liegt eine
Datei `env`, die nur zum Sourcen aus `~/.profile` gedacht ist. Wird sie als Kommando
ausgeführt, setzt sie in einer Subshell `PATH` und beendet sich mit 0, **ohne das
uebergebene Programm zu starten**. Damit ist `env HD_...=1 scummvm ...` ein reiner
No-op: rc=0, keine Ausgabe, kein ScummVM-Prozess. Das erklaert alle Beobachtungen,
einschliesslich der 0-Byte-Logs frueherer Autopilot-Laeufe.

## 1. Ursache mit Datei:Zeile

Betroffene Datei (ausserhalb des Repos, Teil der Shell-Umgebung):

```
/opt/data/home/.local/bin/env        (Datei, ausfuehrbar, 11 Zeilen)
/opt/data/home/.profile:2            . "$HOME/.local/bin/env"
PATH: ...:/opt/data/home/.local/bin:/usr/local/bin:/usr/bin:...
```

Der Inhalt vor dem Fix (vollstaendig, siehe `issue_hdenv/env.vorher`):

```sh
#!/bin/sh
# add binaries to PATH if they aren't added yet
# affix colons on either side of $PATH to simplify matching
case ":${PATH}:" in
    *:"$HOME/.local/bin":*)
        ;;
    *)
        # Prepending path in case a system-installed binary needs to be overridden
        export PATH="$HOME/.local/bin:$PATH"
        ;;
esac
```

Es gibt keine Argumentverarbeitung. `case` trifft zu (Verzeichnis ist bereits im PATH),
das Skript endet mit 0. `exec`/`"$@"` kommt nicht vor.

Der Beweis, dass der Variablenname keine Rolle spielt – jeder `env`-Aufruf mit Argumenten
wird verschluckt:

```
$ type env
env is hashed (/opt/data/home/.local/bin/env)
$ env FOO=1 /bin/echo INNER_RAN      # vor dem Fix
$ echo $?
0                                     # "INNER_RAN" fehlt
$ env HD_DUMP_SEQ=1 $B --version      # vor dem Fix
$ echo $?
0                                     # keine Ausgabe, obwohl --version sonst druckt
$ $B --version                        # direkt, ohne env
ScummVM 2026.2.1gitdirty ...
```

Damit ist auch ausgeschlossen, dass ein `HD_*`-Wert oder ein Engine-Pfad die Ursache ist:
`env` wird vor jedem ScummVM-Code ausgewertet. Der Fork erreicht in den fehlerhaften
Laeufen `main()`/`scummvm_main()` nie.

## 2. Ausgeschlossene Kandidaten (nicht erreicht)

Alle genannten Code-Stellen sind unschuldig, weil der Prozess bei `env VAR=...` gar nicht
startet. Zusaetzlich wurden sie gegen das Symptom geprueft (direkter Binary-Aufruf mit
denselben Variablen funktioniert):

- `scummvm/fork/engines/scumm/scumm.cpp:3329-3340` `hdAufnahmenPruefen()` /
  `g_system->fatalError()`: wuerde mit exit(1) und einer Warnung enden, nicht mit rc=0
  und 0 Byte. Wird nur aus den Zeit-/Bild-Grenzen bei 3347/3355/3369 aufgerufen.
- `scummvm/fork/engines/scumm/scumm.cpp:3347-3375` `HD_DUMP_AT` / `HD_EXIT_AFTER` /
  `HD_EXIT_AFTER_SHOTS` -> `g_system->quit()`: erreicht erst nach Spielframes, schreibt
  vorher Ausgabe.
- `scummvm/fork/engines/scumm/room.cpp:354-362` `HD_CAPTURE_ROOM`/`HD_JUMP_ROOM` ->
  `_hdCaptureArmed = true`: reiner Zustandswechsel, kein quit.
- `scummvm/fork/engines/scumm/gfx.cpp:4630-4727` `HD_DUMP_SEQ` -> `h%05d.ppm`/`r%05d.ppm`:
  schreibt nur, beendet nichts; fehlendes Verzeichnis haette nur zu fehlenden Dateien
  gefuehrt, nicht zu rc=0 vor jeder Ausgabe.
- Schreibfehler `hd_seq`/`hd_state.log`: `hd_seq` existiert und ist beschreibbar; der
  Bypass-Lauf schrieb 81 `h*.ppm`. Kein Fehlerpfad fuehrt zu einem stillen rc=0.
- `HD_STATE_LOG` wird im Code nicht gelesen (nur `HD_STATE_LOG_OFF`,
  `gfx.cpp:1713`); das Symptom trat auch mit beliebigen anderen Variablen auf (siehe
  `FOO=1` oben).

`gdb` ist nicht installiert (`which gdb` leer); ein Backtrace war daher nicht noetig,
weil der Fehler vor dem Prozessstart liegt.

## 3. Fix

Die Datei wird so ergaenzt, dass sie beim Ausfuehren mit Argumenten an das echte
`/usr/bin/env` weiterreicht, beim Sourcen (ohne Argumente, wie in `~/.profile` und
`~/.zshrc`) aber unveraendert den PATH setzt:

```sh
#!/bin/sh
# This file is meant to be sourced from ~/.profile, but ~/.local/bin is also on
# PATH, so a bare `env` resolves to it. Without this guard an executed
# `env VAR=... command` silently ignored its arguments and exited 0. Sourcing
# (no arguments) keeps the original PATH behaviour below.
if [ "$#" -gt 0 ]; then
    exec /usr/bin/env "$@"
fi
# add binaries to PATH if they aren't added yet
...
```

Dateien: `issue_hdenv/env.vorher` (alt), `issue_hdenv/env.nachher` (neu). Die Datei liegt
in der Shell-Umgebung, nicht im Git-Repo; der Commit enthaelt daher den Befund und die
Belege. Die Aenderung wurde angewendet und verifiziert.

Gegenprobe, dass Sourcen unveraendert funktioniert:

```
$ bash -c '. /opt/data/home/.local/bin/env; echo rc=$?'
rc=0
```

## 4. Messwerte vorher/nachher

Repro wie im Auftrag, aus `/opt/data/local/comi-hd-repo/reports/konform/run36`,
`B=.../build-x11/scummvm`, `I=.../release/linux/scummvm_video.ini`.

| Lauf | rc | Logbytes | h*.ppm |
|---|---:|---:|---:|
| vorher, ohne Variable (direkt) | 124 | 11531 | 0 |
| vorher, `env HD_DUMP_SEQ=1` | **0** | **0** | 0 |
| nachher, ohne Variable (direkt) | 124 | 7637 | 0 |
| nachher, `env HD_DUMP_SEQ=1` | **124** | **9463** | 0 (kein Capture-Raum) |
| nachher, `env HD_DUMP_SEQ=1 HD_CAPTURE_ROOM=87 HD_DUMP_AT=20` | **124** | **29238** | **55 h + 55 r** |

Der Capture-Lauf wurde mit `timeout 30` gefahren; die 81 Bilder im Bypass-Lauf oben
(`/usr/bin/env`, `timeout 60`) zeigen, dass die Bildzahl nur von der Laufzeit abhaengt.
Belege: `issue_hdenv/vorher_HD_DUMP_SEQ.log` (0 Byte),
`issue_hdenv/nachher_HD_DUMP_SEQ.log`, `issue_hdenv/nachher_capture.log`,
`issue_hdenv/nachher_bypass_capture.log`.

Die frueheren Autopilot-Laeufe passen ins Bild: `work/dumps/36ab/hd.log` und
`work/dumps/36ab/off.log` sind vom 03.12. 07:33 und beide 0 Byte, weil
`/opt/data/projects/comi-hd/autopilot/font_ab36.sh:27` `env HD_DUMP_SEQ=1 ...` benutzt.
Diese Skripte muessen nach dem Fix nicht geaendert werden; sie funktionieren wieder, weil
`env` wieder das echte `env` ist. Alternativ kann ueberall `/usr/bin/env` verwendet werden.

## 5. Geaenderte Dateien

- Shell-Umgebung (nicht im Repo): `/opt/data/home/.local/bin/env` – Argumente werden an
  `/usr/bin/env` weitergegeben, Sourcen bleibt unveraendert.
- Dieses Repo: `reports/konform/BEFUND_HD_ENV.md`, Belege unter
  `reports/konform/issue_hdenv/`.

Kein ScummVM-Quelltext und keine Assets wurden geaendert.
