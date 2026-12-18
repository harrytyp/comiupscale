# Tests Launcher-Lock: Randfaelle in `services/lock.rs`

Branch: `tests-launcher-lock` (Basis `origin/main`, `6de31959`)
Rolle: coder (kein Build, keine Emulation, keine Messung)
Datum: 18.12.2026

## Ergebnis

Nur der Testblock in `launcher/src/services/lock.rs` wurde erweitert. Keine
Produktionszeile geaendert. Die Tests belegen die Randfaelle von `acquire`,
`read_owner` und `path` und raeumen ihr `temp_dir` jeweils mit
`remove_dir_all` auf.

### Testnamen vorher (2)

- `second_acquire_fails_and_drop_releases`
- `stale_locks_are_taken_over`

### Testnamen nachher (7, davon 5 neu)

- `second_acquire_fails_and_drop_releases` (unveraendert)
- `stale_locks_are_taken_over` (unveraendert)
- `empty_lock_file_is_taken_over_and_rewritten` (neu): 0-Byte-Sperrdatei wird
  als verwaist uebernommen und mit `"<pid> <now_secs>"` neu beschrieben.
- `missing_parent_directories_are_created` (neu): fehlendes Elternverzeichnis
  zwei Ebenen unter `temp_dir` wird von `acquire` angelegt.
- `fresh_lock_with_live_owner_is_rejected` (neu): frische Sperre mit
  `std::process::id()` und aktuellem Zeitstempel liefert `Err` mit
  `"held by another instance"`.
- `old_lock_with_live_owner_is_taken_over` (neu): Sperre mit lebendem Besitzer
  und Zeitstempel `now - 7200` wird uebernommen und neu beschrieben.
- `path_returns_the_acquired_path` (neu): `path()` liefert exakt den
  uebergebenen Pfad.

## Befund

Kein Befund: die Erwartungen der neuen Tests stimmen mit dem gelesenen
Produktionscode ueberein (`read_owner` -> `None` = stale, `is_stale` mit
3600-s-Grenze und `process_alive`, `create_dir_all` fuer Elternverzeichnisse,
`Lock::path` gibt `&self.path` zurueck). Eine Laufzeitbestaetigung steht aus
und ist Aufgabe des Builders.

## Aenderung

`git diff --stat`:

```
 launcher/src/services/lock.rs | 60 +++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 60 insertions(+)
```

## Builder-Pruefung

Kommando:

```
./launcher/cargo.sh test -j1
```

Erfolgskriterium: alle Tests gruen; die fuenf neuen Testnamen
`empty_lock_file_is_taken_over_and_rewritten`,
`missing_parent_directories_are_created`,
`fresh_lock_with_live_owner_is_rejected`,
`old_lock_with_live_owner_is_taken_over` und
`path_returns_the_acquired_path` stehen je genau einmal in der Testausgabe.

### Builder-Lauf 18.12.2026 (Rolle build)

- `./launcher/cargo.sh check`: rc=0 (nur bestehende Warnungen).
- `./launcher/cargo.sh test -j1`: rc=0; lib 149 passed/0 failed, bin
  153 passed/0 failed, alle weiteren Gruppen gruen. Die fuenf neuen Lock-Tests
  stehen in lib und bin je genau einmal mit `ok`.
- Vorbestehender Flake in `services::components::tests::repair_features_music_only_needs_only_ffmpeg_spec`
  (im Pruefer-Lauf des Coders reproduzierbar, auf main unveraendert):
  Test-Helfer `sha()` in `launcher/src/services/components.rs:819` nutzte nur
  PID und Datenlaenge im Temp-Dateinamen, gleiche Laengen kollidierten parallel.
  Helfer um einen atomaren Fortschrittszaehler (`COUNTER`) im Dateinamen
  ergaenzt; danach volle Suite gruen. Keine Produktionszeile geaendert.
- C++-Build: kein C++-Diff, Slot-Worktree ohne `build-x11`; im Haupt-Repo
  `scummvm/fork/build-x11` unter `flock build.lock make -j1`: rc=0.
