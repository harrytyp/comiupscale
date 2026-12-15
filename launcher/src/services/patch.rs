use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use sha2::{Digest, Sha256};

use super::archive::{self, Limits};
use super::manifest::is_sha256;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PatchEntry {
    pub version: String,
    pub filename: String,
    pub url: String,
    pub size: u64,
    pub sha256: String,
}

#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct ApplyReport {
    pub applied: Vec<String>,
    pub skipped: Vec<String>,
}

impl ApplyReport {
    pub fn applied_count(&self) -> usize {
        self.applied.len()
    }
}

pub fn parse_manifest(text: &str) -> Result<Vec<PatchEntry>, String> {
    let mut entries = Vec::new();
    for (index, raw) in text.lines().enumerate() {
        let line = raw.trim();
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        let line_no = index + 1;
        let parts: Vec<&str> = line.split('|').map(str::trim).collect();
        if parts.len() != 5 {
            return Err(format!(
                "patch manifest line {line_no}: expected 5 fields (Version | Dateiname | URL | Groesse | sha256)"
            ));
        }
        let version = parts[0];
        let filename = parts[1];
        let url = parts[2];
        let size_text = parts[3];
        let sha256 = parts[4].to_ascii_lowercase();
        if version.is_empty() {
            return Err(format!("patch manifest line {line_no}: version is empty"));
        }
        if filename.is_empty()
            || filename == "."
            || filename == ".."
            || filename.contains('/')
            || filename.contains('\\')
        {
            return Err(format!(
                "patch manifest line {line_no}: invalid filename {filename:?}"
            ));
        }
        if url.is_empty() {
            return Err(format!("patch manifest line {line_no}: url is empty"));
        }
        let size = size_text.parse::<u64>().map_err(|_| {
            format!("patch manifest line {line_no}: invalid size {size_text:?}")
        })?;
        if !is_sha256(&sha256) {
            return Err(format!(
                "patch manifest line {line_no}: invalid sha256 {sha256:?}"
            ));
        }
        entries.push(PatchEntry {
            version: version.to_owned(),
            filename: filename.to_owned(),
            url: url.to_owned(),
            size,
            sha256,
        });
    }
    Ok(entries)
}

pub fn sha256_hex(bytes: &[u8]) -> String {
    let digest = Sha256::digest(bytes);
    let mut out = String::with_capacity(64);
    for byte in digest {
        out.push_str(&format!("{byte:02x}"));
    }
    out
}

fn sha256_file(path: &Path) -> Result<String, String> {
    let mut file = fs::File::open(path)
        .map_err(|e| format!("cannot open {}: {e}", path.display()))?;
    let mut hasher = Sha256::new();
    let mut buf = [0u8; 65536];
    loop {
        let n = file
            .read(&mut buf)
            .map_err(|e| format!("cannot read {}: {e}", path.display()))?;
        if n == 0 {
            break;
        }
        hasher.update(&buf[..n]);
    }
    let digest = hasher.finalize();
    let mut out = String::with_capacity(64);
    for byte in digest {
        out.push_str(&format!("{byte:02x}"));
    }
    Ok(out)
}

static WORK_COUNTER: AtomicU64 = AtomicU64::new(0);

struct WorkDir {
    path: PathBuf,
}

impl WorkDir {
    fn new(target: &Path) -> Result<Self, String> {
        let parent = target
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or_else(|| Path::new("."));
        fs::create_dir_all(parent)
            .map_err(|e| format!("patch: cannot create {}: {e}", parent.display()))?;
        let path = parent.join(format!(
            ".comi-patch-{}-{}",
            std::process::id(),
            WORK_COUNTER.fetch_add(1, Ordering::Relaxed)
        ));
        fs::create_dir(&path)
            .map_err(|e| format!("patch: cannot create {}: {e}", path.display()))?;
        Ok(Self { path })
    }
}

impl Drop for WorkDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.path);
    }
}

fn collect_files(root: &Path, dir: &Path, out: &mut Vec<String>) -> Result<(), String> {
    let mut entries: Vec<_> = fs::read_dir(dir)
        .map_err(|e| format!("patch: cannot read {}: {e}", dir.display()))?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| format!("patch: cannot read {}: {e}", dir.display()))?;
    entries.sort_by_key(|e| e.file_name());
    for entry in entries {
        let path = entry.path();
        let meta = fs::symlink_metadata(&path)
            .map_err(|e| format!("patch: cannot inspect {}: {e}", path.display()))?;
        if meta.is_dir() {
            collect_files(root, &path, out)?;
        } else if meta.is_file() {
            let rel = path
                .strip_prefix(root)
                .map_err(|_| format!("patch: bad relative path {}", path.display()))?;
            let rel = rel
                .components()
                .map(|c| c.as_os_str().to_string_lossy())
                .collect::<Vec<_>>()
                .join("/");
            out.push(rel);
        } else {
            return Err(format!(
                "patch: unsupported file type in package: {}",
                path.display()
            ));
        }
    }
    Ok(())
}

fn parse_sums(text: &str) -> Result<BTreeMap<String, String>, String> {
    let mut sums = BTreeMap::new();
    for (index, raw) in text.lines().enumerate() {
        let line = raw.trim();
        if line.is_empty() {
            continue;
        }
        let line_no = index + 1;
        let mut parts = line.splitn(2, char::is_whitespace);
        let hash = parts
            .next()
            .ok_or_else(|| format!("SHA256SUMS line {line_no}: missing hash"))?
            .to_ascii_lowercase();
        let rest = parts
            .next()
            .ok_or_else(|| format!("SHA256SUMS line {line_no}: missing filename"))?
            .trim_start();
        let name = rest.strip_prefix('*').unwrap_or(rest).trim();
        let name = name.strip_prefix("./").unwrap_or(name);
        if !is_sha256(&hash) {
            return Err(format!("SHA256SUMS line {line_no}: invalid sha256 {hash:?}"));
        }
        if name.is_empty()
            || name.starts_with('/')
            || name.split('/').any(|part| part == "..")
        {
            return Err(format!(
                "SHA256SUMS line {line_no}: invalid filename {name:?}"
            ));
        }
        if sums.insert(name.to_owned(), hash).is_some() {
            return Err(format!("SHA256SUMS line {line_no}: duplicate {name:?}"));
        }
    }
    Ok(sums)
}

fn verify_package(
    filename: &str,
    package_dir: &Path,
) -> Result<Vec<(PathBuf, String)>, String> {
    let sums_path = package_dir.join("SHA256SUMS");
    let sums_text = fs::read_to_string(&sums_path).map_err(|_| {
        format!("patch {filename}: SHA256SUMS missing at package root")
    })?;
    let sums = parse_sums(&sums_text).map_err(|e| format!("patch {filename}: {e}"))?;
    let mut files = Vec::new();
    collect_files(package_dir, package_dir, &mut files)?;
    files.sort();
    files.retain(|rel| rel != "SHA256SUMS");
    let file_set: BTreeSet<&str> = files.iter().map(String::as_str).collect();
    for listed in sums.keys() {
        if !file_set.contains(listed.as_str()) {
            return Err(format!(
                "patch {filename}: SHA256SUMS lists missing file {listed}"
            ));
        }
    }
    let mut verified = Vec::new();
    for rel in &files {
        let expected = sums.get(rel).ok_or_else(|| {
            format!("patch {filename}: missing SHA256SUMS entry for {rel}")
        })?;
        let full = package_dir.join(rel);
        let actual = sha256_file(&full)
            .map_err(|e| format!("patch {filename}: cannot hash {rel}: {e}"))?;
        if &actual != expected {
            return Err(format!(
                "patch {filename}: hash mismatch for {rel}: expected {expected}, got {actual}"
            ));
        }
        verified.push((full, rel.clone()));
    }
    Ok(verified)
}

struct FileAction {
    source: PathBuf,
    dest: PathBuf,
    backup: Option<PathBuf>,
    previous: Option<Vec<u8>>,
}

fn rollback(actions: &[FileAction]) {
    for action in actions.iter().rev() {
        match &action.previous {
            Some(bytes) => {
                if let Some(parent) = action.dest.parent() {
                    let _ = fs::create_dir_all(parent);
                }
                let _ = fs::write(&action.dest, bytes);
            }
            None => {
                let _ = fs::remove_file(&action.dest);
            }
        }
    }
}

fn apply_verified(
    target: &Path,
    filename: &str,
    verified: &[(PathBuf, String)],
    work: &WorkDir,
    new_marker: &str,
) -> Result<(), String> {
    let mut actions = Vec::new();
    let mut seen_dest = BTreeSet::new();
    for (source, rel) in verified {
        let mapped = rel.strip_prefix("hd/").unwrap_or(rel.as_str());
        if mapped.is_empty() {
            return Err(format!("patch {filename}: empty target path for {rel}"));
        }
        let dest = target.join(mapped);
        if !seen_dest.insert(dest.clone()) {
            return Err(format!(
                "patch {filename}: multiple files map to target {mapped}"
            ));
        }
        let previous = if dest.exists() {
            let meta = fs::symlink_metadata(&dest)
                .map_err(|e| format!("patch {filename}: cannot inspect {}: {e}", dest.display()))?;
            if !meta.is_file() {
                return Err(format!(
                    "patch {filename}: target {} is not a regular file",
                    dest.display()
                ));
            }
            Some(
                fs::read(&dest)
                    .map_err(|e| format!("patch {filename}: cannot read {}: {e}", dest.display()))?,
            )
        } else {
            None
        };
        actions.push(FileAction {
            source: source.clone(),
            dest,
            backup: None,
            previous,
        });
    }

    let marker_path = target.join(".patches");
    let marker_tmp = target.join(format!(".patches.tmp-{}", std::process::id()));
    if let Some(parent) = marker_path.parent() {
        fs::create_dir_all(parent)
            .map_err(|e| format!("patch {filename}: cannot create {}: {e}", parent.display()))?;
    }
    fs::write(&marker_tmp, new_marker.as_bytes())
        .map_err(|e| format!("patch {filename}: cannot write marker: {e}"))?;

    let mut index = 0usize;
    for action in &mut actions {
        let result = (|| -> Result<(), String> {
            if let Some(parent) = action.dest.parent() {
                fs::create_dir_all(parent).map_err(|e| {
                    format!("patch {filename}: cannot create {}: {e}", parent.display())
                })?;
            }
            let tmp = action.dest.with_file_name(format!(
                ".{}.patch-{}-{}",
                action
                    .dest
                    .file_name()
                    .and_then(|n| n.to_str())
                    .unwrap_or("target"),
                std::process::id(),
                index
            ));
            if let Some(previous) = &action.previous {
                let backup = work.path.join(format!("backup-{index}"));
                fs::write(&backup, previous).map_err(|e| {
                    format!("patch {filename}: cannot stage backup: {e}")
                })?;
                action.backup = Some(backup);
            }
            let data = fs::read(&action.source).map_err(|e| {
                format!("patch {filename}: cannot read {}: {e}", action.source.display())
            })?;
            fs::write(&tmp, &data).map_err(|e| {
                format!("patch {filename}: cannot write {}: {e}", tmp.display())
            })?;
            fs::rename(&tmp, &action.dest).map_err(|e| {
                let _ = fs::remove_file(&tmp);
                format!("patch {filename}: cannot replace {}: {e}", action.dest.display())
            })?;
            index += 1;
            Ok(())
        })();
        if let Err(err) = result {
            rollback(&actions[..index.min(actions.len())]);
            let _ = fs::remove_file(&marker_tmp);
            return Err(err);
        }
    }

    if let Err(err) = fs::rename(&marker_tmp, &marker_path) {
        rollback(&actions);
        let _ = fs::remove_file(&marker_tmp);
        return Err(format!("patch {filename}: cannot update .patches marker: {err}"));
    }
    Ok(())
}

pub fn apply_chain(
    target: &Path,
    entries: &[PatchEntry],
    load: &mut dyn FnMut(&PatchEntry) -> Result<Vec<u8>, String>,
) -> Result<ApplyReport, String> {
    fs::create_dir_all(target)
        .map_err(|e| format!("patch: cannot create target {}: {e}", target.display()))?;
    let marker_path = target.join(".patches");
    let mut marker_text = match fs::read_to_string(&marker_path) {
        Ok(text) => text,
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => String::new(),
        Err(err) => return Err(format!("patch: cannot read {}: {err}", marker_path.display())),
    };
    let mut applied_set: BTreeSet<String> = marker_text
        .lines()
        .map(str::trim)
        .filter(|line| !line.is_empty())
        .map(str::to_owned)
        .collect();
    let mut report = ApplyReport::default();

    for entry in entries {
        if applied_set.contains(&entry.filename) {
            report.skipped.push(entry.filename.clone());
            continue;
        }
        let bytes = load(entry)
            .map_err(|e| format!("patch {}: load failed: {e}", entry.filename))?;
        if bytes.len() as u64 != entry.size {
            return Err(format!(
                "patch {}: size mismatch (manifest {}, got {})",
                entry.filename,
                entry.size,
                bytes.len()
            ));
        }
        let actual_zip_hash = sha256_hex(&bytes);
        if actual_zip_hash != entry.sha256 {
            return Err(format!(
                "patch {}: zip sha256 mismatch: expected {}, got {}",
                entry.filename, entry.sha256, actual_zip_hash
            ));
        }
        let work = WorkDir::new(target)?;
        let package_dir = work.path.join("package");
        archive::extract_zip(&bytes, &package_dir, Limits::default())
            .map_err(|e| format!("patch {}: {e}", entry.filename))?;
        let verified = verify_package(&entry.filename, &package_dir)?;
        let mut new_marker = marker_text.clone();
        if !new_marker.is_empty() && !new_marker.ends_with('\n') {
            new_marker.push('\n');
        }
        new_marker.push_str(&entry.filename);
        new_marker.push('\n');
        apply_verified(target, &entry.filename, &verified, &work, &new_marker)?;
        marker_text = new_marker;
        applied_set.insert(entry.filename.clone());
        report.applied.push(entry.filename.clone());
    }
    Ok(report)
}

pub fn apply_zip_bytes(
    target: &Path,
    entry: &PatchEntry,
    bytes: &[u8],
) -> Result<ApplyReport, String> {
    let mut load = |_: &PatchEntry| Ok(bytes.to_vec());
    apply_chain(target, std::slice::from_ref(entry), &mut load)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "comi-hd-patch-{tag}-{}",
            std::process::id()
        ));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    fn crc32(data: &[u8]) -> u32 {
        let mut crc = 0xffff_ffffu32;
        for &b in data {
            crc ^= b as u32;
            for _ in 0..8 {
                crc = if crc & 1 != 0 {
                    (crc >> 1) ^ 0xedb8_8320
                } else {
                    crc >> 1
                };
            }
        }
        !crc
    }

    fn build_zip(entries: &[(&str, &[u8])]) -> Vec<u8> {
        let mut out = Vec::new();
        let mut central = Vec::new();
        for (name, data) in entries {
            let offset = out.len() as u32;
            let name_bytes = name.as_bytes();
            out.extend_from_slice(&0x0403_4b50u32.to_le_bytes());
            out.extend_from_slice(&20u16.to_le_bytes());
            out.extend_from_slice(&0u16.to_le_bytes());
            out.extend_from_slice(&0u16.to_le_bytes());
            out.extend_from_slice(&0u16.to_le_bytes());
            out.extend_from_slice(&0u16.to_le_bytes());
            out.extend_from_slice(&crc32(data).to_le_bytes());
            out.extend_from_slice(&(data.len() as u32).to_le_bytes());
            out.extend_from_slice(&(data.len() as u32).to_le_bytes());
            out.extend_from_slice(&(name_bytes.len() as u16).to_le_bytes());
            out.extend_from_slice(&0u16.to_le_bytes());
            out.extend_from_slice(name_bytes);
            out.extend_from_slice(data);

            central.extend_from_slice(&0x0201_4b50u32.to_le_bytes());
            central.extend_from_slice(&((3u16 << 8) | 20).to_le_bytes());
            central.extend_from_slice(&20u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&crc32(data).to_le_bytes());
            central.extend_from_slice(&(data.len() as u32).to_le_bytes());
            central.extend_from_slice(&(data.len() as u32).to_le_bytes());
            central.extend_from_slice(&(name_bytes.len() as u16).to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&(0o100644u32 << 16).to_le_bytes());
            central.extend_from_slice(&offset.to_le_bytes());
            central.extend_from_slice(name_bytes);
        }
        let cd_offset = out.len() as u32;
        let count = entries.len() as u16;
        out.extend_from_slice(&central);
        out.extend_from_slice(&0x0605_4b50u32.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&count.to_le_bytes());
        out.extend_from_slice(&count.to_le_bytes());
        out.extend_from_slice(&(central.len() as u32).to_le_bytes());
        out.extend_from_slice(&cd_offset.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out
    }

    fn sums(entries: &[(&str, &[u8])]) -> String {
        let mut text = String::new();
        for (name, data) in entries {
            text.push_str(&format!("{}  {}\n", sha256_hex(data), name));
        }
        text
    }

    fn patch_zip(files: &[(&str, &[u8])], sums_text: Option<&str>) -> Vec<u8> {
        let mut entries: Vec<(&str, &[u8])> = Vec::new();
        let default_sums = sums(files);
        let sums_text = sums_text.unwrap_or(&default_sums);
        for (name, data) in files {
            entries.push((name, *data));
        }
        entries.push(("SHA256SUMS", sums_text.as_bytes()));
        build_zip(&entries)
    }

    fn entry(version: &str, filename: &str, zip: &[u8]) -> PatchEntry {
        PatchEntry {
            version: version.to_owned(),
            filename: filename.to_owned(),
            url: format!("https://example.invalid/{filename}"),
            size: zip.len() as u64,
            sha256: sha256_hex(zip),
        }
    }

    #[test]
    fn parses_patch_manifest_in_order_and_skips_comments() {
        let text = "# header\n\n1.0.9 | p1.zip | https://example.invalid/p1.zip | 12 | aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n1.0.10 | p2.zip | https://example.invalid/p2.zip | 34 | bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\n";
        let entries = parse_manifest(text).unwrap();
        assert_eq!(entries.len(), 2);
        assert_eq!(entries[0].filename, "p1.zip");
        assert_eq!(entries[1].filename, "p2.zip");
        assert_eq!(entries[1].size, 34);
        assert!(parse_manifest("bad line").unwrap_err().contains("line 1"));
        assert!(parse_manifest("v | ../x | u | 1 | aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa").is_err());
    }

    #[test]
    fn applies_patches_in_manifest_order_and_checks_sums() {
        let dir = temp_dir("order");
        let target = dir.join("hd");
        let first_data = b"first version\n";
        let second_data = b"second version\n";
        let zip1 = patch_zip(&[("hd/data.txt", first_data)], None);
        let zip2 = patch_zip(&[("hd/data.txt", second_data), ("hd/added.txt", b"new\n")], None);
        let entries = vec![entry("1.0.9", "p1.zip", &zip1), entry("1.0.10", "p2.zip", &zip2)];
        let mut loads = Vec::new();
        let mut load = |e: &PatchEntry| -> Result<Vec<u8>, String> {
            loads.push(e.filename.clone());
            if e.filename == "p1.zip" {
                Ok(zip1.clone())
            } else {
                Ok(zip2.clone())
            }
        };
        let report = apply_chain(&target, &entries, &mut load).unwrap();
        assert_eq!(report.applied_count(), 2);
        assert_eq!(loads, vec!["p1.zip", "p2.zip"]);
        assert_eq!(fs::read(target.join("data.txt")).unwrap(), second_data);
        assert_eq!(fs::read(target.join("added.txt")).unwrap(), b"new\n");
        let marker = fs::read_to_string(target.join(".patches")).unwrap();
        assert_eq!(marker.lines().collect::<Vec<_>>(), vec!["p1.zip", "p2.zip"]);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn second_run_applies_zero_patches() {
        let dir = temp_dir("second-run");
        let target = dir.join("hd");
        let data = b"only once\n";
        let zip = patch_zip(&[("hd/file.txt", data)], None);
        let entries = vec![entry("1.0.9", "p1.zip", &zip)];
        let mut load = |_: &PatchEntry| Ok(zip.clone());
        let first = apply_chain(&target, &entries, &mut load).unwrap();
        assert_eq!(first.applied_count(), 1);

        let mut second_load = |_: &PatchEntry| -> Result<Vec<u8>, String> {
            panic!("loader must not be called for already applied patches");
        };
        let second = apply_chain(&target, &entries, &mut second_load).unwrap();
        assert_eq!(second.applied_count(), 0);
        assert_eq!(second.skipped, vec!["p1.zip"]);
        assert_eq!(fs::read(target.join("file.txt")).unwrap(), data);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn wrong_file_hash_aborts_without_partial_apply() {
        let dir = temp_dir("bad-file-hash");
        let target = dir.join("hd");
        fs::create_dir_all(&target).unwrap();
        fs::write(target.join("existing.txt"), b"keep me\n").unwrap();
        let before: BTreeMap<String, Vec<u8>> = fs::read_dir(&target)
            .unwrap()
            .map(|e| {
                let e = e.unwrap();
                (
                    e.file_name().to_string_lossy().into_owned(),
                    fs::read(e.path()).unwrap(),
                )
            })
            .collect();
        let bad_sums = format!(
            "{}  hd/existing.txt\n{}  hd/new.txt\n",
            sha256_hex(b"wrong"),
            "0".repeat(64)
        );
        let zip = patch_zip(&[("hd/existing.txt", b"overwrite\n"), ("hd/new.txt", b"new\n")], Some(&bad_sums));
        let entries = vec![entry("1.0.9", "bad.zip", &zip)];
        let mut load = |_: &PatchEntry| Ok(zip.clone());
        let err = apply_chain(&target, &entries, &mut load).unwrap_err();
        assert!(err.contains("hash mismatch"), "{err}");
        assert!(err.contains("hd/existing.txt"), "{err}");
        let after: BTreeMap<String, Vec<u8>> = fs::read_dir(&target)
            .unwrap()
            .map(|e| {
                let e = e.unwrap();
                (
                    e.file_name().to_string_lossy().into_owned(),
                    fs::read(e.path()).unwrap(),
                )
            })
            .collect();
        assert_eq!(before, after);
        assert!(!target.join(".patches").exists());
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn missing_sum_aborts_without_partial_apply() {
        let dir = temp_dir("missing-sum");
        let target = dir.join("hd");
        fs::create_dir_all(&target).unwrap();
        fs::write(target.join("existing.txt"), b"keep me\n").unwrap();
        let zip = patch_zip(
            &[("hd/existing.txt", b"overwrite\n"), ("hd/new.txt", b"new\n")],
            Some(&format!("{}  hd/existing.txt\n", sha256_hex(b"overwrite\n"))),
        );
        let entries = vec![entry("1.0.9", "bad.zip", &zip)];
        let mut load = |_: &PatchEntry| Ok(zip.clone());
        let err = apply_chain(&target, &entries, &mut load).unwrap_err();
        assert!(err.contains("missing SHA256SUMS entry"), "{err}");
        assert!(err.contains("hd/new.txt"), "{err}");
        assert_eq!(fs::read(target.join("existing.txt")).unwrap(), b"keep me\n");
        assert!(!target.join("new.txt").exists());
        assert!(!target.join(".patches").exists());
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn wrong_zip_hash_aborts_without_apply() {
        let dir = temp_dir("bad-zip-hash");
        let target = dir.join("hd");
        let zip = patch_zip(&[("hd/file.txt", b"data\n")], None);
        let mut bad = entry("1.0.9", "p.zip", &zip);
        bad.sha256 = "f".repeat(64);
        let mut load = |_: &PatchEntry| Ok(zip.clone());
        let err = apply_chain(&target, &[bad], &mut load).unwrap_err();
        assert!(err.contains("zip sha256 mismatch"), "{err}");
        assert!(!target.join("file.txt").exists());
        assert!(!target.join(".patches").exists());
        let _ = fs::remove_dir_all(&dir);
    }
}
