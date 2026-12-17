# COMI Installationsziel aus scummvm.ini (`hd_path`)

Stand: 2026-12-17, Branch `hd-path-ini`, Basis `cbf59446`.

## Ausgangslage

- `launcher/src/services/engine.rs`: `parse_comi_ini` liest `[comi]` tolerant und setzt
  `ComiIni.hd_path`; `read_scummvm_ini` liest die Datei, fehlend ergibt `None`.
- `launcher/src/services/install.rs`: `install_express_with` nutzte bisher ausschliesslich
  `req.target_dir` als HD-Ziel; die vorhandene INI wurde nur beim Schreiben
  (`engine::write_scummvm_ini`) gelesen.
- `reports/launcher/summary.md` Abschnitt 1.2, Zeile "Spielpfad/HD-Pfad aus `scummvm.ini`
  lesen und respektieren": Status `offen`; offener Punkt war die Uebernahme eines manuell
  gesetzten `hd_path` als Installationsziel.

## Aenderung

- Neue oeffentliche Funktion `resolve_hd_target(scummvm_ini: &Path, requested: &Path)
  -> PathBuf` in `launcher/src/services/install.rs` (Zeilen 136-156):
  liest die vorhandene INI ueber `engine::read_scummvm_ini`. Fehlende Datei, fehlende
  `[comi]`-Sektion, Parserfehler, leeres `hd_path` oder ein Kandidat ohne existierenden
  Ordner bzw. ohne `hd.json` ergeben `requested`; andernfalls wird der INI-Ordner
  zurueckgegeben. Keine neue Abhaengigkeit.
- `preflight_write_check_target` (Zeilen 158-173) prueft das aufgeloeste Ziel statt starr
  `req.target_dir`; `preflight_write_check` bleibt als Wrapper fuer das angefragte Ziel
  erhalten.
- `install_express_with` (ab Zeile ~548) loest das HD-Ziel nach der Spielordner-Pruefung
  mit `resolve_hd_target(&req.scummvm_ini, &req.target_dir)` auf und verwendet es fuer
  Staging, Entpacken, Packcheck, `report.hd_path`, State und INI (`hd_path`). Staging,
  Packcheck, State- und INI-Ablauf sowie bestehendes Fehlerverhalten bleiben sonst gleich.

## Tests in `launcher/src/services/install.rs` (`mod tests`)

- `ini_hd_path_with_hd_json_is_used_as_install_target`: vorhandene INI mit `hd_path` auf
  einen Ordner mit `hd.json` installiert dorthin; `report.hd_path`, State und INI zeigen
  auf den INI-Ordner, `req.target_dir` bleibt unberuehrt.
- `ini_hd_path_missing_or_without_hd_json_falls_back_to_requested_target`: fehlender Ordner
  und Ordner ohne `hd.json` fallen auf `req.target_dir` zurueck.
- `broken_ini_falls_back_to_requested_target`: kaputte INI (Parserfehler) bricht nicht ab
  und faellt auf `req.target_dir` zurueck.

Bestehende `install`-Tests wurden weder abgeschwaecht noch umbenannt.

## Builder-Pruefung

Kein Build/Test in dieser Coder-Lane ausgefuehrt. Der Builder muss die `install`-Tests
(inklusive der drei neuen Testfaelle) ausfuehren und Zahl sowie Exit-Code belegen.

## Offene Punkte

- UI-Auswahl des Installationsziels bleibt offen; diese Aenderung betrifft nur die
  Dienstschicht `install_express_with`.
