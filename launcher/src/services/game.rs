//! Spielerkennung: Dateiliste, Validierung, Kandidaten (Steam/GOG), Pfadnormalisierung.

use std::collections::BTreeSet;
use std::path::{Component, Path, PathBuf};

/// Files every COMI installation must provide (compared case-insensitively).
pub const REQUIRED_FILES: [&str; 7] = [
    "COMI.LA0",
    "COMI.LA1",
    "COMI.LA2",
    "RESOURCE",
    "MUSIC",
    "SOUND",
    "VOXDISK1.BAT",
];

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct GameDir {
    pub path: PathBuf,
    pub found: BTreeSet<String>,
}

/// Checks a folder for the COMI files; every missing file is named.
pub fn validate_game_dir(dir: &Path) -> Result<GameDir, String> {
    if !dir.is_dir() {
        return Err(format!("game folder {} does not exist", dir.display()));
    }
    let present: BTreeSet<String> = std::fs::read_dir(dir)
        .map_err(|e| format!("cannot read {}: {e}", dir.display()))?
        .flatten()
        .map(|entry| entry.file_name().to_string_lossy().to_uppercase())
        .collect();
    let mut missing = Vec::new();
    let mut found = BTreeSet::new();
    for name in REQUIRED_FILES {
        if present.contains(name) {
            found.insert(name.to_owned());
        } else {
            missing.push(name);
        }
    }
    if !missing.is_empty() {
        return Err(format!(
            "game folder {} is missing: {}",
            dir.display(),
            missing.join(", ")
        ));
    }
    Ok(GameDir {
        path: dir.to_path_buf(),
        found,
    })
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Os {
    Linux,
    MacOs,
    Windows,
}

/// Typical Steam/GOG install folders, built platform-neutrally.
pub fn candidates(os: Os, home: &Path) -> Vec<PathBuf> {
    let game = "The Curse of Monkey Island";
    match os {
        Os::Linux => vec![
            home.join(".steam/steam/steamapps/common").join(game),
            home.join(".local/share/Steam/steamapps/common").join(game),
            home.join(".var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps/common")
                .join(game),
            home.join("GOG Games").join(game),
        ],
        Os::MacOs => vec![
            home.join("Library/Application Support/Steam/steamapps/common")
                .join(game),
            home.join("GOG Games").join(game),
        ],
        Os::Windows => vec![
            PathBuf::from(format!(r"C:\Program Files (x86)\Steam\steamapps\common\{game}")),
            PathBuf::from(format!(r"C:\Program Files\Steam\steamapps\common\{game}")),
            PathBuf::from(format!(r"C:\GOG Games\{game}")),
            PathBuf::from(format!(r"C:\Program Files (x86)\GOG Galaxy\Games\{game}")),
        ],
    }
}

/// Extracts the Steam install folder from `reg query ... /v SteamPath` output.
pub fn parse_steam_reg_output(output: &str) -> Vec<PathBuf> {
    for line in output.lines() {
        let Some(value) = reg_sz_value(line, "SteamPath") else {
            continue;
        };
        let normalized = value.replace('\\', "/");
        let base = clean_path(Path::new(normalized.trim_end_matches('/')));
        return vec![clean_path(
            &base
                .join("steamapps/common")
                .join("The Curse of Monkey Island"),
        )];
    }
    Vec::new()
}

/// Extracts GOG install folders from `reg query ...\Games /s` output.
pub fn parse_gog_reg_output(output: &str) -> Vec<PathBuf> {
    output
        .lines()
        .filter_map(|line| reg_sz_value(line, "path"))
        .filter(|value| is_windows_absolute(value))
        .map(|value| clean_path(Path::new(&value.replace('\\', "/"))))
        .collect()
}

fn reg_sz_value<'a>(line: &'a str, name: &str) -> Option<&'a str> {
    let trimmed = line.trim();
    let (left, right) = trimmed.split_once("REG_SZ")?;
    if left.trim() != name {
        return None;
    }
    let value = right.trim();
    if value.is_empty() {
        None
    } else {
        Some(value)
    }
}

fn is_windows_absolute(value: &str) -> bool {
    let bytes = value.as_bytes();
    let drive = bytes.len() >= 3
        && bytes[0].is_ascii_alphabetic()
        && bytes[1] == b':'
        && (bytes[2] == b'\\' || bytes[2] == b'/');
    let unc = value.starts_with(r"\\") || value.starts_with("//");
    drive || unc
}

/// Steam/GOG install folders from the Windows registry; empty without Windows.
pub fn registry_candidates() -> Vec<PathBuf> {
    #[cfg(windows)]
    {
        let mut found = Vec::new();
        if let Some(output) = run_reg(&["query", r"HKCU\Software\Valve\Steam", "/v", "SteamPath"]) {
            found.extend(parse_steam_reg_output(&output));
        }
        let gog = run_reg(&[
            "query",
            r"HKLM\SOFTWARE\WOW6432Node\GOG.com\Games",
            "/s",
        ])
        .or_else(|| run_reg(&["query", r"HKLM\SOFTWARE\GOG.com\Games", "/s"]));
        if let Some(output) = gog {
            found.extend(parse_gog_reg_output(&output));
        }
        found
    }
    #[cfg(not(windows))]
    {
        Vec::new()
    }
}

#[cfg(windows)]
fn run_reg(args: &[&str]) -> Option<String> {
    let output = std::process::Command::new("reg").args(args).output().ok()?;
    if !output.status.success() {
        return None;
    }
    Some(String::from_utf8_lossy(&output.stdout).into_owned())
}

/// Existing game folders among the known candidates, in candidate order.
pub fn find_candidates(os: Os, home: &Path) -> Vec<PathBuf> {
    let mut all = candidates(os, home);
    if os == Os::Windows {
        all.extend(registry_candidates());
    }
    let mut seen = BTreeSet::new();
    all.into_iter()
        .filter(|path| seen.insert(clean_path(path)))
        .filter(|path| validate_game_dir(path).is_ok())
        .collect()
}

/// Lexically cleans a path (`.` and `..`, duplicate separators) without touching the disk.
pub fn clean_path(path: &Path) -> PathBuf {
    let mut out = PathBuf::new();
    for component in path.components() {
        match component {
            Component::CurDir => {}
            Component::ParentDir => {
                if !out.pop() {
                    out.push("..");
                }
            }
            other => out.push(other.as_os_str()),
        }
    }
    if out.as_os_str().is_empty() {
        out.push(".");
    }
    out
}

/// Normalised display string with forward slashes and no trailing slash.
pub fn normalize_display(path: &Path) -> String {
    let cleaned = clean_path(path);
    let text = cleaned.to_string_lossy().replace('\\', "/");
    let trimmed = text.trim_end_matches('/');
    if trimmed.is_empty() {
        "/".to_owned()
    } else {
        trimmed.to_owned()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("comi-hd-game-{tag}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        dir
    }

    fn make_game(dir: &Path) {
        for name in REQUIRED_FILES {
            std::fs::write(dir.join(name), b"x").unwrap();
        }
    }

    #[test]
    fn complete_folder_passes_and_each_missing_file_is_named() {
        let dir = temp_dir("full");
        make_game(&dir);
        let game = validate_game_dir(&dir).expect("complete folder");
        assert_eq!(game.found.len(), REQUIRED_FILES.len());
        assert_eq!(game.path, dir);

        for missing in REQUIRED_FILES {
            let case = temp_dir(&format!("miss-{missing}"));
            make_game(&case);
            std::fs::remove_file(case.join(missing)).unwrap();
            let err = validate_game_dir(&case).unwrap_err();
            assert!(err.contains(missing), "missing {missing} not named: {err}");
            for other in REQUIRED_FILES {
                if other != missing {
                    assert!(!err.contains(other), "unexpectedly reported {other}: {err}");
                }
            }
            let _ = std::fs::remove_dir_all(&case);
        }

        // lowercase files are accepted (Windows-style folder on a case-sensitive FS)
        let lower = temp_dir("lower");
        make_game(&lower);
        std::fs::rename(lower.join("COMI.LA0"), lower.join("comi.la0")).unwrap();
        std::fs::rename(lower.join("RESOURCE"), lower.join("resource")).unwrap();
        validate_game_dir(&lower).expect("lowercase names accepted");

        assert!(validate_game_dir(&dir.join("nope")).unwrap_err().contains("does not exist"));
        let _ = std::fs::remove_dir_all(&dir);
        let _ = std::fs::remove_dir_all(&lower);
    }

    #[test]
    fn candidates_cover_steam_and_gog_on_all_platforms() {
        let home = Path::new("/home/player");
        let linux = candidates(Os::Linux, home);
        assert!(linux.contains(&PathBuf::from(
            "/home/player/.steam/steam/steamapps/common/The Curse of Monkey Island"
        )));
        assert!(linux.contains(&PathBuf::from(
            "/home/player/GOG Games/The Curse of Monkey Island"
        )));
        let mac = candidates(Os::MacOs, home);
        assert!(mac.contains(&PathBuf::from(
            "/home/player/Library/Application Support/Steam/steamapps/common/The Curse of Monkey Island"
        )));
        assert!(mac.contains(&PathBuf::from(
            "/home/player/GOG Games/The Curse of Monkey Island"
        )));
        let win = candidates(Os::Windows, home);
        assert!(win.contains(&PathBuf::from(
            r"C:\Program Files (x86)\Steam\steamapps\common\The Curse of Monkey Island"
        )));
        assert!(win.contains(&PathBuf::from(
            r"C:\GOG Games\The Curse of Monkey Island"
        )));
    }

    #[test]
    fn only_existing_candidates_are_returned() {
        let dir = temp_dir("find");
        let home = dir.join("home");
        let steam = home.join(".steam/steam/steamapps/common/The Curse of Monkey Island");
        std::fs::create_dir_all(&steam).unwrap();
        make_game(&steam);
        // GOG folder exists but is incomplete -> not a candidate
        let gog = home.join("GOG Games/The Curse of Monkey Island");
        std::fs::create_dir_all(&gog).unwrap();
        std::fs::write(gog.join("COMI.LA0"), b"x").unwrap();
        let found = find_candidates(Os::Linux, &home);
        assert_eq!(found, vec![steam]);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn paths_are_cleaned_and_normalised() {
        assert_eq!(normalize_display(Path::new("/games/./COMI/../COMI/")), "/games/COMI");
        assert_eq!(normalize_display(Path::new("/games//COMI///hd/")), "/games/COMI/hd");
        assert_eq!(normalize_display(Path::new(r"C:\Games\COMI\")), "C:/Games/COMI");
        assert_eq!(
            normalize_display(Path::new(r"C:\GOG Games\The Curse of Monkey Island")),
            "C:/GOG Games/The Curse of Monkey Island"
        );
        assert_eq!(clean_path(Path::new("a/../b")), PathBuf::from("b"));
        assert_eq!(clean_path(Path::new("../a")), PathBuf::from("../a"));
    }

    #[test]
    fn steam_registry_fixture_yields_candidate() {
        let fixture = "\r\nHKEY_CURRENT_USER\\Software\\Valve\\Steam\r\n    SteamPath    REG_SZ    C:/Program Files (x86)/Steam\r\n\r\n";
        assert_eq!(
            parse_steam_reg_output(fixture),
            vec![PathBuf::from(
                "C:/Program Files (x86)/Steam/steamapps/common/The Curse of Monkey Island"
            )]
        );
        let backslash = "HKEY_CURRENT_USER\\Software\\Valve\\Steam\n    SteamPath    REG_SZ    D:\\Steam Library\\Steam\n";
        assert_eq!(
            parse_steam_reg_output(backslash),
            vec![PathBuf::from(
                "D:/Steam Library/Steam/steamapps/common/The Curse of Monkey Island"
            )]
        );
        assert!(parse_steam_reg_output("    gameName    REG_SZ    Steam\n").is_empty());
    }

    #[test]
    fn gog_registry_fixture_yields_install_paths() {
        let fixture = "HKEY_LOCAL_MACHINE\\SOFTWARE\\WOW6432Node\\GOG.com\\Games\\123\n    gameName    REG_SZ    The Curse of Monkey Island\n    exe    REG_SZ    C:\\GOG Games\\The Curse of Monkey Island\\COMI.EXE\n    path    REG_SZ    C:\\GOG Games\\The Curse of Monkey Island\n\nHKEY_LOCAL_MACHINE\\SOFTWARE\\WOW6432Node\\GOG.com\\Games\\456\n    gameName    REG_SZ    Other Game\n    path    REG_SZ    D:\\Games\\Other Game\n    exe    REG_SZ    D:\\Games\\Other Game\\other.exe\n";
        assert_eq!(
            parse_gog_reg_output(fixture),
            vec![
                PathBuf::from("C:/GOG Games/The Curse of Monkey Island"),
                PathBuf::from("D:/Games/Other Game"),
            ]
        );
        let unc = parse_gog_reg_output("    path    REG_SZ    \\\\server\\share\\Game\n");
        assert_eq!(unc.len(), 1);
        assert!(normalize_display(&unc[0]).ends_with("server/share/Game"));
        assert!(parse_gog_reg_output("    path    REG_SZ    relative/folder\n").is_empty());
    }

    #[cfg(not(windows))]
    #[test]
    fn registry_candidates_is_empty_off_windows() {
        assert!(registry_candidates().is_empty());
    }
}
