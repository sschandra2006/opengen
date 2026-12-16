use aho_corasick::AhoCorasick;
use pyo3::prelude::*;
use rayon::prelude::*;
use std::collections::HashSet;
use std::fs;

const AI_PROSE_TELLS: &[&str] = &[
    "delve",
    "delves",
    "delved",
    "delving",
    "tapestry",
    "testament to",
    "beacon of",
    "unleash",
    "unleashes",
    "unleashed",
    "unleashing",
    "elevate your",
    "revolutionize",
    "revolutionizes",
    "revolutionized",
    "revolutionizing",
    "in today's fast-paced",
    "it is worth noting that",
    "game-changer",
    "gamechanger",
    "synergy",
    "synergies",
    "synergistic",
    "moreover,",
    "furthermore,",
];

fn normalize_spacing(input: &str) -> String {
    let replaced = input.replace(" — ", ", ").replace('—', ", ");
    let mut out = String::with_capacity(replaced.len());
    let mut prev_space = false;
    for ch in replaced.chars() {
        if ch.is_whitespace() {
            if !prev_space {
                out.push(' ');
                prev_space = true;
            }
        } else {
            if matches!(ch, ',' | '.' | ';' | '!' | '?') && out.ends_with(' ') {
                out.pop();
            }
            out.push(ch);
            prev_space = false;
        }
    }
    out.trim().to_string()
}

pub fn scan_ai_tells_impl(text: &str) -> (Vec<String>, usize) {
    let ac = AhoCorasick::builder()
        .ascii_case_insensitive(true)
        .build(AI_PROSE_TELLS)
        .expect("valid tell patterns");
    let mut unique = HashSet::new();
    let mut count = 0usize;
    for mat in ac.find_iter(text) {
        count += 1;
        let slice = &text[mat.start()..mat.end()];
        unique.insert(slice.to_ascii_lowercase().trim().to_string());
    }
    let mut sorted: Vec<String> = unique.into_iter().collect();
    sorted.sort();
    (sorted, count)
}

pub fn humanize_prose_impl(text: &str) -> String {
    let ac = AhoCorasick::builder()
        .ascii_case_insensitive(true)
        .build(AI_PROSE_TELLS)
        .expect("valid tell patterns");
    let empty_reps = vec![""; AI_PROSE_TELLS.len()];
    let scrubbed = ac.replace_all(text, &empty_reps);
    normalize_spacing(&scrubbed)
}

pub fn compute_dhash_rgba_impl(rgba: &[u8], width: usize, height: usize) -> String {
    if width == 0 || height == 0 || rgba.len() < width * height * 4 {
        return "0000000000000000".to_string();
    }
    let mut bits: u64 = 0;
    for y in 0..8usize {
        let sy = (y * height) / 8;
        let mut row_luma = [0u32; 9];
        for x in 0..9usize {
            let sx = (x * width) / 9;
            let idx = (sy * width + sx) * 4;
            let r = rgba[idx] as u32;
            let g = rgba[idx + 1] as u32;
            let b = rgba[idx + 2] as u32;
            row_luma[x] = (r * 77 + g * 150 + b * 29) >> 8;
        }
        for x in 0..8usize {
            bits = (bits << 1) | u64::from(row_luma[x + 1] > row_luma[x]);
        }
    }
    format!("{:016x}", bits)
}

pub fn apply_grain_fast_impl(rgb_or_rgba: &[u8], channels: usize, intensity: f32) -> Vec<u8> {
    let stride = channels.max(3);
    let scale = 255.0 * intensity;
    rgb_or_rgba
        .par_chunks(stride)
        .enumerate()
        .flat_map_iter(|(px_idx, chunk)| {
            // Deterministic lightweight white-noise hash per pixel
            let hash = (px_idx as u32).wrapping_mul(1664525).wrapping_add(1013904223);
            let centered = ((hash >> 16) as f32 / 65535.0) - 0.5;
            let delta = centered * scale;
            chunk.iter().enumerate().map(move |(c, &val)| {
                if c < 3 {
                    (val as f32 + delta).clamp(0.0, 255.0) as u8
                } else {
                    val
                }
            })
        })
        .collect()
}

pub fn scan_python_imports_impl(paths: Vec<String>) -> Vec<(String, Vec<String>)> {
    paths
        .into_par_iter()
        .map(|p| {
            let content = fs::read_to_string(&p).unwrap_or_default();
            let mut imports = Vec::new();
            for line in content.lines() {
                let trimmed = line.trim_start();
                if let Some(rest) = trimmed.strip_prefix("from ") {
                    if let Some(mod_name) = rest.split_whitespace().next() {
                        if mod_name.starts_with("opengen.") {
                            imports.push(mod_name.to_string());
                        }
                    }
                } else if let Some(rest) = trimmed.strip_prefix("import ") {
                    if let Some(mod_name) = rest.split([',', ' ']).next() {
                        if mod_name.starts_with("opengen.") {
                            imports.push(mod_name.to_string());
                        }
                    }
                }
            }
            (p, imports)
        })
        .collect()
}

#[pyfunction]
fn scan_ai_tells(text: &str) -> (Vec<String>, usize) {
    scan_ai_tells_impl(text)
}

#[pyfunction]
fn humanize_prose(text: &str) -> String {
    humanize_prose_impl(text)
}

#[pyfunction]
fn compute_dhash_rgba(rgba: &[u8], width: usize, height: usize) -> String {
    compute_dhash_rgba_impl(rgba, width, height)
}

#[pyfunction]
fn apply_grain_fast(bytes: &[u8], channels: usize, intensity: f32) -> Vec<u8> {
    apply_grain_fast_impl(bytes, channels, intensity)
}

#[pyfunction]
fn scan_python_imports(paths: Vec<String>) -> Vec<(String, Vec<String>)> {
    scan_python_imports_impl(paths)
}

#[pymodule]
fn _native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(scan_ai_tells, m)?)?;
    m.add_function(wrap_pyfunction!(humanize_prose, m)?)?;
    m.add_function(wrap_pyfunction!(compute_dhash_rgba, m)?)?;
    m.add_function(wrap_pyfunction!(apply_grain_fast, m)?)?;
    m.add_function(wrap_pyfunction!(scan_python_imports, m)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_humanize_and_scan() {
        let sample = "Let us delve into this tapestry — a true game-changer!";
        let (tells, count) = scan_ai_tells_impl(sample);
        assert!(count >= 3);
        assert!(tells.contains(&"delve".to_string()));
        let cleaned = humanize_prose_impl(sample);
        assert!(!cleaned.to_lowercase().contains("delve"));
        assert!(!cleaned.contains('—'));
    }

    #[test]
    fn test_dhash_and_grain() {
        let px = vec![128u8; 16 * 16 * 4];
        let hash = compute_dhash_rgba_impl(&px, 16, 16);
        assert_eq!(hash.len(), 16);
        let grained = apply_grain_fast_impl(&px, 4, 0.04);
        assert_eq!(grained.len(), px.len());
    }
}
