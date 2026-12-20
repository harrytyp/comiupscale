# Issue #63 – AKOS-0365-Kandidatenpack in Produktionspfad uebernommen

Datum: 2026-12-20
Rolle: build, Branch `build/63-uebernahme` von `origin/main` (`8401ca8c`).

## Quelle

Der im Auftrag genannte Scratch-Pfad `/opt/data/cache/scratch/hd_candidate63/costumes/`
existierte nicht. Das Gate-bestandene Kandidatenpack liegt versioniert auf `origin/main`
unter `hd_candidate63/costumes/` (Commit `2e86b2f8`, ergaenzt um `a9d6ecb8`). Alle 12
Dateien dort wurden per `git hash-object` gegen den Blob auf `origin/main` geprueft:
12/12 identisch. Es wurde nichts aus fremdem Scratch kopiert.

## Ziel

Produktionspfad `hd/costumes/` im Haupt-Repo `/opt/data/local/comi-hd-repo`, aufgeloest
ueber `hd -> release/linux/hd`; `release/` ist per `.gitignore` (Zeile 88 `/release/`)
nicht versioniert. Die 12 Dateien wurden 1:1 aus `hd_candidate63/costumes/` uebernommen;
sonst kein Asset angefasst. `git status --porcelain -- hd/ hd_candidate63/` im
Haupt-Repo war vorher und nachher leer.

## Uebernommene Dateien (12)

SHA-256 im Produktionspfad nach der Uebernahme, je 576x624 RGBA:

| Datei | SHA-256 |
|---|---|
| `LFLF_0072_AKOS_0365_aframe_0.png` | `7b4a95e629075c283d936808e5fbd9c7a780e027a7a16de5a17f31e12028774e` |
| `LFLF_0072_AKOS_0365_aframe_1.png` | `213f603475c7c44717c3cb76847dae64450d092bd3af4344730b9c8ba123b033` |
| `LFLF_0072_AKOS_0365_aframe_2.png` | `d2861b4a46cde0da2d6e6c6fbfa1e8bf40fca8a97fc62d37637fe5ed9a0c05b9` |
| `LFLF_0072_AKOS_0365_aframe_3.png` | `f10bf5a88a530cac90dbc927d8a51fb0e0f8fd49c5bb956514b6ba7913c16add` |
| `LFLF_0072_AKOS_0365_aframe_4.png` | `3301b06cc88e0c5d30c06c0b3f33cea0776a5369169aa8f360d7200d6abc2990` |
| `LFLF_0072_AKOS_0365_aframe_5.png` | `e55ecb43e95325317da4c81a30fea9f08a16b19099d34549e310959428d0421c` |
| `LFLF_0072_AKOS_0365_aframe_6.png` | `8d1a2258a114e369e7510f4b0769f58e318b88b1caf7971f0dc57a56a2dd36f0` |
| `LFLF_0072_AKOS_0365_aframe_7.png` | `7ec68f3d5f19b431592bcf26d1bb5895b1ffdb4d60082a962e1a640374d8108c` |
| `LFLF_0072_AKOS_0365_aframe_8.png` | `65388da35a53f05176658cf64cbb2ed86e11242f0a624e1c6ac1fcda246075dd` |
| `LFLF_0072_AKOS_0365_aframe_9.png` | `e883792e6443c1db2f864ae9050c8fbcd7c77e340ada4c5da341121ec8a83122` |
| `LFLF_0072_AKOS_0365_aframe_10.png` | `5dc6eb3159fc2b3503743c3590201aa51af75f7ca824d9455f779f12d2be40d3` |
| `LFLF_0072_AKOS_0365_aframe_11.png` | `4449bc899466f22f4545ddb1404043c970bae6275c6398f2c711e3512e2b3658` |

## Vorher (Produktionspack, zur Abgrenzung)

| Datei | SHA-256 vorher |
|---|---|
| `LFLF_0072_AKOS_0365_aframe_0.png` | `f5f9ce458526c0ad29f233e6d466d052c6dc67796c650112236e8ccc32baf065` |
| `LFLF_0072_AKOS_0365_aframe_1.png` | `3e400e37bf2406d418e220d02d6614c1fb25b55095de11ed59766cb2f057dc97` |
| `LFLF_0072_AKOS_0365_aframe_2.png` | `239fd773fc82df9d63bd070ee102869ae71e312479f63f2414f89c19a24756bb` |
| `LFLF_0072_AKOS_0365_aframe_3.png` | `2bc917bc9bfe9166cdfbd8f75222e2a24361b3db97cd52dfcc326fbc850ea8e3` |
| `LFLF_0072_AKOS_0365_aframe_4.png` | `ea705315f4d5d8cbf165969db267acd0d90558822014d8e5557c191ec60d4da9` |
| `LFLF_0072_AKOS_0365_aframe_5.png` | `303df75ab67a453a948c95403e01cd9b1220e05308f3d55faa8c04782c1530ed` |
| `LFLF_0072_AKOS_0365_aframe_6.png` | `7e527cef3e7b088be53c7a689e6392d26d82448f9781d3e3decd8d7dd4bc424b` |
| `LFLF_0072_AKOS_0365_aframe_7.png` | `138aca50aeb8443a50e344acf7349c065868aefd674791d5cfaef78732ee2afb` |
| `LFLF_0072_AKOS_0365_aframe_8.png` | `f73f71add3d36f80a2a45e31ab9a1338fb613b540d6b8622a28e7af56f8bac47` |
| `LFLF_0072_AKOS_0365_aframe_9.png` | `b6027a693be4d376457a0dbf1515c4ee33504250c24f37105f23ad2c9fde81e8` |
| `LFLF_0072_AKOS_0365_aframe_10.png` | `4de68c14f414d6ff426ee30f2c035e34f13e96005ff8e44db380f4a730f57655` |
| `LFLF_0072_AKOS_0365_aframe_11.png` | `9395962bd71bd86b91afe87528428313d6cf48eebeee180c618e47b953f88f3e` |

## Beleg

- Gate bestanden: `reports/sicht/63-kandidat/vision_gate/ergebnis.json` (Exit 0, ja/ja,
  Beleg-Merge `140462ad`), `meta.json` room 72, ausloeser_room 30, Lauf 2026-12-19,
  Korrelation 0,851.
- Messung Kandidatenpack im Fenster `320,400,640,480`: Weissblock HD 1 px gegen 8-Bit
  0 px, vorher Produktionspack 7105 px.
- Kein neuer Sicht-/Gate-Lauf, keine Aenderung an `reports/sicht/63-kandidat`, kein
  Code und kein neuer `getenv`-Schalter.
