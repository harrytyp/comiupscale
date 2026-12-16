use std::fs;
use std::path::PathBuf;
use std::process::Command;

fn binary() -> &'static str {
    env!("CARGO_BIN_EXE_comi-hd-launcher")
}

fn snapshot_dir() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("tests")
        .join("snapshots")
}

struct Image {
    width: u32,
    height: u32,
    rgba: Vec<u8>,
}

/// Decodes the stored-block PNG that `rune::render::write_png` writes when the
/// crate is built without the `png` feature (zlib header + uncompressed blocks).
fn decode_stored_png(bytes: &[u8]) -> Result<Image, String> {
    if !bytes.starts_with(b"\x89PNG\r\n\x1a\n") {
        return Err("not a PNG signature".to_owned());
    }
    let mut pos = 8;
    let mut width = 0u32;
    let mut height = 0u32;
    let mut idat: Vec<u8> = Vec::new();
    while pos + 8 <= bytes.len() {
        let len = u32::from_be_bytes(bytes[pos..pos + 4].try_into().unwrap()) as usize;
        let kind = &bytes[pos + 4..pos + 8];
        let data = &bytes[pos + 8..pos + 8 + len];
        match kind {
            b"IHDR" => {
                width = u32::from_be_bytes(data[0..4].try_into().unwrap());
                height = u32::from_be_bytes(data[4..8].try_into().unwrap());
                if data[8] != 8 || data[9] != 6 {
                    return Err(format!("unsupported bit depth/colour type: {}/{}", data[8], data[9]));
                }
            }
            b"IDAT" => idat.extend_from_slice(data),
            b"IEND" => break,
            _ => {}
        }
        pos += 12 + len;
    }
    if width == 0 || height == 0 || idat.len() < 6 {
        return Err("missing IHDR/IDAT".to_owned());
    }
    if idat[0] != 0x78 || (idat[1] & 0x06) != 0 {
        return Err("IDAT is not an uncompressed stored-block zlib stream".to_owned());
    }
    let mut z = 2usize;
    let mut raw = Vec::new();
    loop {
        if z + 5 > idat.len() {
            return Err("truncated zlib block header".to_owned());
        }
        let header = idat[z];
        let btype = (header >> 1) & 0x03;
        if btype != 0 {
            return Err(format!("expected stored deflate block, got type {btype}"));
        }
        let len = u16::from_le_bytes([idat[z + 1], idat[z + 2]]) as usize;
        let nlen = u16::from_le_bytes([idat[z + 3], idat[z + 4]]) as usize;
        if len != (!nlen & 0xffff) {
            return Err("stored block length check failed".to_owned());
        }
        z += 5;
        if z + len > idat.len() {
            return Err("stored block shorter than declared".to_owned());
        }
        raw.extend_from_slice(&idat[z..z + len]);
        z += len;
        if header & 0x01 == 1 {
            break;
        }
    }
    let row = width as usize * 4;
    if raw.len() != (row + 1) * height as usize {
        return Err(format!("unexpected raw size {}", raw.len()));
    }
    let mut rgba = Vec::with_capacity(row * height as usize);
    for y in 0..height as usize {
        let start = y * (row + 1);
        if raw[start] != 0 {
            return Err(format!("row filter {} unsupported", raw[start]));
        }
        rgba.extend_from_slice(&raw[start + 1..start + 1 + row]);
    }
    Ok(Image { width, height, rgba })
}

fn render(page: &str, state: &str, size: &str) -> Image {
    let out = std::env::temp_dir().join(format!(
        "comi-hd-launcher-snap-{}-{}-{}-{}.png",
        page, state, size, std::process::id()
    ));
    let _ = fs::remove_file(&out);
    let status = Command::new(binary())
        .args([
            "--headless", "--page", page, "--state", state, "--size", size, "--out",
        ])
        .arg(&out)
        .output()
        .expect("run --headless");
    assert!(
        status.status.success(),
        "headless {page}/{state}/{size} failed: {}",
        String::from_utf8_lossy(&status.stderr)
    );
    let bytes = fs::read(&out).expect("headless PNG exists");
    let _ = fs::remove_file(&out);
    decode_stored_png(&bytes).expect("headless PNG decodes")
}

fn differing_share(a: &Image, b: &Image, channel_tolerance: u8) -> f64 {
    assert_eq!((a.width, a.height), (b.width, b.height), "image dimensions differ");
    let mut differing = 0usize;
    let pixels = a.width as usize * a.height as usize;
    for i in 0..pixels {
        let o = i * 4;
        let diff = (0..4)
            .map(|c| a.rgba[o + c].abs_diff(b.rgba[o + c]))
            .max()
            .unwrap_or(0);
        if diff > channel_tolerance {
            differing += 1;
        }
    }
    differing as f64 / pixels as f64
}

fn check_snapshot(name: &str, page: &str, state: &str, size: &str) {
    let rendered = render(page, state, size);
    let baseline_path = snapshot_dir().join(name);
    let baseline_bytes = fs::read(&baseline_path)
        .unwrap_or_else(|e| panic!("missing baseline {}: {e}", baseline_path.display()));
    let baseline = decode_stored_png(&baseline_bytes)
        .unwrap_or_else(|e| panic!("baseline {} does not decode: {e}", baseline_path.display()));
    let share = differing_share(&rendered, &baseline, 24);
    assert!(
        share <= 0.01,
        "snapshot {name} differs from baseline: {:.3} % of pixels (limit 1 %)",
        share * 100.0
    );
    println!("{name}: differing pixels {:.4} %", share * 100.0);
}

#[test]
fn snapshots_match_with_pixel_tolerance() {
    check_snapshot("home-640x400.png", "home", "success", "640x400");
    check_snapshot("settings-640x400.png", "settings", "running", "640x400");
    check_snapshot("setup-error-390x844.png", "setup", "error", "390x844");
    check_snapshot("logs-640x400.png", "logs", "success", "640x400");
    check_snapshot("versions-640x400.png", "versions", "success", "640x400");
    check_snapshot("engine-640x400.png", "engine", "success", "640x400");
}
