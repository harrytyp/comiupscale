//! Sichere Archive: ZIP und tar.gz entpacken, mit Pfad-, Symlink-, Doppel- und
//! Groessenabwehr. Entpackt in ein Nachbarverzeichnis und benennt erst bei Erfolg um.

use std::collections::HashSet;
use std::fs;
use std::io::Read;
use std::path::{Path, PathBuf};

use flate2::read::{DeflateDecoder, GzDecoder};

#[derive(Clone, Copy, Debug)]
pub struct Limits {
    pub max_entries: usize,
    pub max_total_bytes: u64,
    pub max_entry_bytes: u64,
}

impl Default for Limits {
    fn default() -> Self {
        Self {
            max_entries: 200_000,
            max_total_bytes: 20 * 1024 * 1024 * 1024,
            max_entry_bytes: 4 * 1024 * 1024 * 1024,
        }
    }
}

fn is_windows_reserved(part: &str) -> bool {
    let base = part.split('.').next().unwrap_or(part).to_ascii_uppercase();
    matches!(
        base.as_str(),
        "CON" | "PRN" | "AUX" | "NUL" | "COM1" | "COM2" | "COM3" | "COM4" | "COM5" | "COM6"
            | "COM7" | "COM8" | "COM9" | "LPT1" | "LPT2" | "LPT3" | "LPT4" | "LPT5" | "LPT6"
            | "LPT7" | "LPT8" | "LPT9"
    )
}

fn safe_rel(name: &str, what: &str) -> Result<PathBuf, String> {
    if name.is_empty() {
        return Err(format!("{what}: empty entry name"));
    }
    if name.contains('\0') {
        return Err(format!("{what}: entry name contains NUL"));
    }
    if name.starts_with('/') || name.starts_with('\\') {
        return Err(format!("{what}: absolute entry name {name:?}"));
    }
    let mut out = PathBuf::new();
    for part in name.split(['/', '\\']) {
        match part {
            "" | "." => continue,
            ".." => return Err(format!("{what}: entry {name:?} escapes the target directory")),
            part => {
                if part.contains(':') {
                    return Err(format!("{what}: entry {name:?} has a drive prefix"));
                }
                if part.ends_with('.') || part.ends_with(' ') {
                    return Err(format!("{what}: entry {name:?} ends with dot or space"));
                }
                if is_windows_reserved(part) {
                    return Err(format!(
                        "{what}: entry {name:?} uses a reserved Windows name"
                    ));
                }
                out.push(part);
            }
        }
    }
    if out.as_os_str().is_empty() {
        return Err(format!("{what}: empty entry path for {name:?}"));
    }
    Ok(out)
}

fn u16_at(b: &[u8], o: usize) -> Result<u16, String> {
    b.get(o..o + 2)
        .map(|s| u16::from_le_bytes([s[0], s[1]]))
        .ok_or_else(|| "archive truncated".to_owned())
}

fn u32_at(b: &[u8], o: usize) -> Result<u32, String> {
    b.get(o..o + 4)
        .map(|s| u32::from_le_bytes([s[0], s[1], s[2], s[3]]))
        .ok_or_else(|| "archive truncated".to_owned())
}

struct Planned {
    rel: PathBuf,
    is_dir: bool,
    data_start: usize,
    comp_size: usize,
    uncomp_size: u64,
    method: u16,
}

fn extract_planned(
    bytes: &[u8],
    planned: &[Planned],
    dest: &Path,
) -> Result<Vec<String>, String> {
    if dest.exists() {
        return Err(format!("target {} already exists", dest.display()));
    }
    let tmp = dest.with_file_name(format!(
        "{}.tmp-{}",
        dest.file_name().and_then(|n| n.to_str()).unwrap_or("target"),
        std::process::id()
    ));
    let _ = fs::remove_dir_all(&tmp);
    let result = (|| -> Result<Vec<String>, String> {
        fs::create_dir_all(&tmp).map_err(|e| format!("cannot create {}: {e}", tmp.display()))?;
        let mut names = Vec::new();
        for entry in planned {
            let target = tmp.join(&entry.rel);
            if entry.is_dir {
                fs::create_dir_all(&target)
                    .map_err(|e| format!("cannot create {}: {e}", target.display()))?;
                continue;
            }
            if let Some(parent) = target.parent() {
                fs::create_dir_all(parent)
                    .map_err(|e| format!("cannot create {}: {e}", parent.display()))?;
            }
            let mut data = Vec::with_capacity(entry.uncomp_size as usize);
            match entry.method {
                0 => {
                    let end = entry.data_start + entry.comp_size;
                    let slice = bytes
                        .get(entry.data_start..end)
                        .ok_or("archive data out of bounds")?;
                    data.extend_from_slice(slice);
                }
                8 => {
                    let end = entry.data_start + entry.comp_size;
                    let slice = bytes
                        .get(entry.data_start..end)
                        .ok_or("archive data out of bounds")?;
                    let mut decoder = DeflateDecoder::new(slice);
                    decoder
                        .read_to_end(&mut data)
                        .map_err(|e| format!("deflate error in {:?}: {e}", entry.rel))?;
                }
                other => return Err(format!("unsupported compression method {other}")),
            }
            if data.len() as u64 != entry.uncomp_size {
                return Err(format!(
                    "size mismatch for {:?}: got {}, declared {}",
                    entry.rel,
                    data.len(),
                    entry.uncomp_size
                ));
            }
            fs::write(&target, &data)
                .map_err(|e| format!("cannot write {}: {e}", target.display()))?;
            names.push(entry.rel.to_string_lossy().into_owned());
        }
        fs::rename(&tmp, dest)
            .map_err(|e| format!("cannot move into {}: {e}", dest.display()))?;
        Ok(names)
    })();
    if result.is_err() {
        let _ = fs::remove_dir_all(&tmp);
    }
    result
}

pub fn extract_zip(bytes: &[u8], dest: &Path, limits: Limits) -> Result<Vec<String>, String> {
    let eocd = find_eocd(bytes).ok_or("zip end record not found")?;
    let entries_total = u16_at(bytes, eocd + 10)? as usize;
    let cd_offset = u32_at(bytes, eocd + 16)? as usize;
    if entries_total == 0xFFFF || cd_offset == 0xFFFF_FFFF {
        return Err("zip64 archives are not supported".to_owned());
    }
    if entries_total > limits.max_entries {
        return Err(format!(
            "archive has {entries_total} entries, limit {}",
            limits.max_entries
        ));
    }
    let mut pos = cd_offset;
    let mut seen = HashSet::new();
    let mut total: u64 = 0;
    let mut planned = Vec::new();
    for _ in 0..entries_total {
        if u32_at(bytes, pos)? != 0x0201_4b50 {
            return Err("bad central directory signature".to_owned());
        }
        let made_by = u16_at(bytes, pos + 4)?;
        let flags = u16_at(bytes, pos + 8)?;
        let method = u16_at(bytes, pos + 10)?;
        let comp_size = u32_at(bytes, pos + 20)? as u64;
        let uncomp_size = u32_at(bytes, pos + 24)? as u64;
        let name_len = u16_at(bytes, pos + 28)? as usize;
        let extra_len = u16_at(bytes, pos + 30)? as usize;
        let comment_len = u16_at(bytes, pos + 32)? as usize;
        let ext_attr = u32_at(bytes, pos + 38)?;
        let local_offset = u32_at(bytes, pos + 42)? as usize;
        let name_bytes = bytes
            .get(pos + 46..pos + 46 + name_len)
            .ok_or("zip name out of bounds")?;
        let name = std::str::from_utf8(name_bytes).map_err(|_| "zip name is not UTF-8")?;
        if flags & 0x0001 != 0 {
            return Err(format!("entry {name:?} is encrypted"));
        }
        let is_symlink = (made_by >> 8) == 3 && ((ext_attr >> 16) & 0o170000) == 0o120000;
        if is_symlink {
            return Err(format!("entry {name:?} is a symlink"));
        }
        let is_dir = name.ends_with('/');
        let rel = safe_rel(name, "zip")?;
        if !seen.insert(rel.clone()) {
            return Err(format!("zip has duplicate entry {name:?}"));
        }
        if uncomp_size > limits.max_entry_bytes {
            return Err(format!("entry {name:?} is too large: {uncomp_size} bytes"));
        }
        total = total.saturating_add(uncomp_size);
        if total > limits.max_total_bytes {
            return Err(format!("uncompressed archive too large: {total} bytes"));
        }
        if comp_size > bytes.len() as u64 {
            return Err(format!("entry {name:?} points outside the archive"));
        }
        if u32_at(bytes, local_offset)? != 0x0403_4b50 {
            return Err("bad local file header".to_owned());
        }
        let local_name_len = u16_at(bytes, local_offset + 26)? as usize;
        let local_extra_len = u16_at(bytes, local_offset + 28)? as usize;
        let data_start = local_offset + 30 + local_name_len + local_extra_len;
        if data_start + comp_size as usize > bytes.len() {
            return Err(format!("entry {name:?} data out of bounds"));
        }
        planned.push(Planned {
            rel,
            is_dir,
            data_start,
            comp_size: comp_size as usize,
            uncomp_size,
            method,
        });
        pos += 46 + name_len + extra_len + comment_len;
    }
    extract_planned(bytes, &planned, dest)
}

fn find_eocd(bytes: &[u8]) -> Option<usize> {
    if bytes.len() < 22 {
        return None;
    }
    let start = bytes.len().saturating_sub(22 + 65535);
    (start..=bytes.len() - 22)
        .rev()
        .find(|&i| bytes[i..i + 4] == [0x50, 0x4b, 0x05, 0x06])
}

struct TarEntry {
    rel: PathBuf,
    is_dir: bool,
    data_start: usize,
    size: usize,
}

fn cstr(bytes: &[u8]) -> String {
    let end = bytes.iter().position(|&b| b == 0).unwrap_or(bytes.len());
    String::from_utf8_lossy(&bytes[..end]).into_owned()
}

fn octal(field: &[u8]) -> Result<u64, String> {
    let text = cstr(field);
    let text = text.trim();
    if text.is_empty() {
        return Ok(0);
    }
    u64::from_str_radix(text, 8).map_err(|_| format!("bad tar size {text:?}"))
}

/// Extracts a gzip-compressed tar archive.
pub fn extract_tar_gz(bytes: &[u8], dest: &Path, limits: Limits) -> Result<Vec<String>, String> {
    let mut decoded = Vec::new();
    let mut decoder = GzDecoder::new(bytes).take(limits.max_total_bytes + 1);
    decoder
        .read_to_end(&mut decoded)
        .map_err(|e| format!("gzip error: {e}"))?;
    if decoded.len() as u64 > limits.max_total_bytes {
        return Err(format!(
            "uncompressed archive too large (limit {} bytes)",
            limits.max_total_bytes
        ));
    }
    let mut entries = Vec::new();
    let mut seen = HashSet::new();
    let mut pos = 0usize;
    let mut long_name: Option<String> = None;
    let mut total = 0u64;
    while pos + 512 <= decoded.len() {
        let header = &decoded[pos..pos + 512];
        if header.iter().all(|&b| b == 0) {
            break;
        }
        let name_field = cstr(&header[0..100]);
        let prefix = cstr(&header[345..500]);
        let size = octal(&header[124..136])? as usize;
        let typeflag = header[156];
        let data_start = pos + 512;
        let padded = (size + 511) / 512 * 512;
        if data_start + padded > decoded.len() {
            return Err("tar entry data out of bounds".to_owned());
        }
        pos = data_start + padded;
        match typeflag {
            b'L' => {
                long_name = Some(cstr(&decoded[data_start..data_start + size]));
                continue;
            }
            b'x' | b'g' => continue,
            b'0' | 0 => {}
            b'5' => {}
            b'2' | b'1' => return Err(format!("tar entry {name_field:?} is a link")),
            other => return Err(format!("unsupported tar entry type {:?}", other as char)),
        }
        let full_name = long_name.take().unwrap_or_else(|| {
            if prefix.is_empty() {
                name_field
            } else {
                format!("{prefix}/{name_field}")
            }
        });
        let is_dir = typeflag == b'5';
        let rel = safe_rel(&full_name, "tar")?;
        if !seen.insert(rel.clone()) {
            return Err(format!("tar has duplicate entry {full_name:?}"));
        }
        if entries.len() >= limits.max_entries {
            return Err(format!("archive has too many entries (limit {})", limits.max_entries));
        }
        if size as u64 > limits.max_entry_bytes {
            return Err(format!("entry {full_name:?} is too large: {size} bytes"));
        }
        total += size as u64;
        if total > limits.max_total_bytes {
            return Err(format!("uncompressed archive too large: {total} bytes"));
        }
        entries.push(TarEntry {
            rel,
            is_dir,
            data_start,
            size,
        });
    }
    let planned: Vec<Planned> = entries
        .into_iter()
        .map(|e| Planned {
            rel: e.rel,
            is_dir: e.is_dir,
            data_start: e.data_start,
            comp_size: e.size,
            uncomp_size: e.size as u64,
            method: 0,
        })
        .collect();
    extract_planned(&decoded, &planned, dest)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Write;

    /// Builds a stored-method ZIP with the given entries (name, data, symlink flag).
    fn build_zip(entries: &[(&str, &[u8], bool)]) -> Vec<u8> {
        let mut out = Vec::new();
        let mut central = Vec::new();
        for (name, data, symlink) in entries {
            let offset = out.len() as u32;
            let name_bytes = name.as_bytes();
            out.extend_from_slice(&0x0403_4b50u32.to_le_bytes());
            out.extend_from_slice(&20u16.to_le_bytes());
            out.extend_from_slice(&0u16.to_le_bytes());
            out.extend_from_slice(&0u16.to_le_bytes()); // stored
            out.extend_from_slice(&0u32.to_le_bytes());
            out.extend_from_slice(&(crc32(data)).to_le_bytes());
            out.extend_from_slice(&(data.len() as u32).to_le_bytes());
            out.extend_from_slice(&(data.len() as u32).to_le_bytes());
            out.extend_from_slice(&(name_bytes.len() as u16).to_le_bytes());
            out.extend_from_slice(&0u16.to_le_bytes());
            out.extend_from_slice(name_bytes);
            out.extend_from_slice(data);

            central.extend_from_slice(&0x0201_4b50u32.to_le_bytes());
            central.extend_from_slice(&((3u16 << 8) | 20).to_le_bytes()); // unix
            central.extend_from_slice(&20u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u32.to_le_bytes());
            central.extend_from_slice(&(crc32(data)).to_le_bytes());
            central.extend_from_slice(&(data.len() as u32).to_le_bytes());
            central.extend_from_slice(&(data.len() as u32).to_le_bytes());
            central.extend_from_slice(&(name_bytes.len() as u16).to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&(if *symlink { 0o120777u32 << 16 } else { 0o100644u32 << 16 }).to_le_bytes());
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

    fn crc32(data: &[u8]) -> u32 {
        let mut crc = 0xffff_ffffu32;
        for &b in data {
            crc ^= b as u32;
            for _ in 0..8 {
                crc = if crc & 1 != 0 { (crc >> 1) ^ 0xedb8_8320 } else { crc >> 1 };
            }
        }
        !crc
    }

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("comi-hd-archive-{tag}-{}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    #[test]
    fn good_zip_extracts_and_bad_zips_leave_no_target() {
        let dir = temp_dir("good");
        let zip = build_zip(&[("hd/readme.txt", b"hello", false), ("hd/data/a.bin", b"1234", false)]);
        let dest = dir.join("out");
        let names = extract_zip(&zip, &dest, Limits::default()).unwrap();
        assert_eq!(names.len(), 2);
        assert_eq!(fs::read(dest.join("hd/readme.txt")).unwrap(), b"hello");
        assert_eq!(fs::read(dest.join("hd/data/a.bin")).unwrap(), b"1234");

        // path traversal
        let bad = build_zip(&[("../evil.txt", b"x", false)]);
        let dest2 = dir.join("out2");
        assert!(extract_zip(&bad, &dest2, Limits::default()).unwrap_err().contains("escapes"));
        assert!(!dest2.exists());
        // absolute path
        let bad = build_zip(&[("/etc/evil", b"x", false)]);
        assert!(extract_zip(&bad, &dest2, Limits::default()).unwrap_err().contains("absolute"));
        // symlink
        let bad = build_zip(&[("link", b"target", true)]);
        assert!(extract_zip(&bad, &dest2, Limits::default()).unwrap_err().contains("symlink"));
        // duplicate
        let bad = build_zip(&[("a.txt", b"1", false), ("a.txt", b"2", false)]);
        assert!(extract_zip(&bad, &dest2, Limits::default()).unwrap_err().contains("duplicate"));
        // too large (bomb style)
        let limits = Limits { max_total_bytes: 5, ..Limits::default() };
        let zip = build_zip(&[("a.txt", b"123456", false)]);
        assert!(extract_zip(&zip, &dest2, limits).unwrap_err().contains("too large"));
        assert!(!dest2.exists());
        // second extraction into same target is refused
        assert!(extract_zip(&build_zip(&[("x", b"1", false)]), &dir.join("out"), Limits::default()).is_err());
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn safe_rel_rejects_windows_reserved_names_and_trailing_dot_or_space() {
        let err = safe_rel("CON", "zip").unwrap_err();
        assert!(err.contains("reserved Windows name"), "{err}");
        let err = safe_rel("com1.txt", "zip").unwrap_err();
        assert!(err.contains("reserved Windows name"), "{err}");
        let err = safe_rel("dir/nul", "zip").unwrap_err();
        assert!(err.contains("reserved Windows name"), "{err}");
        let err = safe_rel("name.", "zip").unwrap_err();
        assert!(err.contains("ends with dot or space"), "{err}");
        let err = safe_rel("name ", "zip").unwrap_err();
        assert!(err.contains("ends with dot or space"), "{err}");
        let err = safe_rel("dir/aux", "tar").unwrap_err();
        assert!(err.contains("reserved Windows name"), "{err}");

        for good in [
            "hd/objects/foo_0001.png",
            "console.png",
            "aux_1.png",
            "de/readme.txt",
            "nul_file.bin",
            "com10.txt",
        ] {
            assert!(safe_rel(good, "zip").is_ok(), "rejected valid entry {good:?}");
        }
    }

    #[test]
    fn extract_zip_rejects_windows_reserved_entry() {
        let dir = temp_dir("reserved");
        let dest = dir.join("out");
        let bad = build_zip(&[("CON", b"x", false)]);
        let err = extract_zip(&bad, &dest, Limits::default()).unwrap_err();
        assert!(err.contains("reserved Windows name"), "{err}");
        assert!(!dest.exists());
        let _ = fs::remove_dir_all(&dir);
    }

    fn single_entry_zip(name: &str, method: u16, comp: &[u8], uncomp: &[u8]) -> Vec<u8> {
        let mut out = Vec::new();
        let nb = name.as_bytes();
        out.extend_from_slice(&0x0403_4b50u32.to_le_bytes());
        out.extend_from_slice(&20u16.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&method.to_le_bytes());
        out.extend_from_slice(&0u32.to_le_bytes());
        out.extend_from_slice(&crc32(uncomp).to_le_bytes());
        out.extend_from_slice(&(comp.len() as u32).to_le_bytes());
        out.extend_from_slice(&(uncomp.len() as u32).to_le_bytes());
        out.extend_from_slice(&(nb.len() as u16).to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(nb);
        out.extend_from_slice(comp);
        let cd_offset = out.len() as u32;
        out.extend_from_slice(&0x0201_4b50u32.to_le_bytes());
        out.extend_from_slice(&((3u16 << 8) | 20).to_le_bytes());
        out.extend_from_slice(&20u16.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&method.to_le_bytes());
        out.extend_from_slice(&0u32.to_le_bytes());
        out.extend_from_slice(&crc32(uncomp).to_le_bytes());
        out.extend_from_slice(&(comp.len() as u32).to_le_bytes());
        out.extend_from_slice(&(uncomp.len() as u32).to_le_bytes());
        out.extend_from_slice(&(nb.len() as u16).to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&(0o100644u32 << 16).to_le_bytes());
        out.extend_from_slice(&0u32.to_le_bytes());
        out.extend_from_slice(nb);
        let cd_size = out.len() as u32 - cd_offset;
        out.extend_from_slice(&0x0605_4b50u32.to_le_bytes());
        out.extend_from_slice(&[0u8; 2]);
        out.extend_from_slice(&[0u8; 2]);
        out.extend_from_slice(&1u16.to_le_bytes());
        out.extend_from_slice(&1u16.to_le_bytes());
        out.extend_from_slice(&cd_size.to_le_bytes());
        out.extend_from_slice(&cd_offset.to_le_bytes());
        out.extend_from_slice(&[0u8; 2]);
        out
    }

    #[test]
    fn deflated_zip_entry_extracts() {
        let dir = temp_dir("deflate");
        let plain = b"hello hello hello";
        let mut encoder = flate2::write::DeflateEncoder::new(Vec::new(), flate2::Compression::default());
        encoder.write_all(plain).unwrap();
        let compressed = encoder.finish().unwrap();
        let zip = single_entry_zip("a.txt", 8, &compressed, plain);
        let dest = dir.join("out");
        extract_zip(&zip, &dest, Limits::default()).expect("deflated extract");
        assert_eq!(fs::read(dest.join("a.txt")).unwrap(), plain);
        let _ = fs::remove_dir_all(&dir);
    }

    fn tar_header(name: &str, size: usize, typeflag: u8) -> [u8; 512] {
        let mut h = [0u8; 512];
        h[..name.len()].copy_from_slice(name.as_bytes());
        h[100..108].copy_from_slice(b"0000644\0");
        h[108..116].copy_from_slice(b"0000000\0");
        h[116..124].copy_from_slice(b"0000000\0");
        let size_text = format!("{:011o}\0", size);
        h[124..136].copy_from_slice(size_text.as_bytes());
        h[136..148].copy_from_slice(b"00000000000\0");
        h[156] = typeflag;
        h[257..263].copy_from_slice(b"ustar\0");
        h[263..265].copy_from_slice(b"00");
        let csum: u32 = h.iter().map(|&b| b as u32).sum();
        let csum_text = format!("{:06o}\0 ", csum);
        h[148..156].copy_from_slice(csum_text.as_bytes());
        h
    }

    fn build_tar_gz(files: &[(&str, &[u8], u8)]) -> Vec<u8> {
        let mut tar = Vec::new();
        for (name, data, kind) in files {
            tar.extend_from_slice(&tar_header(name, data.len(), *kind));
            tar.extend_from_slice(data);
            let pad = (512 - data.len() % 512) % 512;
            tar.extend(std::iter::repeat_n(0u8, pad));
        }
        tar.extend(std::iter::repeat_n(0u8, 1024));
        let mut enc = flate2::write::GzEncoder::new(Vec::new(), flate2::Compression::default());
        enc.write_all(&tar).unwrap();
        enc.finish().unwrap()
    }

    #[test]
    fn tar_gz_extracts_and_rejects_unsafe_entries() {
        let dir = temp_dir("tar");
        let good = build_tar_gz(&[("hd/a.txt", b"abc", b'0'), ("hd", b"", b'5')]);
        let dest = dir.join("out");
        let names = extract_tar_gz(&good, &dest, Limits::default()).unwrap();
        assert!(names.iter().any(|n| n == "hd/a.txt"));
        assert_eq!(fs::read(dest.join("hd/a.txt")).unwrap(), b"abc");

        let bad = build_tar_gz(&[("../evil", b"x", b'0')]);
        assert!(extract_tar_gz(&bad, &dir.join("bad1"), Limits::default())
            .unwrap_err()
            .contains("escapes"));
        let bad = build_tar_gz(&[("link", b"x", b'2')]);
        assert!(extract_tar_gz(&bad, &dir.join("bad2"), Limits::default())
            .unwrap_err()
            .contains("link"));
        assert!(!dir.join("bad1").exists() && !dir.join("bad2").exists());
        let _ = fs::remove_dir_all(&dir);
    }
}
