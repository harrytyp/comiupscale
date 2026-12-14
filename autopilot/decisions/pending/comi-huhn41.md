# #41 Huhn Alpha-0: entschieden, kein Code committet
- Zeit-Takt `HD_CAPTURE_TIME=1 HD_CAPTURE_MS=15 HD_FIXED_DELTA=5`
  (aus/an/anfix, `gfx.cpp:6240`, `gfx.cpp:331`-`:339`): `frames.txt`
  identisch je Lauf (md5 `3f8b22e5ef6806a2a196e14d958941eb`).
- `henR` fest (Boxen `zeit_aus`): 144134 / 70944 / 144465, also nicht
  eine Zahl; eigene DRAW-Zeilen F105 je Lauf verschieden (Akteur/
  Kostuem/Cel), kein 0070 bei F105 in den Zeit-Laeufen, zweiter
  Raum-14-Eintritt F92 (`aus`) gegen F91 (`an`/`anfix`).
- `anfix` Zeit-Basis: 0070 Shot 30 = 0, HD/R 415449/144465 = 2,8758,
  corr 0,9675/0,9659, 0/62 leere h-Dumps. Vorlauf fest: 1,5206x.
- Kein Code (`git diff` leer), `getenv` 21, `regress.py` Exit 0,
  Abdeckung 790/982; Patch bleibt
  `_measure_archive/huhn41/kandidat-a0.patch`.
- #41 mit diesen Zahlen geschlossen (`BEFUND_41huhn.md` Abschnitt 7);
  keine weitere Messvariante in diesem Auftrag.
