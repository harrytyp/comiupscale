#![forbid(unsafe_code)]

use std::error::Error;
use std::fmt::Write as _;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command as ProcessCommand;

use rune::render::{Gpu, OFFSCREEN_FORMAT, Offscreen, Renderer, write_png};
use rune::{AppSpec, Cx, El, Env, Runtime, col, el, text};

mod theme;

const DEFAULT_SIZE: (u32, u32) = (640, 400);
const WINDOW_TITLE: &str = "COMI HD Launcher";

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Page {
    Home,
}

impl Page {
    fn parse(value: &str) -> Result<Self, String> {
        match value {
            "home" => Ok(Self::Home),
            other => Err(format!("unknown page {other:?}; supported pages: home")),
        }
    }

    fn id(self) -> &'static str {
        match self {
            Self::Home => "home",
        }
    }

    fn title(self) -> &'static str {
        match self {
            Self::Home => "Overview",
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
enum Command {
    Gui,
    Selftest,
    Headless {
        page: Page,
        size: (u32, u32),
        out: PathBuf,
    },
    DumpTree {
        page: Page,
        size: (u32, u32),
        out: Option<PathBuf>,
    },
    Help,
}

#[derive(Default)]
struct State {
    page: Page,
}

impl Default for Page {
    fn default() -> Self {
        Self::Home
    }
}

fn app_spec() -> AppSpec<State> {
    let mut spec = AppSpec::new(WINDOW_TITLE, (640.0, 400.0), State::default, view);
    spec.fonts = theme::FONT_BYTES;
    spec.families = theme::FONT_FAMILIES;
    spec
}

fn runtime(state: State, size: (f32, f32)) -> Runtime<State> {
    let text = rune::text::TextSystem::for_window(theme::FONT_BYTES, theme::FONT_FAMILIES);
    Runtime::with_text(state, view, size, Env::new(true, 1.0), text)
}

fn view(s: &State, _: &mut Cx<State>) -> El {
    let p = theme::palette();
    let heading = text(WINDOW_TITLE)
        .key("title")
        .font(theme::display_style(20.0, 600.0))
        .color(p.brass);
    let page_label = text(s.page.title())
        .key("page-title")
        .font(theme::body_style(14.0, 400.0))
        .color(p.parchment_dim);
    let play_style = theme::button_style();
    let play = theme::apply_button(
        el()
            .key("play-button")
            .role("button")
            .label("Play")
            .focusable(true)
            .size(180.0, 44.0),
    )
    .child(
        text("Play")
            .font(play_style.font)
            .color(play_style.text),
    );
    col()
        .key("app")
        .w_full()
        .h_full()
        .center()
        .gap(theme::SPACE_4)
        .fill(p.ocean_deep)
        .child(heading)
        .child(page_label)
        .child(play)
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
        if page.is_some() || size.is_some() || out.is_some() {
            return Err("without --headless or --dump-tree no page/size/out option is accepted"
                .to_owned());
        }
        return Ok(Command::Gui);
    }

    let page = Page::parse(page.as_deref().unwrap_or("home"))?;
    let size = size.unwrap_or(DEFAULT_SIZE);

    if headless {
        let out = out.ok_or_else(|| "--headless requires --out <png>".to_owned())?;
        return Ok(Command::Headless { page, size, out });
    }

    Ok(Command::DumpTree { page, size, out })
}

fn usage() -> &'static str {
    "Usage:\n  comi-hd-launcher\n  comi-hd-launcher --selftest\n  comi-hd-launcher --headless --page home --size WxH --out <png>\n  comi-hd-launcher --dump-tree [--page home] [--size WxH] [--out <file>]"
}

fn selftest() -> Result<(), String> {
    let _ = parse_args(["--selftest".to_owned()])?;
    let mut rt = runtime(
        State::default(),
        (DEFAULT_SIZE.0 as f32, DEFAULT_SIZE.1 as f32),
    );
    rt.frame(0.0);
    let elements = rt.elements();
    if elements.is_empty() {
        return Err("selftest failed: element tree is empty".to_owned());
    }
    let has_play = elements.iter().any(|e| e.key.as_deref() == Some("play-button"));
    if !has_play {
        return Err("selftest failed: play-button missing from element tree".to_owned());
    }
    println!(
        "selftest ok: page={} elements={}",
        Page::Home.id(),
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

fn render_headless(page: Page, size: (u32, u32), out: &Path) -> Result<(), String> {
    ensure_vulkan_driver();
    let gpu = Gpu::headless();
    let mut renderer = Renderer::new(&gpu.device, OFFSCREEN_FORMAT);
    let target = Offscreen::new(&gpu.device, size.0, size.1);
    let mut rt = runtime(State { page }, (size.0 as f32, size.1 as f32));
    rt.frame(0.0);
    renderer.render_runtime_to_offscreen(&gpu.device, &gpu.queue, &target, &mut rt);
    let rgba = target.read(&gpu.device);
    write_png(out, size.0, size.1, &rgba)
        .map_err(|e| format!("failed to write {}: {e}", out.display()))?;
    println!(
        "headless ok: page={} size={}x{} out={}",
        page.id(),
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

fn dump_tree(page: Page, size: (u32, u32), out: Option<&Path>) -> Result<(), String> {
    let mut rt = runtime(State { page }, (size.0 as f32, size.1 as f32));
    rt.frame(0.0);
    let elements = rt.elements();
    if elements.is_empty() {
        return Err("element tree is empty".to_owned());
    }

    let mut output = String::new();
    writeln!(output, "page {} {}x{} elements={}", page.id(), size.0, size.1, elements.len())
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
        println!("tree ok: page={} elements={} out={}", page.id(), elements.len(), path.display());
    } else {
        print!("{output}");
    }
    Ok(())
}

fn run(command: Command) -> Result<(), Box<dyn Error>> {
    match command {
        Command::Gui => {
            rune::run(app_spec());
            Ok(())
        }
        Command::Selftest => selftest().map_err(Into::into),
        Command::Headless { page, size, out } => render_headless(page, size, &out).map_err(Into::into),
        Command::DumpTree { page, size, out } => {
            dump_tree(page, size, out.as_deref()).map_err(Into::into)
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
                page: Page::Home,
                size: (640, 400),
                out: PathBuf::from("out.png"),
            }
        );
    }

    #[test]
    fn rejects_bad_headless_and_size_arguments() {
        assert!(parse_args(args(&["--headless", "--page", "home", "--size", "640x400"])).is_err());
        assert!(parse_args(args(&["--headless", "--page", "other", "--out", "x.png"])).is_err());
        assert!(parse_args(args(&["--headless", "--page", "home", "--size", "0x10", "--out", "x.png"])).is_err());
        assert!(parse_args(args(&["--headless", "--page", "home", "--size", "wide", "--out", "x.png"])).is_err());
        assert!(parse_args(args(&["--bogus"])).is_err());
    }

    #[test]
    fn parses_dump_tree_defaults_and_custom_values() {
        assert_eq!(
            parse_args(args(&["--dump-tree"])).unwrap(),
            Command::DumpTree {
                page: Page::Home,
                size: DEFAULT_SIZE,
                out: None,
            }
        );
        assert_eq!(
            parse_args(args(&["--dump-tree", "--size", "320x200", "--out", "tree.txt"])).unwrap(),
            Command::DumpTree {
                page: Page::Home,
                size: (320, 200),
                out: Some(PathBuf::from("tree.txt")),
            }
        );
    }

    #[test]
    fn view_builds_non_empty_element_tree() {
        let mut rt = runtime(State::default(), (640.0, 400.0));
        rt.frame(0.0);
        let elements = rt.elements();
        assert!(!elements.is_empty());
        assert!(elements.iter().any(|e| e.key.as_deref() == Some("play-button")));
        assert!(elements.iter().any(|e| e.text.as_deref() == Some(WINDOW_TITLE)));
    }
}
