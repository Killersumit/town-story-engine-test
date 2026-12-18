use hound::{SampleFormat, WavReader, WavSpec, WavWriter};
use rayon::prelude::*;
use serde::Deserialize;
use serde_json::Value;
use std::collections::HashMap;
use std::f64::consts::PI;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;

const SR: u32 = 48_000;
const SR_F: f64 = 48_000.0;
const DEFAULT_FPS: f64 = 24.0;

// ============================================================================
// Shared helpers
// ============================================================================

fn round_n(v: f64, decimals: i32) -> f64 {
    let f = 10.0_f64.powi(decimals);
    let r = (v * f).round() / f;
    if r == 0.0 {
        0.0
    } else {
        r
    }
}

fn read_wav_mono_f64(path: &Path) -> Result<(Vec<f64>, u32), String> {
    let mut reader = WavReader::open(path)
        .map_err(|e| format!("failed to open wav {}: {e}", path.display()))?;
    let spec = reader.spec();
    let ch = spec.channels.max(1) as usize;
    let raw: Vec<f64> = match (spec.sample_format, spec.bits_per_sample) {
        (SampleFormat::Int, 16) => reader
            .samples::<i16>()
            .map(|s| s.map(|v| v as f64 / 32768.0))
            .collect::<Result<Vec<_>, _>>()
            .map_err(|e| format!("wav read error {}: {e}", path.display()))?,
        (SampleFormat::Int, b) => {
            let scale = (1_i64 << (b.saturating_sub(1).min(31))) as f64;
            reader
                .samples::<i32>()
                .map(|s| s.map(|v| v as f64 / scale))
                .collect::<Result<Vec<_>, _>>()
                .map_err(|e| format!("wav read error {}: {e}", path.display()))?
        }
        (SampleFormat::Float, _) => reader
            .samples::<f32>()
            .map(|s| s.map(|v| v as f64))
            .collect::<Result<Vec<_>, _>>()
            .map_err(|e| format!("wav read error {}: {e}", path.display()))?,
    };
    if ch == 1 {
        return Ok((raw, spec.sample_rate));
    }
    let mono = raw
        .chunks_exact(ch)
        .map(|frame| frame.iter().sum::<f64>() / ch as f64)
        .collect();
    Ok((mono, spec.sample_rate))
}

fn write_wav_mono_i16(path: &Path, samples: &[f64], sr: u32) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        if !parent.as_os_str().is_empty() {
            fs::create_dir_all(parent)
                .map_err(|e| format!("failed to create dir {}: {e}", parent.display()))?;
        }
    }
    let spec = WavSpec {
        channels: 1,
        sample_rate: sr,
        bits_per_sample: 16,
        sample_format: SampleFormat::Int,
    };
    let mut writer = WavWriter::create(path, spec)
        .map_err(|e| format!("failed to create wav {}: {e}", path.display()))?;
    for &x in samples {
        let clamped = x.clamp(-1.0, 1.0);
        let q = (clamped * 32767.0) as i16;
        writer
            .write_sample(q)
            .map_err(|e| format!("wav write error {}: {e}", path.display()))?;
    }
    writer
        .finalize()
        .map_err(|e| format!("wav finalize error {}: {e}", path.display()))?;
    Ok(())
}

fn apply_fade(buf: &mut [f64], start: f64, end: f64) {
    let n = buf.len();
    if n == 0 {
        return;
    }
    if n == 1 {
        buf[0] *= start;
        return;
    }
    let denom = (n - 1) as f64;
    for (i, s) in buf.iter_mut().enumerate() {
        let w = start + (end - start) * (i as f64 / denom);
        *s *= w;
    }
}

/// Boxcar moving average matching `np.convolve(x, np.ones(n) / n, "same")`.
fn smooth_same(x: &[f64], win: usize) -> Vec<f64> {
    let n = x.len();
    if n == 0 || win <= 1 {
        return x.to_vec();
    }
    let mut pref = Vec::with_capacity(n + 1);
    pref.push(0.0);
    let mut acc = 0.0;
    for &v in x {
        acc += v;
        pref.push(acc);
    }
    let left = (win / 2) as isize;
    let right = ((win - 1) / 2) as isize;
    let inv = 1.0 / win as f64;
    let mut out = Vec::with_capacity(n);
    for i in 0..n as isize {
        let lo = (i - left).max(0) as usize;
        let hi = (i + right + 1).min(n as isize).max(0) as usize;
        out.push((pref[hi] - pref[lo]) * inv);
    }
    out
}

// ============================================================================
// 1. cmd_foley
// ============================================================================

#[derive(Clone)]
struct SetInfo {
    surface: String,
    ambience: Option<(String, f64)>,
    regions: Vec<([f64; 4], String)>,
}

#[derive(Deserialize)]
struct SetLibJson {
    surface: Option<String>,
    ambience: Option<Vec<Value>>,
    #[serde(default)]
    regions: Vec<(Vec<f64>, String)>,
}

fn builtin_sets() -> HashMap<String, SetInfo> {
    let mut m = HashMap::new();
    let add = |m: &mut HashMap<String, SetInfo>,
               name: &str,
               surface: &str,
               amb: Option<(&str, f64)>,
               regions: Vec<([f64; 4], &str)>| {
        m.insert(
            name.to_string(),
            SetInfo {
                surface: surface.to_string(),
                ambience: amb.map(|(a, db)| (a.to_string(), db)),
                regions: regions
                    .into_iter()
                    .map(|(r, s)| (r, s.to_string()))
                    .collect(),
            },
        );
    };
    add(&mut m, "baseplate", "grass", Some(("amb_park", 34.0)), vec![]);
    add(&mut m, "baseplate_night", "grass", Some(("amb_night", 30.0)), vec![]);
    add(
        &mut m,
        "driveway",
        "concrete",
        Some(("amb_suburb", 32.0)),
        vec![
            ([-90.0, -26.0, -8.5, 21.5], "grass"),
            ([8.5, -26.0, 90.0, 21.5], "grass"),
        ],
    );
    add(
        &mut m,
        "school_front",
        "concrete",
        Some(("amb_street", 30.0)),
        vec![([-200.0, 5.5, 200.0, 60.0], "grass")],
    );
    add(
        &mut m,
        "school_hall",
        "tile",
        Some(("amb_school_hall", 28.0)),
        vec![],
    );
    add(
        &mut m,
        "school_hall_night",
        "tile",
        Some(("amb_house", 32.0)),
        vec![],
    );
    add(
        &mut m,
        "cafeteria",
        "tile",
        Some(("amb_school_hall", 26.0)),
        vec![],
    );
    add(
        &mut m,
        "bedroom",
        "wood",
        Some(("amb_house", 34.0)),
        vec![([-4.5, -6.5, 4.5, 2.5], "carpet")],
    );
    add(
        &mut m,
        "park",
        "grass",
        Some(("amb_park", 28.0)),
        vec![([-200.0, -3.0, 200.0, 3.0], "concrete")],
    );
    m
}

fn load_sets(core_dir: &Path) -> HashMap<String, SetInfo> {
    let mut sets = builtin_sets();
    let setlib = core_dir.join("..").join("render").join("setlib");
    if let Ok(entries) = fs::read_dir(&setlib) {
        for entry in entries.flatten() {
            let p = entry.path();
            if p.extension().and_then(|s| s.to_str()) != Some("json") {
                continue;
            }
            let Some(stem) = p.file_stem().and_then(|s| s.to_str()) else {
                continue;
            };
            if sets.contains_key(stem) {
                continue;
            }
            let Ok(text) = fs::read_to_string(&p) else {
                continue;
            };
            let Ok(parsed) = serde_json::from_str::<SetLibJson>(&text) else {
                continue;
            };
            let amb = parsed.ambience.and_then(|arr| {
                if arr.len() >= 2 {
                    let name = arr[0].as_str()?.to_string();
                    let db = arr[1].as_f64()?;
                    Some((name, db))
                } else {
                    None
                }
            });
            let regions = parsed
                .regions
                .into_iter()
                .filter_map(|(rect, kind)| {
                    if rect.len() == 4 {
                        Some(([rect[0], rect[1], rect[2], rect[3]], kind))
                    } else {
                        None
                    }
                })
                .collect();
            sets.insert(
                stem.to_string(),
                SetInfo {
                    surface: parsed.surface.unwrap_or_else(|| "grass".to_string()),
                    ambience: amb,
                    regions,
                },
            );
        }
    }
    sets
}

fn get_set<'a>(sets: &'a HashMap<String, SetInfo>, name: &str) -> &'a SetInfo {
    if let Some(info) = sets.get(name) {
        return info;
    }
    if let Some((base, _)) = name.rsplit_once('_') {
        if let Some(info) = sets.get(base) {
            return info;
        }
    }
    &sets["baseplate"]
}

fn set_surface<'a>(sets: &'a HashMap<String, SetInfo>, name: &str, x: f64, y: f64) -> &'a str {
    let info = get_set(sets, name);
    for (r, kind) in &info.regions {
        if r[0] <= x && x <= r[2] && r[1] <= y && y <= r[3] {
            return kind.as_str();
        }
    }
    info.surface.as_str()
}

fn place_name(set_name: &str) -> &str {
    set_name.strip_suffix("_night").unwrap_or(set_name)
}

#[derive(Deserialize)]
struct SegMetaItem {
    i: usize,
    t0: Option<f64>,
    #[allow(dead_code)]
    t1: Option<f64>,
    f0: Option<i64>,
    base: Option<f64>,
    set: Option<String>,
}

#[derive(Deserialize)]
struct PlanJson {
    #[serde(default)]
    beats: Vec<PlanBeat>,
}

#[derive(Deserialize)]
struct PlanBeat {
    #[serde(default)]
    text: String,
    set: Option<String>,
}

#[derive(Deserialize)]
struct TimingsJson {
    #[serde(default)]
    words: Vec<String>,
    #[serde(default)]
    times: Vec<[f64; 2]>,
    duration: Option<f64>,
}

#[derive(Deserialize)]
struct BakeJson {
    fps: Option<f64>,
    set: Option<String>,
    #[serde(default)]
    frames: Vec<BakeFrame>,
    #[serde(default)]
    events: Vec<BakeEvent>,
    #[serde(default)]
    effects: Vec<Value>,
}

#[derive(Deserialize)]
struct BakeFrame {
    #[serde(default)]
    actors: HashMap<String, BakeActor>,
    cam: BakeCam,
}

#[derive(Deserialize)]
struct BakeActor {
    loc: [f64; 3],
    vis: Option<bool>,
}

#[derive(Deserialize)]
struct BakeCam {
    pos: [f64; 3],
}

#[derive(Deserialize)]
struct BakeEvent {
    t: f64,
    actor: String,
    name: String,
    gait: Option<String>,
    what: Option<String>,
    heavy: Option<f64>,
}

fn norm_word(w: &str) -> String {
    w.to_lowercase()
        .chars()
        .filter(|c| c.is_ascii_alphanumeric() || *c == '\'')
        .collect()
}

struct SegSpec {
    idx: usize,
    t0: f64,
    f0: Option<i64>,
    base: Option<f64>,
    set_hint: Option<String>,
}

fn discover_segments(clip: &Path) -> Result<Vec<SegSpec>, String> {
    let meta_path = clip.join("segs_meta.json");
    if meta_path.exists() {
        let text = fs::read_to_string(&meta_path)
            .map_err(|e| format!("failed to read {}: {e}", meta_path.display()))?;
        let items: Vec<SegMetaItem> = serde_json::from_str(&text)
            .map_err(|e| format!("failed to parse {}: {e}", meta_path.display()))?;
        return Ok(items
            .into_iter()
            .map(|m| SegSpec {
                idx: m.i,
                t0: m.t0.unwrap_or(0.0),
                f0: m.f0,
                base: m.base,
                set_hint: m.set,
            })
            .collect());
    }

    let plan_path = clip.join("plan.json");
    if plan_path.exists() {
        let plan_text = fs::read_to_string(&plan_path)
            .map_err(|e| format!("failed to read {}: {e}", plan_path.display()))?;
        let plan: PlanJson = serde_json::from_str(&plan_text)
            .map_err(|e| format!("failed to parse {}: {e}", plan_path.display()))?;

        let timings_path = clip.join("timings.json");
        let (words, times, _dur): (Vec<String>, Vec<[f64; 2]>, f64) = if timings_path.exists() {
            let tm_text = fs::read_to_string(&timings_path)
                .map_err(|e| format!("failed to read {}: {e}", timings_path.display()))?;
            let tm: TimingsJson = serde_json::from_str(&tm_text)
                .map_err(|e| format!("failed to parse {}: {e}", timings_path.display()))?;
            let dur = tm.duration.unwrap_or_else(|| {
                tm.times.last().map(|t| t[1]).unwrap_or(0.0)
            });
            (tm.words, tm.times, dur)
        } else {
            let mut words = Vec::new();
            for b in &plan.beats {
                for w in b.text.split_whitespace() {
                    words.push(w.to_string());
                }
            }
            let times: Vec<[f64; 2]> = (0..words.len())
                .map(|i| [i as f64 / 2.6, (i + 1) as f64 / 2.6])
                .collect();
            let dur = words.len() as f64 / 2.6 + 0.5;
            (words, times, dur)
        };

        let norm_words: Vec<String> = words.iter().map(|w| norm_word(w)).collect();
        let mut k = 0usize;
        let mut beat_starts = Vec::with_capacity(plan.beats.len());
        let mut last_t = 0.0_f64;

        for (i, b) in plan.beats.iter().enumerate() {
            let mut wt0 = None;
            for w in b.text.split_whitespace() {
                let nw = norm_word(w);
                if times.is_empty() {
                    break;
                }
                let mut j = k;
                let limit = norm_words.len().min(k + 4);
                while j < limit && norm_words[j] != nw {
                    j += 1;
                }
                if j >= norm_words.len() || norm_words[j] != nw {
                    j = k.min(norm_words.len().saturating_sub(1));
                }
                let t = times[j][0];
                if wt0.is_none() {
                    wt0 = Some(t);
                }
                last_t = t;
                k = j + 1;
            }
            let t0 = if i == 0 {
                0.0
            } else {
                wt0.unwrap_or(last_t)
            };
            beat_starts.push(t0);
        }

        return Ok(plan
            .beats
            .into_iter()
            .enumerate()
            .map(|(i, b)| SegSpec {
                idx: i,
                t0: beat_starts[i],
                f0: None,
                base: None,
                set_hint: b.set,
            })
            .collect());
    }

    // Fallback: scan clip/segs/<i>/bake.json sequentially
    let segs_dir = clip.join("segs");
    let mut indices = Vec::new();
    if let Ok(entries) = fs::read_dir(&segs_dir) {
        for entry in entries.flatten() {
            if entry.path().is_dir() {
                if let Some(name) = entry.file_name().to_str() {
                    if let Ok(idx) = name.parse::<usize>() {
                        if entry.path().join("bake.json").exists() {
                            indices.push(idx);
                        }
                    }
                }
            }
        }
    }
    indices.sort_unstable();
    if indices.is_empty() {
        return Err(format!(
            "no segs_meta.json, plan.json, or segs/*/bake.json found in {}",
            clip.display()
        ));
    }
    Ok(indices
        .into_iter()
        .map(|idx| SegSpec {
            idx,
            t0: 0.0,
            f0: None,
            base: None,
            set_hint: None,
        })
        .collect())
}

fn step_gain(gait: Option<&str>) -> f64 {
    match gait.unwrap_or("walk") {
        "walk" | "carry" => 0.14,
        "stagger" => 0.16,
        "run" => 0.22,
        "scurry" => 0.11,
        _ => 0.2,
    }
}

fn is_extra_actor(actor: &str) -> bool {
    actor.starts_with('x') && actor.len() > 1 && actor[1..].bytes().all(|b| b.is_ascii_digit())
}

pub fn cmd_foley(clip: &Path, core_dir: &Path) -> Result<(), String> {
    let sets = load_sets(core_dir);
    let specs = discover_segments(clip)?;
    let fallback_sequential = !clip.join("segs_meta.json").exists() && !clip.join("plan.json").exists();

    let bakes: Vec<(usize, BakeJson)> = specs
        .par_iter()
        .map(|spec| {
            let bake_path = clip.join("segs").join(spec.idx.to_string()).join("bake.json");
            let text = fs::read_to_string(&bake_path)
                .map_err(|e| format!("failed to read {}: {e}", bake_path.display()))?;
            let bake: BakeJson = serde_json::from_str(&text)
                .map_err(|e| format!("failed to parse {}: {e}", bake_path.display()))?;
            Ok((spec.idx, bake))
        })
        .collect::<Result<Vec<_>, String>>()?;

    let mut sfx_entries: Vec<(f64, Value)> = Vec::new();
    let mut amb_entries: Vec<Value> = Vec::new();
    let mut prev_set: Option<String> = None;
    let mut running_base = 0.0_f64;

    for (spec, (_idx, bake)) in specs.iter().zip(bakes.iter()) {
        let fps = bake.fps.unwrap_or(DEFAULT_FPS);
        let dur = bake.frames.len() as f64 / fps;
        let base = if let Some(b) = spec.base {
            b
        } else if let Some(f0) = spec.f0 {
            f0 as f64 / fps
        } else if fallback_sequential {
            let b = running_base;
            running_base += dur;
            b
        } else {
            (spec.t0 * fps).round() / fps
        };

        let set_name = spec
            .set_hint
            .as_deref()
            .or(bake.set.as_deref())
            .unwrap_or("baseplate");

        if !bake.frames.is_empty() {
            for e in &bake.events {
                if e.t < 0.0 || e.t >= dur {
                    continue;
                }
                let fi = ((e.t * fps).round() as isize)
                    .clamp(0, bake.frames.len() as isize - 1) as usize;
                let fr = &bake.frames[fi];
                let Some(st) = fr.actors.get(&e.actor) else {
                    continue;
                };
                if st.vis == Some(false) {
                    continue;
                }
                let loc = st.loc;
                let cam = fr.cam.pos;
                let dx = loc[0] - cam[0];
                let dy = loc[1] - cam[1];
                let dz = loc[2] - cam[2];
                let d = (dx * dx + dy * dy + dz * dz).sqrt();
                let att = (9.0 / d.max(1e-3)).clamp(0.15, 1.0);
                let g = att * if is_extra_actor(&e.actor) { 0.4 } else { 1.0 };
                let surf = set_surface(&sets, set_name, loc[0], loc[1]);
                let t_abs = round_n(base + e.t, 3);

                match e.name.as_str() {
                    "step" => {
                        let gg = step_gain(e.gait.as_deref()) * g;
                        if gg >= 0.04 {
                            sfx_entries.push((
                                t_abs,
                                serde_json::json!([t_abs, format!("step_{surf}"), round_n(gg, 3)]),
                            ));
                        }
                    }
                    "impact" => {
                        if e.what.as_deref() == Some("butt") {
                            sfx_entries.push((
                                t_abs,
                                serde_json::json!([t_abs, "hit_soft_light", round_n(0.5 * g, 3)]),
                            ));
                        } else {
                            sfx_entries.push((
                                t_abs,
                                serde_json::json!([t_abs, "bodyfall", round_n(0.85 * g, 3)]),
                            ));
                            sfx_entries.push((
                                t_abs,
                                serde_json::json!([t_abs, "punch_light", round_n(0.25 * g, 3)]),
                            ));
                        }
                    }
                    "flop" => {
                        sfx_entries.push((
                            t_abs,
                            serde_json::json!([t_abs, "hit_soft_light", round_n(0.3 * g, 3)]),
                        ));
                    }
                    "hit" | "up" | "sit" => {
                        sfx_entries.push((
                            t_abs,
                            serde_json::json!([t_abs, "cloth", round_n(0.35 * g, 3)]),
                        ));
                    }
                    "takeoff" => {
                        sfx_entries.push((
                            t_abs,
                            serde_json::json!([t_abs, "cloth", round_n(0.3 * g, 3)]),
                        ));
                    }
                    "land" => {
                        let heavy = e.heavy.unwrap_or(1.0);
                        sfx_entries.push((
                            t_abs,
                            serde_json::json!([
                                t_abs,
                                format!("step_{surf}"),
                                round_n(0.35 * g * heavy, 3)
                            ]),
                        ));
                        sfx_entries.push((
                            t_abs,
                            serde_json::json!([
                                t_abs,
                                "hit_soft_light",
                                round_n(0.35 * g * heavy, 3)
                            ]),
                        ));
                    }
                    _ => {}
                }
            }
        }

        if let Some(ref ps) = prev_set {
            if place_name(ps) != place_name(set_name) {
                let t_abs = round_n(base, 3);
                sfx_entries.push((t_abs, serde_json::json!([t_abs, "whoosh", 0.2])));
            }
        }

        let info = get_set(&sets, set_name);
        if let Some((ref amb_name, db)) = info.ambience {
            amb_entries.push(serde_json::json!([
                round_n(base, 3),
                round_n(base + dur, 3),
                amb_name,
                db
            ]));
        }

        for ef in &bake.effects {
            if ef.get("kind").and_then(|v| v.as_str()) == Some("sfx") {
                let t = ef.get("t").and_then(|v| v.as_f64()).unwrap_or(0.0);
                let name = ef.get("name").and_then(|v| v.as_str()).unwrap_or("");
                let gain = ef.get("gain").and_then(|v| v.as_f64()).unwrap_or(1.0);
                let dur_val = ef.get("dur").cloned().unwrap_or(Value::Null);
                let t_abs = round_n(base + t, 3);
                sfx_entries.push((
                    t_abs,
                    serde_json::json!([t_abs, name, gain, dur_val]),
                ));
            }
        }

        prev_set = Some(set_name.to_string());
    }

    sfx_entries.sort_by(|a, b| a.0.total_cmp(&b.0));
    let sfx_json: Vec<Value> = sfx_entries.into_iter().map(|(_, v)| v).collect();

    let sfx_out = serde_json::to_string(&sfx_json)
        .map_err(|e| format!("failed to serialize sfx.json: {e}"))?;
    fs::write(clip.join("sfx.json"), sfx_out)
        .map_err(|e| format!("failed to write sfx.json: {e}"))?;

    let amb_out = serde_json::to_string(&amb_entries)
        .map_err(|e| format!("failed to serialize amb.json: {e}"))?;
    fs::write(clip.join("amb.json"), amb_out)
        .map_err(|e| format!("failed to write amb.json: {e}"))?;

    Ok(())
}

// ============================================================================
// 2. cmd_tidy
// ============================================================================

fn envelope_db(a: &[f64], sr: u32) -> Vec<f64> {
    let hop = ((sr as f64) * 0.01) as usize;
    let hop = hop.max(1);
    let sq: Vec<f64> = a.iter().map(|&v| v * v).collect();
    let smoothed = smooth_same(&sq, hop * 2);
    let mut out = Vec::with_capacity((smoothed.len() + hop - 1) / hop);
    let mut i = 0;
    while i < smoothed.len() {
        let rms = smoothed[i].max(0.0).sqrt();
        out.push(20.0 * (rms + 1e-7).log10());
        i += hop;
    }
    out
}

fn percentile(vals: &[f64], p: f64) -> f64 {
    if vals.is_empty() {
        return -140.0;
    }
    let mut s = vals.to_vec();
    s.sort_by(|a, b| a.total_cmp(b));
    let pos = (p / 100.0) * (s.len() - 1) as f64;
    let lo = pos.floor() as usize;
    let hi = pos.ceil() as usize;
    let frac = pos - lo as f64;
    s[lo] * (1.0 - frac) + s[hi] * frac
}

pub fn cmd_tidy(input: &Path, output: &Path, max_pause: f64) -> Result<(), String> {
    let (a_full, sr) = read_wav_mono_f64(input)?;
    if a_full.is_empty() {
        return write_wav_mono_i16(output, &a_full, sr);
    }

    let db = envelope_db(&a_full, sr);
    let thresh = percentile(&db, 95.0) - 38.0;
    let first_loud = db.iter().position(|&d| d > thresh);
    let last_loud = db.iter().rposition(|&d| d > thresh);

    let (Some(i0), Some(i1)) = (first_loud, last_loud) else {
        return write_wav_mono_i16(output, &a_full, sr);
    };

    let hop = ((sr as f64) * 0.01) as usize;
    let hop = hop.max(1);
    let trim_start = (i0 * hop).saturating_sub((0.01 * sr as f64) as usize);
    let trim_end = ((i1 + 1) * hop + (0.03 * sr as f64) as usize).min(a_full.len());
    let a = &a_full[trim_start..trim_end];

    let db2 = envelope_db(a, sr);
    let thresh2 = percentile(&db2, 95.0) - 38.0;
    let fade = (sr as f64 * 0.004) as usize;

    let mut out = Vec::with_capacity(a.len());
    let mut pos = 0usize;
    let mut s0: Option<usize> = None;

    for (i, v) in db2
        .iter()
        .map(|&d| d < thresh2)
        .chain(std::iter::once(false))
        .enumerate()
    {
        if v && s0.is_none() {
            s0 = Some(i);
        } else if !v {
            if let Some(start_i) = s0.take() {
                let qs = (start_i * hop).min(a.len());
                let qe = (i * hop).min(a.len());
                if (qe - qs) as f64 / sr as f64 > max_pause + 0.03 {
                    let keep = (max_pause * sr as f64 / 2.0) as usize;
                    let end = (qs + keep).min(a.len());
                    if end > pos {
                        let mut seg = a[pos..end].to_vec();
                        let f = fade.min(seg.len());
                        let seg_len = seg.len();
                        apply_fade(&mut seg[seg_len - f..], 1.0, 0.0);
                        out.extend_from_slice(&seg);
                    }
                    pos = qe.saturating_sub(keep).min(a.len());
                }
            }
        }
    }
    if pos < a.len() {
        out.extend_from_slice(&a[pos..]);
    }

    write_wav_mono_i16(output, &out, sr)
}

// ============================================================================
// 3. cmd_mix
// ============================================================================

struct Rng {
    state: u64,
}

impl Rng {
    fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        z ^ (z >> 31)
    }

    fn next_f64(&mut self) -> f64 {
        let u = (self.next_u64() >> 11) as f64 / ((1_u64 << 53) as f64);
        u.max(1e-12)
    }

    fn randn_vec(&mut self, len: usize) -> Vec<f64> {
        let mut out = Vec::with_capacity(len);
        let mut i = 0;
        while i < len {
            let u1 = self.next_f64();
            let u2 = self.next_f64();
            let r = (-2.0 * u1.ln()).sqrt();
            let theta = 2.0 * PI * u2;
            out.push(r * theta.cos());
            if i + 1 < len {
                out.push(r * theta.sin());
            }
            i += 2;
        }
        out
    }
}

fn rms_db(x: &[f64]) -> f64 {
    if x.is_empty() {
        return 20.0 * (1e-9_f64).log10();
    }
    let mean_sq = x.iter().map(|&v| v * v).sum::<f64>() / x.len() as f64;
    20.0 * (mean_sq.sqrt() + 1e-9).log10()
}

fn env_vec(d: f64, a: f64, r: Option<f64>) -> Vec<f64> {
    let n = (d * SR_F) as usize;
    let r_val = r.unwrap_or(d);
    let mut out = Vec::with_capacity(n);
    for i in 0..n {
        let t = i as f64 / SR_F;
        out.push((t / a).min(1.0) * (-t / (r_val / 4.0)).exp());
    }
    out
}

fn tone_vec(f: f64, d: f64, a: f64, harm: &[f64]) -> Vec<f64> {
    let ev = env_vec(d, a, None);
    let mut out = Vec::with_capacity(ev.len());
    for (i, &e) in ev.iter().enumerate() {
        let t = i as f64 / SR_F;
        let mut sum = 0.0;
        for (hi, &h) in harm.iter().enumerate() {
            sum += h * (2.0 * PI * f * (hi + 1) as f64 * t).sin();
        }
        out.push(sum * e);
    }
    out
}

fn synth_sfx(name: &str, rng: &mut Rng) -> Option<Vec<f64>> {
    match name {
        "whoosh" => {
            let d = 0.34;
            let n = (d * SR_F) as usize;
            let noise = smooth_same(&rng.randn_vec(n), 60);
            Some(
                noise
                    .into_iter()
                    .enumerate()
                    .map(|(i, s)| {
                        let t = i as f64 / SR_F;
                        s * (PI * t / d).sin().powi(2) * 5.0
                    })
                    .collect(),
            )
        }
        "pop" => {
            let ev = env_vec(0.09, 0.002, None);
            Some(
                ev.into_iter()
                    .enumerate()
                    .map(|(i, e)| {
                        let t = i as f64 / SR_F;
                        (2.0 * PI * (520.0 * t + 2600.0 * t * t)).sin() * e
                    })
                    .collect(),
            )
        }
        "sparkle" => {
            let freqs = [1568.0, 1976.0, 2349.0, 3136.0, 3951.0];
            let step = (0.045 * SR_F) as usize;
            let tone_len = (0.5 * SR_F) as usize;
            let total = tone_len + 4 * step;
            let mut out = vec![0.0; total];
            for (idx, &f) in freqs.iter().enumerate() {
                let tn = tone_vec(f, 0.5, 0.002, &[1.0, 0.2]);
                let off = idx * step;
                for (j, &s) in tn.iter().enumerate() {
                    if off + j < total {
                        out[off + j] += s;
                    }
                }
            }
            for s in &mut out {
                *s *= 0.5;
            }
            Some(out)
        }
        "ding" => Some(
            tone_vec(1760.0, 0.7, 0.002, &[1.0, 0.4, 0.15])
                .into_iter()
                .map(|s| s * 0.7)
                .collect(),
        ),
        "boing" => {
            let ev = env_vec(0.38, 0.004, None);
            let mut phase = 0.0;
            Some(
                ev.into_iter()
                    .enumerate()
                    .map(|(i, e)| {
                        let t = i as f64 / SR_F;
                        let freq = 180.0 + 240.0 * (2.0 * PI * 7.0 * t).sin().abs();
                        phase += freq / SR_F;
                        (2.0 * PI * phase).sin() * e
                    })
                    .collect(),
            )
        }
        "thud" => {
            let ev = env_vec(0.25, 0.002, None);
            let mut phase = 0.0;
            Some(
                ev.into_iter()
                    .enumerate()
                    .map(|(i, e)| {
                        let t = i as f64 / SR_F;
                        let freq = 120.0 * (-t * 14.0).exp() + 45.0;
                        phase += freq / SR_F;
                        (2.0 * PI * phase).sin() * e * 1.4
                    })
                    .collect(),
            )
        }
        "sad" => {
            let mut out = tone_vec(392.0, 0.28, 0.01, &[1.0, 0.5]);
            out.extend(tone_vec(311.0, 0.5, 0.01, &[1.0, 0.5]));
            for s in &mut out {
                *s *= 0.6;
            }
            Some(out)
        }
        "rise" => {
            let d = 0.5;
            let n = (d * SR_F) as usize;
            let mut phase = 0.0;
            let mut out = Vec::with_capacity(n);
            for i in 0..n {
                let t = i as f64 / SR_F;
                let freq = 300.0 + 900.0 * (t / d).powi(2);
                phase += freq / SR_F;
                out.push((2.0 * PI * phase).sin() * (PI * t / d).sin() * 0.6);
            }
            Some(out)
        }
        "fall" => {
            let d = 0.5;
            let n = (d * SR_F) as usize;
            let mut phase = 0.0;
            let mut out = Vec::with_capacity(n);
            for i in 0..n {
                let t = i as f64 / SR_F;
                let freq = 1100.0 - 800.0 * (t / d);
                phase += freq / SR_F;
                out.push((2.0 * PI * phase).sin() * (PI * t / d).sin() * 0.6);
            }
            Some(out)
        }
        "tick" => Some(
            tone_vec(2400.0, 0.04, 0.001, &[1.0])
                .into_iter()
                .map(|s| s * 0.5)
                .collect(),
        ),
        _ => None,
    }
}

fn synth_bed(d: f64, rng: &mut Rng) -> Vec<f64> {
    let target_len = (d * SR_F) as usize;
    let mut out = vec![0.0; target_len + SR as usize];
    let beat = 60.0 / 112.0;
    let chords = [
        [261.6, 329.6, 392.0],
        [196.0, 246.9, 293.7],
        [220.0, 261.6, 329.6],
        [174.6, 220.0, 261.6],
    ];
    let put = |out: &mut [f64], x: &[f64], t: f64, g: f64| {
        let i = (t * SR_F) as usize;
        if i < out.len() {
            let n = x.len().min(out.len() - i);
            for k in 0..n {
                out[i + k] += x[k] * g;
            }
        }
    };

    let mut b = 0usize;
    while (b as f64) * beat < d {
        let ch = chords[(b / 4) % 4];
        let step = b % 4;
        let bass = tone_vec(ch[0] / 2.0, 0.4, 0.004, &[1.0, 0.5, 0.2]);
        put(&mut out, &bass, b as f64 * beat, 0.5);

        let i1 = [0, 2, 1, 2][step];
        let i2 = [1, 0, 2, 1][step];
        let p1 = tone_vec(ch[i1] * 2.0, 0.3, 0.002, &[1.0, 0.25]);
        let p2 = tone_vec(ch[i2] * 2.0, 0.25, 0.002, &[1.0, 0.25]);
        put(&mut out, &p1, b as f64 * beat, 0.35);
        put(&mut out, &p2, (b as f64 + 0.5) * beat, 0.28);

        for k in [0.0, 0.5] {
            let n_sh = (0.05 * SR_F) as usize;
            let sm = smooth_same(&rng.randn_vec(n_sh), 3);
            let ev = env_vec(0.05, 0.002, None);
            let shaker: Vec<f64> = sm.into_iter().zip(ev).map(|(s, e)| s * e).collect();
            put(&mut out, &shaker, (b as f64 + k) * beat, 0.05);
        }
        b += 1;
    }

    out.truncate(target_len);
    out
}

fn load_audio_48k_mono(path: &Path, temp_wav: &Path) -> Result<Vec<f64>, String> {
    if path
        .extension()
        .and_then(|s| s.to_str())
        .map(|s| s.eq_ignore_ascii_case("wav"))
        .unwrap_or(false)
    {
        if let Ok(reader) = WavReader::open(path) {
            let spec = reader.spec();
            if spec.sample_rate == SR && spec.channels == 1 {
                drop(reader);
                let (samples, _) = read_wav_mono_f64(path)?;
                return Ok(samples);
            }
        }
    }

    let status = Command::new("ffmpeg")
        .args(["-v", "error", "-y", "-i"])
        .arg(path)
        .args(["-ar", "48000", "-ac", "1"])
        .arg(temp_wav)
        .status()
        .map_err(|e| format!("failed to spawn ffmpeg for {}: {e}", path.display()))?;
    if !status.success() {
        return Err(format!(
            "ffmpeg decode failed for {} (status {status})",
            path.display()
        ));
    }
    let (samples, _) = read_wav_mono_f64(temp_wav)?;
    Ok(samples)
}

fn sfx_alias(name: &str) -> &str {
    match name {
        "thud" => "hit_soft",
        "pop" => "ui_pop",
        "tick" => "ui_toggle",
        "whoosh" => "whoosh",
        other => other,
    }
}

fn load_sfx_variants(
    sfx_dir: &Path,
    mapped: &str,
    temp_wav: &Path,
) -> Result<Vec<Vec<f64>>, String> {
    let mut numbered: Vec<PathBuf> = Vec::new();
    let mut single: Option<PathBuf> = None;
    let prefix = format!("{mapped}_");
    let exact = format!("{mapped}.wav");

    if let Ok(entries) = fs::read_dir(sfx_dir) {
        for entry in entries.flatten() {
            let p = entry.path();
            let Some(fname) = p.file_name().and_then(|s| s.to_str()) else {
                continue;
            };
            if fname == exact {
                single = Some(p);
            } else if fname.starts_with(&prefix) && fname.ends_with(".wav") {
                let mid = &fname[prefix.len()..fname.len() - 4];
                if !mid.is_empty() && mid.bytes().all(|b| b.is_ascii_digit()) {
                    numbered.push(p);
                }
            }
        }
    }
    numbered.sort();

    let files = if !numbered.is_empty() {
        numbered
    } else if let Some(s) = single {
        vec![s]
    } else {
        Vec::new()
    };

    let mut out = Vec::with_capacity(files.len());
    for f in files {
        out.push(load_audio_48k_mono(&f, temp_wav)?);
    }
    Ok(out)
}

fn sample_sfx<'a>(
    cache: &'a mut HashMap<String, Vec<Vec<f64>>>,
    sfx_dir: &Path,
    name: &str,
    t: f64,
    temp_wav: &Path,
) -> Result<Option<&'a [f64]>, String> {
    let mapped = sfx_alias(name).to_string();
    if !cache.contains_key(&mapped) {
        let variants = load_sfx_variants(sfx_dir, &mapped, temp_wav)?;
        cache.insert(mapped.clone(), variants);
    }
    let v = &cache[&mapped];
    if v.is_empty() {
        return Ok(None);
    }
    let idx = ((t * 1000.0 + 7.0) as isize).rem_euclid(v.len() as isize) as usize;
    Ok(Some(&v[idx]))
}

pub fn cmd_mix(
    clip: &Path,
    seconds: Option<f64>,
    sfx_dir: &Path,
    music_db: f64,
) -> Result<(), String> {
    let audio_dir = clip.join("audio");
    fs::create_dir_all(&audio_dir)
        .map_err(|e| format!("failed to create {}: {e}", audio_dir.display()))?;
    let temp_wav = audio_dir.join(format!("_t_{}.wav", std::process::id()));

    let res = cmd_mix_inner(clip, seconds, sfx_dir, music_db, &audio_dir, &temp_wav);
    let _ = fs::remove_file(&temp_wav);
    res
}

fn cmd_mix_inner(
    clip: &Path,
    seconds: Option<f64>,
    sfx_dir: &Path,
    music_db: f64,
    audio_dir: &Path,
    temp_wav: &Path,
) -> Result<(), String> {
    let mut rng = Rng::new(7);

    let vo_path = audio_dir.join("vo.wav");
    let mut vo = load_audio_48k_mono(&vo_path, temp_wav)?;
    let n = match seconds {
        Some(s) => (s * SR_F) as usize,
        None => vo.len() + (0.35 * SR_F) as usize,
    };
    vo.resize(n, 0.0);

    // Find optional audio/music.* (ignoring temp files)
    let mut music_files: Vec<PathBuf> = Vec::new();
    if let Ok(entries) = fs::read_dir(audio_dir) {
        for entry in entries.flatten() {
            let p = entry.path();
            if let Some(fname) = p.file_name().and_then(|s| s.to_str()) {
                if fname.starts_with("music.") && p.is_file() {
                    music_files.push(p);
                }
            }
        }
    }
    music_files.sort();

    let (mut music, music_label) = if let Some(mfile) = music_files.into_iter().next() {
        let raw = load_audio_48k_mono(&mfile, temp_wav)?;
        let mut tiled = Vec::with_capacity(n);
        if raw.is_empty() {
            tiled.resize(n, 0.0);
        } else {
            while tiled.len() < n {
                tiled.extend_from_slice(&raw);
            }
            tiled.truncate(n);
        }
        let fname = mfile
            .file_name()
            .and_then(|s| s.to_str())
            .unwrap_or("music");
        (tiled, format!("audio/{fname}"))
    } else {
        (synth_bed(n as f64 / SR_F, &mut rng), "synth bed".to_string())
    };

    let voice_active: Vec<f64> = vo.iter().copied().filter(|&v| v.abs() > 0.01).collect();
    let vr = rms_db(&voice_active);
    let k_sfx = 10.0_f64.powf((vr + 5.0) / 20.0) / 0.9;

    let mut lib_cache: HashMap<String, Vec<Vec<f64>>> = HashMap::new();

    // ---- sound effects
    let mut sfx = vec![0.0_f64; n];
    let sfx_path = clip.join("sfx.json");
    let sfx_events: Vec<Vec<Value>> = if sfx_path.exists() {
        let text = fs::read_to_string(&sfx_path)
            .map_err(|e| format!("failed to read {}: {e}", sfx_path.display()))?;
        serde_json::from_str(&text)
            .map_err(|e| format!("failed to parse {}: {e}", sfx_path.display()))?
    } else {
        Vec::new()
    };
    let sfx_count = sfx_events.len();

    for ev in &sfx_events {
        if ev.len() < 3 {
            continue;
        }
        let Some(t) = ev[0].as_f64() else { continue };
        let Some(name) = ev[1].as_str() else { continue };
        let Some(gain) = ev[2].as_f64() else { continue };

        let mut x: Vec<f64> =
            if let Some(s) = sample_sfx(&mut lib_cache, sfx_dir, name, t, temp_wav)? {
                s.to_vec()
            } else if let Some(mut s) = synth_sfx(name, &mut rng) {
                let max_abs = s.iter().fold(0.0_f64, |m, &v| m.max(v.abs()));
                let scale = 0.9 / (max_abs + 1e-9);
                for v in &mut s {
                    *v *= scale;
                }
                s
            } else {
                continue;
            };

        if let Some(dur) = ev.get(3).and_then(|v| v.as_f64()) {
            if dur > 0.0 {
                let len = (dur * SR_F) as usize;
                if len < x.len() {
                    x.truncate(len);
                    let f = (len / 2).min((0.25 * SR_F) as usize);
                    apply_fade(&mut x[len - f..], 1.0, 0.0);
                }
            }
        }

        let i = (t.max(0.0) * SR_F) as usize;
        if i < n {
            let m = x.len().min(n - i);
            for k in 0..m {
                sfx[i + k] += x[k] * gain * k_sfx;
            }
        }
    }

    // ---- ambience beds
    let mut amb = vec![0.0_f64; n];
    let amb_path = clip.join("amb.json");
    let amb_events: Vec<Vec<Value>> = if amb_path.exists() {
        let text = fs::read_to_string(&amb_path)
            .map_err(|e| format!("failed to read {}: {e}", amb_path.display()))?;
        serde_json::from_str(&text)
            .map_err(|e| format!("failed to parse {}: {e}", amb_path.display()))?
    } else {
        Vec::new()
    };

    for ev in &amb_events {
        if ev.len() < 4 {
            continue;
        }
        let Some(t0) = ev[0].as_f64() else { continue };
        let Some(t1) = ev[1].as_f64() else { continue };
        let Some(name) = ev[2].as_str() else { continue };
        let Some(db) = ev[3].as_f64() else { continue };

        let Some(x) = sample_sfx(&mut lib_cache, sfx_dir, name, 0.0, temp_wav)? else {
            continue;
        };
        if x.is_empty() {
            continue;
        }
        let i0 = (t0.max(0.0) * SR_F) as usize;
        let i1 = ((t1.max(0.0) * SR_F) as usize).min(n);
        if i1 <= i0 {
            continue;
        }
        let seg_len = i1 - i0;
        let x_dur = x.len() as f64 / SR_F;
        let off = (((t0 * 7.3).rem_euclid(x_dur)) * SR_F) as usize % x.len();
        let gain_scale = 10.0_f64.powf((vr - db - rms_db(x)) / 20.0);

        let mut seg = Vec::with_capacity(seg_len);
        for k in 0..seg_len {
            seg.push(x[(off + k) % x.len()] * gain_scale);
        }
        let f = ((0.15 * SR_F) as usize).min(seg_len / 2);
        apply_fade(&mut seg[..f], 0.0, 1.0);
        apply_fade(&mut seg[seg_len - f..], 1.0, 0.0);
        for k in 0..seg_len {
            amb[i0 + k] += seg[k];
        }
    }

    // ---- duck music under voice
    let vo_abs: Vec<f64> = vo.iter().map(|v| v.abs()).collect();
    let e = smooth_same(&vo_abs, (0.12 * SR_F) as usize);
    let e_max = e.iter().copied().fold(0.0_f64, f64::max);
    let music_scale = 10.0_f64.powf((vr - music_db - rms_db(&music)) / 20.0);
    for (i, m) in music.iter_mut().enumerate() {
        let duck = 1.0 - 0.45 * (e[i] / (e_max * 0.25 + 1e-9)).clamp(0.0, 1.0);
        *m = (*m * music_scale) * duck;
    }

    // ---- final mix + fade + master
    let mut mix: Vec<f64> = (0..n)
        .map(|i| vo[i] + music[i] + sfx[i] + amb[i])
        .collect();
    let fade = ((0.05 * SR_F) as usize).min(mix.len());
    let mix_len = mix.len();
    apply_fade(&mut mix[mix_len - fade..], 1.0, 0.0);

    let mix_scaled: Vec<f64> = mix.into_iter().map(|v| v * 0.8).collect();
    let mix_wav = audio_dir.join("mix.wav");
    write_wav_mono_i16(&mix_wav, &mix_scaled, SR)?;

    let final_wav = audio_dir.join("final_audio.wav");
    let status = Command::new("ffmpeg")
        .args(["-v", "error", "-y", "-i"])
        .arg(&mix_wav)
        .args([
            "-af",
            "acompressor=threshold=-18dB:ratio=3:attack=5:release=80,loudnorm=I=-14:TP=-1:LRA=5",
            "-ar",
            "48000",
            "-ac",
            "2",
        ])
        .arg(&final_wav)
        .status()
        .map_err(|e| format!("failed to spawn ffmpeg for master: {e}"))?;
    if !status.success() {
        return Err(format!("ffmpeg master failed (status {status})"));
    }

    let sfx_max = sfx.iter().fold(0.0_f64, |m, &v| m.max(v.abs()));
    let sfx_rms = if sfx_max > 0.0 {
        let active: Vec<f64> = sfx.iter().copied().filter(|&v| v.abs() > 1e-4).collect();
        if active.is_empty() {
            -99.0
        } else {
            rms_db(&active)
        }
    } else {
        -99.0
    };

    let summary = serde_json::json!({
        "seconds": round_n(n as f64 / SR_F, 2),
        "voice_rms_db": round_n(vr, 1),
        "bed_rms_db": round_n(rms_db(&music), 1),
        "sfx_events": sfx_count,
        "sfx_rms_db": round_n(sfx_rms, 1),
        "amb_rms_db": round_n(rms_db(&amb), 1),
        "music": music_label,
    });
    println!("{summary}");

    Ok(())
}
