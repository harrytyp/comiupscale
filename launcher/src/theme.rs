//! Central design tokens for the COMI HD Launcher.
//!
//! Palette: deep ocean blue, warm parchment, brass/gold, rum brown and tropical green.
//! Typography: Cinzel (display) and EB Garamond (body), both SIL Open Font License 1.1.
//! Styles for button, card, progress, dialog and tab live here so screens never hard-code
//! colours, radii or spacing.

#![allow(dead_code)]

use rune::{Color, El, Family, TextStyle};

pub const SPACE_1: f32 = 4.0;
pub const SPACE_2: f32 = 8.0;
pub const SPACE_3: f32 = 12.0;
pub const SPACE_4: f32 = 16.0;
pub const SPACE_6: f32 = 24.0;

pub const RADIUS_SM: f32 = 6.0;
pub const RADIUS_MD: f32 = 10.0;
pub const RADIUS_LG: f32 = 16.0;
pub const RADIUS_PILL: f32 = 999.0;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct FontSpec {
    pub role: &'static str,
    pub family: &'static str,
    pub file: &'static str,
    pub license: &'static str,
    pub source: &'static str,
}

pub const FONT_DISPLAY: FontSpec = FontSpec {
    role: "display",
    family: "Cinzel",
    file: "assets/fonts/Cinzel.ttf",
    license: "OFL-Cinzel.txt",
    source: "https://github.com/google/fonts/tree/main/ofl/cinzel",
};

pub const FONT_BODY: FontSpec = FontSpec {
    role: "body",
    family: "EB Garamond",
    file: "assets/fonts/EBGaramond.ttf",
    license: "OFL-EBGaramond.txt",
    source: "https://github.com/google/fonts/tree/main/ofl/ebgaramond",
};

pub const FONTS: [FontSpec; 2] = [FONT_DISPLAY, FONT_BODY];

/// Embedded font bytes passed to the Rune window and headless runtime.
pub static FONT_BYTES: &[&[u8]] = &[
    include_bytes!("../assets/fonts/Cinzel.ttf"),
    include_bytes!("../assets/fonts/EBGaramond.ttf"),
];

/// Sans/mono slots for Rune; both point at the body face, display styles name Cinzel explicitly.
pub const FONT_FAMILIES: (&str, &str) = (FONT_BODY.family, FONT_BODY.family);

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Palette {
    pub ocean_deep: Color,
    pub ocean: Color,
    pub ocean_light: Color,
    pub parchment: Color,
    pub parchment_dim: Color,
    pub brass: Color,
    pub brass_dark: Color,
    pub rum: Color,
    pub rum_dark: Color,
    pub tropic: Color,
    pub tropic_dark: Color,
    pub tropic_light: Color,
    pub ink: Color,
    pub muted: Color,
}

pub fn palette() -> Palette {
    Palette {
        ocean_deep: Color::srgb(0x0B2533),
        ocean: Color::srgb(0x123B4F),
        ocean_light: Color::srgb(0x1E5A72),
        parchment: Color::srgb(0xF4E6C8),
        parchment_dim: Color::srgb(0xE2D2AE),
        brass: Color::srgb(0xD9A84E),
        brass_dark: Color::srgb(0xA87525),
        rum: Color::srgb(0x5B3520),
        rum_dark: Color::srgb(0x3A2114),
        tropic: Color::srgb(0x2E7D5B),
        tropic_dark: Color::srgb(0x1D5A40),
        tropic_light: Color::srgb(0x58A97A),
        ink: Color::srgb(0x21170F),
        muted: Color::srgb(0xC9BCA0),
    }
}

pub fn display_style(size: f32, weight: f32) -> TextStyle {
    TextStyle::new(size, weight)
        .family(Family::Named(FONT_DISPLAY.family))
        .lh(size * 1.2)
}

pub fn body_style(size: f32, weight: f32) -> TextStyle {
    TextStyle::new(size, weight)
        .family(Family::Named(FONT_BODY.family))
        .lh(size * 1.35)
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct ButtonStyle {
    pub fill: Color,
    pub hover: Color,
    pub press: Color,
    pub text: Color,
    pub border: Color,
    pub border_width: f32,
    pub radius: f32,
    pub padding_x: f32,
    pub padding_y: f32,
    pub font: TextStyle,
}

pub fn button_style() -> ButtonStyle {
    let p = palette();
    ButtonStyle {
        fill: p.brass,
        hover: p.brass_dark,
        press: p.rum,
        text: p.ocean_deep,
        border: p.brass_dark,
        border_width: 1.5,
        radius: RADIUS_MD,
        padding_x: SPACE_6,
        padding_y: SPACE_3,
        font: body_style(15.0, 600.0),
    }
}

pub fn apply_button(el: El) -> El {
    let s = button_style();
    el.fill(s.fill)
        .radius(s.radius)
        .border(s.border_width, s.border)
        .px(s.padding_x)
        .py(s.padding_y)
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct CardStyle {
    pub fill: Color,
    pub border: Color,
    pub border_width: f32,
    pub radius: f32,
    pub padding: f32,
    pub gap: f32,
    pub title_color: Color,
    pub body_color: Color,
    pub title_font: TextStyle,
    pub body_font: TextStyle,
}

pub fn card_style() -> CardStyle {
    let p = palette();
    CardStyle {
        fill: p.ocean,
        border: p.ocean_light,
        border_width: 1.0,
        radius: RADIUS_LG,
        padding: SPACE_4,
        gap: SPACE_3,
        title_color: p.brass,
        body_color: p.parchment_dim,
        title_font: display_style(18.0, 600.0),
        body_font: body_style(14.0, 400.0),
    }
}

pub fn apply_card(el: El) -> El {
    let s = card_style();
    el.fill(s.fill)
        .radius(s.radius)
        .border(s.border_width, s.border)
        .padding(s.padding)
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct ProgressStyle {
    pub track: Color,
    pub fill: Color,
    pub border: Color,
    pub border_width: f32,
    pub radius: f32,
    pub height: f32,
    pub label_color: Color,
    pub label_font: TextStyle,
}

pub fn progress_style() -> ProgressStyle {
    let p = palette();
    ProgressStyle {
        track: p.rum_dark,
        fill: p.brass,
        border: p.rum,
        border_width: 1.0,
        radius: RADIUS_PILL,
        height: 10.0,
        label_color: p.parchment,
        label_font: body_style(13.0, 500.0),
    }
}

pub fn apply_progress_track(el: El) -> El {
    let s = progress_style();
    el.h(s.height)
        .fill(s.track)
        .radius(s.radius)
        .border(s.border_width, s.border)
}

pub fn apply_progress_fill(el: El) -> El {
    let s = progress_style();
    el.h(s.height).fill(s.fill).radius(s.radius)
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct DialogStyle {
    pub backdrop: Color,
    pub fill: Color,
    pub border: Color,
    pub border_width: f32,
    pub radius: f32,
    pub padding: f32,
    pub gap: f32,
    pub title_color: Color,
    pub body_color: Color,
    pub title_font: TextStyle,
    pub body_font: TextStyle,
}

pub fn dialog_style() -> DialogStyle {
    let p = palette();
    DialogStyle {
        backdrop: p.ocean_deep.alpha(0.72),
        fill: p.parchment,
        border: p.rum,
        border_width: 2.0,
        radius: RADIUS_LG,
        padding: SPACE_6,
        gap: SPACE_4,
        title_color: p.rum_dark,
        body_color: p.ink,
        title_font: display_style(22.0, 600.0),
        body_font: body_style(15.0, 400.0),
    }
}

pub fn apply_dialog(el: El) -> El {
    let s = dialog_style();
    el.fill(s.fill)
        .radius(s.radius)
        .border(s.border_width, s.border)
        .padding(s.padding)
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct TabStyle {
    pub active_fill: Color,
    pub active_text: Color,
    pub inactive_fill: Color,
    pub inactive_text: Color,
    pub hover_fill: Color,
    pub border: Color,
    pub border_width: f32,
    pub radius: f32,
    pub padding_x: f32,
    pub padding_y: f32,
    pub font: TextStyle,
}

pub fn tab_style() -> TabStyle {
    let p = palette();
    TabStyle {
        active_fill: p.brass,
        active_text: p.ocean_deep,
        inactive_fill: p.ocean,
        inactive_text: p.muted,
        hover_fill: p.ocean_light,
        border: p.brass_dark,
        border_width: 1.0,
        radius: RADIUS_SM,
        padding_x: SPACE_4,
        padding_y: SPACE_2,
        font: body_style(14.0, 500.0),
    }
}

pub fn apply_tab(el: El) -> El {
    let s = tab_style();
    el.fill(s.inactive_fill)
        .radius(s.radius)
        .border(s.border_width, s.border)
        .px(s.padding_x)
        .py(s.padding_y)
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct ContrastPair {
    pub name: &'static str,
    pub foreground: Color,
    pub background: Color,
}

/// All text/background pairs used by the palette and styles. WCAG-AA requires >= 4.5:1.
pub fn contrast_pairs() -> Vec<ContrastPair> {
    let p = palette();
    vec![
        ContrastPair { name: "parchment on ocean_deep", foreground: p.parchment, background: p.ocean_deep },
        ContrastPair { name: "parchment on ocean", foreground: p.parchment, background: p.ocean },
        ContrastPair { name: "parchment on ocean_light", foreground: p.parchment, background: p.ocean_light },
        ContrastPair { name: "parchment on rum", foreground: p.parchment, background: p.rum },
        ContrastPair { name: "parchment on rum_dark", foreground: p.parchment, background: p.rum_dark },
        ContrastPair { name: "parchment on tropic_dark", foreground: p.parchment, background: p.tropic_dark },
        ContrastPair { name: "parchment_dim on ocean_deep", foreground: p.parchment_dim, background: p.ocean_deep },
        ContrastPair { name: "parchment_dim on ocean", foreground: p.parchment_dim, background: p.ocean },
        ContrastPair { name: "muted on ocean_deep", foreground: p.muted, background: p.ocean_deep },
        ContrastPair { name: "muted on ocean", foreground: p.muted, background: p.ocean },
        ContrastPair { name: "brass on ocean_deep", foreground: p.brass, background: p.ocean_deep },
        ContrastPair { name: "brass on ocean", foreground: p.brass, background: p.ocean },
        ContrastPair { name: "ocean_deep on brass", foreground: p.ocean_deep, background: p.brass },
        ContrastPair { name: "ocean_deep on tropic_light", foreground: p.ocean_deep, background: p.tropic_light },
        ContrastPair { name: "ink on parchment", foreground: p.ink, background: p.parchment },
        ContrastPair { name: "ink on parchment_dim", foreground: p.ink, background: p.parchment_dim },
    ]
}

/// WCAG 2.x relative luminance from linear sRGB channels.
pub fn relative_luminance(color: Color) -> f32 {
    0.2126 * color.r + 0.7152 * color.g + 0.0722 * color.b
}

pub fn contrast_ratio(a: Color, b: Color) -> f32 {
    let la = relative_luminance(a);
    let lb = relative_luminance(b);
    let (lighter, darker) = if la >= lb { (la, lb) } else { (lb, la) };
    (lighter + 0.05) / (darker + 0.05)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;
    use std::path::PathBuf;

    fn manifest_dir() -> PathBuf {
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
    }

    #[test]
    fn theme_contrast() {
        let pairs = contrast_pairs();
        assert!(!pairs.is_empty());
        let mut report = String::new();
        for pair in pairs {
            let ratio = contrast_ratio(pair.foreground, pair.background);
            report.push_str(&format!(
                "{}: {:.2}:1 ({} on {})\n",
                pair.name,
                ratio,
                pair.foreground.hex(),
                pair.background.hex()
            ));
            assert!(
                ratio >= 4.5,
                "WCAG AA failure for {}: {:.2}:1\n{}",
                pair.name,
                ratio,
                report
            );
        }
        println!("{report}");
    }

    #[test]
    fn fonts_load_and_have_licenses() {
        let fonts_dir = manifest_dir().join("assets/fonts");
        let mut fonts: Vec<PathBuf> = fs::read_dir(&fonts_dir)
            .expect("assets/fonts must exist")
            .map(|entry| entry.expect("read font entry").path())
            .filter(|path| {
                matches!(
                    path.extension().and_then(|ext| ext.to_str()),
                    Some("ttf") | Some("otf")
                )
            })
            .collect();
        fonts.sort();
        assert!(fonts.len() >= 2, "expected two OFL font files, found {}", fonts.len());

        for font in &fonts {
            let bytes = fs::read(font).expect("read font file");
            assert!(bytes.len() > 1024, "font {} is too small", font.display());
            let magic = &bytes[..4];
            assert!(
                magic == [0x00, 0x01, 0x00, 0x00] || magic == b"OTTO" || magic == b"true",
                "font {} is not a TrueType/OpenType file: {:02x?}",
                font.display(),
                magic
            );
            let stem = font.file_stem().and_then(|s| s.to_str()).expect("font stem");
            let license_path = manifest_dir().join("../LICENSES").join(format!("OFL-{stem}.txt"));
            assert!(
                license_path.is_file(),
                "missing license file {} for font {}",
                license_path.display(),
                font.display()
            );
            let license = fs::read_to_string(&license_path).expect("read license file");
            assert!(
                license.contains("SIL Open Font License"),
                "license {} does not look like OFL",
                license_path.display()
            );
        }

        for spec in FONTS {
            assert!(manifest_dir().join(spec.file).is_file(), "declared font {} missing", spec.file);
            assert!(
                manifest_dir().join("../LICENSES").join(spec.license).is_file(),
                "declared license {} missing",
                spec.license
            );
        }
    }

    #[test]
    fn svg_ornaments_are_own_drawings_with_svg_root() {
        let art_dir = manifest_dir().join("assets/art");
        let mut names: Vec<String> = fs::read_dir(&art_dir)
            .expect("assets/art must exist")
            .map(|entry| entry.expect("read art entry").path())
            .filter(|path| path.extension().and_then(|ext| ext.to_str()) == Some("svg"))
            .map(|path| path.file_stem().unwrap().to_string_lossy().into_owned())
            .collect();
        names.sort();
        for required in ["compass_rose", "map", "rope_frame"] {
            assert!(names.iter().any(|n| n == required), "missing SVG ornament {required}");
        }
        assert!(
            names.iter().any(|n| n == "parrot" || n == "wave"),
            "expected parrot or wave ornament, found {names:?}"
        );

        for name in &names {
            let path = art_dir.join(format!("{name}.svg"));
            let svg = fs::read_to_string(&path).expect("read svg");
            let trimmed = svg.trim_start();
            let root = trimmed
                .strip_prefix("<?xml")
                .and_then(|rest| rest.split_once("?>").map(|(_, after)| after.trim_start()))
                .unwrap_or(trimmed);
            assert!(
                root.starts_with("<svg"),
                "{} does not have an svg root element",
                path.display()
            );
            assert!(root.contains("xmlns=\"http://www.w3.org/2000/svg\""), "{} lacks SVG namespace", path.display());
            assert!(root.trim_end().ends_with("</svg>"), "{} has no closing svg tag", path.display());
            assert!(!root.contains("<script"), "{} must not contain scripts", path.display());
        }
    }

    #[test]
    fn style_tokens_are_complete_and_consistent() {
        let p = palette();
        assert_ne!(p.ocean_deep, p.parchment);
        assert!(SPACE_1 < SPACE_2 && SPACE_2 < SPACE_3 && SPACE_3 < SPACE_4 && SPACE_4 < SPACE_6);
        assert!(RADIUS_SM < RADIUS_MD && RADIUS_MD < RADIUS_LG);

        let button = button_style();
        assert_eq!(button.fill, p.brass);
        assert_eq!(button.text, p.ocean_deep);
        assert!(button.padding_x > 0.0 && button.radius > 0.0);
        assert_eq!(button.font.family, Family::Named(FONT_BODY.family));

        let card = card_style();
        assert_eq!(card.fill, p.ocean);
        assert_eq!(card.title_color, p.brass);
        assert_eq!(card.title_font.family, Family::Named(FONT_DISPLAY.family));

        let progress = progress_style();
        assert_eq!(progress.fill, p.brass);
        assert!(progress.height > 0.0);

        let dialog = dialog_style();
        assert_eq!(dialog.fill, p.parchment);
        assert_eq!(dialog.body_color, p.ink);

        let tab = tab_style();
        assert_eq!(tab.active_text, p.ocean_deep);
        assert_eq!(tab.inactive_text, p.muted);
        assert!(tab.font.size > 0.0);
    }

    #[test]
    fn palette_has_required_color_families() {
        let p = palette();
        let colors = [
            p.ocean_deep, p.ocean, p.ocean_light, p.parchment, p.parchment_dim, p.brass,
            p.brass_dark, p.rum, p.rum_dark, p.tropic, p.tropic_dark, p.tropic_light,
        ];
        for (i, a) in colors.iter().enumerate() {
            for b in &colors[i + 1..] {
                assert_ne!(a, b, "palette colors must be distinct");
            }
        }
        let hex = p.ocean_deep.hex();
        assert!(hex.starts_with("#0b2533"), "unexpected ocean_deep hex {hex}");
        assert_eq!(p.parchment.hex(), "#f4e6c8ff");
    }
}
