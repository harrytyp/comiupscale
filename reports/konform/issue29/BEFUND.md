# Befund Issue #29 – HD-Schatten der Raum-44-Figur auf Texturebene

Stand: Branch `issue29-schatten-befund`, Basis `origin/main` = `3cd9bf99`
(`git status --short` beim Start: `?? opencode.json`, `?? run/` – fremd/untracked, unberuehrt).
Rolle coder: keine Code-/Asset-Aenderung, kein Build, keine Sichtaufnahme, kein Vision-Gate.

## Suchweg und Zuordnung Raum 44

- Raum 44 ist `LECF_0002/LFLF_0044` (`dumps/LECF_0002/LFLF_0044/`); dort liegen
  `AKOS_0251`, `AKOS_0252`, `AKOS_0253`.
- `reports/konform/issue29/run_alt/hd_state.log` (HEAD, Dec 10) belegt die im Raum
  gezeichneten Akteure: `F=90 costume HIT: actor=1 costume=0002 cel=22` (Spielfigur
  Guybrush/Ego, `x=366,y=300` laut `JEV EGO`), dazu `actor=4 costume=0251 cel=7`
  und `actor=17 costume=0253 cel=0`.
- Guybrush nutzt hier den Hero-Kostuemsatz `0002`, der unter `hd/costumes/` als
  `LFLF_0001_AKOS_0002` vorliegt (zu `LFLF_0044` gibt es kein `AKOS_0002`). Der Schatten
  ist kein eigenes Objekt: `reports/konform/issue29/BEFUND.md` auf main belegt keine
  Schattentextur (`grep -ci shadow` = 0), `docs/HD-LUECKEN.md` nennt
  `LFLF_0001_AKOS_0002`/`cel=22` mit `schatten=3`.
- Kandidaten unter `hd/costumes/` (Produktionspfad
  `/opt/data/local/comi-hd-repo/hd -> release/linux/hd`, identisch mit
  `release/linux/game/hd`; jeweils Groesse, sha256 der Hauptkandidaten):

| Rolle | HD-Datei | Groesse / Byte | sha256 |
|---|---|---:|---|
| **Schatten der Figur (Guybrush, cel=22)** | `LFLF_0001_AKOS_0002_aframe_22.png` (332x856) | 213234 | `f4ab043a5aa7bdc21ff8714740f61d0dcfaa39924d1b4ec1c1b3a82d30cc4da3` |
| Guybrush cel=34 (Oberkoerper, kein Schatten) | `LFLF_0001_AKOS_0002_aframe_34.png` (152x260) | 48360 | – |
| Actor 4 | `LFLF_0044_AKOS_0251_aframe_7.png` (612x608) | 388033 | `eef49c5c096a61a3a15054977835e00fa61145a8fbf4aba278ef56630db74d58` |
| Actor 4 (cel=0) | `LFLF_0044_AKOS_0251_aframe_0.png` (784x432) | 359867 | – |
| Actor 17 | `LFLF_0044_AKOS_0253_aframe_0.png` (896x1388) | 305800 | `94a63372bc6ad74f39f0dd59a0d95a95553c8b5e589a5917f4a23dc1da669d9f` |

8-Bit-Vorlagen aus `/opt/data/dist/comi-original-assets.zip` (`costumes/…`), nach
`/opt/data/cache/scratch/opencode/issue29/src/` entpackt (nicht im Worktree):
`LFLF_0001_AKOS_0002_aframe_22.png` ist 83x214 (3672 B, P-Mode, keine tRNS),
`LFLF_0044_AKOS_0251_aframe_7.png` 153x152 (7564 B), `LFLF_0044_AKOS_0253_aframe_0.png`
224x347 (3354 B). HD-Groesse ist jeweils exakt 4x (`332x856` = 4 * `83x214`).

## Schattenflaeche in der HD-PNG und in der 8-Bit-Vorlage

Definition Schattenflaeche: Palettenindex 4 `(83,43,43)` im 8-Bit-Originalcel
(`LFLF_0001_AKOS_0002_aframe_22.png`), 1298 Quellpixel, Bounding-Box
`x=3..79, y=189..213` (breites flaches Band unten, 93 % der Breite, 12 % der Hoehe),
1:1 als 4x4-Bloecke auf HD-Groesse abgebildet = **20768 HD-Pixel**
(BBox `x=12..319, y=756..855`).

| Messung (`LFLF_0001_AKOS_0002_aframe_22.png`) | Wert |
|---|---:|
| Schattenflaeche HD gesamt | **20768** Pixel |
| davon `alpha == 0` | **20768** (100,00 %) |
| davon `0 < alpha < 250` | **0** |
| davon `alpha >= 250` | **0** |
| RGB-Mittel der deckenden Pixel | **keine deckenden Pixel** (n=0); RGB aller Schattenpixel ist unveraendert `(83,43,43)`, Braun-Kriterium `r>g>b` erfuellt, aber alpha 0 |
| deckende Braun-Pixel (`140<=R<=205, 30<=G<=80, B<=15`) in der Schattenflaeche | **0** |
| 8-Bit-Vorlage, dieselbe Flaeche: Pixel gesamt | **1298** |
| davon Palette-Index 0 / transparent | **0** (0,00 %) |
| davon Palette-Index 4 `(83,43,43)` | **1298** (100,00 %), `info['transparency'] = None` |

Gegenprobe auf der 8-Bit-transparenten Umgebung (Palettenindex 0, `(0,0,0)`):
im Quellcel 7565 Pixel (42,59 % des Cels), 4x = 121040 HD-Pixel; davon `alpha==0`
110360, `0<alpha<250` 10680, `alpha>=250` **0**. Also auch dort keine deckenden
Braunpixel. In der gesamten HD-Datei sind 284192 Pixel: `alpha==0` 131128,
`0<alpha<250` 18683, `alpha>=250` 134381; die 524 deckenden Engine-Braunpixel der
ganzen Datei (Mittel `(162,3/47,7/4,4)`) liegen ausserhalb der Schattenflaeche
(Schnitt mit Schattenmaske = 0).

Abgleich mit dem alten Befund `reports/konform/issue29/BEFUND.md` (10.12., gleiche
Datei): dort `alpha0=110360` und 21140 Braun-Pixel; im heute ausgelieferten Pack ist
`alpha0=131128` (+20768 = exakt die Schattenflaeche 1298 x 16). Die Schattenflaeche
ist also im aktuellen Pack bereits auf Alpha 0 gesetzt (Datei-mtime
2026-10-25 12:40; `release/linux/game/hd` md5-gleich).

## `scripts/mask_detect.py` auf die Kandidaten (nur gelesen, kein Neubau)

Aufruf mit `/opt/data/local/comi-hd-repo/venv/bin/python3` (Import aus `scripts/`,
keine Datei geaendert). Die HD-PNGs sind RGBA (kein P-Modus/Palette), `room_mask_index`
arbeitet per Doku nur auf P-Bildern; deshalb auf die 8-Bit-Quellcels angewandt:

| Kandidat (Quelle) | `dominant_border_index` (Index, Randanteil, Flaechenanteil) | `room_mask_index` | als Maske auszuschneiden |
|---|---|---|---:|
| `LFLF_0001_AKOS_0002_aframe_22` | `(0, 0.9209, 0.4259)`, Farbe `(0,0,0)` | `(None, 1, 1)` (Farbe nicht in `MASK_COLOURS`) | **0** Pixel |
| `LFLF_0001_AKOS_0002_aframe_34` | `(0, 0.8883, 0.4073)`, Farbe `(0,0,0)` | `(None, 1, 1)` | **0** Pixel |
| `LFLF_0044_AKOS_0251_aframe_7` | `(255, 0.7098, 0.3861)`, Farbe `(255,255,255)` | `(None, 1, 1)` | **0** Pixel |
| `LFLF_0044_AKOS_0251_aframe_0` | `(255, 0.7138, 0.3811)`, Farbe `(255,255,255)` | `(None, 1, 1)` | **0** Pixel |
| `LFLF_0044_AKOS_0253_aframe_0` | `(0, 0.9702, 0.9619)`, Farbe `(0,0,0)` | `(None, 1, 1)` | **0** Pixel |

Ergebnis: Die Maske/auszuschneiden sind **0 Pixel**; `mask_detect.py` erkennt bei keinem
Kandidaten eine Maske (weder Index 0 noch Schatten-Index 4 treffen die Maskenfarben).
Es laeuft ohne Neubau und braucht keine Aenderung.

## Urteil

**Urteil: nein** – im aktuellen HD-Pack ist die Schattenflaeche von
`LFLF_0001_AKOS_0002_aframe_22.png` nicht deckend braun (20768/20768 Pixel `alpha == 0`,
RGB noch `(83,43,43)`), und die 8-Bit-Vorlage ist in derselben Flaeche nicht transparent
(Index 0: 0 von 1298 Pixeln), sondern Palettenindex 4 `(83,43,43)`.

## Empfehlung an den Planer

1. Kein Texturfix noetig: `hd/costumes/LFLF_0001_AKOS_0002_aframe_22.png` hat die
   Schattenflaeche bereits voll auf Alpha 0; keine Datei in `hd/` aendern.
2. Ein im HD-Bild sichtbarer brauner Schatten stammt damit aus Engine-/8-Bit-Rueckfall
   (`shadowMode`/`alpha==0`-Zweig), nicht aus deckendem Braun der HD-Textur;
   `mask_detect.py` schneidet 0 Pixel aus.
3. Naechster Schritt: #29 nicht als Texturproblem weiterfuehren, sondern den Sichtpfad
   (8-Bit-Fallback/ShadowBlend) pruefen; kein neues Asset, kein Code-Fix und kein
   `getenv`-Schalter auf Texturebene.

## Score-Zeile

`COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
(`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`,
Lauf 2026-12-19T05:52:41Z).

Rolle coder: 0 Codeaenderungen, 0 Asset-Aenderungen, Issue #29 bleibt OPEN.
