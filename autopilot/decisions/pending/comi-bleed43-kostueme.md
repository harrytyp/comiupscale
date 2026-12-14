# #43 Kostueme: Raum-9-Paket ohne Kostuem-Bleed (14.12.2026)

- Raum 9 (0009_*): 4 Objekte + 4 Layers mit edge=bleed gebaut, Saum 0, Key 212848->0 (reports/konform/bleed43/BEFUND_BLEED43.md).
- Kostuem-Zweig greift fuer Raum 9 nicht: 1x-Quelle assets/extracted/COMI/costumes fehlt im Repo;
  extract-fix/costumes enthaelt 0 Dateien LFLF_0009_AKOS_0025/0026/0028 (hd/costumes: 220/14/2).
- Raum-Lauf-Log: "Costume bleed skipped - extracted costumes or HD reference missing" (pipeline.py:292).
- Probe (3 Dateien LFLF_0001_AKOS_0001 aus extract-fix): Zweig schreibt (3 written, alpha_diff 0),
  aber Saum bleibt 2108, weil das HD-Alpha kopiert wird (alpha_bleed.py:198-199), statt 0.
- Entscheid offen: 1x-Kostuem-Extraktion fuer LFLF_0009 nachziehen oder Kostuem-Alpha im Schritt haerten?
- #43 war bereits am 13.12.2026 19:51Z geschlossen (bleed43c); dieser Lauf schliesst nicht erneut.
