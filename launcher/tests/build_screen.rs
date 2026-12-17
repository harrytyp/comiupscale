use std::path::{Path, PathBuf};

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

fn elements(state: app::State, size: (f32, f32)) -> Vec<rune::ElementInfo> {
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

fn has_key(elements: &[rune::ElementInfo], key: &str) -> bool {
    elements.iter().any(|el| el.key.as_deref() == Some(key))
}

// Expected numbers: parse("build") -> Page::Build, 11 pages, desktop true and Android false.
#[test]
fn parse_build_page_is_desktop_only() {
    let page = app::Page::parse("build").expect("build page parses");
    assert_eq!(page, app::Page::Build);
    assert_eq!(page.id(), "build");
    assert_eq!(page.title_key(), "page.build");
    assert_eq!(page.nav_key(), "nav-build");
    assert_eq!(page.nav_translation_key(), "nav.build");
    assert_eq!(app::Page::ALL.len(), 11);
    assert!(app::Page::ALL.contains(&app::Page::Build));

    use services::platform_caps::Platform;
    assert!(page.available_on(Platform::Desktop));
    assert!(!page.available_on(Platform::Android));

    let err = app::Page::parse("bogus").expect_err("unknown page rejected");
    assert!(err.contains("build"), "error must list build: {err}");
}

// Expected numbers: 6 required keys in the tree at desktop and compact size.
#[test]
fn build_tree_contains_required_keys() {
    let required = [
        "build-source-local",
        "build-source-remote",
        "build-preflight-button",
        "build-start-button",
        "build-cancel-button",
        "build-status",
    ];
    for (label, size) in [("compact", (390.0, 844.0)), ("desktop", (1280.0, 800.0))] {
        let state = app::State::demo(app::Page::Build, app::Stage::Empty);
        let els = elements(state, size);
        for key in required {
            assert!(has_key(&els, key), "build tree missing {key} at {label} {size:?}");
        }
    }
}

// Expected numbers: empty local source -> 1 error text in state, 0 panic, error node rendered.
#[test]
fn empty_local_source_sets_error_text_in_state() {
    let mut state = app::State::demo(app::Page::Build, app::Stage::Empty);
    state.build.local_source = rune::TextEdit::new("   ");
    state.build.remote_ref = rune::TextEdit::new("");

    app::build_preflight_action(&mut state);

    assert_eq!(state.stage, app::Stage::Error);
    let err = state.build.error.clone().expect("error text in BuildUi");
    assert!(err.contains("Build-Quelle"), "unexpected error text: {err}");
    assert!(state.build.preflight.is_none());
    let status = state.build.status.as_deref().expect("status line in BuildUi");
    assert!(status.contains("vorflug") || status.contains("Vorflug"), "{status}");

    let els = elements(state, (1280.0, 800.0));
    assert!(has_key(&els, "build-error"));
    assert!(els.iter().any(|el| {
        el.key.as_deref() == Some("build-error")
            && el.text.as_deref().unwrap_or("").contains("Build-Quelle")
    }));
    assert!(has_key(&els, "build-status"));
}

// Expected numbers: building paths stay under install_dir, never in the system temp dir.
#[test]
fn work_log_and_lock_paths_are_under_install_dir() {
    let state = app::State::demo(app::Page::Build, app::Stage::Empty);
    let ui = &state.build;
    assert_eq!(ui.install_dir, PathBuf::from("."));
    for path in [&ui.work_dir, &ui.log_path, &ui.lock_path] {
        assert!(
            path.starts_with(&ui.install_dir),
            "path {} is not under install_dir {}",
            path.display(),
            ui.install_dir.display()
        );
        assert!(
            !path.starts_with(std::env::temp_dir()),
            "path {} must not use system temp dir",
            path.display()
        );
    }
    assert_ne!(Path::new(&ui.log_path), Path::new(&ui.lock_path));
}
