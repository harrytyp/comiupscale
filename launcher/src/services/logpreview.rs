//! Logdateien redigiert und gedeckelt als Anzeige-Eintraege liefern.
//!
//! Anders als der ZIP-Report entsteht hier kein Archiv und keine Systeminfo;
//! die Ansicht bekommt nur die vier Logquellen mit ihrem Zustand.

use super::report::{read_text_log, redact_text, truncate_tail, LogSource, Redaction};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum LogState {
    Present,
    Missing,
    Skipped,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct LogView {
    pub name: String,
    pub entry: String,
    pub content: String,
    pub truncated: bool,
    pub original_len: usize,
    pub state: LogState,
}

/// Liest alle uebergebenen Quellen, redigiert den Text und deckelt ihn auf
/// `max_bytes`. Fehlende oder binaere Quellen erscheinen mit ihrem Zustand.
pub fn preview_logs(
    sources: &[LogSource],
    redaction: &Redaction,
    max_bytes: usize,
) -> Vec<LogView> {
    let mut views = Vec::with_capacity(sources.len());
    for source in sources {
        match read_text_log(&source.path) {
            Ok(raw) => {
                let original_len = raw.len();
                let redacted = redact_text(&raw, redaction);
                let truncated = redacted.len() > max_bytes;
                let content = truncate_tail(&redacted, max_bytes);
                views.push(LogView {
                    name: source.name.to_owned(),
                    entry: source.entry.to_owned(),
                    content,
                    truncated,
                    original_len,
                    state: LogState::Present,
                });
            }
            Err(true) => views.push(LogView {
                name: source.name.to_owned(),
                entry: source.entry.to_owned(),
                content: String::new(),
                truncated: false,
                original_len: 0,
                state: LogState::Skipped,
            }),
            Err(false) => views.push(LogView {
                name: source.name.to_owned(),
                entry: source.entry.to_owned(),
                content: String::new(),
                truncated: false,
                original_len: 0,
                state: LogState::Missing,
            }),
        }
    }
    views
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct LogHit {
    pub view: usize,
    pub line: usize,
    pub text: String,
}

/// Sucht ohne Gross-/Kleinschreibung in redigierten `LogView`-Inhalten.
/// `line` ist 1-basiert und `text` die vollstaendige Zeile ohne Zeilenende.
/// Nicht-`Present`-Ansichten, leere Abfragen und `max_hits == 0` liefern keine Treffer.
pub fn search_logs(views: &[LogView], query: &str, max_hits: usize) -> Vec<LogHit> {
    let needle = query.trim().to_lowercase();
    let mut hits = Vec::new();
    if needle.is_empty() || max_hits == 0 {
        return hits;
    }
    for (view_idx, view) in views.iter().enumerate() {
        if view.state != LogState::Present {
            continue;
        }
        for (line_idx, line) in view.content.split('\n').enumerate() {
            let text = line.strip_suffix('\r').unwrap_or(line);
            if text.to_lowercase().contains(&needle) {
                hits.push(LogHit {
                    view: view_idx,
                    line: line_idx + 1,
                    text: text.to_owned(),
                });
                if hits.len() >= max_hits {
                    return hits;
                }
            }
        }
    }
    hits
}
