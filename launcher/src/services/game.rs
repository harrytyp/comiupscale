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

/// Existing game folders among the known candidates, in candidate order.
pub fn find_candidates(os: Os, home: &Path) -> Vec<PathBuf> {
    candidates(os, home)
        .into_iter()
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
}
