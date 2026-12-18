//! Screens: one builder per page, each rendered in the five demo stages.

use rune::{El, ScrollSpec, col, el, row, text, text_input};

use crate::app::{Page, Stage, State};
use comi_hd_launcher::i18n::{self, Language};
use crate::services::platform_caps::Platform;
use crate::theme;

pub struct ScreenSpec {
    pub subtitle: &'static str,
    pub primary: &'static str,
    pub empty: &'static str,
    pub running: &'static str,
    pub error: &'static str,
    pub success: &'static str,
    pub disabled: &'static str,
    pub steps: [&'static str; 4],
    pub logs: [&'static str; 10],
    pub details: [(&'static str, &'static str); 2],
}

impl ScreenSpec {
    pub fn message(&self, stage: Stage) -> &'static str {
        match stage {
            Stage::Empty => self.empty,
            Stage::Running => self.running,
            Stage::Error => self.error,
            Stage::Success => self.success,
            Stage::Disabled => self.disabled,
            Stage::Aborted => self.error,
        }
    }
}

const SETUP: ScreenSpec = ScreenSpec {
    subtitle: "Spielordner wählen und COMI HD in einem Zug installieren.",
    primary: "Jetzt installieren",
    empty: "Noch kein Spielordner gewählt. Wähle den COMI-Ordner und starte die Express-Installation.",
    running: "Installation läuft: Schritt 2 von 4.",
    error: "Der Hash des HD-Pakets stimmt nicht. Der Download wurde verworfen, es bleibt kein beschädigter Stand zurück.",
    success: "COMI HD ist installiert und startklar.",
    disabled: "Installation gesperrt: Das Spiel läuft gerade.",
    steps: ["Spielordner prüfen", "Engine laden", "HD-Paket laden", "Pack prüfen"],
    logs: [
        "[00:00:01] Spielordner geprüft: COMI.LA0 bis LA2, RESOURCE, MUSIC, SOUND gefunden",
        "[00:00:01] Engine v0.0.75 ist bereits vorhanden",
        "[00:00:02] HD-Paket 1.0.11: 1,8 GB, 3 Teile",
        "[00:00:02] Download Teil 1 von 3 gestartet",
        "[00:00:19] Teil 1 geladen (612 MB), SHA-256 geprüft",
        "[00:00:20] Download Teil 2 von 3 gestartet",
        "[00:00:38] Teil 2 geladen (612 MB), SHA-256 geprüft",
        "[00:00:39] Download Teil 3 von 3 gestartet",
        "[00:00:52] Teil 3 geladen (576 MB), SHA-256 geprüft",
        "[00:00:53] Pack geprüft, hd.json geschrieben, 1.204 Bausteine",
    ],
    details: [("Spielordner", "/games/COMI"), ("HD-Paket", "hd_assets_v1.0.11")],
};

const PACKS: ScreenSpec = ScreenSpec {
    subtitle: "Basis-Paket, Patches und Bausteine des HD-Packs.",
    primary: "Fehlende Pakete laden",
    empty: "Kein HD-Paket installiert. Die Basis und alle Patches fehlen noch.",
    running: "Patch-Kette läuft: Patch 3 von 4 wird angewendet.",
    error: "SHA256SUMS passt nicht zum entpackten Paket. Der Lauf wurde abgebrochen.",
    success: "Alle Bausteine sind vollständig, die Patch-Kette ist angewendet.",
    disabled: "Pakete gesperrt: Die Engine wird gerade aktualisiert.",
    steps: ["Basis-Paket prüfen", "Patches sortieren", "Patch-Kette anwenden", "hd.json schreiben"],
    logs: [
        "[00:00:01] Basis-Paket 1.0.11 gefunden",
        "[00:00:01] 4 Patches in der Kette: 1.0.7, 1.0.9, 1.0.10, 1.0.11",
        "[00:00:02] Patch 1.0.7 angewendet (12 Dateien)",
        "[00:00:02] Patch 1.0.9 angewendet (31 Dateien)",
        "[00:00:03] Patch 1.0.10 angewendet (48 Dateien)",
        "[00:00:03] Patch 1.0.11 gefunden, 64 Dateien",
        "[00:00:04] SHA256SUMS entpackt: 2.048 Einträge",
        "[00:00:04] Prüfung der Bausteine: Hintergründe, Objekte, Kostüme, Fonts",
        "[00:00:05] hd.json geschrieben: Version 1.0.11, 1.204 Bausteine",
        "[00:00:05] Zweiter Lauf: 0 Patches anzuwenden",
    ],
    details: [("Basis", "hd_assets_v1.0.11"), ("Patches", "4 angewendet")],
};

const UPSCALER: ScreenSpec = ScreenSpec {
    subtitle: "Eigene HD-Assets aus den Originaldaten erzeugen (Full-Lauf).",
    primary: "Full-Lauf starten",
    empty: "Noch kein Lauf gestartet. Python, NUTcracker und RealESRGAN werden bei Bedarf geladen.",
    running: "Full-Lauf läuft: Schritt 3 von 4 (Alpha-Bleed), 42 % geschafft.",
    error: "Nicht genug Plattenplatz: Der Lauf braucht 12 GB, frei sind 4,1 GB.",
    success: "Full-Lauf beendet: 2.204 Texturen, 1.187 Hintergründe, hd.json geschrieben.",
    disabled: "Upscaler gesperrt: keine Vulkan-fähige GPU gefunden.",
    steps: ["Extrahieren", "Hochskalieren", "Alpha-Bleed", "Ausliefern"],
    logs: [
        "[00:00:01] Vorflug: Vulkan-Gerät gefunden, 6,2 GB RAM frei",
        "[00:00:01] Plattenplatz: 48 GB frei, Lauf braucht 12 GB",
        "[00:00:02] Extraktion der Kostüme gestartet (NUTcracker)",
        "[00:01:12] 2.204 Kostüm-Zellen zerlegt",
        "[00:01:13] Hochskalieren gestartet (RealESRGAN NCNN Vulkan)",
        "[00:14:40] 640 von 1.187 Hintergründen hochskaliert",
        "[00:42:10] 1.187 von 1.187 Hintergründen hochskaliert",
        "[00:42:11] Alpha-Bleed Modell geladen",
        "[00:58:02] Alpha-Bleed fertig, 2.204 Texturen übernommen",
        "[00:58:03] Deploy: 14.921 Dateien nach hd/ geschrieben",
    ],
    details: [("Modus", "Full-Lauf"), ("Ziel", "hd/")],
};

const EXTRAS: ScreenSpec = ScreenSpec {
    subtitle: "4K-Videos, Musik-Import und eigene HD-Pakete.",
    primary: "Videos laden",
    empty: "Keine Extras installiert. 4K-Videos und Musik-Import sind noch offen; ohne Videos läuft COMI in SD-Qualität.",
    running: "Video-Download läuft: Datei 2 von 3, 38 % geladen.",
    error: "Netz nicht erreichbar. Die Video-Liste konnte nicht geladen werden.",
    success: "Extras fertig: 3 Videos in hd/videos, Musik-Import konvertiert 68 Cues.",
    disabled: "Extras gesperrt: Auf Android gibt es keinen lokalen Video-Download.",
    steps: ["Video-Liste holen", "4K-Video laden", "Datei prüfen", "Ziel prüfen"],
    logs: [
        "[00:00:01] Video-Liste von archive.org geholt: 3 Einträge",
        "[00:00:02] OPENING.mp4: 812.967.208 Bytes, 2880x2160",
        "[00:00:02] FINALE.mp4: 140.899.705 Bytes, 2880x2160",
        "[00:00:03] BBSAN.mp4: 116.445.809 Bytes, 2880x2160",
        "[00:00:04] Intro gestartet, bereits vorhandene Datei übersprungen",
        "[00:00:30] Piratey Show zu 38 % geladen",
        "[00:00:31] Teildatei .part bleibt bei Abbruch liegen",
        "[00:01:02] Piratey Show geladen, Größe geprüft",
        "[00:01:03] Ende geladen, Größe geprüft",
        "[00:01:04] Musik-Import: 68 Cues konvertiert",
    ],
    details: [("Videos", "hd/videos"), ("Auswahl", "optional")],
};

const SETTINGS: ScreenSpec = ScreenSpec {
    subtitle: "HD-Grafik, CD-Musik und HD-Pfad für COMI.",
    primary: "Einstellungen speichern",
    empty: "Noch keine Einstellungen gesetzt. HD-Grafik und CD-Musik sind standardmäßig an.",
    running: "Einstellungen werden gespeichert und die Engine prüft den HD-Pfad.",
    error: "Der HD-Pfad existiert nicht oder enthält keine hd.json.",
    success: "Einstellungen gespeichert: HD-Grafik an, CD-Musik an, HD-Pfad gültig.",
    disabled: "Einstellungen gesperrt: ScummVM läuft gerade für dieses Spiel.",
    steps: ["Werte lesen", "HD-Pfad prüfen", "hd.json lesen", "In scummvm.ini schreiben"],
    logs: [
        "[00:00:01] hd_enabled=true",
        "[00:00:01] hq_music=true",
        "[00:00:01] hd_path=release/linux/hd",
        "[00:00:02] hd.json gelesen: Version 1.0.11",
        "[00:00:02] Basisordner vorhanden: backgrounds, objects, costumes, fonts",
        "[00:00:03] Status: 1.204 Bausteine vollständig",
        "[00:00:03] scummvm.ini gelesen: Domain comi",
        "[00:00:04] Schalter HD und CD-Musik geschrieben",
        "[00:00:04] Prüfung: HD-Pack gültig, 0 Lücken",
        "[00:00:05] Nächster Start nutzt HD-Grafik",
    ],
    details: [("HD-Grafik", "an"), ("CD-Musik", "an")],
};

const UPDATE: ScreenSpec = ScreenSpec {
    subtitle: "Launcher und Engine auf dem neuesten Stand halten.",
    primary: "Nach Updates suchen",
    empty: "Noch nicht nach Updates gesucht.",
    running: "Update-Prüfung läuft, Release-Metadaten werden gelesen.",
    error: "GitHub ist nicht erreichbar und im Cache liegt keine aktuelle Liste.",
    success: "Alles aktuell: Launcher 0.1.0, Engine v0.0.75, HD-Paket 1.0.11.",
    disabled: "Update gesperrt: Das Spiel läuft. Erst beenden, dann aktualisieren.",
    steps: ["Updates abfragen", "Dateihashes vergleichen", "Neue Dateien laden", "Tausch mit Rollback"],
    logs: [
        "[00:00:01] Release-Liste abgerufen: 2 neuere Einträge",
        "[00:00:01] Engine v0.0.75 installiert, v0.0.76 verfügbar",
        "[00:00:02] Dateihashes der Engine verglichen: 3 von 14 Dateien neu",
        "[00:00:02] HD-Paket 1.0.11 ist aktuell",
        "[00:00:03] Download Engine-Binary: 64 MB",
        "[00:00:12] SHA-256 der Engine-Binary geprüft",
        "[00:00:12] Unveränderte DLLs aus dem Cache übernommen",
        "[00:00:13] Staging neben der Installation vorbereitet",
        "[00:00:14] Tausch: alte Dateien gesichert, neue aktiv",
        "[00:00:15] Rollback-Datei geschrieben, Neustart erfolgreich",
    ],
    details: [("Launcher", "0.1.0 → 0.1.1"), ("Engine", "v0.0.75 → v0.0.76")],
};

const VERSIONS: ScreenSpec = ScreenSpec {
    subtitle: "HD-Versionen mit Datum, Notizen, Bausteinen, Groesse und Rezept.",
    primary: "Version wechseln",
    empty: "Noch keine Version gewaehlt. Der Katalog liegt offline im Cache.",
    running: "Versionswechsel laeuft: Delta wird gerechnet und das Staging vorbereitet.",
    error: "Hash oder Abbruch im Wechsel: der vorherige Stand ist wiederhergestellt.",
    success: "Version 1.0.11 installiert. hd/audio, hd/videos und eigene Dateien bleiben.",
    disabled: "Wechsel gesperrt: Version 1.0.6 hat unvollstaendige Assets.",
    steps: ["Katalog laden", "Delta rechnen", "Pakete pruefen", "Staging tauschen"],
    logs: [
        "[00:00:01] Katalog hd_versions.json aus Cache geladen (9 Versionen)",
        "[00:00:01] Installiert: 1.0.10, gewaehlt: 1.0.11",
        "[00:00:02] Delta: nur hd_patch_v1.0.11.zip fehlt (4,6 MB)",
        "[00:00:02] hd_patch_v1.0.11.zip aus Paket-Cache bereit",
        "[00:00:03] SHA-256 des Pakets geprueft",
        "[00:00:03] Staging neben der Installation angelegt",
        "[00:00:04] hd/audio, hd/videos und eigene Dateien erhalten",
        "[00:00:05] Patch angewendet, hd.json auf 1.0.11 geschrieben",
        "[00:00:05] Backup der alten Version verworfen (bestaetigt)",
        "[00:00:06] State aktualisiert: hd_version=1.0.11",
    ],
    details: [("Installiert", "1.0.11"), ("Gewaehlt", "1.0.11")],
};

const ENGINE: ScreenSpec = ScreenSpec {
    subtitle: "Engine-Builds mit Datum, Notizen, Plattform und Dateihashes.",
    primary: "Engine aktualisieren",
    empty: "Noch keine Engine-Version gewaehlt. Der Katalog liegt offline im Cache.",
    running: "Engine-Update laeuft: Dateihashes werden verglichen und geaenderte Dateien geladen.",
    error: "Hash oder Abbruch im Engine-Update: der vorherige Stand ist wiederhergestellt.",
    success: "Engine v0.0.75 installiert. scummvm.ini, Saves und HD-Pakete bleiben unveraendert.",
    disabled: "Update gesperrt: Version v0.0.70 hat kein Asset fuer diese Plattform.",
    steps: ["Katalog laden", "Dateihashes vergleichen", "Geaenderte Dateien laden", "Dateien tauschen"],
    logs: [
        "[00:00:01] Katalog engine_versions.json aus Cache geladen (5 Builds)",
        "[00:00:01] Installiert: v0.0.74, gewaehlt: v0.0.75, Plattform: linux",
        "[00:00:02] Dateihashes verglichen: 1 von 3 Dateien neu",
        "[00:00:02] comi-hd geaendert (28,3 MB), SDL2.dll und Startdatei unveraendert",
        "[00:00:03] Download comi-hd gestartet",
        "[00:00:08] SHA-256 der Engine-Binary geprueft",
        "[00:00:08] Unveraenderte Dateien aus der Installation uebernommen",
        "[00:00:09] Dateisicherung angelegt, Staging vorbereitet",
        "[00:00:10] Dateien getauscht, scummvm.ini und HD-Pakete unberuehrt",
        "[00:00:11] State aktualisiert: engine_version=v0.0.75",
    ],
    details: [("Installiert", "v0.0.75"), ("Gewaehlt", "v0.0.75")],
};

const BUILD: ScreenSpec = ScreenSpec {
    subtitle: "Engine aus lokalem Repo-Ordner oder Remote-Ref bauen (nur Desktop).",
    primary: "Build starten",
    empty: "Noch kein Vorflug. Lokalen Repo-Ordner oder Remote-Ref angeben und Vorflug starten.",
    running: "Quellcode-Build läuft: bash build/build-all.sh native, Log wird mitgelesen.",
    error: "Vorflug oder Build fehlgeschlagen. Der installierte offizielle Stand bleibt unveraendert.",
    success: "Vorflug bereit: Commit, Ref, dirty und Toolchain geprüft.",
    disabled: "Quellcode-Build gesperrt: Auf Android gibt es keinen lokalen Selbstbau.",
    steps: ["Quelle prüfen", "Toolchain prüfen", "Build starten", "Log und Fortschritt"],
    logs: [
        "[00:00:01] Build-Quelle: lokaler Repo-Ordner",
        "[00:00:01] Vorflug: Commit und Ref gelesen, dirty geprüft",
        "[00:00:02] Toolchain vollständig",
        "[00:00:02] Build gestartet: bash build/build-all.sh native",
        "[00:00:03] Log und Fortschritt werden gelesen",
        "[00:00:03] Abbruch beendet nur den eigenen Prozessbaum",
        "[00:00:04] Ergebnis als lokale Engine-Version vorbereitet",
        "[00:00:04] Installierter offizieller Stand bleibt unberuehrt",
        "[00:00:04] Uebernahme und Rueckschaltung im Versionsbildschirm offen",
        "[00:00:04] Arbeits-, Log- und Lock-Pfad liegen unter install_dir",
    ],
    details: [("Quelle", "lokal oder Remote-Ref"), ("Arbeitsordner", "unter install_dir")],
};

const LOGS: ScreenSpec = ScreenSpec {
    subtitle: "Logs sammeln, redigieren und als ZIP fuer den Bug-Report verpacken.",
    primary: "Report speichern",
    empty: "Noch kein Report gebaut. Fehlende Logquellen blockieren den Report nicht.",
    running: "Report wird gebaut: Logquellen werden gesammelt und Pfade redigiert.",
    error: "Report konnte nicht gespeichert werden. Die Logquellen bleiben lesbar.",
    success: "Report bereit: comi-hd-report-<Datum>.zip, Issue-URL vorausgefuellt.",
    disabled: "Report gesperrt: Die Engine laeuft gerade und schreibt Logs.",
    steps: ["Logquellen sammeln", "Pfade redigieren", "ZIP mit Datum bauen", "Issue-URL fuellen"],
    logs: [
        "[00:00:01] Launcher-Log gelesen",
        "[00:00:01] Pipeline-Log gelesen",
        "[00:00:01] hd_state.log gelesen",
        "[00:00:02] Engine-Log gelesen",
        "[00:00:02] Benutzername und Home-Pfad ersetzt",
        "[00:00:02] UNC-Pfad ersetzt",
        "[00:00:02] Fehlende Quellen werden nur gelistet",
        "[00:00:03] Systeminfo erzeugt",
        "[00:00:03] ZIP comi-hd-report-<Datum>.zip gebaut",
        "[00:00:03] Issue-URL fuer harrytyp/comiupscale vorbereitet",
    ],
    details: [
        ("Logquellen", "Launcher, Pipeline, hd_state, Engine, Systeminfo"),
        ("Grenze", "64 KiB je Log, 512 KiB ZIP"),
    ],
};

pub fn spec(page: Page) -> &'static ScreenSpec {
    match page {
        Page::Setup => &SETUP,
        Page::Packs => &PACKS,
        Page::Upscaler => &UPSCALER,
        Page::Extras => &EXTRAS,
        Page::Settings => &SETTINGS,
        Page::Update => &UPDATE,
        Page::Logs => &LOGS,
        Page::Versions => &VERSIONS,
        Page::Engine => &ENGINE,
        Page::Build => &BUILD,
        Page::Home => &SETTINGS,
    }
}

pub fn screen(page: Page, stage: Stage, compact: bool, state: &State) -> El {
    screen_for(Platform::host(), page, stage, compact, state)
}

pub fn screen_for(
    platform: Platform,
    page: Page,
    stage: Stage,
    compact: bool,
    state: &State,
) -> El {
    if !page.available_on(platform) {
        return unavailable_screen(page, compact, state.language);
    }
    match page {
        Page::Home => home(stage, compact, state),
        Page::Logs => logs(stage, compact, state),
        Page::Versions => versions(stage, compact, state),
        Page::Engine => engine(stage, compact, state),
        Page::Build => build(stage, compact, state),
        Page::Upscaler => upscaler(stage, compact, state),
        Page::Extras => extras(stage, compact, state),
        Page::Setup => setup(stage, compact, state),
        Page::Packs => packs(stage, compact, state),
        Page::Update => update(stage, compact, state),
        Page::Settings => settings(stage, compact, state),
        _ => page_screen(page, stage, compact, state.language),
    }
}

fn unavailable_screen(page: Page, compact: bool, language: Language) -> El {
    let p = theme::palette();
    let spec = spec(page);
    let message = match page {
        Page::Extras => EXTRAS.disabled,
        Page::Build => BUILD.disabled,
        _ => "Upscaler gesperrt: Auf Android gibt es keinen lokalen Full-Upscaler.",
    };
    let head = row()
        .key("screen-head")
        .w_full()
        .gap(theme::SPACE_3)
        .items_start()
        .flex_wrap()
        .child(title_block(page.title(language), spec.subtitle, compact))
        .child(badge(Stage::Disabled));
    let state_card = theme::apply_card(
        col()
            .key("state-card")
            .w_full()
            .gap(theme::SPACE_2)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(if compact { 13.0 } else { 14.0 }, 400.0))
                    .color(p.parchment)
                    .wrap(),
            ),
    );
    col()
        .key("screen")
        .w_full()
        .grow(1.0)
        .gap(theme::SPACE_3)
        .child(head)
        .child(state_card)
}

const UPDATE_ROLLBACK_ROWS: [(&str, &str, &str); 4] = [
    (
        "0.1.0 · Engine v0.0.75 · 2026-12-01",
        "rollback-status-available",
        "verfügbar",
    ),
    (
        "0.0.9 · Engine v0.0.74 · 2026-11-10",
        "rollback-status-missing-asset",
        "nicht ladbar: fehlendes linux-x64 Plattform-Asset",
    ),
    (
        "0.0.8 · Engine v0.0.73 · 2026-10-28",
        "rollback-status-missing-hash",
        "nicht ladbar: SHA-256 fehlt",
    ),
    (
        "0.1.1 · Engine v0.0.75 · aktuell",
        "rollback-status-installed",
        "installiert – bereits aktuelle Version, kein Download",
    ),
];

fn rollback_window(stage: Stage, compact: bool) -> El {
    let p = theme::palette();
    let mut rows = Vec::new();
    for (i, (detail, status_key, status)) in UPDATE_ROLLBACK_ROWS.iter().enumerate() {
        let selectable = *status_key == "rollback-status-available";
        rows.push(
            col()
                .key(format!("rollback-item-{i}"))
                .gap(1.0)
                .child(
                    text(*detail)
                        .key(format!("rollback-row-{i}"))
                        .font(theme::body_style(12.0, 400.0))
                        .color(if selectable { p.parchment } else { p.parchment_dim })
                        .wrap(),
                )
                .child(
                    text(*status)
                        .key(*status_key)
                        .font(theme::body_style(11.0, 600.0))
                        .color(if selectable { p.tropic_light } else { p.rum })
                        .wrap(),
                ),
        );
    }
    let state_line = match stage {
        Stage::Running => Some((
            "rollback-running",
            "Rollback läuft: Launcher und Engine werden geladen, SHA-256 geprüft und getauscht. Saves und hd/audio bleiben unberührt.",
            p.brass,
        )),
        Stage::Error => Some((
            "rollback-error",
            "Rollback-Fehler: Hash, Paket oder Plattform-Asset ungültig. Die installierte Version bleibt unverändert; Saves und hd/audio bleiben unberührt.",
            p.parchment,
        )),
        Stage::Success => Some((
            "rollback-result",
            "Rollback-Ergebnis: Launcher 0.1.0 und Engine v0.0.75 installiert. State zeigt die alte Version; Saves und hd/audio sind bytegleich erhalten.",
            p.tropic_light,
        )),
        Stage::Disabled => Some((
            "rollback-disabled",
            "Rollback gesperrt: Das Spiel läuft. Erst beenden, dann auf eine frühere stabile Version zurücksetzen.",
            p.muted,
        )),
        Stage::Empty => Some((
            "rollback-empty",
            "Frühere stabile Versionen sind auswählbar. Ein Rollback tauscht nur Launcher und Engine; Nutzerdaten bleiben erhalten.",
            p.parchment_dim,
        )),
        Stage::Aborted => Some((
            "rollback-aborted",
            "Rollback abgebrochen. Die installierte Version bleibt unverändert; Saves und hd/audio bleiben unberührt.",
            p.brass,
        )),
    };
    let list = col()
        .key("rollback-scroll")
        .w_full()
        .h(if compact { 112.0 } else { 140.0 })
        .scroll(ScrollSpec::default())
        .gap(3.0)
        .children(rows);
    let mut card = theme::apply_card(
        col()
            .key("rollback-card")
            .w_full()
            .gap(theme::SPACE_2)
            .child(
                text("Rollback auf frühere Version")
                    .key("rollback-list-title")
                    .font(theme::body_style(13.0, 600.0))
                    .color(p.parchment),
            ),
    );
    if let Some((key, message, color)) = state_line {
        card = card.child(
            text(message)
                .key(key)
                .font(theme::body_style(if compact { 12.0 } else { 13.0 }, 500.0))
                .color(color)
                .wrap(),
        );
    }
    card.child(list)
}

fn title_block(title: &str, subtitle: &str, compact: bool) -> El {
    let p = theme::palette();
    col()
        .key("page-head")
        .grow(1.0)
        .gap(theme::SPACE_1)
        .child(
            text(title)
                .key("page-title")
                .font(theme::display_style(if compact { 20.0 } else { 24.0 }, 600.0))
                .color(p.brass),
        )
        .child(
            text(subtitle)
                .key("page-subtitle")
                .font(theme::body_style(if compact { 13.0 } else { 14.0 }, 400.0))
                .color(p.parchment_dim)
                .wrap(),
        )
}

fn badge(stage: Stage) -> El {
    let p = theme::palette();
    let color = match stage {
        Stage::Empty => p.muted,
        Stage::Running => p.brass,
        Stage::Error => p.parchment,
        Stage::Success => p.tropic_light,
        Stage::Disabled => p.muted,
        Stage::Aborted => p.brass,
    };
    let fill = match stage {
        Stage::Error => p.rum,
        Stage::Success => p.tropic_dark,
        Stage::Aborted => p.rum,
        _ => p.ocean,
    };
    el()
        .key("status-badge")
        .role("status")
        .fill(fill)
        .radius(theme::RADIUS_PILL)
        .border(1.0, color)
        .px(theme::SPACE_3)
        .py(theme::SPACE_1)
        .child(
            text(stage.badge())
                .key("status-badge-text")
                .font(theme::body_style(13.0, 600.0))
                .color(color),
        )
}

fn action_button(label: &str, key: &str, disabled: bool, compact: bool) -> El {
    action_button_with(label, key, disabled, compact, primary_action)
}

fn action_button_with(
    label: &str,
    key: &str,
    disabled: bool,
    compact: bool,
    handler: fn(&mut State),
) -> El {
    let s = theme::button_style();
    let mut button = theme::apply_button(
        text(label.to_owned())
            .key(key)
            .role("button")
            .label(label)
            .focusable(!disabled)
            .disabled(disabled)
            .size(if compact { 200.0 } else { 220.0 }, 44.0)
            .font(theme::body_style(if compact { 14.0 } else { 15.0 }, 600.0))
            .color(if disabled { theme::palette().muted } else { s.text }),
    );
    if !disabled {
        button = button.on_press(handler);
    }
    if disabled {
        button = button
            .fill(theme::palette().ocean)
            .border(1.0, theme::palette().ocean_light);
    }
    button
}

fn primary_action(s: &mut State) {
    s.stage = match s.stage {
        Stage::Running | Stage::Disabled => s.stage,
        _ => Stage::Running,
    };
}

fn percent(stage: Stage) -> f32 {
    match stage {
        Stage::Empty => 0.0,
        Stage::Running => 0.4,
        Stage::Error => 0.45,
        Stage::Success => 1.0,
        Stage::Disabled => 0.0,
        Stage::Aborted => 0.45,
    }
}

fn step_marker(index: usize, stage: Stage) -> &'static str {
    match stage {
        Stage::Empty | Stage::Disabled => "offen",
        Stage::Running => match index {
            0 => "fertig",
            1 => "läuft",
            _ => "offen",
        },
        Stage::Error => match index {
            0 => "fertig",
            1 => "Fehler",
            _ => "offen",
        },
        Stage::Success => "fertig",
        Stage::Aborted => match index {
            0 => "fertig",
            1 => "Abgebrochen",
            _ => "offen",
        },
    }
}

fn progress(stage: Stage, steps: &[&str; 4]) -> El {
    let p = theme::palette();
    let frac = percent(stage);
    let label = format!("{} %", (frac * 100.0).round() as i32);
    let head = row()
        .key("progress-head")
        .w_full()
        .justify_between()
        .items_center()
        .child(
            text("Fortschritt")
                .key("progress-title")
                .font(theme::body_style(13.0, 600.0))
                .color(p.parchment),
        )
        .child(
            text(label)
                .key("progress-label")
                .font(theme::body_style(13.0, 600.0))
                .color(p.brass),
        );
    let fill = if frac > 0.0 {
        theme::apply_progress_fill(el().key("progress-fill").w_frac(frac))
    } else {
        el().key("progress-fill").w(0.0).h(theme::progress_style().height)
    };
    let track = theme::apply_progress_track(el().key("progress-track").w_full())
        .child(fill);
    let mut step_els = Vec::new();
    for (i, step) in steps.iter().enumerate() {
        step_els.push(
            text(format!("{}. {}: {}", i + 1, step, step_marker(i, stage)))
                .key(format!("step-{i}"))
                .font(theme::body_style(13.0, 400.0))
                .color(if i == 1 && stage == Stage::Running {
                    p.brass
                } else {
                    p.parchment_dim
                })
                .wrap(),
        );
    }
    let step_list = col().key("step-list").w_full().gap(2.0).children(step_els);
    col()
        .key("progress")
        .w_full()
        .gap(theme::SPACE_2)
        .child(head)
        .child(track)
        .child(step_list)
}

fn log_window(spec: &ScreenSpec, compact: bool) -> El {
    log_window_height(spec, if compact { 120.0 } else { 130.0 })
}

fn log_window_height(spec: &ScreenSpec, height: f32) -> El {
    let p = theme::palette();
    let mut lines = Vec::new();
    for (i, line) in spec.logs.iter().enumerate() {
        lines.push(
            text(*line)
                .key(format!("log-line-{i}"))
                .font(theme::body_style(12.0, 400.0))
                .color(p.parchment_dim),
        );
    }
    let view = col()
        .key("log-scroll")
        .w_full()
        .h(height)
        .scroll(ScrollSpec::default())
        .gap(2.0)
        .children(lines);
    theme::apply_card(
        col()
            .key("log-card")
            .w_full()
            .gap(theme::SPACE_2)
            .child(
                text("Log")
                    .key("log-title")
                    .font(theme::body_style(13.0, 600.0))
                    .color(p.parchment),
            )
            .child(view),
    )
}

fn log_state_label(state: crate::services::logpreview::LogState) -> &'static str {
    use crate::services::logpreview::LogState;
    match state {
        LogState::Present => "vorhanden",
        LogState::Missing => "fehlend",
        LogState::Skipped => "uebersprungen",
    }
}

fn log_preview_window(entries: &[crate::services::logpreview::LogView], compact: bool) -> El {
    use crate::services::logpreview::LogState;
    let p = theme::palette();
    let mut lines = Vec::new();
    for (i, entry) in entries.iter().enumerate() {
        let state_label = log_state_label(entry.state);
        let mut item = col()
            .key(format!("log-entry-{i}"))
            .w_full()
            .gap(1.0)
            .child(
                row()
                    .key(format!("log-entry-header-{i}"))
                    .w_full()
                    .justify_between()
                    .items_center()
                    .gap(theme::SPACE_2)
                    .child(
                        text(entry.name.clone())
                            .key(format!("log-entry-name-{i}"))
                            .font(theme::body_style(12.0, 600.0))
                            .color(p.parchment),
                    )
                    .child(
                        text(state_label)
                            .key("log-entry-state")
                            .font(theme::body_style(11.0, 400.0))
                            .color(if entry.state == LogState::Present {
                                p.tropic_light
                            } else {
                                p.muted
                            }),
                    ),
            );
        if entry.truncated {
            item = item.child(
                text(format!(
                    "gekuerzt: {} Bytes Original, Anzeige auf {} Bytes begrenzt",
                    entry.original_len,
                    crate::services::report::MAX_LOG_BYTES
                ))
                .key("log-entry-truncated")
                .font(theme::body_style(11.0, 600.0))
                .color(p.brass)
                .wrap(),
            );
        }
        if entry.state == LogState::Present {
            item = item.child(
                text(entry.content.clone())
                    .key(format!("log-entry-content-{i}"))
                    .font(theme::body_style(11.0, 400.0))
                    .color(p.parchment_dim)
                    .wrap(),
            );
        }
        lines.push(item);
    }
    if lines.is_empty() {
        lines.push(
            text("Keine Logquellen.")
                .key("log-entry-empty")
                .font(theme::body_style(12.0, 400.0))
                .color(p.parchment_dim),
        );
    }
    let view = col()
        .key("log-scroll")
        .w_full()
        .h(if compact { 120.0 } else { 130.0 })
        .scroll(ScrollSpec::default())
        .gap(2.0)
        .children(lines);
    theme::apply_card(
        col()
            .key("log-card")
            .w_full()
            .gap(theme::SPACE_2)
            .child(
                text("Log")
                    .key("log-title")
                    .font(theme::body_style(13.0, 600.0))
                    .color(p.parchment),
            )
            .child(view),
    )
}

fn details(spec: &ScreenSpec) -> El {
    let p = theme::palette();
    let mut rows = Vec::new();
    for (name, value) in spec.details {
        rows.push(text(format!("{name}: {value}"))
            .font(theme::body_style(13.0, 400.0))
            .color(p.parchment_dim)
            .wrap());
    }
    col()
        .key("details")
        .w_full()
        .gap(2.0)
        .children(rows)
}

pub const STEAM_SHOP_URL: &str =
    "https://store.steampowered.com/app/730820/The_Curse_of_Monkey_Island";
pub const GOG_SHOP_URL: &str =
    "https://www.gog.com/en/game/the_curse_of_monkey_island";

fn setup(stage: Stage, compact: bool, state: &State) -> El {
    let mut cards = Vec::new();
    if state.setup.is_active() {
        cards.push(setup_card(compact, state));
    }
    if state.byod.is_active() {
        cards.push(byod_card(compact, state));
    }
    if cards.is_empty() {
        return page_screen_with(Page::Setup, stage, compact, state.language, None);
    }
    let extra = if cards.len() == 1 {
        cards.remove(0)
    } else {
        col().key("setup-extras").w_full().gap(theme::SPACE_3).children(cards)
    };
    let extra = col()
        .key("setup-extras-scroll")
        .w_full()
        .grow(1.0)
        .min_h(0.0)
        .scroll(ScrollSpec::default())
        .child(extra);
    page_screen_with(Page::Setup, stage, compact, state.language, Some(extra))
}

fn setup_card(compact: bool, state: &State) -> El {
    let p = theme::palette();
    let ui = &state.setup;
    let disabled =
        matches!(state.stage, Stage::Running | Stage::Disabled) || ui.express_running;
    let status = match &ui.report {
        Some(report) => format!(
            "Spielordner gültig: {} ({} Pflichtdateien gefunden)",
            report.path.display(),
            report.found.len()
        ),
        None => "Status: noch nicht geprüft".to_owned(),
    };
    let express_status = if ui.express_running {
        match ui.express_progress {
            Some((phase, done, total)) if total > 0 => format!(
                "Express-Installation läuft: {} ({done}/{total}).",
                phase.id()
            ),
            Some((phase, _, _)) => {
                format!("Express-Installation läuft: {}.", phase.id())
            }
            None => "Express-Installation läuft.".to_owned(),
        }
    } else {
        match &ui.express_result {
            Some(Ok(report)) => format!(
                "Express-Installation fertig: HD {} und Engine {} nach {}.",
                report.hd_version, report.engine_version, report.hd_path
            ),
            Some(Err(err)) => format!("Express-Installation fehlgeschlagen: {err}"),
            None => "Express-Installation: noch nicht gestartet".to_owned(),
        }
    };
    let express_color = if matches!(&ui.express_result, Some(Err(_))) {
        p.rum
    } else {
        p.parchment_dim
    };
    let mut card = col()
        .key("setup-card")
        .w_full()
        .gap(theme::SPACE_2)
        .child(
            row()
                .key("setup-summary")
                .w_full()
                .gap(theme::SPACE_3)
                .items_center()
                .flex_wrap()
                .child(
                    text("Spielordner (COMI)")
                        .key("setup-title")
                        .font(theme::body_style(13.0, 600.0))
                        .color(p.parchment),
                )
                .child(
                    text(status)
                        .key("setup-status")
                        .font(theme::body_style(11.0, 400.0))
                        .color(p.parchment_dim)
                        .wrap(),
                ),
        );
    if compact {
        card = card
            .child(
                text_input(&ui.folder, theme::body_style(12.0, 400.0))
                    .key("setup-game-field")
                    .single_line()
                    .w_full()
                    .h(34.0)
                    .on_edit(|s: &mut State| &mut s.setup.folder),
            )
            .child(
                row()
                    .key("setup-actions")
                    .w_full()
                    .gap(theme::SPACE_2)
                    .flex_wrap()
                    .child(extras_action_button(
                        "Spielordner prüfen",
                        "setup-check-button",
                        disabled,
                        compact,
                        crate::app::setup_check_action,
                    ))
                    .child(extras_action_button(
                        "Express installieren",
                        "setup-express-button",
                        disabled,
                        compact,
                        crate::app::setup_express_action,
                    )),
            );
    } else {
        card = card.child(
            row()
                .key("setup-actions")
                .w_full()
                .gap(theme::SPACE_2)
                .items_center()
                .flex_wrap()
                .child(
                    text_input(&ui.folder, theme::body_style(12.0, 400.0))
                        .key("setup-game-field")
                        .single_line()
                        .grow(1.0)
                        .h(34.0)
                        .on_edit(|s: &mut State| &mut s.setup.folder),
                )
                .child(extras_action_button(
                    "Spielordner prüfen",
                    "setup-check-button",
                    disabled,
                    compact,
                    crate::app::setup_check_action,
                ))
                .child(extras_action_button(
                    "Express installieren",
                    "setup-express-button",
                    disabled,
                    compact,
                    crate::app::setup_express_action,
                )),
        );
    }
    card = card.child(
        text(express_status)
            .key("setup-express-status")
            .font(theme::body_style(11.0, 400.0))
            .color(express_color)
            .wrap(),
    );
    if let Some(err) = &ui.error {
        card = card.child(
            text(err.clone())
                .key("setup-error")
                .font(theme::body_style(11.0, 500.0))
                .color(p.rum)
                .wrap(),
        );
    }
    card = card
        .child(
            text(
                "Fehlt das Spiel? The Curse of Monkey Island gibt es bei Steam und GOG. \
                 Installiere es dort und wähle danach den Spielordner mit COMI.LA0 bis LA2, \
                 RESOURCE, MUSIC, SOUND und VOXDISK1.BAT aus.",
            )
            .key("setup-help")
            .font(theme::body_style(11.0, 400.0))
            .color(p.parchment_dim)
            .wrap(),
        )
        .child(
            row()
                .key("setup-links")
                .w_full()
                .gap(theme::SPACE_2)
                .flex_wrap()
                .child(extras_action_button(
                    "Steam-Shop öffnen",
                    "setup-steam-link",
                    disabled,
                    compact,
                    crate::app::setup_open_steam_action,
                ))
                .child(extras_action_button(
                    "GOG-Shop öffnen",
                    "setup-gog-link",
                    disabled,
                    compact,
                    crate::app::setup_open_gog_action,
                )),
        );
    theme::apply_card(card)
}

fn byod_card(compact: bool, state: &State) -> El {
    let p = theme::palette();
    let ui = &state.byod;
    let disabled = matches!(state.stage, Stage::Running | Stage::Disabled);
    let status = match &ui.report {
        Some(report) => report.summary(),
        None => "Status: noch nicht geprüft".to_owned(),
    };
    let mut card = col()
        .key("byod-card")
        .w_full()
        .gap(theme::SPACE_2)
        .child(
            row()
                .key("byod-summary")
                .w_full()
                .gap(theme::SPACE_3)
                .items_center()
                .flex_wrap()
                .child(
                    text("Eigener HD-Ordner (BYOD)")
                        .key("byod-title")
                        .font(theme::body_style(13.0, 600.0))
                        .color(p.parchment),
                )
                .child(
                    text(status)
                        .key("byod-status")
                        .font(theme::body_style(11.0, 400.0))
                        .color(p.parchment_dim)
                        .wrap(),
                ),
        );
    if compact {
        card = card
            .child(
                text_input(&ui.folder, theme::body_style(12.0, 400.0))
                    .key("byod-path-field")
                    .single_line()
                    .w_full()
                    .h(34.0)
                    .on_edit(|s: &mut State| &mut s.byod.folder),
            )
            .child(
                row()
                    .key("byod-actions")
                    .w_full()
                    .gap(theme::SPACE_2)
                    .child(extras_action_button(
                        "HD-Ordner prüfen",
                        "byod-check-button",
                        disabled,
                        compact,
                        crate::app::byod_check_action,
                    )),
            );
    } else {
        card = card.child(
            row()
                .key("byod-actions")
                .w_full()
                .gap(theme::SPACE_2)
                .items_center()
                .child(
                    text_input(&ui.folder, theme::body_style(12.0, 400.0))
                        .key("byod-path-field")
                        .single_line()
                        .grow(1.0)
                        .h(34.0)
                        .on_edit(|s: &mut State| &mut s.byod.folder),
                )
                .child(extras_action_button(
                    "HD-Ordner prüfen",
                    "byod-check-button",
                    disabled,
                    compact,
                    crate::app::byod_check_action,
                )),
        );
    }
    if let Some(err) = &ui.error {
        card = card.child(
            text(err.clone())
                .key("byod-error")
                .font(theme::body_style(11.0, 500.0))
                .color(p.rum)
                .wrap(),
        );
    }
    theme::apply_card(card)
}

fn page_screen(page: Page, stage: Stage, compact: bool, language: Language) -> El {
    page_screen_with(page, stage, compact, language, None)
}

fn page_screen_with(
    page: Page,
    stage: Stage,
    compact: bool,
    language: Language,
    extra: Option<El>,
) -> El {
    let spec = spec(page);
    let p = theme::palette();
    let message = spec.message(stage);

    let head = row()
        .key("screen-head")
        .w_full()
        .gap(theme::SPACE_3)
        .items_start()
        .flex_wrap()
        .child(title_block(page.title(language), spec.subtitle, compact))
        .child(badge(stage));

    let state_card = theme::apply_card(
        col()
            .key("state-card")
            .w_full()
            .gap(theme::SPACE_2)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(if compact { 13.0 } else { 14.0 }, 400.0))
                    .color(p.parchment)
                    .wrap(),
            )
            .child(details(spec)),
    );

    let primary_disabled = matches!(stage, Stage::Running | Stage::Disabled);
    let primary_label = match stage {
        Stage::Error => "Erneut versuchen",
        Stage::Aborted => "Wiederaufnehmen",
        _ => spec.primary,
    };
    let mut actions = row().key("actions").gap(theme::SPACE_3).flex_wrap();
    actions = actions.child(action_button(primary_label, "action-button", primary_disabled, compact));
    if stage == Stage::Running {
        let s = theme::button_style();
        let cancel = el()
            .key("cancel-button")
            .role("button")
            .label("Abbrechen")
            .focusable(true)
            .on_press(|s: &mut State| s.stage = Stage::Empty)
            .fill(p.ocean)
            .radius(s.radius)
            .border(1.0, p.ocean_light)
            .px(theme::SPACE_4)
            .py(s.padding_y)
            .child(
                text("Abbrechen")
                    .font(theme::body_style(if compact { 14.0 } else { 15.0 }, 600.0))
                    .color(p.parchment),
            );
        actions = actions.child(cancel);
    }

    let show_progress = !matches!(stage, Stage::Empty);
    let show_log = !matches!(stage, Stage::Empty | Stage::Disabled);

    let mut body = col()
        .key("screen")
        .w_full()
        .grow(1.0)
        .gap(theme::SPACE_3)
        .child(head)
        .child(state_card);
    if let Some(extra) = extra {
        body = body.child(extra);
    }
    if show_progress {
        body = body.child(progress(stage, &spec.steps));
    }
    if show_log {
        body = body.child(log_window(spec, compact));
    }
    body = body.child(actions);
    body
}

fn home(stage: Stage, compact: bool, state: &State) -> El {
    let p = theme::palette();
    let s = theme::button_style();
    let play_disabled = stage == Stage::Disabled;
    let mut play = theme::apply_button(
        el()
            .key("play-button")
            .role("button")
            .label("Spielen")
            .focusable(!play_disabled)
            .disabled(play_disabled)
            .size(if compact { 200.0 } else { 240.0 }, 52.0),
    )
    .child(
        text("Spielen")
            .font(theme::display_style(if compact { 18.0 } else { 20.0 }, 600.0))
            .color(if play_disabled { p.muted } else { s.text }),
    );
    if !play_disabled {
        play = play.on_press(crate::app::play_action);
    } else {
        play = play.fill(p.ocean).border(1.0, p.ocean_light);
    }

    let hero = theme::apply_card(
        col()
            .key("hero")
            .w_full()
            .gap(theme::SPACE_3)
            .items_center()
            .child(
                text("COMI HD")
                    .key("hero-title")
                    .font(theme::display_style(if compact { 30.0 } else { 38.0 }, 700.0))
                    .color(p.brass),
            )
            .child(
                text("The Curse of Monkey Island mit hochauflösenden Grafiken und CD-Musik.")
                    .key("hero-subtitle")
                    .font(theme::body_style(if compact { 13.0 } else { 15.0 }, 400.0))
                    .color(p.parchment_dim)
                    .wrap(),
            )
            .child(play)
            .child(badge(stage)),
    );

    let mut status_rows = Vec::new();
    if let Some(message) = state.engine.error.as_deref() {
        status_rows.push(
            text(message)
                .key("home-status-message")
                .font(theme::body_style(13.0, 400.0))
                .color(p.parchment)
                .wrap(),
        );
    }
    for (key, name, value) in [
        ("home-status-hd", "HD-Paket", state.home.hd_version.as_str()),
        ("home-status-engine", "Engine", state.home.engine_version.as_str()),
        ("home-status-launcher", "Launcher", state.home.launcher_version.as_str()),
    ] {
        status_rows.push(
            text(format!("{name}: {value}"))
                .key(key)
                .font(theme::body_style(13.0, 400.0))
                .color(p.parchment_dim)
                .wrap(),
        );
    }
    let status = theme::apply_card(
        col()
            .key("home-status")
            .w_full()
            .gap(theme::SPACE_2)
            .child(
                text("Status")
                    .key("home-status-title")
                    .font(theme::body_style(13.0, 600.0))
                    .color(p.parchment),
            )
            .children(status_rows),
    );

    col()
        .key("screen")
        .w_full()
        .grow(1.0)
        .gap(theme::SPACE_4)
        .child(hero)
        .child(status)
}


fn settings(stage: Stage, compact: bool, state: &State) -> El {
    let spec = &SETTINGS;
    let p = theme::palette();
    let message = spec.message(stage);
    let ui = &state.settings;

    let head = row()
        .key("screen-head")
        .w_full()
        .gap(theme::SPACE_3)
        .items_start()
        .flex_wrap()
        .child(title_block(Page::Settings.title(state.language), spec.subtitle, compact))
        .child(badge(stage));

    let mut detail_rows = Vec::new();
    for (key, name, value) in [
        ("settings-channel", "Update-Kanal", ui.channel.as_str()),
        ("settings-install-dir", "Installationsordner", ui.install_dir.as_str()),
        ("settings-game-dir", "Spielordner", ui.game_dir.as_str()),
        ("settings-hd-path", "HD-Pfad", ui.hd_path.as_str()),
        ("settings-hd-base", "HD-Basisversion", ui.hd_base.as_str()),
        ("settings-package-cache", "Paket-Cache", ui.package_cache.as_str()),
        ("settings-last-check", "Letzter Update-Check", ui.last_check.as_str()),
        ("settings-official-build", "Offizieller Build", ui.official_build.as_str()),
        ("settings-language", "Sprache", ui.language.as_str()),
    ] {
        detail_rows.push(
            text(format!("{name}: {value}"))
                .key(key)
                .font(theme::body_style(if compact { 12.0 } else { 12.5 }, 400.0))
                .color(p.parchment_dim)
                .wrap(),
        );
    }
    let detail_list = col()
        .key("settings-details")
        .w_full()
        .gap(2.0)
        .children(detail_rows);

    let state_card = theme::apply_card(
        col()
            .key("state-card")
            .w_full()
            .gap(theme::SPACE_2)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(if compact { 13.0 } else { 14.0 }, 400.0))
                    .color(p.parchment)
                    .wrap(),
            )
            .child(detail_list),
    );

    let primary_disabled = matches!(stage, Stage::Running | Stage::Disabled);
    let primary_label = match stage {
        Stage::Error => "Erneut versuchen",
        Stage::Aborted => "Wiederaufnehmen",
        _ => spec.primary,
    };
    let mut actions = row().key("actions").gap(theme::SPACE_3).flex_wrap();
    actions = actions
        .child(action_button(primary_label, "action-button", primary_disabled, compact))
        .child(action_button_with(
            "Deutsch",
            "language-de-button",
            false,
            compact,
            crate::app::language_de_action,
        ).w(if compact { 120.0 } else { 220.0 }))
        .child(action_button_with(
            "English",
            "language-en-button",
            false,
            compact,
            crate::app::language_en_action,
        ).w(if compact { 120.0 } else { 220.0 }));
    if stage == Stage::Running {
        let s = theme::button_style();
        let cancel = el()
            .key("cancel-button")
            .role("button")
            .label("Abbrechen")
            .focusable(true)
            .on_press(|s: &mut State| s.stage = Stage::Empty)
            .fill(p.ocean)
            .radius(s.radius)
            .border(1.0, p.ocean_light)
            .px(theme::SPACE_4)
            .py(s.padding_y)
            .child(
                text("Abbrechen")
                    .font(theme::body_style(if compact { 14.0 } else { 15.0 }, 600.0))
                    .color(p.parchment),
            );
        actions = actions.child(cancel);
    }

    let show_progress = !matches!(stage, Stage::Empty);
    let show_log = !matches!(stage, Stage::Empty | Stage::Disabled);

    let mut body = col()
        .key("screen")
        .w_full()
        .grow(1.0)
        .gap(theme::SPACE_3)
        .child(head)
        .child(state_card);
    if show_progress {
        body = body.child(progress(stage, &spec.steps));
    }
    if show_log {
        body = body.child(log_window_height(spec, if compact { 70.0 } else { 100.0 }));
    }
    body.child(actions)
}

fn packs(stage: Stage, compact: bool, state: &State) -> El {
    let spec = &PACKS;
    let p = theme::palette();
    let message = spec.message(stage);
    let ui = &state.packs;

    let head = row()
        .key("screen-head")
        .w_full()
        .gap(theme::SPACE_3)
        .items_start()
        .flex_wrap()
        .child(title_block(Page::Packs.title(state.language), spec.subtitle, compact))
        .child(badge(stage));

    let mut detail_rows = Vec::new();
    for (key, name, value) in [
        ("packs-hd-version", "HD-Version", ui.hd_version.as_str()),
        ("packs-hd-base", "HD-Basisversion", ui.hd_base.as_str()),
        ("packs-patches", "Patches", ui.patches.as_str()),
        ("packs-components", "Bausteine", ui.components.as_str()),
        ("packs-hd-path", "HD-Pfad", ui.hd_path.as_str()),
        ("packs-package-cache", "Paket-Cache", ui.package_cache.as_str()),
    ] {
        detail_rows.push(
            text(format!("{name}: {value}"))
                .key(key)
                .font(theme::body_style(if compact { 12.0 } else { 12.5 }, 400.0))
                .color(p.parchment_dim)
                .wrap(),
        );
    }
    let detail_list = col()
        .key("packs-details")
        .w_full()
        .gap(2.0)
        .children(detail_rows);

    let repair_status = ui
        .repair_error
        .clone()
        .or_else(|| ui.repair_message.clone());
    let mut state_card_inner = col()
        .key("state-card")
        .w_full()
        .gap(theme::SPACE_2)
        .child(
            text(message)
                .key("state-message")
                .font(theme::body_style(if compact { 13.0 } else { 14.0 }, 400.0))
                .color(p.parchment)
                .wrap(),
        )
        .child(detail_list);
    if let Some(status) = repair_status {
        state_card_inner = state_card_inner.child(
            text(status)
                .key("repair-status")
                .font(theme::body_style(if compact { 12.0 } else { 12.5 }, 400.0))
                .color(p.parchment_dim)
                .wrap(),
        );
    }
    let state_card = theme::apply_card(state_card_inner);

    let primary_disabled = matches!(stage, Stage::Running | Stage::Disabled);
    let primary_label = match stage {
        Stage::Error => "Erneut versuchen",
        Stage::Aborted => "Wiederaufnehmen",
        _ => spec.primary,
    };
    let mut actions = row().key("actions").gap(theme::SPACE_3).flex_wrap();
    actions = actions.child(action_button(primary_label, "action-button", primary_disabled, compact));
    actions = actions.child(
        report_button("Reparieren", "repair-button", compact)
            .on_press(crate::app::repair_action),
    );
    if stage == Stage::Running {
        let s = theme::button_style();
        let cancel = el()
            .key("cancel-button")
            .role("button")
            .label("Abbrechen")
            .focusable(true)
            .on_press(|s: &mut State| s.stage = Stage::Empty)
            .fill(p.ocean)
            .radius(s.radius)
            .border(1.0, p.ocean_light)
            .px(theme::SPACE_4)
            .py(s.padding_y)
            .child(
                text("Abbrechen")
                    .font(theme::body_style(if compact { 14.0 } else { 15.0 }, 600.0))
                    .color(p.parchment),
            );
        actions = actions.child(cancel);
    }

    let show_progress = !matches!(stage, Stage::Empty);
    let show_log = !matches!(stage, Stage::Empty | Stage::Disabled);

    let mut body = col()
        .key("screen")
        .w_full()
        .grow(1.0)
        .gap(theme::SPACE_3)
        .child(head)
        .child(state_card);
    if show_progress {
        body = body.child(progress(stage, &spec.steps));
    }
    if show_log {
        body = body.child(log_window(spec, compact));
    }
    body.child(actions)
}

fn report_button(label: &str, key: &str, compact: bool) -> El {
    let p = theme::palette();
    let s = theme::button_style();
    theme::apply_button(
        el()
            .key(key)
            .role("button")
            .label(label)
            .focusable(true)
            .size(if compact { 200.0 } else { 220.0 }, 44.0),
    )
    .child(
        text(label)
            .font(theme::body_style(if compact { 14.0 } else { 15.0 }, 600.0))
            .color(s.text),
    )
    .border(1.5, p.brass_dark)
}

fn logs(stage: Stage, compact: bool, state: &State) -> El {
    let p = theme::palette();
    let spec = &LOGS;
    let message = spec.message(stage);
    let report_status = state
        .report
        .error
        .clone()
        .or_else(|| state.report.message.clone());

    let actions = row()
        .key("actions")
        .gap(theme::SPACE_3)
        .flex_wrap()
        .child(
            report_button("Report speichern", "report-save-button", compact)
                .on_press(crate::app::report_save_action),
        )
        .child(
            report_button("Issue öffnen", "issue-open-button", compact)
                .on_press(crate::app::issue_open_action),
        );

    if compact {
        let mut body = col()
            .key("screen")
            .w_full()
            .grow(1.0)
            .gap(theme::SPACE_2)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(13.0, 400.0))
                    .color(p.parchment)
                    .wrap(),
            );
        if let Some(status) = report_status {
            body = body.child(
                text(status)
                    .key("report-status")
                    .font(theme::body_style(12.0, 400.0))
                    .color(p.parchment)
                    .wrap(),
            );
        }
        return body
            .child(log_preview_window(&state.report.logs, compact))
            .child(actions);
    }

    let head = row()
        .key("screen-head")
        .w_full()
        .gap(theme::SPACE_3)
        .items_start()
        .flex_wrap()
        .child(title_block(i18n::t(state.language, "page.logs"), spec.subtitle, compact))
        .child(badge(stage));

    let mut state_card = col()
        .key("state-card")
        .w_full()
        .gap(theme::SPACE_2)
        .child(
            text(message)
                .key("state-message")
                .font(theme::body_style(if compact { 13.0 } else { 14.0 }, 400.0))
                .color(p.parchment)
                .wrap(),
        );
    if let Some(status) = report_status {
        state_card = state_card.child(
            text(status)
                .key("report-status")
                .font(theme::body_style(12.0, 400.0))
                .color(p.parchment)
                .wrap(),
        );
    }
    let state_card = theme::apply_card(
        state_card
            .child(details(spec))
            .child(
                text(format!(
                    "ZIP: comi-hd-report-<Datum>.zip | Grenze: {} KiB je Log, {} KiB ZIP",
                    crate::services::report::MAX_LOG_BYTES / 1024,
                    crate::services::report::MAX_REPORT_BYTES / 1024
                ))
                .key("report-limit")
                .font(theme::body_style(12.0, 400.0))
                .color(p.parchment_dim)
                .wrap(),
            )
            .child(
                text(format!(
                    "Issue-URL: https://github.com/{}/issues/new",
                    crate::services::report::ISSUE_REPO
                ))
                .key("issue-url-preview")
                .font(theme::body_style(12.0, 400.0))
                .color(p.parchment_dim)
                .wrap(),
            ),
    );

    col()
        .key("screen")
        .w_full()
        .grow(1.0)
        .gap(theme::SPACE_3)
        .child(head)
        .child(state_card)
        .child(log_preview_window(&state.report.logs, compact))
        .child(actions)
}

fn asset_line(a: &crate::services::catalog::CatalogAsset) -> String {
    let mut line = format!(
        "{} · {} · {}",
        a.filename,
        a.components.join("/"),
        a.usage
    );
    if a.optional {
        line.push_str(" · optional");
    }
    line
}

fn versions_window(compact: bool, state: &State) -> El {
    let p = theme::palette();
    let ui = &state.hd_versions;
    let installed = ui.installed_version.as_deref();
    let rows = crate::services::catalog::version_rows(
        &ui.catalog,
        installed,
        ui.selected_version.as_deref(),
    );
    let mut items = Vec::new();
    for (i, row) in rows.iter().enumerate() {
        let version = row.version;
        let color = if !row.selectable {
            p.muted
        } else if row.installed || row.selected {
            p.brass
        } else {
            p.parchment_dim
        };
        let mut item = col()
            .key(format!("version-item-{i}"))
            .gap(1.0)
            .child(
                text(format!(
                    "{} · {} · {} Bytes · {}",
                    version.version,
                    version.date,
                    version.size,
                    version.components.join("/")
                ))
                .key(format!("version-row-{i}"))
                .font(theme::body_style(12.0, if row.installed || row.selected { 600.0 } else { 400.0 }))
                .color(color),
            )
            .child(
                text(format!(
                    "Rezept: {} Pakete · Notizen: {}",
                    version.recipe.len(),
                    version.notes_url
                ))
                .key(format!("version-meta-{i}"))
                .font(theme::body_style(11.0, 400.0))
                .color(p.parchment_dim),
            );
        if !version.assets.is_empty() {
            item = item.child(
                text(format!("Assets: {}", version.assets.len()))
                    .key(format!("version-assets-{i}"))
                    .font(theme::body_style(11.0, 600.0))
                    .color(p.parchment_dim),
            );
            for (j, asset) in version.assets.iter().enumerate() {
                item = item.child(
                    text(asset_line(asset))
                        .key(format!("version-asset-{i}-{j}"))
                        .font(theme::body_style(10.0, 400.0))
                        .color(p.parchment_dim)
                        .wrap(),
                );
            }
        }
        if row.installed {
            item = item.child(
                text("installiert")
                    .key("version-installed")
                    .font(theme::body_style(11.0, 600.0))
                    .color(p.tropic_light),
            );
        }
        if row.selected {
            item = item.child(
                text("gewählt")
                    .key("version-selected")
                    .font(theme::body_style(11.0, 600.0))
                    .color(p.brass),
            );
        }
        if !row.selectable {
            item = item.child(
                text("nicht auswählbar: unvollständige Assets")
                    .key("version-unavailable")
                    .font(theme::body_style(11.0, 600.0))
                    .color(p.rum),
            );
        }
        if row.selectable {
            let version = version.version.clone();
            item = item.on_press(move |s: &mut State| s.hd_versions.select(&version));
        }
        items.push(item);
    }
    let view = col()
        .key("version-scroll")
        .w_full()
        .h(if compact { 130.0 } else { 170.0 })
        .scroll(ScrollSpec::default())
        .gap(3.0)
        .children(items);
    let card = col()
        .key("version-card")
        .w_full()
        .gap(theme::SPACE_2)
        .child(
            text(format!("Versionen ({})", rows.len()))
                .key("version-list-title")
                .font(theme::body_style(13.0, 600.0))
                .color(p.parchment),
        );
    let card = match &ui.catalog_error {
        Some(error) => card.child(
            text(error.clone())
                .key("version-catalog-error")
                .font(theme::body_style(12.0, 600.0))
                .color(p.rum)
                .wrap(),
        ),
        None => card,
    };
    theme::apply_card(card.child(view))
}

fn build(stage: Stage, compact: bool, state: &State) -> El {
    let p = theme::palette();
    let spec = &BUILD;
    let ui = &state.build;
    let busy = matches!(stage, Stage::Running | Stage::Disabled) || ui.session.is_active();
    let message = ui
        .status
        .clone()
        .unwrap_or_else(|| spec.message(stage).to_owned());

    let head = row()
        .key("screen-head")
        .w_full()
        .gap(theme::SPACE_3)
        .items_start()
        .flex_wrap()
        .child(title_block(Page::Build.title(state.language), spec.subtitle, compact))
        .child(badge(stage));

    let mut state_card = col()
        .key("state-card")
        .w_full()
        .gap(theme::SPACE_1)
        .child(
            text(message)
                .key("build-status")
                .font(theme::body_style(if compact { 12.0 } else { 13.0 }, 500.0))
                .color(p.parchment)
                .wrap(),
        );
    if let Some(adopted) = &ui.adopted {
        state_card = state_card.child(
            text(format!(
                "Uebernommen: Version {} · Commit {} · official_build={}",
                adopted.engine_version, adopted.commit_sha, adopted.official_build
            ))
            .key("build-adopted")
            .font(theme::body_style(if compact { 11.0 } else { 12.0 }, 500.0))
            .color(p.tropic_light)
            .wrap(),
        );
    }
    if let Some(err) = &ui.error {
        state_card = state_card.child(
            text(err.clone())
                .key("build-error")
                .font(theme::body_style(11.0, 500.0))
                .color(p.rum)
                .wrap(),
        );
    }

    let sources = col()
        .key("build-source-card")
        .w_full()
        .gap(theme::SPACE_1)
        .child(
            text("Lokaler Repo-Ordner")
                .key("build-source-local-label")
                .font(theme::body_style(12.0, 600.0))
                .color(p.parchment),
        )
        .child(
            text_input(&ui.local_source, theme::body_style(12.0, 400.0))
                .key("build-source-local")
                .single_line()
                .w_full()
                .h(34.0)
                .on_edit(|s: &mut State| &mut s.build.local_source),
        )
        .child(
            text("Remote-Ref (main, Tag, Commit)")
                .key("build-source-remote-label")
                .font(theme::body_style(12.0, 600.0))
                .color(p.parchment),
        )
        .child(
            text_input(&ui.remote_ref, theme::body_style(12.0, 400.0))
                .key("build-source-remote")
                .single_line()
                .w_full()
                .h(34.0)
                .on_edit(|s: &mut State| &mut s.build.remote_ref),
        )
        .child(
            row()
                .key("build-source-actions")
                .w_full()
                .gap(theme::SPACE_2)
                .child(extras_action_button(
                    "Vorflug starten",
                    "build-preflight-button",
                    busy,
                    compact,
                    crate::app::build_preflight_action,
                )),
        );

    let preflight_card = match &ui.preflight {
        Some(preflight) => {
            let commit = if preflight.source.commit_sha.trim().is_empty() {
                "(nicht ermittelbar)".to_owned()
            } else {
                preflight.source.commit_sha.clone()
            };
            let ref_name = if preflight.source.ref_name.trim().is_empty() {
                "(unbekannt)".to_owned()
            } else {
                preflight.source.ref_name.clone()
            };
            let available = if preflight.toolchain.available.is_empty() {
                "keine".to_owned()
            } else {
                preflight.toolchain.available.join(", ")
            };
            let missing = if preflight.toolchain.missing.is_empty() {
                "keine".to_owned()
            } else {
                preflight.toolchain.missing.join(", ")
            };
            let mut card = col()
                .key("build-preflight-card")
                .w_full()
                .gap(theme::SPACE_1)
                .child(
                    text(format!(
                        "Vorflug: Commit {commit} · Ref {ref_name} · dirty={}",
                        if preflight.source.dirty { "ja" } else { "nein" }
                    ))
                    .key("build-preflight-summary")
                    .font(theme::body_style(11.0, 500.0))
                    .color(p.parchment)
                    .wrap(),
                )
                .child(
                    text(format!(
                        "Toolchain: vorhanden [{available}] · fehlend [{missing}]"
                    ))
                    .key("build-preflight-toolchain")
                    .font(theme::body_style(11.0, 400.0))
                    .color(if preflight.ready() { p.parchment_dim } else { p.rum })
                    .wrap(),
                );
            for (index, warning) in preflight.source.warnings.iter().enumerate() {
                card = card.child(
                    text(format!("Hinweis: {warning}"))
                        .key(format!("build-preflight-warning-{index}"))
                        .font(theme::body_style(11.0, 400.0))
                        .color(p.brass)
                        .wrap(),
                );
            }
            card
        }
        None => col()
            .key("build-preflight-card")
            .w_full()
            .gap(theme::SPACE_1)
            .child(
                text("Vorflug noch nicht geprüft.")
                    .key("build-preflight-empty")
                    .font(theme::body_style(11.0, 400.0))
                    .color(p.parchment_dim),
            ),
    };

    let progress_line = match &ui.progress {
        Some(progress) => format!(
            "Fortschritt: {} Zeilen{} · zuletzt: {}",
            progress.lines,
            progress
                .percent
                .map(|value| format!(" · {value} %"))
                .unwrap_or_default(),
            progress.last_line.as_deref().unwrap_or("-")
        ),
        None => "Fortschritt: noch keine Log-Zeilen.".to_owned(),
    };
    let mut log_lines = Vec::new();
    if ui.log.trim().is_empty() {
        log_lines.push(
            text("Noch keine Log-Zeilen.")
                .key("build-log-empty")
                .font(theme::body_style(11.0, 400.0))
                .color(p.parchment_dim),
        );
    } else {
        let tail: Vec<&str> = ui
            .log
            .lines()
            .rev()
            .filter(|line| !line.trim().is_empty())
            .take(6)
            .collect();
        for (index, line) in tail.into_iter().rev().enumerate() {
            log_lines.push(
                text(line.to_owned())
                    .key(format!("build-log-line-{index}"))
                    .font(theme::body_style(11.0, 400.0))
                    .color(p.parchment_dim),
            );
        }
    }
    let log_view = col()
        .key("log-scroll")
        .w_full()
        .h(if compact { 56.0 } else { 88.0 })
        .scroll(ScrollSpec::default())
        .gap(2.0)
        .children(log_lines);
    let output_card = theme::apply_card(
        col()
            .key("build-output-card")
            .w_full()
            .gap(theme::SPACE_1)
            .child(
                text(progress_line)
                    .key("build-progress")
                    .font(theme::body_style(11.0, 400.0))
                    .color(p.parchment_dim)
                    .wrap(),
            )
            .child(log_view),
    );

    let cancel_disabled = !(ui.session.is_active() || stage == Stage::Running);
    let actions = row()
        .key("actions")
        .gap(theme::SPACE_3)
        .flex_wrap()
        .child(extras_action_button(
            "Build starten",
            "build-start-button",
            busy,
            compact,
            crate::app::build_start_action,
        ))
        .child(extras_action_button(
            "Build abbrechen",
            "build-cancel-button",
            cancel_disabled,
            compact,
            crate::app::build_cancel_action,
        ));

    let form_card = theme::apply_card(
        col()
            .key("build-form-card")
            .w_full()
            .gap(theme::SPACE_2)
            .child(state_card)
            .child(sources)
            .child(preflight_card),
    );

    col()
        .key("screen")
        .w_full()
        .grow(1.0)
        .gap(if compact { theme::SPACE_2 } else { theme::SPACE_3 })
        .child(head)
        .child(form_card)
        .child(output_card)
        .child(actions)
}

fn versions_feedback(state: &State) -> Option<El> {
    let p = theme::palette();
    if let Some(report) = &state.hd_versions.report {
        let list = |items: &[String]| -> String {
            if items.is_empty() {
                "keine".to_owned()
            } else {
                items.join(", ")
            }
        };
        let previous = report.previous_version.as_deref().unwrap_or("keine");
        return Some(theme::apply_card(
            col()
                .key("version-report-card")
                .w_full()
                .gap(theme::SPACE_1)
                .child(
                    text(format!(
                        "HD {} -> {} ({})",
                        previous,
                        report.version,
                        report.kind.id()
                    ))
                    .key("version-switch-report")
                    .font(theme::body_style(12.0, 600.0))
                    .color(p.parchment)
                    .wrap(),
                )
                .child(
                    text(format!(
                        "geladen: {} · aus Cache: {} · angewendet: {}",
                        list(&report.downloaded_packages),
                        list(&report.cached_packages),
                        list(&report.applied_packages),
                    ))
                    .key("version-report-packages")
                    .font(theme::body_style(11.0, 400.0))
                    .color(p.parchment_dim)
                    .wrap(),
                )
                .child(
                    text(format!(
                        "Patches: {} · Komponenten: {} · Bytes: {} geladen / {} gesamt",
                        list(&report.patches),
                        list(&report.components),
                        report.download_bytes,
                        report.total_bytes,
                    ))
                    .key("version-report-details")
                    .font(theme::body_style(11.0, 400.0))
                    .color(p.parchment_dim)
                    .wrap(),
                ),
        ));
    }
    state.hd_versions.error.as_ref().map(|err| {
        theme::apply_card(
            col()
                .key("version-error-card")
                .w_full()
                .gap(theme::SPACE_1)
                .child(
                    text(err.clone())
                        .key("version-switch-error")
                        .font(theme::body_style(12.0, 500.0))
                        .color(p.rum)
                        .wrap(),
                ),
        )
    })
}

fn versions(stage: Stage, compact: bool, state: &State) -> El {
    let p = theme::palette();
    let language = state.language;
    let spec = &VERSIONS;
    let message = if state.hd_versions.confirmed {
        let target = state.hd_versions.selected_version.as_deref().unwrap_or("?");
        format!(
            "Wechsel auf Version {target} bestätigen: noch einmal „Version wechseln“ drücken. \
             Vorhandene Dateien werden vorher gesichert; hd/audio, hd/videos und eigene Dateien bleiben."
        )
    } else {
        spec.message(stage).to_owned()
    };
    let feedback = versions_feedback(state);
    let actions = row()
        .key("actions")
        .gap(theme::SPACE_3)
        .flex_wrap()
        .child(
            report_button("Version wechseln", "version-switch-button", compact)
                .on_press(crate::app::hd_switch_action),
        );

    if compact {
        let mut screen = col()
            .key("screen")
            .w_full()
            .grow(1.0)
            .gap(theme::SPACE_2)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(13.0, 400.0))
                    .color(p.parchment)
                    .wrap(),
            )
            .child(versions_window(compact, state));
        if let Some(extra) = feedback {
            screen = screen.child(extra);
        }
        return screen.child(actions);
    }

    let head = row()
        .key("screen-head")
        .w_full()
        .gap(theme::SPACE_3)
        .items_start()
        .flex_wrap()
        .child(title_block(i18n::t(language, "page.versions"), spec.subtitle, compact))
        .child(badge(stage));

    let state_card = theme::apply_card(
        col()
            .key("state-card")
            .w_full()
            .gap(theme::SPACE_2)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(if compact { 13.0 } else { 14.0 }, 400.0))
                    .color(p.parchment)
                    .wrap(),
            )
            .child(details(spec)),
    );

    let mut screen = col()
        .key("screen")
        .w_full()
        .grow(1.0)
        .gap(theme::SPACE_3)
        .child(head)
        .child(state_card)
        .child(versions_window(compact, state));
    if let Some(extra) = feedback {
        screen = screen.child(extra);
    }
    screen.child(actions)
}

fn engine_window(compact: bool, state: &State) -> El {
    let p = theme::palette();
    let ui = &state.engine;
    let rows = crate::services::engine_versions::release_rows(
        &ui.catalog,
        &ui.platform,
        ui.installed_version.as_deref(),
        ui.selected_version.as_deref(),
    );
    let mut items = Vec::new();
    for (i, row) in rows.iter().enumerate() {
        let release = row.release;
        let color = if !row.selectable {
            p.muted
        } else if row.installed || row.selected {
            p.brass
        } else {
            p.parchment_dim
        };
        let platforms: Vec<&str> = release.assets.keys().map(|s| s.as_str()).collect();
        let mut item = col()
            .key(format!("engine-item-{i}"))
            .gap(1.0)
            .child(
                text(format!(
                    "{} · {} · {}",
                    release.version,
                    release.date,
                    platforms.join("/")
                ))
                .key(format!("engine-row-{i}"))
                .font(theme::body_style(
                    12.0,
                    if row.installed || row.selected { 600.0 } else { 400.0 },
                ))
                .color(color),
            )
            .child(
                text(format!(
                    "Plattform-Assets: {} · Notizen: {}",
                    release.assets.len(),
                    release.notes_url
                ))
                .key(format!("engine-meta-{i}"))
                .font(theme::body_style(11.0, 400.0))
                .color(p.parchment_dim),
            );
        if row.installed {
            item = item.child(
                text("installiert")
                    .key("engine-installed")
                    .font(theme::body_style(11.0, 600.0))
                    .color(p.tropic_light),
            );
        }
        if row.selected {
            item = item.child(
                text("gewählt")
                    .key("engine-selected")
                    .font(theme::body_style(11.0, 600.0))
                    .color(p.brass),
            );
        }
        if !row.selectable {
            item = item.child(
                text("nicht auswählbar: kein Plattform-Asset")
                    .key("engine-unavailable")
                    .font(theme::body_style(11.0, 600.0))
                    .color(p.rum),
            );
        }
        if row.selectable {
            let version = release.version.clone();
            item = item.on_press(move |s: &mut State| s.engine.select(&version));
        }
        items.push(item);
    }
    let view = col()
        .key("engine-scroll")
        .w_full()
        .h(if compact { 130.0 } else { 170.0 })
        .scroll(ScrollSpec::default())
        .gap(3.0)
        .children(items);
    let mut card = col()
        .key("engine-card")
        .w_full()
        .gap(theme::SPACE_2)
        .child(
            text(format!("Engine-Builds ({})", rows.len()))
                .key("engine-list-title")
                .font(theme::body_style(13.0, 600.0))
                .color(p.parchment),
        )
        .child(view);
    if let Some(err) = &ui.catalog_error {
        card = card.child(
            text(err.clone())
                .key("engine-catalog-error")
                .font(theme::body_style(11.0, 400.0))
                .color(p.rum)
                .wrap(),
        );
    }
    theme::apply_card(card)
}

fn engine_feedback(state: &State) -> Option<El> {
    let p = theme::palette();
    if let Some(report) = &state.engine.report {
        return Some(engine_report_card(report, p));
    }
    state.engine.error.as_ref().map(|err| {
        theme::apply_card(
            col()
                .key("engine-error-card")
                .w_full()
                .gap(theme::SPACE_1)
                .child(
                    text(err.clone())
                        .key("engine-error")
                        .font(theme::body_style(12.0, 500.0))
                        .color(p.rum)
                        .wrap(),
                ),
        )
    })
}

fn engine_report_card(
    report: &crate::services::engine_versions::EngineSwitchReport,
    p: theme::Palette,
) -> El {
    let list = |items: &[String]| -> String {
        if items.is_empty() {
            "keine".to_owned()
        } else {
            items.join(", ")
        }
    };
    let previous = report.previous_version.as_deref().unwrap_or("keine");
    theme::apply_card(
        col()
            .key("engine-report-card")
            .w_full()
            .gap(theme::SPACE_1)
            .child(
                text(format!(
                    "Engine {} -> {} ({})",
                    previous, report.version, report.platform
                ))
                .key("engine-report-title")
                .font(theme::body_style(12.0, 600.0))
                .color(p.parchment),
            )
            .child(
                text(format!("geladen: {}", list(&report.downloaded_files)))
                    .key("engine-report-downloaded")
                    .font(theme::body_style(11.0, 400.0))
                    .color(p.parchment_dim)
                    .wrap(),
            )
            .child(
                text(format!("aus Installation: {}", list(&report.installed_files)))
                    .key("engine-report-installed")
                    .font(theme::body_style(11.0, 400.0))
                    .color(p.parchment_dim)
                    .wrap(),
            )
            .child(
                text(format!("aus Cache: {}", list(&report.cached_files)))
                    .key("engine-report-cached")
                    .font(theme::body_style(11.0, 400.0))
                    .color(p.parchment_dim)
                    .wrap(),
            )
            .child(
                text(format!(
                    "Bytes: {} geladen / {} gesamt",
                    report.download_bytes, report.total_bytes
                ))
                .key("engine-report-bytes")
                .font(theme::body_style(11.0, 400.0))
                .color(p.parchment_dim),
            ),
    )
}

fn engine(stage: Stage, compact: bool, state: &State) -> El {
    let p = theme::palette();
    let spec = &ENGINE;
    let message = state
        .engine
        .error
        .as_deref()
        .unwrap_or_else(|| spec.message(stage));
    let feedback = engine_feedback(state);
    let actions = row()
        .key("actions")
        .gap(theme::SPACE_3)
        .flex_wrap()
        .child(engine_switch_button(
            "Engine aktualisieren",
            "engine-switch-button",
            compact,
        ));

    if compact {
        let mut screen = col()
            .key("screen")
            .w_full()
            .grow(1.0)
            .gap(theme::SPACE_2)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(13.0, 400.0))
                    .color(p.parchment)
                    .wrap(),
            )
            .child(engine_window(compact, state));
        if let Some(extra) = feedback {
            screen = screen.child(extra);
        }
        return screen.child(actions);
    }

    let head = row()
        .key("screen-head")
        .w_full()
        .gap(theme::SPACE_3)
        .items_start()
        .flex_wrap()
        .child(title_block(i18n::t(state.language, "page.engine"), spec.subtitle, compact))
        .child(badge(stage));

    let state_card = theme::apply_card(
        col()
            .key("state-card")
            .w_full()
            .gap(theme::SPACE_2)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(if compact { 13.0 } else { 14.0 }, 400.0))
                    .color(p.parchment)
                    .wrap(),
            )
            .child(details(spec)),
    );

    let mut screen = col()
        .key("screen")
        .w_full()
        .grow(1.0)
        .gap(theme::SPACE_3)
        .child(head)
        .child(state_card)
        .child(engine_window(compact, state));
    if let Some(extra) = feedback {
        screen = screen.child(extra);
    }
    screen.child(actions)
}

fn engine_switch_button(label: &str, key: &str, compact: bool) -> El {
    let p = theme::palette();
    let s = theme::button_style();
    theme::apply_button(
        el()
            .key(key)
            .role("button")
            .label(label)
            .focusable(true)
            .size(if compact { 200.0 } else { 220.0 }, 44.0)
            .on_press(crate::app::engine_switch_action),
    )
    .child(
        text(label)
            .font(theme::body_style(if compact { 14.0 } else { 15.0 }, 600.0))
            .color(s.text),
    )
    .border(1.5, p.brass_dark)
}
fn upscaler_button(
    label: &str,
    key: &str,
    disabled: bool,
    compact: bool,
    action: fn(&mut State),
) -> El {
    let p = theme::palette();
    let s = theme::button_style();
    let mut button = theme::apply_button(
        el()
            .key(key)
            .role("button")
            .label(label)
            .focusable(!disabled)
            .disabled(disabled)
            .size(if compact { 200.0 } else { 220.0 }, 44.0),
    )
    .child(
        text(label)
            .font(theme::body_style(if compact { 14.0 } else { 15.0 }, 600.0))
            .color(if disabled { p.muted } else { s.text }),
    )
    .border(1.5, p.brass_dark);
    if disabled {
        button = button
            .fill(p.ocean)
            .border(1.0, p.ocean_light);
    } else {
        button = button.on_press(action);
    }
    button
}

fn upscaler_options(compact: bool, state: &State) -> El {
    let p = theme::palette();
    let ui = &state.upscaler;
    let cfg = &ui.config;
    let onoff = |flag: bool| if flag { "an" } else { "aus" };
    let tile = if cfg.tile_size == 0 {
        "auto".to_owned()
    } else {
        cfg.tile_size.to_string()
    };
    let backend = if cfg.backend == "local" {
        "lokal".to_owned()
    } else {
        "optional (versteckt)".to_owned()
    };
    let config_path = ui
        .config_path
        .as_ref()
        .map(|path| path.display().to_string())
        .unwrap_or_else(|| "Standardwerte".to_owned());
    let mut rows = Vec::new();
    if let Some(err) = &ui.config_error {
        rows.push(
            text(err.clone())
                .key("upscaler-config-error")
                .font(theme::body_style(11.0, 500.0))
                .color(p.rum)
                .wrap(),
        );
    }
    rows.push(
        text(format!(
            "Upscale: {} · Engine: {} · Modell: {} · Skalierung: {}x",
            onoff(cfg.upscale_enabled),
            cfg.engine,
            cfg.model,
            cfg.scale
        ))
        .key("upscaler-option-engine")
        .font(theme::body_style(11.0, 400.0))
        .color(p.parchment_dim)
        .wrap(),
    );
    rows.push(
        text(format!("GPU: {} · Tile: {}", cfg.gpu, tile))
            .key("upscaler-option-gpu")
            .font(theme::body_style(11.0, 400.0))
            .color(p.parchment_dim)
            .wrap(),
    );
    rows.push(
        text(format!(
            "Backend: {} · Alpha: {} · Edge: {}",
            backend, cfg.alpha_filter, cfg.alpha_edge
        ))
        .key("upscaler-option-backend")
        .font(theme::body_style(11.0, 400.0))
        .color(p.parchment_dim)
        .wrap(),
    );
    rows.push(
        text(format!(
            "Alpha {} · Keyfill: {} · Key-Abstand: {} · Key transparent: {}",
            onoff(cfg.alpha_enabled),
            onoff(cfg.keyfill),
            cfg.key_distance,
            onoff(cfg.key_transparent)
        ))
        .key("upscaler-option-alpha")
        .font(theme::body_style(11.0, 400.0))
        .color(p.parchment_dim)
        .wrap(),
    );
    rows.push(
        text(format!("Zielordner: {}", ui.run.target))
            .key("upscaler-option-target")
            .font(theme::body_style(11.0, 400.0))
            .color(p.parchment_dim)
            .wrap(),
    );
    rows.push(
        text(format!("Config: {config_path}"))
            .key("upscaler-option-config")
            .font(theme::body_style(11.0, 400.0))
            .color(p.parchment_dim)
            .wrap(),
    );
    match &ui.preflight {
        Some(report) => {
            for check in &report.checks {
                rows.push(
                    text(format!(
                        "Vorflug {}: {} - {}",
                        check.label,
                        if check.ok { "ok" } else { "FEHLER" },
                        check.detail
                    ))
                    .key(format!("upscaler-preflight-{}", check.id))
                    .font(theme::body_style(11.0, 500.0))
                    .color(if check.ok { p.parchment_dim } else { p.rum })
                    .wrap(),
                );
            }
        }
        None => rows.push(
            text("Vorflug noch nicht geprüft.")
                .key("upscaler-preflight-none")
                .font(theme::body_style(11.0, 400.0))
                .color(p.parchment_dim)
                .wrap(),
        ),
    }
    let view = col()
        .key("upscaler-options-scroll")
        .w_full()
        .h(if compact { 72.0 } else { 78.0 })
        .scroll(ScrollSpec::default())
        .gap(2.0)
        .children(rows);
    theme::apply_card(
        col()
            .key("upscaler-options-card")
            .w_full()
            .gap(theme::SPACE_1)
            .child(
                text("Optionen & Vorflug")
                    .key("upscaler-options-title")
                    .font(theme::body_style(13.0, 600.0))
                    .color(p.parchment),
            )
            .child(view),
    )
}

fn upscaler_progress(compact: bool, state: &State) -> El {
    let p = theme::palette();
    let run = &state.upscaler.run;
    let frac = run.percent.clamp(0.0, 1.0);
    let label = format!("{} %", (frac * 100.0).round() as i32);
    let head = row()
        .key("progress-head")
        .w_full()
        .justify_between()
        .items_center()
        .child(
            text("Fortschritt")
                .key("progress-title")
                .font(theme::body_style(13.0, 600.0))
                .color(p.parchment),
        )
        .child(
            text(label)
                .key("progress-label")
                .font(theme::body_style(13.0, 600.0))
                .color(p.brass),
        );
    let fill = if frac > 0.0 {
        theme::apply_progress_fill(el().key("progress-fill").w_frac(frac))
    } else {
        el().key("progress-fill")
            .w(0.0)
            .h(theme::progress_style().height)
    };
    let track = theme::apply_progress_track(el().key("progress-track").w_full()).child(fill);
    let mut items = Vec::new();
    for (index, step) in run.steps.iter().enumerate() {
        let marker = match step.status.as_str() {
            "ok" => "fertig",
            "skipped" => "übersprungen",
            "laeuft" => "läuft",
            "fehler" => "Fehler",
            _ => "offen",
        };
        let active = run.current == Some(index) || step.status == "laeuft";
        items.push(
            text(format!(
                "{}. {}: {} ({:.0} %)",
                index + 1,
                step.name,
                marker,
                step.fraction * 100.0
            ))
            .key(format!("upscaler-step-{index}"))
            .font(theme::body_style(11.0, if active { 600.0 } else { 400.0 }))
            .color(if active { p.brass } else { p.parchment_dim })
            .wrap(),
        );
    }
    let steps_view = col()
        .key("upscaler-steps-scroll")
        .w_full()
        .h(if compact { 64.0 } else { 68.0 })
        .scroll(ScrollSpec::default())
        .gap(2.0)
        .children(items);
    col()
        .key("upscaler-progress")
        .w_full()
        .gap(theme::SPACE_1)
        .child(head)
        .child(track)
        .child(steps_view)
}

fn upscaler_log(compact: bool, state: &State) -> El {
    let p = theme::palette();
    let run = &state.upscaler.run;
    let mut lines = Vec::new();
    if run.logs.is_empty() {
        lines.push(
            text("Noch keine Log-Zeilen.")
                .key("log-line-empty")
                .font(theme::body_style(12.0, 400.0))
                .color(p.parchment_dim),
        );
    } else {
        for (index, line) in run.logs.iter().enumerate() {
            lines.push(
                text(line.clone())
                    .key(format!("log-line-{index}"))
                    .font(theme::body_style(12.0, 400.0))
                    .color(p.parchment_dim),
            );
        }
    }
    let view = col()
        .key("upscaler-log-scroll")
        .w_full()
        .h(if compact { 72.0 } else { 88.0 })
        .scroll(ScrollSpec::default())
        .gap(2.0)
        .children(lines);
    theme::apply_card(
        col()
            .key("upscaler-log-card")
            .w_full()
            .gap(theme::SPACE_1)
            .child(
                text("Log")
                    .key("log-title")
                    .font(theme::body_style(13.0, 600.0))
                    .color(p.parchment),
            )
            .child(view),
    )
}

fn upscaler(stage: Stage, compact: bool, state: &State) -> El {
    use crate::services::pipeline::RunPhase;
    let p = theme::palette();
    let spec = &UPSCALER;
    let ui = &state.upscaler;
    let run = &ui.run;
    let message = if stage == Stage::Disabled {
        spec.disabled.to_owned()
    } else {
        match run.phase {
            RunPhase::Ready => {
                if let Some(report) = &ui.preflight {
                    if !report.ok {
                        report.message()
                    } else {
                        spec.empty.to_owned()
                    }
                } else {
                    spec.empty.to_owned()
                }
            }
            RunPhase::Running => match run.active_step() {
                Some(step) => format!(
                    "Full-Lauf läuft: Schritt {} von {} ({}), {:.0} % im Schritt.",
                    step.index + 1,
                    run.steps.len().max(1),
                    step.name,
                    step.fraction * 100.0
                ),
                None => spec.running.to_owned(),
            },
            RunPhase::Success => format!(
                "Full-Lauf beendet: {} Schritte, Ziel {} geschrieben.",
                run.steps.len(),
                run.target
            ),
            RunPhase::Failed => run
                .error
                .clone()
                .unwrap_or_else(|| spec.error.to_owned()),
            RunPhase::Aborted => {
                "Full-Lauf abgebrochen. Prozessbaum und Lock sind frei; Wiederaufnehmen setzt am Arbeitsstand an."
                    .to_owned()
            }
        }
    };
    let running = run.phase == RunPhase::Running || stage == Stage::Running;
    let start_disabled = running || stage == Stage::Disabled || ui.handle.is_active();
    let start_label = match run.phase {
        RunPhase::Aborted => "Neu starten",
        RunPhase::Failed => "Erneut versuchen",
        _ => spec.primary,
    };
    let mut actions = row().key("actions").gap(theme::SPACE_3).flex_wrap();
    actions = actions.child(upscaler_button(
        start_label,
        "upscaler-start-button",
        start_disabled,
        compact,
        crate::app::upscaler_start_action,
    ));
    if running {
        actions = actions.child(upscaler_button(
            "Abbrechen",
            "upscaler-cancel-button",
            false,
            compact,
            crate::app::upscaler_cancel_action,
        ));
    }
    if matches!(run.phase, RunPhase::Aborted | RunPhase::Failed) {
        actions = actions.child(upscaler_button(
            "Wiederaufnehmen",
            "upscaler-resume-button",
            false,
            compact,
            crate::app::upscaler_resume_action,
        ));
    }

    if compact {
        return col()
            .key("screen")
            .w_full()
            .grow(1.0)
            .gap(theme::SPACE_2)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(13.0, 400.0))
                    .color(p.parchment)
                    .wrap(),
            )
            .child(upscaler_options(compact, state))
            .child(upscaler_progress(compact, state))
            .child(upscaler_log(compact, state))
            .child(actions);
    }

    let head = row()
        .key("screen-head")
        .w_full()
        .gap(theme::SPACE_3)
        .items_start()
        .flex_wrap()
        .child(title_block(i18n::t(state.language, "page.upscaler"), spec.subtitle, compact))
        .child(badge(stage));

    let state_card = theme::apply_card(
        col()
            .key("state-card")
            .w_full()
            .gap(theme::SPACE_1)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(if compact { 13.0 } else { 14.0 }, 400.0))
                    .color(p.parchment)
                    .wrap(),
            )
            .child(
                text(format!("Phase: {} · Ziel: {}", run.phase.id(), run.target))
                    .key("upscaler-phase")
                    .font(theme::body_style(12.0, 500.0))
                    .color(p.parchment_dim)
                    .wrap(),
            ),
    );

    col()
        .key("screen")
        .w_full()
        .grow(1.0)
        .gap(theme::SPACE_3)
        .child(head)
        .child(state_card)
        .child(upscaler_options(compact, state))
        .child(upscaler_progress(compact, state))
        .child(upscaler_log(compact, state))
        .child(actions)
}

fn format_video_bytes(bytes: u64) -> String {
    if bytes >= 1_000_000_000 {
        format!("{:.2} GB", bytes as f64 / 1_000_000_000.0)
    } else if bytes >= 1_000_000 {
        format!("{:.1} MB", bytes as f64 / 1_000_000.0)
    } else if bytes >= 1_000 {
        format!("{:.1} KB", bytes as f64 / 1_000.0)
    } else {
        format!("{bytes} B")
    }
}

fn video_progress_line(progress: &crate::app::VideoProgress) -> String {
    let pct = if progress.bytes_total == 0 {
        0.0
    } else {
        (progress.bytes_done as f64 / progress.bytes_total as f64 * 100.0).clamp(0.0, 100.0)
    };
    format!(
        "Datei {} von {}: {} · {:.0} % ({} von {} Bytes)",
        progress.index,
        progress.total,
        progress.file,
        pct,
        progress.bytes_done,
        progress.bytes_total
    )
}

fn extras_window(compact: bool, state: &State) -> El {
    let p = theme::palette();
    let ui = &state.extras;
    let mut items = Vec::new();
    for (i, entry) in ui.entries.iter().enumerate() {
        let name = entry.name.clone();
        let selected = ui.selected.contains(&entry.name);
        let dimensions = match (entry.width, entry.height) {
            (Some(w), Some(h)) => format!(" · {w}x{h}"),
            _ => String::new(),
        };
        let mut item = col()
            .key(format!("video-item-{i}"))
            .gap(1.0)
            .child(
                text(format!(
                    "{} · {} Bytes ({}){}",
                    entry.name,
                    entry.size,
                    format_video_bytes(entry.size),
                    dimensions
                ))
                .key(format!("video-row-{i}"))
                .font(theme::body_style(
                    12.0,
                    if selected { 600.0 } else { 400.0 },
                ))
                .color(if selected { p.brass } else { p.parchment_dim })
                .wrap(),
            )
            .child(
                text(if selected { "ausgewählt" } else { "nicht ausgewählt" })
                    .key(format!("video-selected-{i}"))
                    .font(theme::body_style(11.0, 400.0))
                    .color(if selected { p.tropic_light } else { p.muted }),
            );
        if let Some(status) = ui.statuses.get(&entry.name) {
            item = item.child(
                text(format!("Status: {status}"))
                    .key(format!("video-status-{i}"))
                    .font(theme::body_style(11.0, 600.0))
                    .color(p.tropic_light),
            );
        }
        item = item.on_press(move |s: &mut State| s.extras.toggle_selected(&name));
        items.push(item);
    }
    let any_ready = ui
        .statuses
        .values()
        .any(|status| status == "geladen" || status == "vorhanden");
    let mut card = col()
        .key("videos-card")
        .w_full()
        .gap(theme::SPACE_2)
        .child(
            text(format!("Videos ({})", ui.entries.len()))
                .key("video-list-title")
                .font(theme::body_style(13.0, 600.0))
                .color(p.parchment),
        );
    if let Some(progress) = &ui.progress {
        card = card.child(
            text(video_progress_line(progress))
                .key("video-progress")
                .font(theme::body_style(11.0, 500.0))
                .color(p.brass)
                .wrap(),
        );
    }
    if let Some(err) = &ui.list_error {
        card = card.child(
            text(err.clone())
                .key("videos-list-error")
                .font(theme::body_style(11.0, 400.0))
                .color(p.rum)
                .wrap(),
        );
    }
    let view = col()
        .key("video-scroll")
        .w_full()
        .h(if compact { 110.0 } else { 150.0 })
        .scroll(ScrollSpec::default())
        .gap(3.0)
        .children(items);
    card = card.child(view);
    if ui.entries.is_empty() || !any_ready {
        card = card.child(
            text("Hinweis: Ohne 4K-Videos läuft COMI in SD-Qualität.")
                .key("videos-sd-hint")
                .font(theme::body_style(11.0, 400.0))
                .color(p.parchment_dim)
                .wrap(),
        );
    }
    theme::apply_card(card)
}

fn extras_feedback(ui: &crate::app::ExtrasUi) -> Option<El> {
    let p = theme::palette();
    if let Some(report) = &ui.report {
        let downloaded = if report.downloaded.is_empty() {
            "keine".to_owned()
        } else {
            report.downloaded.join(", ")
        };
        let skipped = if report.skipped.is_empty() {
            "keine".to_owned()
        } else {
            report.skipped.join(", ")
        };
        return Some(theme::apply_card(
            col()
                .key("videos-report-card")
                .w_full()
                .gap(theme::SPACE_1)
                .child(
                    text(report.summary())
                        .key("videos-report")
                        .font(theme::body_style(12.0, 600.0))
                        .color(p.tropic_light)
                        .wrap(),
                )
                .child(
                    text(format!("geladen: {downloaded}"))
                        .key("videos-report-downloaded")
                        .font(theme::body_style(11.0, 400.0))
                        .color(p.parchment_dim)
                        .wrap(),
                )
                .child(
                    text(format!("übersprungen: {skipped}"))
                        .key("videos-report-skipped")
                        .font(theme::body_style(11.0, 400.0))
                        .color(p.parchment_dim)
                        .wrap(),
                ),
        ));
    }
    ui.error.as_ref().map(|err| {
        theme::apply_card(
            col()
                .key("videos-error-card")
                .w_full()
                .gap(theme::SPACE_1)
                .child(
                    text(err.clone())
                        .key("videos-error")
                        .font(theme::body_style(12.0, 500.0))
                        .color(p.rum)
                        .wrap(),
                ),
        )
    })
}

fn extras_music_card(compact: bool, state: &State) -> El {
    let p = theme::palette();
    let ui = &state.extras;
    let (covered, total, status) = match &ui.music {
        Some(music) => (
            music.covered,
            music.total,
            format!("Status: {}", music.status),
        ),
        None => (0, 125, "Status: noch kein Import".to_owned()),
    };
    let disabled = matches!(state.stage, Stage::Running | Stage::Disabled);
    let mut card = col()
        .key("music-card")
        .w_full()
        .gap(theme::SPACE_2)
        .child(
            row()
                .key("music-summary")
                .w_full()
                .gap(theme::SPACE_3)
                .items_center()
                .flex_wrap()
                .child(
                    text("Musik-Import (OST / CD-Musik)")
                        .key("music-title")
                        .font(theme::body_style(13.0, 600.0))
                        .color(p.parchment),
                )
                .child(
                    text(format!("{covered} von {total} Cues"))
                        .key("music-coverage")
                        .font(theme::body_style(12.0, 600.0))
                        .color(p.brass),
                )
                .child(
                    text(status)
                        .key("music-status")
                        .font(theme::body_style(11.0, 400.0))
                        .color(p.parchment_dim),
                ),
        );
    if compact {
        card = card
            .child(
                text_input(&ui.music_path, theme::body_style(12.0, 400.0))
                    .key("music-path-field")
                    .single_line()
                    .w_full()
                    .h(34.0)
                    .on_edit(|s: &mut State| &mut s.extras.music_path),
            )
            .child(
                row()
                    .key("music-actions")
                    .w_full()
                    .gap(theme::SPACE_2)
                    .child(extras_action_button(
                        "Musik-Import starten",
                        "music-import-button",
                        disabled,
                        compact,
                        crate::app::extras_music_action,
                    )),
            );
    } else {
        card = card.child(
            row()
                .key("music-actions")
                .w_full()
                .gap(theme::SPACE_2)
                .items_center()
                .child(
                    text_input(&ui.music_path, theme::body_style(12.0, 400.0))
                        .key("music-path-field")
                        .single_line()
                        .grow(1.0)
                        .h(34.0)
                        .on_edit(|s: &mut State| &mut s.extras.music_path),
                )
                .child(extras_action_button(
                    "Musik-Import starten",
                    "music-import-button",
                    disabled,
                    compact,
                    crate::app::extras_music_action,
                )),
        );
    }
    if let Some(report) = &ui.music_report {
        card = card.child(
            text(report.clone())
                .key("music-report")
                .font(theme::body_style(11.0, 500.0))
                .color(p.tropic_light)
                .wrap(),
        );
    }
    if let Some(err) = &ui.music_error {
        card = card.child(
            text(err.clone())
                .key("music-error")
                .font(theme::body_style(11.0, 500.0))
                .color(p.rum)
                .wrap(),
        );
    }
    theme::apply_card(card)
}

fn help_info_card(compact: bool) -> El {
    let p = theme::palette();
    let body_size = if compact { 12.0 } else { 13.0 };
    let section = |key: &str, title: &str, body: &str| {
        col()
            .key(key)
            .w_full()
            .gap(theme::SPACE_1)
            .child(
                text(title.to_owned())
                    .key(format!("{key}-title"))
                    .font(theme::body_style(body_size, 600.0))
                    .color(p.parchment),
            )
            .child(
                text(body.to_owned())
                    .key(format!("{key}-body"))
                    .font(theme::body_style(body_size, 400.0))
                    .color(p.parchment_dim)
                    .wrap(),
            )
    };
    let card = col()
        .key("help-info")
        .w_full()
        .gap(theme::SPACE_3)
        .child(
            text("Hilfe und Info")
                .key("help-info-title")
                .font(theme::body_style(13.0, 600.0))
                .color(p.brass),
        )
        .child(section(
            "help-modes",
            "Express, Full und BYOD",
            "Express installiert Engine und HD-Paket in einem Zug.\nFull-Lauf erzeugt eigene HD-Assets aus den Originaldaten.\nBYOD nutzt einen eigenen, vorhandenen HD-Ordner.",
        ))
        .child(section(
            "help-paths",
            "Speicherorte",
            "Saves: ScummVM-Speicherordner (Linux ~/.local/share/scummvm/saves; sonst savepath in scummvm.ini).\nLogs: Launcher-, Pipeline-, hd_state- und Engine-Log im Launcher-Logordner, lesbar auf der Logs-Seite.",
        ))
        .child(section(
            "help-legal",
            "Rechtliches",
            "Launcher- und Engine-Code stehen unter GPL v3.\nCOMI-Spieldaten und HD-Assets sind nicht lizenziert und werden nicht mitgeliefert.",
        ))
        .child(section(
            "help-contact",
            "Kontakt und Fehler",
            "Fehlerberichte und Issues: https://github.com/harrytyp/comiupscale/issues (auf der Logs-Seite vorausgefüllt öffnen).",
        ));
    theme::apply_card(card)
}

fn extras_action_button(
    label: &str,
    key: &str,
    disabled: bool,
    compact: bool,
    handler: fn(&mut State),
) -> El {
    let p = theme::palette();
    let s = theme::button_style();
    let label_text = text(label.to_owned())
        .font(theme::body_style(if compact { 14.0 } else { 15.0 }, 600.0))
        .color(if disabled { p.muted } else { s.text });
    let mut button = theme::apply_button(
        el()
            .key(key)
            .role("button")
            .label(label)
            .focusable(!disabled)
            .disabled(disabled)
            .size(if compact { 200.0 } else { 220.0 }, 44.0),
    )
    .child(label_text);
    if !disabled {
        button = button.on_press(handler);
    } else {
        button = button.fill(p.ocean).border(1.0, p.ocean_light);
    }
    button
}

fn extras(stage: Stage, compact: bool, state: &State) -> El {
    let p = theme::palette();
    let spec = &EXTRAS;
    let ui = &state.extras;
    let message = if let Some(err) = ui.error.as_deref() {
        err.to_owned()
    } else if let Some(report) = &ui.report {
        report.summary()
    } else if let Some(progress) = &ui.progress {
        if stage == Stage::Running {
            video_progress_line(progress)
        } else {
            spec.message(stage).to_owned()
        }
    } else if stage == Stage::Success && !ui.entries.is_empty() {
        format!(
            "Video-Liste geladen: {} Einträge. Ziel hd/videos, Auswahl optional; vorhandene Dateien werden übersprungen.",
            ui.entries.len()
        )
    } else {
        spec.message(stage).to_owned()
    };
    let busy = matches!(stage, Stage::Running | Stage::Disabled);
    let actions = row()
        .key("actions")
        .gap(theme::SPACE_3)
        .flex_wrap()
        .child(extras_action_button(
            "Videos laden",
            "extras-download-button",
            busy,
            compact,
            crate::app::extras_download_action,
        ))
        .child(extras_action_button(
            "Video-Liste holen",
            "extras-refresh-button",
            busy,
            compact,
            crate::app::extras_refresh_action,
        ));
    let feedback = extras_feedback(ui);

    if compact {
        let mut screen = col()
            .key("extras-scroll")
            .w_full()
            .grow(1.0)
            .min_h(0.0)
            .scroll(ScrollSpec::default())
            .gap(theme::SPACE_2)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(13.0, 400.0))
                    .color(p.parchment)
                    .wrap(),
            )
            .child(extras_window(compact, state))
            .child(extras_music_card(compact, state))
            .child(help_info_card(compact));
        if let Some(extra) = feedback {
            screen = screen.child(extra);
        }
        return extras_scroll_frame(screen.child(actions));
    }

    let head = row()
        .key("screen-head")
        .w_full()
        .gap(theme::SPACE_3)
        .items_start()
        .flex_wrap()
        .child(title_block(i18n::t(state.language, "page.extras"), spec.subtitle, compact))
        .child(badge(stage));

    let state_card = theme::apply_card(
        col()
            .key("state-card")
            .w_full()
            .gap(theme::SPACE_2)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(if compact { 13.0 } else { 14.0 }, 400.0))
                    .color(p.parchment)
                    .wrap(),
            )
            .child(
                text(format!(
                    "Videos: {} Einträge, Ziel hd/videos",
                    ui.entries.len()
                ))
                .key("extras-detail-videos")
                .font(theme::body_style(13.0, 400.0))
                .color(p.parchment_dim)
                .wrap(),
            )
            .child(
                text(if ui.selected.is_empty() {
                    "Auswahl: keine (alle Videos)".to_owned()
                } else {
                    format!("Auswahl: {} von {} Videos", ui.selected.len(), ui.entries.len())
                })
                .key("extras-detail-selection")
                .font(theme::body_style(13.0, 400.0))
                .color(p.parchment_dim)
                .wrap(),
            ),
    );

    let mut screen = col()
        .key("extras-scroll")
        .w_full()
        .grow(1.0)
        .min_h(0.0)
        .scroll(ScrollSpec::default())
        .gap(theme::SPACE_3)
        .child(head)
        .child(state_card)
        .child(extras_window(compact, state))
        .child(extras_music_card(compact, state))
        .child(help_info_card(compact));
    if let Some(extra) = feedback {
        screen = screen.child(extra);
    }
    extras_scroll_frame(screen.child(actions))
}

fn extras_scroll_frame(content: El) -> El {
    col()
        .key("screen")
        .w_full()
        .grow(1.0)
        .min_h(0.0)
        .child(content)
}

fn update_feedback(compact: bool, state: &State) -> El {
    let p = theme::palette();
    let (status, color) = if let Some(err) = &state.update.rollback_error {
        (
            state
                .update
                .rollback_message
                .clone()
                .unwrap_or_else(|| format!("Rollback fehlgeschlagen: {err}")),
            p.rum,
        )
    } else if let Some(message) = &state.update.rollback_message {
        (message.clone(), p.tropic_light)
    } else if let Some(err) = &state.update.error {
        (format!("Update-Prüfung fehlgeschlagen: {err}"), p.rum)
    } else if let Some(message) = &state.update.message {
        (message.clone(), p.tropic_light)
    } else {
        (UPDATE.message(state.stage).to_owned(), p.parchment)
    };
    let notes = state
        .update
        .notes_url
        .clone()
        .unwrap_or_else(|| "Keine Release-Notes-URL vorhanden.".to_owned());
    theme::apply_card(
        col()
            .key("update-result-card")
            .w_full()
            .gap(theme::SPACE_2)
            .child(
                text(status)
                    .key("update-status-line")
                    .font(theme::body_style(if compact { 12.0 } else { 13.0 }, 500.0))
                    .color(color)
                    .wrap(),
            )
            .child(action_button_with(
                &notes,
                "update-notes-link",
                false,
                compact,
                crate::app::update_notes_action,
            )),
    )
}

fn update(stage: Stage, compact: bool, state: &State) -> El {
    let p = theme::palette();
    let spec = &UPDATE;
    let message = spec.message(stage);
    let primary_disabled = matches!(stage, Stage::Running | Stage::Disabled);
    let primary_label = match stage {
        Stage::Error => "Erneut versuchen",
        Stage::Aborted => "Wiederaufnehmen",
        _ => spec.primary,
    };
    let rollback_disabled = matches!(stage, Stage::Running | Stage::Disabled);
    let rollback_label = if matches!(stage, Stage::Error | Stage::Aborted) {
        "Rollback erneut versuchen"
    } else {
        "Rollback starten"
    };
    let actions = row()
        .key("actions")
        .gap(theme::SPACE_3)
        .flex_wrap()
        .child(action_button_with(
            primary_label,
            "action-button",
            primary_disabled,
            compact,
            crate::app::update_check_action,
        ))
        .child(action_button_with(
            rollback_label,
            "rollback-button",
            rollback_disabled,
            compact,
            crate::app::update_rollback_action,
        ));
    if compact {
        return col()
            .key("screen")
            .w_full()
            .grow(1.0)
            .gap(theme::SPACE_2)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(13.0, 400.0))
                    .color(p.parchment)
                    .wrap(),
            )
            .child(update_feedback(compact, state))
            .child(rollback_window(stage, compact))
            .child(actions);
    }
    let head = row()
        .key("screen-head")
        .w_full()
        .gap(theme::SPACE_3)
        .items_start()
        .flex_wrap()
        .child(title_block(i18n::t(state.language, "page.update"), spec.subtitle, compact))
        .child(badge(stage));
    let state_card = theme::apply_card(
        col()
            .key("state-card")
            .w_full()
            .gap(theme::SPACE_2)
            .child(
                text(message)
                    .key("state-message")
                    .font(theme::body_style(if compact { 13.0 } else { 14.0 }, 400.0))
                    .color(p.parchment)
                    .wrap(),
            )
            .child(details(spec)),
    );
    col()
        .key("screen")
        .w_full()
        .grow(1.0)
        .gap(theme::SPACE_3)
        .child(head)
        .child(state_card)
        .child(update_feedback(compact, state))
        .child(rollback_window(stage, compact))
        .child(actions)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::services::catalog::CatalogAsset;

    fn asset(
        filename: &str,
        components: &[&str],
        usage: &str,
        optional: bool,
    ) -> CatalogAsset {
        CatalogAsset {
            filename: filename.to_owned(),
            url: format!("https://example.invalid/{filename}"),
            size: 123,
            sha256: "0".repeat(64),
            components: components.iter().map(|c| (*c).to_owned()).collect(),
            usage: usage.to_owned(),
            optional,
        }
    }

    #[test]
    fn asset_line_shows_components_usage_and_optional_marker() {
        let optional = asset("hd_assets_part2.zip", &["backgrounds", "objects"], "optional", true);
        assert_eq!(
            asset_line(&optional),
            "hd_assets_part2.zip · backgrounds/objects · optional · optional"
        );
        let required = asset("hd_patch_v1.0.9.zip", &[], "recipe", false);
        assert_eq!(asset_line(&required), "hd_patch_v1.0.9.zip ·  · recipe");
        assert!(!asset_line(&required).contains("· optional"));
    }

    #[test]
    fn versions_window_lists_assets_of_first_version() {
        let mut state = crate::app::State::demo(crate::app::Page::Versions, crate::app::Stage::Empty);
        state.hd_versions.catalog.versions.truncate(1);
        state.hd_versions.catalog.versions[0].assets = vec![
            asset("hd_assets_part2.zip", &["costumes"], "optional", true),
            asset("hd_patch_v1.0.9.zip", &["backgrounds", "objects"], "recipe", false),
        ];
        let text = rune::text::TextSystem::for_window(
            crate::theme::FONT_BYTES,
            crate::theme::FONT_FAMILIES,
        );
        let mut rt: rune::Runtime<crate::app::State> = rune::Runtime::with_text(
            state,
            crate::app::view,
            (640.0, 400.0),
            rune::Env::new(true, 1.0),
            text,
        );
        rt.frame(0.0);
        let els = rt.elements();
        let keys: Vec<&str> = els.iter().filter_map(|e| e.key.as_deref()).collect();
        for key in ["version-row-0", "version-meta-0", "version-assets-0", "version-asset-0-0", "version-asset-0-1"] {
            assert!(keys.contains(&key), "missing key {key}");
        }
        let asset0 = els
            .iter()
            .find(|e| e.key.as_deref() == Some("version-asset-0-0"))
            .and_then(|e| e.text.as_deref())
            .unwrap_or("");
        assert!(asset0.contains("hd_assets_part2.zip"), "{asset0}");
        assert!(asset0.contains("costumes"), "{asset0}");
        assert!(asset0.contains("optional"), "{asset0}");
    }
}
