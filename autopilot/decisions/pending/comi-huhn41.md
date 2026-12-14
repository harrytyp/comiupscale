# #41 Huhn Alpha-0: Messbasis offen, Kandidat zurueckgenommen
- Frage: Warum wandert `henR` auch mit fester Boxliste 40319/39076/50767?
  (`reports/konform/BEFUND_41huhn.md` Abschnitt 2)
- Boxen fest: `measure_huhn41.py:95,:104` mit `--hd-state melder_aus/hd_state.log`
  fuer alle drei Laeufe; `frames.txt` identisch (Shot 30 = Frame 105).
- r-Bilder weichen trotzdem ab (Shot 30, 0070-Box r: 609/608/779);
  `r` aus 8-Bit-`vs` ab `sdX`: `gfx.cpp:6326`-`:6330`.
- Flaeche anfix fest: 77197 HD / 50767 r = 1,5206 > 1,2 (`gfx.cpp:5126`-`:5141`
  Kandidatenstand, Patch `_measure_archive/huhn41/kandidat-a0.patch`).
- Zum Entscheiden noetig: deterministische Folge (Zeit-Takt/FIXED_DELTA,
  `gfx.cpp:6208`-`:6221`) mit gleichem `henR` in drei Laeufen, dann Patch neu messen.
- Bis dahin kein Code committet, kein zweiter Ansatz in diesem Auftrag.
