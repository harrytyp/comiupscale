mod services {
    pub use comi_hd_launcher::services::*;
}

mod platform {
    pub use comi_hd_launcher::platform::*;
}

#[path = "../src/theme.rs"]
mod theme;

#[path = "../src/screens.rs"]
mod screens;

#[path = "../src/app.rs"]
mod app;

const HELP_KEYS: [&str; 4] = ["help-info", "help-modes", "help-paths", "help-legal"];

fn help_elements(size: (f32, f32)) -> Vec<rune::ElementInfo> {
    let state = app::State::demo(app::Page::Extras, app::Stage::Success);
    let text = rune::text::TextSystem::for_window(theme::FONT_BYTES, theme::FONT_FAMILIES);
    let mut rt: rune::Runtime<app::State> = rune::Runtime::with_text(
        state,
        app::view,
        size,
        rune::Env::new(true, 1.0),
        text,
    );
    rt.frame(0.0);
    rt.elements().to_vec()
}

fn assert_help_keys(elements: &[rune::ElementInfo]) {
    for key in HELP_KEYS {
        assert!(
            elements.iter().any(|el| el.key.as_deref() == Some(key)),
            "missing help key {key}"
        );
    }
}

fn help_card_text(elements: &[rune::ElementInfo]) -> String {
    let card = elements
        .iter()
        .find(|el| el.key.as_deref() == Some("help-info"))
        .expect("help-info missing");
    let prefix = format!("{}/", card.path);
    elements
        .iter()
        .filter(|el| {
            el.path == card.path
                || el.path.starts_with(&prefix)
                || el
                    .key
                    .as_deref()
                    .is_some_and(|key| key.starts_with("help-"))
        })
        .filter_map(|el| el.text.as_deref())
        .collect::<Vec<_>>()
        .join("\n")
}

#[test]
fn all_help_keys_present() {
    let elements = help_elements((1280.0, 800.0));
    assert_help_keys(&elements);
}

#[test]
fn help_texts_explain_modes_paths_and_legal() {
    let elements = help_elements((1280.0, 800.0));
    let text = help_card_text(&elements);
    for needle in [
        "Express",
        "Full",
        "BYOD",
        "Saves",
        "Logs",
        "GPL v3",
        "nicht lizenziert",
    ] {
        assert!(text.contains(needle), "help text missing {needle:?}: {text}");
    }
}

#[test]
fn card_renders_in_compact_and_desktop() {
    for (label, size) in [
        ("compact", (390.0, 844.0)),
        ("desktop", (640.0, 400.0)),
    ] {
        let elements = help_elements(size);
        for key in HELP_KEYS {
            assert!(
                elements.iter().any(|el| el.key.as_deref() == Some(key)),
                "{key} missing at {label} {size:?}"
            );
        }
    }
}
