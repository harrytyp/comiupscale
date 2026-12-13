# COMI E7 — #66 und #67 selbst nachgemessen und geschlossen

Branch `e7-schliessen` von `origin/main` (`fea49f0b6be2fb04ca52e65e4e871471a90ba438`),
Lane `/opt/data/worktrees/comi-b`. Kein Code in `scummvm/` im Commit, kein Push,
kein Merge. Fremde Änderungen (`issue56/`, `issue65b/`) unberührt und nicht mitcommittet.
#46 und #27 bleiben offen (E4-Beleg aus dem Boot-Param-Eintritt; `BEFUND_46d.md`
hat dieselbe Frage schon offen gelassen).

## Vorbedingungen (K1)

- `git grep -c HD_66_FIX scummvm/` → keine Ausgabe, Exit 1, also **0** Treffer.
- `git merge-base --is-ancestor 0993d19c origin/main` → Exit 0 (ja).
  `0993d19c` = `fix(#67): make HD costume sort stable so actor limbs keep 8-bit paint order`.

| Issue | Befehl (eigene Messung, Lane-Binary auf `origin/main`) | Zahl | Urteil |
|---|---|---|---|
| #66 | `RUN=/opt/data/worktrees/comi-b/reports/konform/issue66/run_e7 HD_66_FIX=0 sh reports/konform/issue66/run_seq.sh`, dann `python3 reports/konform/issue66/measure66.py reports/konform/issue66/run_e7 --all` (vorher `make -C scummvm/fork/build-x11 scummvm`: keine Arbeit, Baum identisch zu `origin/main`) | `frames=958 sd_bg_frames(diffHR_bg<0.1)=0 []`; `grep -c 66MASK run_e7/run.log` = 0 | geschlossen (erwartet `frames>=800`, `sd_bg=0`: gehalten) |
| #67 | Laufspiegel von `autopilot/sicht.sh` aus dem Haupt-Repo (`/opt/data/projects/comi-hd/autopilot/sicht.sh`, `REPO` hart auf Haupt-Repo, daher gleiche Umgebung in der Lane: `HD_DUMP_SEQ=1 HD_DUMP_AT=25 HD_CAPTURE_ROOM=19 --boot-param=19`, Lane-Binary auf `origin/main`; aus: `git apply -R 0993d19c` nur Sort-Stelle in `gfx.cpp` fürs Messbinary, danach `git checkout -- scummvm/...` + Rebuild, `git diff scummvm/` leer) | an: Haut-orange Hand-Box (x454 y376, 126x74) Median **1839 px** über 33 Frames (min 1652), Bestpaar `h00003/r00003` Korrelation 0.967 mit 2114 px; aus: `h00000` **642 px**, Median 642 px (erwartet `>=1500 px` bei Fix an: gehalten) | geschlossen |

Belegordner #67 (neu erzeugt, Messartefakte in der Lane, ppm/png nicht committet):
`reports/konform/issue67/run_e7/pair-an/messung.txt` und
`reports/konform/issue67/run_e7aus/pair-aus/messung.txt`.
Zaehlung wie `reports/sicht/issues4-67-an/messung.txt` (Schwellen aus
`reports/konform/issue67/measure_67.py`: Haut-orange `R>150, 70<G<185, B<130, R-G>35`);
an den alten Paarbilddateien nachgerechnet: an 1835 / aus 642 px, wie im E4-Befund.

## Schliessungen

Je ein englischer Kommentar (hoechstens drei Saetze, Messwert + Belegpfad),
danach `gh issue close` fuer #66 und #67.

## Score nach dem Lauf

`python3 /opt/data/scripts/score_projects.py` → COMI: 26 offene Issues,
982 HD-Objekte, 790 fehlende State-Dateien (vorher 28 / 982 / 790).
