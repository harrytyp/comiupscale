#![forbid(unsafe_code)]

use std::error::Error;
use std::fmt::Write as _;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command as ProcessCommand;

use rune::render::{Gpu, OFFSCREEN_FORMAT, Offscreen, Renderer, write_png};
use rune::{Env, Runtime};

mod app;
mod platform;
mod screens;
mod services;
use comi_hd_launcher::theme;

const DEFAULT_SIZE: (u32, u32) = (640, 400);
const WINDOW_TITLE: &str = "COMI HD Launcher";

#[derive(Clone, Debug, PartialEq, Eq)]
enum Command {
    Gui,
    Selftest,
    Headless {
        page: app::Page,
        stage: app::Stage,
        size: (u32, u32),
        out: PathBuf,
    },
    DumpTree {
        page: app::Page,
        stage: app::Stage,
        size: (u32, u32),
        out: Option<PathBuf>,
    },
    Help,
}

fn app_spec() -> rune::AppSpec<app::State> {
    let mut spec = rune::AppSpec::new(WINDOW_TITLE, (640.0, 400.0), app::State::default, app::view);
    spec.fonts = theme::FONT_BYTES;
    spec.families = theme::FONT_FAMILIES;
    spec.poll = Some(app::poll);
    spec
}

fn runtime(state: app::State, size: (f32, f32)) -> Runtime<app::State> {
    let text = rune::text::TextSystem::for_window(theme::FONT_BYTES, theme::FONT_FAMILIES);
    Runtime::with_text(state, app::view, size, Env::new(true, 1.0), text)
}

fn parse_size(value: &str) -> Result<(u32, u32), String> {
    let (w, h) = value
        .split_once('x')
        .or_else(|| value.split_once('X'))
        .ok_or_else(|| format!("invalid size {value:?}; expected WxH, for example 640x400"))?;
    let width = w
        .parse::<u32>()
        .map_err(|_| format!("invalid width in size {value:?}"))?;
    let height = h
        .parse::<u32>()
        .map_err(|_| format!("invalid height in size {value:?}"))?;
    if width == 0 || height == 0 || width > 16384 || height > 16384 {
        return Err(format!(
            "size {value:?} out of range; width and height must be 1..=16384"
        ));
    }
    Ok((width, height))
}

fn parse_args<I>(args: I) -> Result<Command, String>
where
    I: IntoIterator<Item = String>,
{
    let args: Vec<String> = args.into_iter().collect();
    if args.iter().any(|a| a == "--help" || a == "-h") {
        return Ok(Command::Help);
    }
    if args.iter().any(|a| a == "--selftest") {
        if args.len() != 1 {
            return Err("--selftest does not take additional arguments".to_owned());
        }
        return Ok(Command::Selftest);
    }

    let mut headless = false;
    let mut dump_tree = false;
    let mut page: Option<String> = None;
    let mut state: Option<String> = None;
    let mut size: Option<(u32, u32)> = None;
    let mut out: Option<PathBuf> = None;
    let mut i = 0;
    while i < args.len() {
        let arg = &args[i];
        match arg.as_str() {
            "--headless" => headless = true,
            "--dump-tree" => dump_tree = true,
            "--page" => {
                i += 1;
                let value = args
                    .get(i)
                    .ok_or_else(|| "--page requires a value".to_owned())?;
                page = Some(value.clone());
            }
            "--state" => {
                i += 1;
                let value = args
                    .get(i)
                    .ok_or_else(|| "--state requires a value".to_owned())?;
                state = Some(value.clone());
            }
            "--size" => {
                i += 1;
                let value = args
                    .get(i)
                    .ok_or_else(|| "--size requires a value".to_owned())?;
                size = Some(parse_size(value)?);
            }
            "--out" => {
                i += 1;
                let value = args
                    .get(i)
                    .ok_or_else(|| "--out requires a value".to_owned())?;
                out = Some(PathBuf::from(value));
            }
            other => return Err(format!("unknown argument {other:?}")),
        }
        i += 1;
    }

    if headless && dump_tree {
        return Err("--headless and --dump-tree cannot be combined".to_owned());
    }
    if !headless && !dump_tree {
        if page.is_some() || state.is_some() || size.is_some() || out.is_some() {
            return Err("without --headless or --dump-tree no page/state/size/out option is accepted"
                .to_owned());
        }
        return Ok(Command::Gui);
    }

    let page = app::Page::parse(page.as_deref().unwrap_or("home"))?;
    let stage = app::Stage::parse(state.as_deref().unwrap_or("empty"))?;
    let size = size.unwrap_or(DEFAULT_SIZE);

    if headless {
        let out = out.ok_or_else(|| "--headless requires --out <png>".to_owned())?;
        return Ok(Command::Headless { page, stage, size, out });
    }

    Ok(Command::DumpTree { page, stage, size, out })
}

fn usage() -> &'static str {
    "Usage:\n  comi-hd-launcher\n  comi-hd-launcher --selftest\n  comi-hd-launcher --headless --page <home|setup|packs|upscaler|extras|settings|update|logs|versions|engine|build> [--state <empty|running|error|success|disabled|aborted>] [--size WxH] --out <png>\n  comi-hd-launcher --dump-tree [--page <id>] [--state <id>] [--size WxH] [--out <file>]"
}

fn selftest() -> Result<(), String> {
    let _ = parse_args(["--selftest".to_owned()])?;
    let mut rt = runtime(
        app::State::demo(app::Page::Home, app::Stage::Empty),
        (DEFAULT_SIZE.0 as f32, DEFAULT_SIZE.1 as f32),
    );
    rt.frame(0.0);
    let elements = rt.elements();
    if elements.is_empty() {
        return Err("selftest failed: element tree is empty".to_owned());
    }
    let has = |key: &str| elements.iter().any(|e| e.key.as_deref() == Some(key));
    for key in ["nav-home", "nav-setup", "nav-settings", "play-button"] {
        if !has(key) {
            return Err(format!("selftest failed: {key} missing from element tree"));
        }
    }
    let clean = services::report::redact_text(
        "alice /home/alice",
        &services::report::Redaction::new("Alice", "/home/Alice"),
    );
    if clean.to_ascii_lowercase().contains("alice") {
        return Err("selftest failed: report redaction leaked username".to_owned());
    }
    println!(
        "selftest ok: page={} elements={}",
        app::Page::Home.id(),
        elements.len()
    );
    Ok(())
}

fn ensure_vulkan_driver() {
    if std::env::var_os("VK_ICD_FILENAMES").is_some()
        || std::env::var_os("VK_DRIVER_FILES").is_some()
    {
        return;
    }
    let has_icd_dir = ["/etc/vulkan/icd.d", "/usr/share/vulkan/icd.d"]
        .iter()
        .any(|dir| {
            Path::new(dir)
                .read_dir()
                .map(|mut entries| entries.next().is_some())
                .unwrap_or(false)
        });
    if has_icd_dir {
        return;
    }
    let candidates = [
        "/usr/lib/chromium/vk_swiftshader_icd.json",
        "/usr/lib/x86_64-linux-gnu/vulkan/icd.d/lvp_icd.x86_64.json",
    ];
    let Some(icd) = candidates.iter().find(|path| Path::new(path).is_file()) else {
        return;
    };
    let Ok(exe) = std::env::current_exe() else {
        return;
    };
    let args: Vec<String> = std::env::args().skip(1).collect();
    match ProcessCommand::new(exe)
        .args(args)
        .env("VK_ICD_FILENAMES", icd)
        .status()
    {
        Ok(status) => std::process::exit(status.code().unwrap_or(1)),
        Err(_) => {}
    }
}

fn render_headless(
    page: app::Page,
    stage: app::Stage,
    size: (u32, u32),
    out: &Path,
) -> Result<(), String> {
    ensure_vulkan_driver();
    let gpu = Gpu::headless();
    let mut renderer = Renderer::new(&gpu.device, OFFSCREEN_FORMAT);
    let target = Offscreen::new(&gpu.device, size.0, size.1);
    let mut rt = runtime(
        app::State::demo(page, stage),
        (size.0 as f32, size.1 as f32),
    );
    rt.frame(0.0);
    renderer.render_runtime_to_offscreen(&gpu.device, &gpu.queue, &target, &mut rt);
    let rgba = target.read(&gpu.device);
    write_png(out, size.0, size.1, &rgba)
        .map_err(|e| format!("failed to write {}: {e}", out.display()))?;
    println!(
        "headless ok: page={} state={} size={}x{} out={}",
        page.id(),
        stage.id(),
        size.0,
        size.1,
        out.display()
    );
    Ok(())
}

fn escape_tree_text(value: &str) -> String {
    value
        .replace('\\', "\\\\")
        .replace('\n', "\\n")
        .replace('\r', "\\r")
        .replace('"', "\\\"")
}

fn dump_tree(
    page: app::Page,
    stage: app::Stage,
    size: (u32, u32),
    out: Option<&Path>,
) -> Result<(), String> {
    let mut rt = runtime(
        app::State::demo(page, stage),
        (size.0 as f32, size.1 as f32),
    );
    rt.frame(0.0);
    let elements = rt.elements();
    if elements.is_empty() {
        return Err("element tree is empty".to_owned());
    }

    let mut output = String::new();
    writeln!(
        output,
        "page {} state {} {}x{} elements={}",
        page.id(),
        stage.id(),
        size.0,
        size.1,
        elements.len()
    )
    .expect("write to String");
    for (index, element) in elements.iter().enumerate() {
        write!(
            output,
            "{index}\trole={}\tpath={}\trect=[{:.1},{:.1},{:.1},{:.1}]",
            element.role,
            element.path,
            element.rect[0],
            element.rect[1],
            element.rect[2],
            element.rect[3]
        )
        .expect("write to String");
        if element.disabled {
            write!(output, "\tdisabled").expect("write to String");
        }
        if let Some(key) = &element.key {
            write!(output, "\tkey={key}").expect("write to String");
        }
        if let Some(label) = &element.label {
            write!(output, "\tlabel=\"{}\"", escape_tree_text(label)).expect("write to String");
        }
        if let Some(text) = &element.text {
            write!(output, "\ttext=\"{}\"", escape_tree_text(text)).expect("write to String");
        }
        writeln!(output).expect("write to String");
    }

    if let Some(path) = out {
        if let Some(parent) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
            fs::create_dir_all(parent)
                .map_err(|e| format!("failed to create {}: {e}", parent.display()))?;
        }
        fs::write(path, output)
            .map_err(|e| format!("failed to write {}: {e}", path.display()))?;
        println!(
            "tree ok: page={} state={} elements={} out={}",
            page.id(),
            stage.id(),
            elements.len(),
            path.display()
        );
    } else {
        print!("{output}");
    }
    Ok(())
}

fn run(command: Command) -> Result<(), Box<dyn Error>> {
    match command {
        Command::Gui => {
            app_spec()
                .with_state(app::State::default())
                .on_window_geometry(app::on_window_geometry)
                .run();
            Ok(())
        }
        Command::Selftest => selftest().map_err(Into::into),
        Command::Headless { page, stage, size, out } => {
            render_headless(page, stage, size, &out).map_err(Into::into)
        }
        Command::DumpTree { page, stage, size, out } => {
            dump_tree(page, stage, size, out.as_deref()).map_err(Into::into)
        }
        Command::Help => {
            println!("{}", usage());
            Ok(())
        }
    }
}

fn main() {
    let command = match parse_args(std::env::args().skip(1)) {
        Ok(command) => command,
        Err(message) => {
            eprintln!("error: {message}\n\n{}", usage());
            std::process::exit(2);
        }
    };
    if let Err(error) = run(command) {
        eprintln!("error: {error}");
        std::process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn args(values: &[&str]) -> Vec<String> {
        values.iter().map(|v| (*v).to_owned()).collect()
    }

    #[test]
    fn parses_gui_default_and_selftest() {
        assert_eq!(parse_args(Vec::<String>::new()).unwrap(), Command::Gui);
        assert_eq!(parse_args(args(&["--selftest"])).unwrap(), Command::Selftest);
        assert!(parse_args(args(&["--selftest", "--headless"])).is_err());
    }

    #[test]
    fn parses_headless_with_required_options() {
        assert_eq!(
            parse_args(args(&[
                "--headless",
                "--page",
                "home",
                "--size",
                "640x400",
                "--out",
                "out.png"
            ]))
            .unwrap(),
            Command::Headless {
                page: app::Page::Home,
                stage: app::Stage::Empty,
                size: (640, 400),
                out: PathBuf::from("out.png"),
            }
        );
        assert_eq!(
            parse_args(args(&[
                "--headless",
                "--page",
                "setup",
                "--state",
                "error",
                "--out",
                "x.png"
            ]))
            .unwrap(),
            Command::Headless {
                page: app::Page::Setup,
                stage: app::Stage::Error,
                size: DEFAULT_SIZE,
                out: PathBuf::from("x.png"),
            }
        );
    }

    #[test]
    fn rejects_bad_headless_and_size_arguments() {
        assert!(parse_args(args(&["--headless", "--page", "home", "--size", "640x400"])).is_err());
        assert!(parse_args(args(&["--headless", "--page", "other", "--out", "x.png"])).is_err());
        assert!(parse_args(args(&["--headless", "--page", "home", "--state", "bogus", "--out", "x.png"])).is_err());
        assert!(parse_args(args(&["--headless", "--page", "home", "--size", "0x10", "--out", "x.png"])).is_err());
        assert!(parse_args(args(&["--headless", "--page", "home", "--size", "wide", "--out", "x.png"])).is_err());
        assert!(parse_args(args(&["--bogus"])).is_err());
    }

    #[test]
    fn parses_dump_tree_defaults_and_custom_values() {
        assert_eq!(
            parse_args(args(&["--dump-tree"])).unwrap(),
            Command::DumpTree {
                page: app::Page::Home,
                stage: app::Stage::Empty,
                size: DEFAULT_SIZE,
                out: None,
            }
        );
        assert_eq!(
            parse_args(args(&["--dump-tree", "--page", "settings", "--state", "success", "--size", "320x200", "--out", "tree.txt"])).unwrap(),
            Command::DumpTree {
                page: app::Page::Settings,
                stage: app::Stage::Success,
                size: (320, 200),
                out: Some(PathBuf::from("tree.txt")),
            }
        );
    }

    #[test]
    fn view_builds_non_empty_element_tree() {
        let mut rt = runtime(app::State::demo(app::Page::Home, app::Stage::Success), (640.0, 400.0));
        rt.frame(0.0);
        let elements = rt.elements();
        assert!(!elements.is_empty());
        assert!(elements.iter().any(|e| e.key.as_deref() == Some("play-button")));
        assert!(elements.iter().any(|e| e.text.as_deref() == Some(WINDOW_TITLE)));
    }

    fn check_page(page: app::Page, stage: app::Stage, size: (u32, u32)) {
        let (w, h) = (size.0 as f32, size.1 as f32);
        let mut rt = runtime(app::State::demo(page, stage), (w, h));
        rt.frame(0.0);
        let els = rt.elements();
        let tag = format!("{} {} {}x{}", page.id(), stage.id(), size.0, size.1);
        for p in app::Page::ALL {
            if matches!(p, app::Page::Logs | app::Page::Versions | app::Page::Engine | app::Page::Build) && page != p {
                continue;
            }
            assert!(
                els.iter().any(|e| e.key.as_deref() == Some(p.nav_key())),
                "{tag}: nav key {} missing",
                p.nav_key()
            );
        }
        if page == app::Page::Home {
            assert!(
                els.iter().any(|e| e.key.as_deref() == Some("play-button")),
                "{tag}: play-button missing"
            );
        }
        for e in &els {
            if e.path.contains("log-scroll")
                || e.path.contains("version-scroll")
                || e.path.contains("engine-scroll")
                || e.path.contains("rollback-scroll")
                || e.path.contains("video-scroll")
                || e.path.contains("upscaler-options-scroll")
                || e.path.contains("upscaler-steps-scroll")
                || e.path.contains("upscaler-log-scroll")
                || e.path.contains("extras-scroll")
            {
                continue;
            }
            assert!(!e.text_cut, "{tag}: text cut at {}: {:?}", e.path, e.text);
            let [x, y, ew, eh] = e.rect;
            assert!(
                x >= -1.0 && y >= -1.0 && x + ew <= w + 1.0 && y + eh <= h + 1.0,
                "{tag}: {} outside window rect={:?}",
                e.path,
                e.rect
            );
            if e.role == "text" {
                assert!(
                    e.visible[2] > 0.0 && e.visible[3] > 0.0,
                    "{tag}: text invisible at {}: {:?}",
                    e.path,
                    e.text
                );
            }
        }
        for i in 0..els.len() {
            for j in i + 1..els.len() {
                if els[i].parent.is_none() || els[i].parent != els[j].parent {
                    continue;
                }
                let a = els[i].rect;
                let b = els[j].rect;
                if a[2] <= 0.5 || a[3] <= 0.5 || b[2] <= 0.5 || b[3] <= 0.5 {
                    continue;
                }
                let ox = (a[0] + a[2]).min(b[0] + b[2]) - a[0].max(b[0]);
                let oy = (a[1] + a[3]).min(b[1] + b[3]) - a[1].max(b[1]);
                assert!(
                    ox <= 0.5 || oy <= 0.5,
                    "{tag}: siblings overlap: {} {:?} vs {} {:?}",
                    els[i].path,
                    a,
                    els[j].path,
                    b
                );
            }
        }
    }

    #[test]
    fn every_screen_state_and_size_fits_without_overlap() {
        for page in app::Page::ALL {
            for stage in app::Stage::ALL {
                for size in [(1280, 800), (390, 844)] {
                    check_page(page, stage, size);
                }
            }
        }
    }

    fn write_test_png(path: &Path, width: u32, height: u32) {
        if let Some(parent) = path.parent() {
            fs::create_dir_all(parent).unwrap();
        }
        let mut out = Vec::new();
        out.extend_from_slice(&[0x89, b'P', b'N', b'G', 0x0d, 0x0a, 0x1a, 0x0a]);
        out.extend_from_slice(&13u32.to_be_bytes());
        out.extend_from_slice(b"IHDR");
        out.extend_from_slice(&width.to_be_bytes());
        out.extend_from_slice(&height.to_be_bytes());
        out.extend_from_slice(&[8, 6, 0, 0, 0]);
        out.extend_from_slice(&[0, 0, 0, 0]);
        fs::write(path, out).unwrap();
    }

    #[test]
    fn setup_byod_card_shows_status_and_named_error() {
        let root = std::env::temp_dir().join(format!(
            "comi-hd-launcher-byod-ui-{}",
            std::process::id()
        ));
        let _ = fs::remove_dir_all(&root);
        let good = root.join("own_hd");
        write_test_png(&good.join("backgrounds/0001_start.png"), 1280, 960);
        write_test_png(&good.join("objects/obj_1.png"), 256, 192);

        let mut state = app::State::demo(app::Page::Setup, app::Stage::Empty);
        let mut rt = runtime(state.clone(), (1280.0, 800.0));
        rt.frame(0.0);
        assert!(
            !rt.elements()
                .iter()
                .any(|e| e.key.as_deref() == Some("byod-card")),
            "BYOD card must stay hidden without a BYOD folder"
        );

        state.byod.folder = rune::TextEdit::new(good.to_string_lossy().as_ref());
        let mut rt = runtime(state.clone(), (1280.0, 800.0));
        rt.frame(0.0);
        let els = rt.elements();
        for key in [
            "byod-card",
            "byod-title",
            "byod-path-field",
            "byod-check-button",
            "byod-status",
        ] {
            assert!(
                els.iter().any(|e| e.key.as_deref() == Some(key)),
                "setup BYOD tree missing {key}"
            );
        }

        app::byod_check_action(&mut state);
        assert_eq!(state.stage, app::Stage::Success);
        assert!(state.byod.error.is_none());
        let report = state.byod.report.clone().expect("BYOD report");
        assert_eq!(report.rooms, 1);
        assert_eq!(report.objects, 1);
        assert!(good.join("hd.json").is_file());
        let mut rt = runtime(state.clone(), (1280.0, 800.0));
        rt.frame(0.0);
        let els = rt.elements();
        assert!(els.iter().any(|e| {
            e.key.as_deref() == Some("byod-status")
                && e.text.as_deref().unwrap_or("").contains("1 Räume")
        }));

        let bad = root.join("missing_objects");
        write_test_png(&bad.join("backgrounds/0001_start.png"), 1280, 960);
        state.byod.folder = rune::TextEdit::new(bad.to_string_lossy().as_ref());
        app::byod_check_action(&mut state);
        assert_eq!(state.stage, app::Stage::Error);
        assert!(state.byod.report.is_none());
        let err = state.byod.error.clone().expect("BYOD error");
        assert!(err.contains("objects"), "{err}");
        assert!(!bad.join("hd.json").exists());
        let mut rt = runtime(state, (1280.0, 800.0));
        rt.frame(0.0);
        let els = rt.elements();
        assert!(els.iter().any(|e| {
            e.key.as_deref() == Some("byod-error")
                && e.text.as_deref().unwrap_or("").contains("objects")
        }));

        let _ = fs::remove_dir_all(&root);
    }
}
