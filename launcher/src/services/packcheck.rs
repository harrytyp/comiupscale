use std::fs;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

use sha2::{Digest, Sha256};

use super::json::{self, Json, obj};
use super::manifest::is_sha256;

pub const SCHEMA: u32 = 1;
pub const BASE_COMPONENTS: [&str; 2] = ["backgrounds", "objects"];

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct VideoInfo {
    pub files: u64,
    pub naming: String,
    pub suspect: Vec<String>,
}

impl Default for VideoInfo {
    fn default() -> Self {
        Self {
            files: 0,
            naming: "san".to_owned(),
            suspect: Vec::new(),
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct HdManifest {
    pub schema: u32,
    pub name: String,
    pub title: String,
    pub version: String,
    pub engine_min: String,
    pub scale: u32,
    pub created: String,
    pub rooms: u64,
    pub objects: u64,
    pub costumes: u64,
    pub videos: VideoInfo,
    pub manifest_sha256: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PackReport {
    pub rooms: u64,
    pub objects: u64,
    pub costumes: u64,
    pub videos: VideoInfo,
    pub scale: Option<u32>,
}

#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct ManifestOptions {
    pub name: Option<String>,
    pub title: Option<String>,
    pub version: Option<String>,
    pub engine_min: Option<String>,
    pub scale: Option<u32>,
    pub created: Option<String>,
}

fn sha256_hex(bytes: &[u8]) -> String {
    let digest = Sha256::digest(bytes);
    let mut out = String::with_capacity(64);
    for byte in digest {
        out.push_str(&format!("{byte:02x}"));
    }
    out
}

fn sort_json(value: &Json) -> Json {
    match value {
        Json::Arr(items) => Json::Arr(items.iter().map(sort_json).collect()),
        Json::Obj(fields) => {
            let mut sorted = fields.clone();
            sorted.sort_by(|a, b| a.0.cmp(&b.0));
            Json::Obj(
                sorted
                    .into_iter()
                    .map(|(key, value)| (key, sort_json(&value)))
                    .collect(),
            )
        }
        other => other.clone(),
    }
}

fn canonical(value: &Json) -> String {
    sort_json(value).to_string()
}

fn manifest_to_json(man: &HdManifest, include_hash: bool) -> Json {
    let video_suspect = Json::Arr(
        man.videos
            .suspect
            .iter()
            .cloned()
            .map(Json::Str)
            .collect(),
    );
    let mut fields = vec![
        ("schema".to_owned(), Json::Num(man.schema as f64)),
        ("name".to_owned(), Json::Str(man.name.clone())),
        ("title".to_owned(), Json::Str(man.title.clone())),
        ("version".to_owned(), Json::Str(man.version.clone())),
        ("engine_min".to_owned(), Json::Str(man.engine_min.clone())),
        ("scale".to_owned(), Json::Num(man.scale as f64)),
        ("created".to_owned(), Json::Str(man.created.clone())),
        ("rooms".to_owned(), Json::Num(man.rooms as f64)),
        ("objects".to_owned(), Json::Num(man.objects as f64)),
        ("costumes".to_owned(), Json::Num(man.costumes as f64)),
        (
            "videos".to_owned(),
            obj(vec![
                ("files", Json::Num(man.videos.files as f64)),
                ("naming", Json::Str(man.videos.naming.clone())),
                ("suspect", video_suspect),
            ]),
        ),
    ];
    if include_hash {
        if let Some(hash) = &man.manifest_sha256 {
            fields.push(("manifest_sha256".to_owned(), Json::Str(hash.clone())));
        }
    }
    Json::Obj(fields)
}

fn compute_manifest_hash(man: &HdManifest) -> String {
    let value = manifest_to_json(man, false);
    sha256_hex(canonical(&value).as_bytes())
}

fn int_field(value: &Json, key: &str, ctx: &str) -> Result<Option<u64>, String> {
    match value.get(key) {
        None | Some(Json::Null) => Ok(None),
        Some(Json::Num(n)) => {
            if !n.is_finite() || *n < 0.0 || n.fract() != 0.0 {
                return Err(format!("{ctx}: field `{key}` must be a non-negative integer"));
            }
            if *n > u64::MAX as f64 {
                return Err(format!("{ctx}: field `{key}` is out of range"));
            }
            Ok(Some(*n as u64))
        }
        Some(_) => Err(format!("{ctx}: field `{key}` must be a number")),
    }
}

fn req_str(value: &Json, key: &str, ctx: &str) -> Result<String, String> {
    value
        .str_field(key)
        .map(str::to_owned)
        .ok_or_else(|| format!("{ctx}: missing field `{key}`"))
}

fn opt_str(value: &Json, key: &str, ctx: &str) -> Result<Option<String>, String> {
    match value.get(key) {
        None | Some(Json::Null) => Ok(None),
        Some(Json::Str(s)) => Ok(Some(s.clone())),
        Some(_) => Err(format!("{ctx}: field `{key}` must be a string")),
    }
}

fn parse_videos(value: &Json, ctx: &str) -> Result<VideoInfo, String> {
    value
        .fields()
        .map_err(|e| format!("{ctx}: videos: {e}"))?;
    let files = int_field(value, "files", ctx)?.unwrap_or(0);
    let naming = opt_str(value, "naming", ctx)?.unwrap_or_else(|| "san".to_owned());
    let suspect = match value.get("suspect") {
        None | Some(Json::Null) => Vec::new(),
        Some(v) => v
            .arr()
            .map_err(|e| format!("{ctx}: videos.suspect: {e}"))?
            .iter()
            .map(|item| match item {
                Json::Str(s) => Ok(s.clone()),
                _ => Err(format!("{ctx}: videos.suspect must contain strings")),
            })
            .collect::<Result<Vec<_>, _>>()?,
    };
    Ok(VideoInfo {
        files,
        naming,
        suspect,
    })
}

pub fn parse_hd_json(text: &str) -> Result<HdManifest, String> {
    let root = json::parse(text).map_err(|e| format!("hd.json: {e}"))?;
    let ctx = "hd.json";
    let schema_u64 = int_field(&root, "schema", ctx)?
        .ok_or_else(|| format!("{ctx}: missing field `schema`"))?;
    let schema = u32::try_from(schema_u64)
        .map_err(|_| format!("{ctx}: schema {schema_u64} is out of range"))?;
    if schema != SCHEMA {
        return Err(format!("{ctx}: unsupported schema {schema}, expected {SCHEMA}"));
    }
    let name = req_str(&root, "name", ctx)?;
    let title = req_str(&root, "title", ctx)?;
    let version = req_str(&root, "version", ctx)?;
    let scale_u64 = int_field(&root, "scale", ctx)?
        .ok_or_else(|| format!("{ctx}: missing field `scale`"))?;
    if scale_u64 == 0 {
        return Err(format!("{ctx}: scale must be at least 1"));
    }
    let scale = u32::try_from(scale_u64)
        .map_err(|_| format!("{ctx}: scale {scale_u64} is out of range"))?;
    let engine_min = opt_str(&root, "engine_min", ctx)?.unwrap_or_default();
    let created = opt_str(&root, "created", ctx)?.unwrap_or_default();
    let rooms = int_field(&root, "rooms", ctx)?.unwrap_or(0);
    let objects = int_field(&root, "objects", ctx)?.unwrap_or(0);
    let costumes = int_field(&root, "costumes", ctx)?.unwrap_or(0);
    let videos = match root.get("videos") {
        None | Some(Json::Null) => VideoInfo::default(),
        Some(value) => parse_videos(value, ctx)?,
    };
    let manifest_sha256 = match opt_str(&root, "manifest_sha256", ctx)? {
        Some(expected) => {
            if !is_sha256(&expected) {
                return Err(format!("{ctx}: invalid manifest_sha256 {expected:?}"));
            }
            let fields = root
                .fields()
                .map_err(|e| format!("{ctx}: {e}"))?
                .iter()
                .filter(|(key, _)| key != "manifest_sha256")
                .cloned()
                .collect();
            let without = Json::Obj(fields);
            let actual = sha256_hex(canonical(&without).as_bytes());
            if actual != expected {
                return Err(format!(
                    "{ctx}: manifest_sha256 mismatch: expected {expected}, got {actual}"
                ));
            }
            Some(expected)
        }
        None => None,
    };
    Ok(HdManifest {
        schema,
        name,
        title,
        version,
        engine_min,
        scale,
        created,
        rooms,
        objects,
        costumes,
        videos,
        manifest_sha256,
    })
}

pub fn read_hd_json(path: &Path) -> Result<HdManifest, String> {
    let text = fs::read_to_string(path)
        .map_err(|e| format!("hd.json: cannot read {}: {e}", path.display()))?;
    parse_hd_json(&text)
}

pub fn write_manifest(path: &Path, man: &HdManifest) -> Result<(), String> {
    let mut to_write = man.clone();
    if to_write.schema != SCHEMA {
        return Err(format!(
            "hd.json: unsupported schema {}, expected {SCHEMA}",
            to_write.schema
        ));
    }
    if to_write.name.trim().is_empty() {
        return Err("hd.json: name is empty".to_owned());
    }
    if to_write.title.trim().is_empty() {
        return Err("hd.json: title is empty".to_owned());
    }
    if to_write.version.trim().is_empty() {
        return Err("hd.json: version is empty".to_owned());
    }
    if to_write.scale == 0 {
        return Err("hd.json: scale must be at least 1".to_owned());
    }
    to_write.manifest_sha256 = Some(compute_manifest_hash(&to_write));
    let value = manifest_to_json(&to_write, true);
    let text = format!("{}\n", value.to_string());
    if let Some(parent) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
        fs::create_dir_all(parent)
            .map_err(|e| format!("hd.json: cannot create {}: {e}", parent.display()))?;
    }
    let tmp = path.with_file_name(format!(
        "{}.tmp",
        path.file_name()
            .and_then(|n| n.to_str())
            .ok_or_else(|| format!("hd.json: bad path {}", path.display()))?
    ));
    fs::write(&tmp, text.as_bytes())
        .map_err(|e| format!("hd.json: cannot write {}: {e}", tmp.display()))?;
    fs::rename(&tmp, path).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        format!("hd.json: cannot rename {} to {}: {e}", tmp.display(), path.display())
    })
}

fn is_png(path: &Path) -> bool {
    path.extension()
        .and_then(|ext| ext.to_str())
        .map(|ext| ext.eq_ignore_ascii_case("png"))
        .unwrap_or(false)
}

fn collect_pngs(root: &Path, recursive: bool) -> Result<Vec<PathBuf>, String> {
    if !root.exists() {
        return Ok(Vec::new());
    }
    if !root.is_dir() {
        return Err(format!("pack: {} is not a directory", root.display()));
    }
    let mut entries: Vec<_> = fs::read_dir(root)
        .map_err(|e| format!("pack: cannot read {}: {e}", root.display()))?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| format!("pack: cannot read {}: {e}", root.display()))?;
    entries.sort_by_key(|e| e.file_name());
    let mut out = Vec::new();
    for entry in entries {
        let path = entry.path();
        let meta = fs::symlink_metadata(&path)
            .map_err(|e| format!("pack: cannot inspect {}: {e}", path.display()))?;
        if meta.is_dir() {
            if recursive {
                out.extend(collect_pngs(&path, true)?);
            }
        } else if meta.is_file() && is_png(&path) {
            out.push(path);
        }
    }
    Ok(out)
}

fn png_dimensions(path: &Path) -> Result<(u32, u32), String> {
    let bytes = fs::read(path)
        .map_err(|e| format!("pack: cannot read PNG {}: {e}", path.display()))?;
    const SIG: [u8; 8] = [0x89, b'P', b'N', b'G', 0x0d, 0x0a, 0x1a, 0x0a];
    if bytes.len() < 24 || bytes[..8] != SIG || &bytes[12..16] != b"IHDR" {
        return Err(format!("pack: invalid PNG file {}", path.display()));
    }
    let width = u32::from_be_bytes([bytes[16], bytes[17], bytes[18], bytes[19]]);
    let height = u32::from_be_bytes([bytes[20], bytes[21], bytes[22], bytes[23]]);
    if width == 0 || height == 0 {
        return Err(format!("pack: invalid PNG dimensions in {}", path.display()));
    }
    Ok((width, height))
}

fn required_pngs(pack_dir: &Path, component: &str) -> Result<Vec<PathBuf>, String> {
    let dir = pack_dir.join(component);
    if !dir.is_dir() {
        return Err(format!(
            "pack: missing base component `{component}`: folder {} not found",
            dir.display()
        ));
    }
    let pngs = collect_pngs(&dir, false)?;
    if pngs.is_empty() {
        return Err(format!(
            "pack: missing base component `{component}`: no PNG files in {}",
            dir.display()
        ));
    }
    for path in &pngs {
        png_dimensions(path)?;
    }
    Ok(pngs)
}

fn is_room_background(path: &Path) -> bool {
    let Some(name) = path.file_name().and_then(|n| n.to_str()) else {
        return false;
    };
    let bytes = name.as_bytes();
    bytes.len() >= 5
        && bytes[..4].iter().all(|b| b.is_ascii_digit())
        && bytes[4] == b'_'
}

fn suspect_video_name(name: &str) -> bool {
    let lower = name.to_ascii_lowercase();
    let Some(stem) = lower.strip_suffix(".mp4") else {
        return false;
    };
    for lang in ["de", "en", "es", "fr", "it"] {
        for sep in ['_', '-'] {
            let marker = format!("{sep}{lang}");
            if let Some(pos) = stem.rfind(&marker) {
                let tail = &stem[pos + marker.len()..];
                if tail.is_empty() {
                    return true;
                }
                if tail.len() > 1
                    && (tail.starts_with('_') || tail.starts_with('-'))
                    && tail[1..].chars().all(|c| c.is_ascii_digit())
                {
                    return true;
                }
            }
        }
    }
    false
}

fn video_info(videos_dir: &Path) -> Result<VideoInfo, String> {
    if !videos_dir.exists() {
        return Ok(VideoInfo::default());
    }
    if !videos_dir.is_dir() {
        return Err(format!(
            "pack: videos component {} is not a directory",
            videos_dir.display()
        ));
    }
    let mut entries: Vec<_> = fs::read_dir(videos_dir)
        .map_err(|e| format!("pack: cannot read {}: {e}", videos_dir.display()))?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| format!("pack: cannot read {}: {e}", videos_dir.display()))?;
    entries.sort_by_key(|e| e.file_name());
    let mut files = 0u64;
    let mut suspect = Vec::new();
    for entry in entries {
        let path = entry.path();
        if path.is_file() {
            files += 1;
            let name = entry.file_name().to_string_lossy().into_owned();
            if suspect_video_name(&name) {
                suspect.push(name);
            }
        }
    }
    Ok(VideoInfo {
        files,
        naming: "san".to_owned(),
        suspect,
    })
}

fn detect_scale(backgrounds: &[PathBuf]) -> Result<Option<u32>, String> {
    for path in backgrounds.iter().take(3) {
        let (width, _) = png_dimensions(path)?;
        for scale in [4u32, 3, 2] {
            if width % scale == 0 && matches!(width / scale, 320 | 640 | 1280) {
                return Ok(Some(scale));
            }
        }
    }
    Ok(None)
}

pub fn inspect_pack(pack_dir: &Path) -> Result<PackReport, String> {
    let backgrounds = required_pngs(pack_dir, "backgrounds")?;
    let objects = required_pngs(pack_dir, "objects")?;
    let costumes_dir = pack_dir.join("costumes");
    let costumes = if costumes_dir.exists() {
        collect_pngs(&costumes_dir, true)?
    } else {
        Vec::new()
    };
    let rooms = backgrounds
        .iter()
        .filter(|path| is_room_background(path))
        .count() as u64;
    let videos = video_info(&pack_dir.join("videos"))?;
    let scale = detect_scale(&backgrounds)?;
    Ok(PackReport {
        rooms,
        objects: objects.len() as u64,
        costumes: costumes.len() as u64,
        videos,
        scale,
    })
}

fn today_utc() -> String {
    let days = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| (d.as_secs() / 86_400) as i64)
        .unwrap_or(0);
    let z = days + 719_468;
    let era = if z >= 0 { z } else { z - 146_096 } / 146_097;
    let doe = z - era * 146_097;
    let yoe = (doe - doe / 1_460 + doe / 36_524 - doe / 146_096) / 365;
    let y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = mp + if mp < 10 { 3 } else { -9 };
    let y = y + if m <= 2 { 1 } else { 0 };
    format!("{y:04}-{m:02}-{d:02}")
}

pub fn build_manifest(pack_dir: &Path, options: &ManifestOptions) -> Result<HdManifest, String> {
    let report = inspect_pack(pack_dir)?;
    let fallback_name = pack_dir
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or("pack")
        .to_owned();
    let name = options.name.clone().unwrap_or(fallback_name);
    let title = options.title.clone().unwrap_or_else(|| name.clone());
    let version = options.version.clone().unwrap_or_else(|| "0.0.0".to_owned());
    let engine_min = options.engine_min.clone().unwrap_or_default();
    let created = options.created.clone().unwrap_or_else(today_utc);
    let scale = match options.scale {
        Some(0) => return Err("hd.json: scale must be at least 1".to_owned()),
        Some(scale) => scale,
        None => report.scale.ok_or_else(|| {
            "hd.json: cannot detect scale from backgrounds PNGs; pass an explicit scale".to_owned()
        })?,
    };
    let mut manifest = HdManifest {
        schema: SCHEMA,
        name,
        title,
        version,
        engine_min,
        scale,
        created,
        rooms: report.rooms,
        objects: report.objects,
        costumes: report.costumes,
        videos: report.videos,
        manifest_sha256: None,
    };
    manifest.manifest_sha256 = Some(compute_manifest_hash(&manifest));
    Ok(manifest)
}

pub fn write_hd_json(pack_dir: &Path, options: &ManifestOptions) -> Result<HdManifest, String> {
    let manifest = build_manifest(pack_dir, options)?;
    write_manifest(&pack_dir.join("hd.json"), &manifest)?;
    Ok(manifest)
}

pub fn validate_pack(pack_dir: &Path, manifest: &HdManifest) -> Result<PackReport, String> {
    if manifest.schema != SCHEMA {
        return Err(format!(
            "pack: unsupported hd.json schema {}, expected {SCHEMA}",
            manifest.schema
        ));
    }
    if manifest.name.trim().is_empty() {
        return Err("pack: hd.json name is empty".to_owned());
    }
    if manifest.title.trim().is_empty() {
        return Err("pack: hd.json title is empty".to_owned());
    }
    if manifest.version.trim().is_empty() {
        return Err("pack: hd.json version is empty".to_owned());
    }
    if manifest.scale == 0 {
        return Err("pack: hd.json scale must be at least 1".to_owned());
    }
    let report = inspect_pack(pack_dir)?;
    if manifest.rooms != 0 && manifest.rooms != report.rooms {
        return Err(format!(
            "pack: rooms mismatch: hd.json {}, directory {}",
            manifest.rooms, report.rooms
        ));
    }
    if manifest.objects != 0 && manifest.objects != report.objects {
        return Err(format!(
            "pack: objects mismatch: hd.json {}, directory {}",
            manifest.objects, report.objects
        ));
    }
    if manifest.costumes != 0 && manifest.costumes != report.costumes {
        return Err(format!(
            "pack: costumes mismatch: hd.json {}, directory {}",
            manifest.costumes, report.costumes
        ));
    }
    if let Some(detected) = report.scale {
        if detected != manifest.scale {
            return Err(format!(
                "pack: scale mismatch: hd.json {}, backgrounds {}",
                manifest.scale, detected
            ));
        }
    }
    if manifest.videos.files != 0 && manifest.videos.files != report.videos.files {
        return Err(format!(
            "pack: videos mismatch: hd.json {}, directory {}",
            manifest.videos.files, report.videos.files
        ));
    }
    if !manifest.videos.suspect.is_empty() {
        return Err(format!(
            "pack: video names with language suffix (expected SAN names): {}",
            manifest.videos.suspect.join(", ")
        ));
    }
    if !report.videos.suspect.is_empty() {
        return Err(format!(
            "pack: video names with language suffix (expected SAN names): {}",
            report.videos.suspect.join(", ")
        ));
    }
    Ok(report)
}

pub fn check_pack(pack_dir: &Path) -> Result<PackReport, String> {
    let manifest = read_hd_json(&pack_dir.join("hd.json"))?;
    validate_pack(pack_dir, &manifest)
}

pub fn check_byod_pack(pack_dir: &Path) -> Result<PackReport, String> {
    inspect_pack(pack_dir)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "comi-hd-packcheck-{tag}-{}",
            std::process::id()
        ));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    fn png_bytes(width: u32, height: u32) -> Vec<u8> {
        let mut out = Vec::new();
        out.extend_from_slice(&[0x89, b'P', b'N', b'G', 0x0d, 0x0a, 0x1a, 0x0a]);
        out.extend_from_slice(&13u32.to_be_bytes());
        out.extend_from_slice(b"IHDR");
        out.extend_from_slice(&width.to_be_bytes());
        out.extend_from_slice(&height.to_be_bytes());
        out.extend_from_slice(&[8, 6, 0, 0, 0]);
        out.extend_from_slice(&[0, 0, 0, 0]);
        out
    }

    fn write_png(path: &Path, width: u32, height: u32) {
        if let Some(parent) = path.parent() {
            fs::create_dir_all(parent).unwrap();
        }
        fs::write(path, png_bytes(width, height)).unwrap();
    }

    fn sample_pack(tag: &str) -> PathBuf {
        let dir = temp_dir(tag).join("pack");
        write_png(&dir.join("backgrounds/0001_start.png"), 1280, 960);
        write_png(&dir.join("backgrounds/0002_room.png"), 1280, 960);
        write_png(&dir.join("objects/obj_1.png"), 256, 192);
        write_png(&dir.join("objects/obj_2.png"), 256, 192);
        write_png(&dir.join("costumes/costume_1.png"), 320, 240);
        dir
    }

    #[test]
    fn writes_reads_and_checks_hd_json_with_counts() {
        let dir = sample_pack("roundtrip");
        let options = ManifestOptions {
            name: Some("byod-own".to_owned()),
            title: Some("Own HD Pack".to_owned()),
            version: Some("1.2.3".to_owned()),
            engine_min: Some("2026.2.1".to_owned()),
            scale: None,
            created: Some("2026-12-15".to_owned()),
        };
        let written = write_hd_json(&dir, &options).unwrap();
        assert_eq!(written.name, "byod-own");
        assert_eq!(written.title, "Own HD Pack");
        assert_eq!(written.version, "1.2.3");
        assert_eq!(written.scale, 4);
        assert_eq!(written.rooms, 2);
        assert_eq!(written.objects, 2);
        assert_eq!(written.costumes, 1);
        assert!(written.manifest_sha256.is_some());

        let read = read_hd_json(&dir.join("hd.json")).unwrap();
        assert_eq!(read, written);
        let report = check_pack(&dir).unwrap();
        assert_eq!(report.rooms, 2);
        assert_eq!(report.objects, 2);
        assert_eq!(report.costumes, 1);
        assert_eq!(report.scale, Some(4));

        let mut changed = read.clone();
        changed.rooms = 99;
        let err = validate_pack(&dir, &changed).unwrap_err();
        assert!(err.contains("rooms mismatch"), "{err}");
        let _ = fs::remove_dir_all(dir.parent().unwrap());
    }

    #[test]
    fn missing_base_folder_reports_component_name() {
        let dir = temp_dir("missing-base");
        let pack = dir.join("pack");
        write_png(&pack.join("objects/obj.png"), 256, 192);
        let err = write_hd_json(&pack, &ManifestOptions::default()).unwrap_err();
        assert!(err.contains("backgrounds"), "{err}");

        let pack2 = dir.join("pack2");
        write_png(&pack2.join("backgrounds/0001_start.png"), 1280, 960);
        let err = write_hd_json(&pack2, &ManifestOptions::default()).unwrap_err();
        assert!(err.contains("objects"), "{err}");
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn accepts_byod_folder_with_own_hd_pngs() {
        let dir = temp_dir("byod-good");
        let pack = dir.join("my_byod");
        write_png(&pack.join("backgrounds/0001_start.png"), 1280, 960);
        write_png(&pack.join("objects/obj.png"), 512, 384);
        let report = check_byod_pack(&pack).unwrap();
        assert_eq!(report.rooms, 1);
        assert_eq!(report.objects, 1);
        assert_eq!(report.scale, Some(4));
        let manifest = write_hd_json(&pack, &ManifestOptions::default()).unwrap();
        assert_eq!(manifest.name, "my_byod");
        assert_eq!(manifest.rooms, 1);
        assert_eq!(manifest.objects, 1);
        check_pack(&pack).unwrap();
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn rejects_incomplete_byod_folder_with_named_reason() {
        let dir = temp_dir("byod-bad");
        let pack = dir.join("missing_objects");
        write_png(&pack.join("backgrounds/0001_start.png"), 1280, 960);
        let err = check_byod_pack(&pack).unwrap_err();
        assert!(err.contains("objects"), "{err}");

        let pack2 = dir.join("empty_backgrounds");
        fs::create_dir_all(pack2.join("backgrounds")).unwrap();
        write_png(&pack2.join("objects/obj.png"), 512, 384);
        let err = check_byod_pack(&pack2).unwrap_err();
        assert!(err.contains("backgrounds"), "{err}");

        let pack3 = dir.join("broken_png");
        fs::create_dir_all(pack3.join("backgrounds")).unwrap();
        fs::write(pack3.join("backgrounds/0001_start.png"), b"not a png").unwrap();
        write_png(&pack3.join("objects/obj.png"), 512, 384);
        let err = check_byod_pack(&pack3).unwrap_err();
        assert!(err.contains("backgrounds"), "{err}");
        assert!(err.contains("invalid PNG"), "{err}");
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn rejects_suspect_video_names_and_bad_manifest_hash() {
        let dir = temp_dir("videos");
        let pack = dir.join("pack");
        write_png(&pack.join("backgrounds/0001_start.png"), 1280, 960);
        write_png(&pack.join("objects/obj.png"), 256, 192);
        fs::create_dir_all(pack.join("videos")).unwrap();
        fs::write(pack.join("videos/intro_de.mp4"), b"video").unwrap();
        write_png(&dir.join("pack/backgrounds/0002_room.png"), 1280, 960);
        let manifest = write_hd_json(&pack, &ManifestOptions::default()).unwrap();
        assert_eq!(manifest.videos.files, 1);
        assert_eq!(manifest.videos.suspect, vec!["intro_de.mp4"]);
        let err = check_pack(&pack).unwrap_err();
        assert!(err.contains("language suffix"), "{err}");
        assert!(err.contains("intro_de.mp4"), "{err}");

        let mut broken = fs::read_to_string(pack.join("hd.json")).unwrap();
        broken = broken.replace("\"version\":\"0.0.0\"", "\"version\":\"9.9.9\"");
        fs::write(pack.join("hd.json"), broken).unwrap();
        let err = read_hd_json(&pack.join("hd.json")).unwrap_err();
        assert!(err.contains("manifest_sha256 mismatch"), "{err}");
        let _ = fs::remove_dir_all(&dir);
    }
}
