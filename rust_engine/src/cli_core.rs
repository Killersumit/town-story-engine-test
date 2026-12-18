use serde::Deserialize;
use serde_json::{json, Value};
use std::collections::{HashSet, VecDeque};
use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::Mutex;
use std::thread;

const STORY_STUB: &str = r#"import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import plan_story  # noqa: E402
FPS, SEGMENTS, frames_of, build = plan_story.load(os.path.dirname(os.path.abspath(__file__)))
"#;

pub fn cmd_run(args: &[String]) -> Result<(), String> {
    if args.is_empty() || matches!(args[0].as_str(), "-h" | "--help" | "help") {
        print_usage();
        return Ok(());
    }
    let root = find_root();
    let sub = args[0].as_str();
    let rest = &args[1..];
    match sub {
        "cast" => cmd_cast(&root),
        "new" => cmd_new(&root, rest),
        "check-plan" => cmd_check_plan(&root, rest),
        "post" => cmd_post(&root, rest),
        "preview" => cmd_render_clip(&root, rest, RenderMode::Preview),
        "final" => cmd_render_clip(&root, rest, RenderMode::Final),
        "demo" => cmd_demo(&root, rest),
        other => Err(format!("unknown run subcommand '{other}' (expected: cast, new, check-plan, post, preview, final, demo)")),
    }
}

fn print_usage() {
    println!(
        "Usage: tse-rs run <subcommand> [args...]\n\
         Subcommands:\n  \
         cast                                  List available classic characters\n  \
         new <name> [--script <p>|--text <s>] Create clip folder + skeleton plan.json\n  \
         check-plan <name>                     Fast picture_words + setinfo check\n  \
         post <name> [--grade g] [--music-db d] Run foley + post-clip + mix + ffmpeg\n  \
         preview <name> [--resume] [--fast]    Render preview (or --fast 360x640) + post\n  \
         final <name> [--resume]               Render 1080x1920 final + post\n  \
         demo [--final] [--fast] [--resume]    Run built-in demo pipeline"
    );
}

fn find_root() -> PathBuf {
    if let Ok(cwd) = env::current_dir() {
        for anc in cwd.ancestors() {
            if anc.join("bounce/core/picture_words.json").is_file()
                || anc.join("make_video.py").is_file()
            {
                return anc.to_path_buf();
            }
        }
        return cwd;
    }
    PathBuf::from(".")
}

fn find_python(root: &Path) -> PathBuf {
    if let Some(p) = env::var_os("PYTHON") {
        if !p.is_empty() {
            return PathBuf::from(p);
        }
    }
    let unix_venv = root.join(".venv/bin/python");
    if unix_venv.is_file() {
        return unix_venv;
    }
    let win_venv = root.join(".venv/Scripts/python.exe");
    if win_venv.is_file() {
        return win_venv;
    }
    PathBuf::from(if cfg!(windows) { "python" } else { "python3" })
}

fn default_render_jobs(root: &Path) -> usize {
    let settings_path = root.join("settings.json");
    if let Ok(raw) = fs::read_to_string(settings_path) {
        if let Ok(v) = serde_json::from_str::<Value>(&raw) {
            if let Some(n) = v.get("render_jobs").and_then(|x| x.as_u64()) {
                return (n as usize).max(1);
            }
        }
    }
    3
}

fn clip_dir(root: &Path, name: &str) -> PathBuf {
    let p = Path::new(name);
    if p.is_dir() && (p.join("story.py").is_file() || p.join("plan.json").is_file()) {
        return p.to_path_buf();
    }
    root.join("bounce/clips").join(name)
}

// ------------------------------------------------------------------ cast

fn cmd_cast(root: &Path) -> Result<(), String> {
    let base = root.join("assets/avatars_classic");
    let entries = fs::read_dir(&base)
        .map_err(|e| format!("failed to read {}: {e}", base.display()))?;
    let mut names = Vec::new();
    for entry in entries.flatten() {
        let p = entry.path();
        if p.join("avatar.json").is_file() {
            if let Some(name) = p.file_name().and_then(|s| s.to_str()) {
                names.push(name.to_string());
            }
        }
    }
    names.sort();

    println!(
        "{} characters (picture of all of them: assets/cast_lineup.jpg; after adding characters: python tools/cast_picture.py):",
        names.len()
    );
    for n in &names {
        let spec = root.join("avatars_classic").join(format!("{n}.json"));
        let role = fs::read_to_string(&spec)
            .ok()
            .and_then(|raw| serde_json::from_str::<Value>(&raw).ok())
            .and_then(|v| v.get("role").and_then(|r| r.as_str()).map(str::to_string))
            .unwrap_or_default();
        println!("  {n:<12} {role}");
    }
    Ok(())
}

// ------------------------------------------------------------------ new

fn cmd_new(root: &Path, args: &[String]) -> Result<(), String> {
    let mut name: Option<String> = None;
    let mut script_path: Option<String> = None;
    let mut text_arg: Option<String> = None;

    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--script" => {
                i += 1;
                if i >= args.len() {
                    return Err("--script requires a file path".into());
                }
                script_path = Some(args[i].clone());
            }
            "--text" => {
                i += 1;
                if i >= args.len() {
                    return Err("--text requires a string".into());
                }
                text_arg = Some(args[i].clone());
            }
            flag if flag.starts_with('-') => {
                return Err(format!("unknown flag '{flag}' for 'new'"));
            }
            pos => {
                if name.is_none() {
                    name = Some(pos.to_string());
                } else {
                    return Err(format!("unexpected extra argument '{pos}' for 'new'"));
                }
            }
        }
        i += 1;
    }

    let name = name.ok_or_else(|| "usage: new <name> [--script <file> | --text <str>]".to_string())?;
    let d = root.join("bounce/clips").join(&name);
    fs::create_dir_all(d.join("audio"))
        .map_err(|e| format!("failed to create {}: {e}", d.display()))?;

    let raw_text = if let Some(t) = text_arg {
        t
    } else if let Some(sp) = script_path {
        let p = if Path::new(&sp).exists() {
            PathBuf::from(&sp)
        } else {
            root.join(&sp)
        };
        fs::read_to_string(&p)
            .map_err(|e| format!("failed to read script {}: {e}", p.display()))?
    } else {
        String::new()
    };

    let collapsed = raw_text.split_whitespace().collect::<Vec<_>>().join(" ");
    if !collapsed.is_empty() {
        fs::write(d.join("script.txt"), &collapsed)
            .map_err(|e| format!("failed to write script.txt: {e}"))?;
    }

    let story_py = d.join("story.py");
    if !story_py.exists() {
        fs::write(&story_py, STORY_STUB)
            .map_err(|e| format!("failed to write story.py: {e}"))?;
    }

    let plan_path = d.join("plan.json");
    if !collapsed.is_empty() && !plan_path.exists() {
        let beats: Vec<Value> = split_sentences(&collapsed)
            .into_iter()
            .map(|s| json!({ "text": s, "set": "baseplate", "place": {}, "do": [] }))
            .collect();
        let plan = json!({ "cast": {}, "beats": beats });
        let pretty = serde_json::to_string_pretty(&plan)
            .map_err(|e| format!("failed to serialize plan.json: {e}"))?;
        fs::write(&plan_path, pretty)
            .map_err(|e| format!("failed to write plan.json: {e}"))?;
    }

    println!("ready: {}", d.display());
    println!(
        "next: stage plan.json (sets, places, actions), then: python make_video.py voice {name}   (or put your own recording at audio/vo_raw.mp3 first)"
    );
    Ok(())
}

fn split_sentences(text: &str) -> Vec<String> {
    let mut out = Vec::new();
    let chars: Vec<char> = text.chars().collect();
    let mut i = 0;
    let n = chars.len();
    while i < n {
        let start = i;
        while i < n && !matches!(chars[i], '.' | '!' | '?') {
            i += 1;
        }
        if i == start {
            i += 1;
            continue;
        }
        while i < n && matches!(chars[i], '.' | '!' | '?' | '"') {
            i += 1;
        }
        let s: String = chars[start..i].iter().collect();
        let trimmed = s.trim();
        if !trimmed.is_empty() {
            out.push(trimmed.to_string());
        }
    }
    out
}

// ------------------------------------------------------------------ check-plan

#[derive(Deserialize)]
struct PictureWordsFile {
    entries: Vec<VocabEntry>,
}

#[derive(Deserialize)]
struct VocabEntry {
    words: Vec<String>,
    need: Vec<String>,
}

fn load_known_sets(root: &Path) -> HashSet<String> {
    let mut sets = HashSet::new();
    let setinfo_path = root.join("bounce/core/setinfo.py");
    if let Ok(raw) = fs::read_to_string(setinfo_path) {
        let mut in_sets = false;
        for line in raw.lines() {
            let trimmed = line.trim();
            if trimmed.starts_with("SETS = {") {
                in_sets = true;
                continue;
            }
            if in_sets {
                if line.starts_with('}') {
                    break;
                }
                if let Some(rest) = line.strip_prefix("    \"") {
                    if let Some(end) = rest.find('"') {
                        sets.insert(rest[..end].to_string());
                    }
                }
            }
        }
    }
    let setlib_dir = root.join("bounce/render/setlib");
    if let Ok(entries) = fs::read_dir(setlib_dir) {
        for entry in entries.flatten() {
            let p = entry.path();
            if p.extension().and_then(|e| e.to_str()) == Some("json") {
                if let Some(stem) = p.file_stem().and_then(|s| s.to_str()) {
                    sets.insert(stem.to_string());
                }
            }
        }
    }
    sets
}

fn load_renderable_held(root: &Path) -> HashSet<String> {
    let mut hand = HashSet::new();
    let propinfo_path = root.join("bounce/core/propinfo.py");
    if let Ok(raw) = fs::read_to_string(propinfo_path) {
        let mut in_props = false;
        for line in raw.lines() {
            let trimmed = line.trim();
            if trimmed.starts_with("PROPS = {") {
                in_props = true;
                continue;
            }
            if in_props {
                if line.starts_with('}') {
                    break;
                }
                if line.contains("hand=True") {
                    if let Some(q0) = trimmed.find('"') {
                        if let Some(q1) = trimmed[q0 + 1..].find('"') {
                            hand.insert(trimmed[q0 + 1..q0 + 1 + q1].to_string());
                        }
                    }
                }
            }
        }
    }
    hand
}

fn extract_words(text: &str) -> HashSet<String> {
    let mut set = HashSet::new();
    let lower = text.to_lowercase();
    let bytes = lower.as_bytes();
    let mut i = 0;
    while i < bytes.len() {
        if bytes[i].is_ascii_lowercase() {
            let start = i;
            i += 1;
            while i < bytes.len()
                && (bytes[i].is_ascii_lowercase() || bytes[i] == b'\'' || bytes[i] == b'-')
            {
                i += 1;
            }
            set.insert(lower[start..i].to_string());
        } else {
            i += 1;
        }
    }
    set
}

fn format_commas(val: i64) -> String {
    let neg = val < 0;
    let s = val.unsigned_abs().to_string();
    let mut out = String::new();
    for (idx, ch) in s.chars().rev().enumerate() {
        if idx > 0 && idx % 3 == 0 {
            out.push(',');
        }
        out.push(ch);
    }
    if neg {
        out.push('-');
    }
    out.chars().rev().collect()
}

fn value_truthy(v: Option<&Value>) -> bool {
    match v {
        None | Some(Value::Null) => false,
        Some(Value::Bool(b)) => *b,
        Some(Value::Number(n)) => n.as_f64().unwrap_or(0.0) != 0.0,
        Some(Value::String(s)) => !s.is_empty(),
        Some(Value::Array(a)) => !a.is_empty(),
        Some(Value::Object(m)) => !m.is_empty(),
    }
}

fn collect_evidence(b: &Value) -> HashSet<String> {
    let mut ev = HashSet::new();
    let set_name = b.get("set").and_then(|v| v.as_str()).unwrap_or("");
    ev.insert(format!("set:{set_name}"));

    if let Some(props) = b.get("props").and_then(|v| v.as_array()) {
        for p in props {
            let pname = p.get("name").and_then(|v| v.as_str());
            let pprop = p.get("prop").and_then(|v| v.as_str());
            let is_model = pprop.is_some()
                || p.get("kind").and_then(|v| v.as_str()) == Some("model")
                || value_truthy(p.get("model"));
            for nm in [pname, pprop].into_iter().flatten() {
                let low = nm.to_lowercase();
                ev.insert(format!("prop:{low}"));
                if is_model {
                    ev.insert(format!("model:{low}"));
                }
            }
            if matches!(pprop, Some("homework") | Some("homework_desk")) {
                ev.insert("prop:homework".to_string());
            }
        }
    }

    if let Some(dos) = b.get("do").and_then(|v| v.as_array()) {
        for d in dos {
            let v = d.get("do").and_then(|x| x.as_str()).unwrap_or("None");
            ev.insert(format!("verb:{v}"));
            match v {
                "hold" => {
                    let item = d.get("item").and_then(|x| x.as_str()).unwrap_or("phone");
                    ev.insert(format!("held:{item}"));
                    ev.insert("held:*".to_string());
                }
                "selfie" => {
                    ev.insert("held:phone".to_string());
                    let sink = d.get("sink").and_then(|x| x.as_f64()).unwrap_or(0.3);
                    if sink != 0.0 {
                        ev.insert("verb:sink".to_string());
                    }
                }
                "photo" => {
                    let item = d.get("item").and_then(|x| x.as_str()).unwrap_or("camera");
                    ev.insert(format!("held:{item}"));
                }
                "sit" => {
                    if let Some(on) = d.get("on").and_then(|x| x.as_str()) {
                        if on.starts_with("swing") {
                            ev.insert("verb:swing".to_string());
                            ev.insert("prop:swing".to_string());
                        }
                    }
                }
                "sleep" => {
                    ev.insert("verb:lie".to_string());
                    ev.insert("face:sleep".to_string());
                }
                "eat" | "give" => {
                    if let Some(item) = d.get("item").and_then(|x| x.as_str()) {
                        if !item.is_empty() {
                            ev.insert(format!("held:{item}"));
                            ev.insert("held:*".to_string());
                        }
                    }
                }
                "ride" => {
                    ev.insert("prop:bike".to_string());
                }
                "bug" => {
                    let st = d.get("to").and_then(|x| x.as_f64()).unwrap_or(1.0);
                    ev.insert("bug:spots".to_string());
                    if st >= 2.0 {
                        ev.insert("bug:antennae".to_string());
                    }
                    if st >= 3.0 {
                        ev.insert("bug:wings".to_string());
                    }
                }
                "draw" => {
                    let item = d.get("item").and_then(|x| x.as_str()).unwrap_or("marker");
                    ev.insert(format!("held:{item}"));
                    ev.insert("held:*".to_string());
                }
                "scoop" => {
                    ev.insert("verb:carry".to_string());
                    ev.insert("held:*".to_string());
                }
                _ => {}
            }
            if let Some(face) = d.get("face").and_then(|x| x.as_str()) {
                if !face.is_empty() {
                    ev.insert(format!("face:{face}"));
                }
            }
        }
    }

    if let Some(bugs) = b.get("bugs").and_then(|v| v.as_object()) {
        for st_val in bugs.values() {
            let st = st_val.as_f64().unwrap_or(0.0);
            if st > 0.0 {
                ev.insert("bug:spots".to_string());
                if st >= 2.0 {
                    ev.insert("bug:antennae".to_string());
                }
                if st >= 3.0 {
                    ev.insert("bug:wings".to_string());
                }
            }
        }
    }

    if value_truthy(b.get("flying")) {
        ev.insert("verb:fly".to_string());
    }
    if value_truthy(b.get("signs")) {
        ev.insert("sign".to_string());
    }

    if let Some(tags) = b.get("tags").and_then(|v| v.as_array()) {
        for tg in tags {
            ev.insert("tag".to_string());
            if let Some(txt) = tg.get("text").and_then(|x| x.as_str()) {
                if !txt.is_empty() {
                    ev.insert(format!("tag:{}", txt.to_lowercase()));
                }
            }
            if let Some(to) = tg.get("to").and_then(|x| x.as_f64()) {
                ev.insert(format!("tag:${}", format_commas(to.round() as i64)));
            }
        }
    }

    if let Some(turkeys) = b.get("turkeys").and_then(|v| v.as_array()) {
        for tk in turkeys {
            let style = tk.get("style").and_then(|x| x.as_str()).unwrap_or("turkey");
            ev.insert(format!("creature:{style}"));
            let head = style.split(':').next().unwrap_or("");
            ev.insert(format!("creature:{head}"));
            if value_truthy(tk.get("walk")) {
                ev.insert("verb:walk".to_string());
                let speed = tk.get("speed").and_then(|x| x.as_f64()).unwrap_or(5.5);
                if speed > 7.0 {
                    ev.insert("verb:run".to_string());
                }
            }
            if matches!(head, "beetle" | "ladybug" | "firefly" | "cootie" | "queen") {
                ev.insert("creature:bug".to_string());
            }
        }
    }

    if matches!(b.get("bus"), Some(v) if !v.is_null()) {
        ev.insert("bus".to_string());
    }

    let life_sum: i64 = b
        .get("life")
        .and_then(|v| v.as_array())
        .map(|arr| arr.iter().filter_map(|x| x.as_i64()).sum())
        .unwrap_or(0);
    if value_truthy(b.get("followers")) || life_sum >= 6 {
        ev.insert("crowd".to_string());
    }

    ev
}

fn cmd_check_plan(root: &Path, args: &[String]) -> Result<(), String> {
    let target = args
        .first()
        .ok_or_else(|| "usage: check-plan <name|plan.json>".to_string())?;
    let plan_path = if Path::new(target).is_file() {
        PathBuf::from(target)
    } else {
        root.join("bounce/clips").join(target).join("plan.json")
    };
    let plan_raw = fs::read_to_string(&plan_path)
        .map_err(|e| format!("failed to read {}: {e}", plan_path.display()))?;
    let plan: Value = serde_json::from_str(&plan_raw)
        .map_err(|e| format!("invalid JSON in {}: {e}", plan_path.display()))?;

    let vocab_path = root.join("bounce/core/picture_words.json");
    let vocab_raw = fs::read_to_string(&vocab_path)
        .map_err(|e| format!("failed to read {}: {e}", vocab_path.display()))?;
    let vocab: PictureWordsFile = serde_json::from_str(&vocab_raw)
        .map_err(|e| format!("invalid JSON in {}: {e}", vocab_path.display()))?;

    let known_sets = load_known_sets(root);
    let renderable_held = load_renderable_held(root);

    let beats = plan
        .get("beats")
        .and_then(|v| v.as_array())
        .ok_or_else(|| "plan.json missing 'beats' array".to_string())?;

    let mut bad = 0usize;
    let mut warnings = 0usize;

    for (i, b) in beats.iter().enumerate() {
        let set_name = b.get("set").and_then(|v| v.as_str()).unwrap_or("");
        if set_name.is_empty() {
            warnings += 1;
            println!("beat {i:2} SET warning: missing or empty set");
        } else {
            let base = set_name.strip_suffix("_night").unwrap_or(set_name);
            if !known_sets.contains(set_name) && !known_sets.contains(base) {
                bad += 1;
                println!("beat {i:2} SET: unknown set '{set_name}': build it (render/setlib) first");
            }
        }

        let place_empty = match b.get("place") {
            Some(Value::Object(m)) => m.is_empty(),
            _ => true,
        };
        if place_empty {
            warnings += 1;
            println!("beat {i:2} warn: empty place (no actors staged)");
        }

        let text = b.get("text").and_then(|v| v.as_str()).unwrap_or("");
        let ev = collect_evidence(b);
        let words = extract_words(text);
        let waive = b.get("not_shown").and_then(|v| v.as_object());

        for entry in &vocab.entries {
            let Some(hit) = entry.words.iter().find(|w| words.contains(w.as_str())) else {
                continue;
            };
            let ok = entry
                .need
                .iter()
                .any(|need| need.split('+').all(|part| ev.contains(part)));
            if ok {
                continue;
            }
            if let Some(wmap) = waive {
                if let Some((_k, why)) = wmap.iter().find(|(k, _)| {
                    let kl = k.to_lowercase();
                    entry.words.iter().any(|ew| *ew == kl)
                }) {
                    let why_s = why.as_str().unwrap_or("");
                    println!("beat {i:2} picture waiver '{hit}': {why_s}   <- show the user");
                    continue;
                }
            }
            bad += 1;
            println!(
                "beat {i:2} PICTURE: the line says '{hit}' but the beat stages none of: {}",
                entry.need.join(" or ")
            );
        }

        if let Some(dos) = b.get("do").and_then(|v| v.as_array()) {
            for d in dos {
                if d.get("do").and_then(|v| v.as_str()) == Some("hold") {
                    let item = d.get("item").and_then(|v| v.as_str()).unwrap_or("phone");
                    if !renderable_held.contains(item) {
                        warnings += 1;
                        println!("beat {i:2} picture warning: held item '{item}' is not built in the renderer yet");
                    }
                }
            }
        }
        if let Some(props) = b.get("props").and_then(|v| v.as_array()) {
            for p in props {
                if let Some(pname) = p.get("name").and_then(|v| v.as_str()) {
                    let has_model = value_truthy(p.get("prop"))
                        || p.get("kind").and_then(|v| v.as_str()) == Some("model")
                        || value_truthy(p.get("model"));
                    if !has_model {
                        warnings += 1;
                        println!("beat {i:2} picture warning: prop '{pname}' is a plain box (looks like a placeholder)");
                    }
                }
            }
        }
    }

    println!("\n{bad} problem(s), {warnings} warning(s)");
    if bad > 0 {
        Err(format!("{bad} plan check problem(s)"))
    } else {
        Ok(())
    }
}

// ------------------------------------------------------------------ post / preview / final / demo

#[derive(Clone, Copy, PartialEq, Eq)]
enum RenderMode {
    Preview,
    Final,
}

#[derive(Deserialize)]
struct StoryInspect {
    fps: u32,
    segs: Vec<SegInfo>,
}

#[derive(Deserialize)]
struct SegInfo {
    i: usize,
    name: String,
    t0: f64,
    t1: f64,
    set: String,
    f0: usize,
    f1: usize,
}

#[derive(Deserialize)]
struct TimingsFile {
    words: Vec<String>,
    times: Vec<[f64; 2]>,
    duration: f64,
}

#[derive(Deserialize)]
struct CaptionsFile {
    words: Vec<String>,
    times: Vec<[f64; 2]>,
}

fn inspect_story(root: &Path, clip: &Path) -> Result<StoryInspect, String> {
    let py = find_python(root);
    let story_py = clip.join("story.py");
    if !story_py.is_file() {
        return Err(format!("missing {}", story_py.display()));
    }
    let script = "import importlib.util, json, sys; \
        spec = importlib.util.spec_from_file_location('s', sys.argv[1]); \
        m = importlib.util.module_from_spec(spec); \
        spec.loader.exec_module(m); \
        print(json.dumps({'fps': int(m.FPS), 'segs': [{'i': i, 'name': str(s[0]), 't0': float(s[1]), 't1': float(s[2]), 'set': str(s[3]), 'f0': int(m.frames_of(s[1], s[2])[0]), 'f1': int(m.frames_of(s[1], s[2])[1])} for i, s in enumerate(m.SEGMENTS)]}))";
    let out = Command::new(&py)
        .arg("-c")
        .arg(script)
        .arg(&story_py)
        .output()
        .map_err(|e| format!("failed to run {}: {e}", py.display()))?;
    if !out.status.success() {
        let err = String::from_utf8_lossy(&out.stderr);
        return Err(format!("failed to inspect {}: {err}", story_py.display()));
    }
    serde_json::from_slice(&out.stdout)
        .map_err(|e| format!("invalid story inspect JSON: {e}"))
}

fn write_segs_meta(clip: &Path, segs: &[SegInfo]) -> Result<(), String> {
    let meta: Vec<Value> = segs
        .iter()
        .map(|s| json!({ "i": s.i, "t0": s.t0, "t1": s.t1, "set": s.set }))
        .collect();
    let json_str = serde_json::to_string(&meta)
        .map_err(|e| format!("failed to serialize segs_meta.json: {e}"))?;
    fs::write(clip.join("segs_meta.json"), json_str)
        .map_err(|e| format!("failed to write segs_meta.json: {e}"))
}

fn run_checked(cmd: &mut Command, label: &str) -> Result<(), String> {
    let status = cmd
        .stdin(Stdio::null())
        .status()
        .map_err(|e| format!("failed to spawn {label}: {e}"))?;
    if !status.success() {
        return Err(format!("{label} exited with {status}"));
    }
    Ok(())
}

fn run_post_pipeline(
    root: &Path,
    clip: &Path,
    fps: u32,
    grade: &str,
    music_db: f64,
    ambience: bool,
) -> Result<(), String> {
    let exe = env::current_exe().map_err(|e| format!("current_exe failed: {e}"))?;

    // Ensure segs_meta.json exists (supports running `post` on older clips)
    let segs_meta_path = clip.join("segs_meta.json");
    let segs_info: Vec<SegInfo> = if segs_meta_path.is_file() {
        let raw = fs::read_to_string(&segs_meta_path)
            .map_err(|e| format!("failed to read segs_meta.json: {e}"))?;
        let vals: Vec<Value> = serde_json::from_str(&raw)
            .map_err(|e| format!("invalid segs_meta.json: {e}"))?;
        vals.into_iter()
            .enumerate()
            .map(|(idx, v)| {
                let i = v.get("i").and_then(|x| x.as_u64()).unwrap_or(idx as u64) as usize;
                let t0 = v.get("t0").and_then(|x| x.as_f64()).unwrap_or(0.0);
                let t1 = v.get("t1").and_then(|x| x.as_f64()).unwrap_or(0.0);
                let set = v
                    .get("set")
                    .and_then(|x| x.as_str())
                    .unwrap_or("baseplate")
                    .to_string();
                let f0 = (t0 * fps as f64).round() as usize;
                let f1 = (t1 * fps as f64).round() as usize;
                SegInfo {
                    i,
                    name: format!("b{i:02}"),
                    t0,
                    t1,
                    set,
                    f0,
                    f1,
                }
            })
            .collect()
    } else {
        let insp = inspect_story(root, clip)?;
        write_segs_meta(clip, &insp.segs)?;
        insp.segs
    };

    // 1. Foley
    run_checked(
        Command::new(&exe)
            .arg("foley")
            .arg(clip)
            .arg("--core-dir")
            .arg(root.join("bounce/core")),
        "tse-rs foley",
    )?;
    if !ambience {
        fs::write(clip.join("amb.json"), "[]")
            .map_err(|e| format!("failed to clear amb.json: {e}"))?;
    }

    // 2. Build pairs + caps JSON for post-clip
    let is_frame = |p: &Path| {
        p.extension()
            .and_then(|e| e.to_str())
            .map(|e| e.eq_ignore_ascii_case("png") || e.eq_ignore_ascii_case("jpg") || e.eq_ignore_ascii_case("jpeg"))
            .unwrap_or(false)
    };
    let fdir = clip.join("frames");
    fs::create_dir_all(&fdir).map_err(|e| format!("failed to create frames dir: {e}"))?;
    if let Ok(entries) = fs::read_dir(&fdir) {
        for entry in entries.flatten() {
            let p = entry.path();
            if is_frame(&p) {
                let _ = fs::remove_file(p);
            }
        }
    }

    let mut pairs: Vec<[String; 2]> = Vec::new();
    let mut out_ext = "png".to_string();
    for s in &segs_info {
        let seg_frames_dir = clip.join("segs").join(s.i.to_string()).join("frames");
        let mut src_files = Vec::new();
        if let Ok(entries) = fs::read_dir(&seg_frames_dir) {
            for entry in entries.flatten() {
                let p = entry.path();
                if is_frame(&p) {
                    src_files.push(p);
                }
            }
        }
        src_files.sort();
        let expected = s.f1.saturating_sub(s.f0);
        if src_files.len() != expected {
            println!(
                "segment {} has {} frames, expected {}",
                s.i,
                src_files.len(),
                expected
            );
        }
        for (k, src) in src_files.into_iter().take(expected).enumerate() {
            let ext = src
                .extension()
                .and_then(|e| e.to_str())
                .map(|e| e.to_ascii_lowercase())
                .unwrap_or_else(|| "png".to_string());
            if pairs.is_empty() {
                out_ext = ext.clone();
            }
            let dst = fdir.join(format!("{:04}.{ext}", s.f0 + k + 1));
            pairs.push([
                src.to_string_lossy().into_owned(),
                dst.to_string_lossy().into_owned(),
            ]);
        }
    }

    let tm_raw = fs::read_to_string(clip.join("timings.json"))
        .map_err(|e| format!("failed to read timings.json: {e}"))?;
    let tm: TimingsFile =
        serde_json::from_str(&tm_raw).map_err(|e| format!("invalid timings.json: {e}"))?;
    let (words, times) = if clip.join("captions.json").is_file() {
        let cap_raw = fs::read_to_string(clip.join("captions.json"))
            .map_err(|e| format!("failed to read captions.json: {e}"))?;
        let cf: CaptionsFile =
            serde_json::from_str(&cap_raw).map_err(|e| format!("invalid captions.json: {e}"))?;
        (cf.words, cf.times)
    } else {
        (tm.words, tm.times)
    };

    let mut caps: Vec<Value> = Vec::new();
    for (k, w) in words.iter().enumerate() {
        if k >= times.len() {
            break;
        }
        let t0 = times[k][0];
        let t1 = if k + 1 < words.len() && k + 1 < times.len() {
            times[k + 1][0]
        } else {
            tm.duration
        };
        let text = w
            .trim_matches(|c: char| matches!(c, '"' | '.' | ',' | '!' | '?' | ';' | ':' | '¿' | '¡'))
            .to_lowercase();
        if !text.is_empty() {
            caps.push(json!([t0, t1, text, "word"]));
        }
    }

    let pairs_path = clip.join("_pairs.json");
    let caps_path = clip.join("_caps.json");
    fs::write(
        &pairs_path,
        serde_json::to_string(&pairs).map_err(|e| format!("serialize pairs: {e}"))?,
    )
    .map_err(|e| format!("write _pairs.json: {e}"))?;
    let caps_obj = json!({ "fps": fps, "captions": caps, "effects": [] });
    fs::write(
        &caps_path,
        serde_json::to_string(&caps_obj).map_err(|e| format!("serialize caps: {e}"))?,
    )
    .map_err(|e| format!("write _caps.json: {e}"))?;

    let mut post_cmd = Command::new(&exe);
    post_cmd
        .arg("post-clip")
        .arg(clip)
        .arg("--grade")
        .arg(grade)
        .arg("--fps")
        .arg(fps.to_string())
        .arg("--fonts")
        .arg(root.join("assets/fonts"))
        .arg("--pairs-json")
        .arg(&pairs_path)
        .arg("--caps-json")
        .arg(&caps_path);
    if grade == "none" {
        post_cmd.arg("--skip-grade");
    }
    let post_res = run_checked(&mut post_cmd, "tse-rs post-clip");
    let _ = fs::remove_file(&pairs_path);
    let _ = fs::remove_file(&caps_path);
    post_res?;

    // 3. Mix audio
    run_checked(
        Command::new(&exe)
            .arg("mix")
            .arg(clip)
            .arg("--seconds")
            .arg(format!("{:.3}", tm.duration))
            .arg("--sfx-dir")
            .arg(root.join("assets/sfx"))
            .arg("--music-db")
            .arg(format!("{music_db}")),
        "tse-rs mix",
    )?;

    // 4. Encode video + mux audio with ffmpeg
    let silent = clip.join("silent.mp4");
    let out = clip.join("out.mp4");
    let frame_pattern = fdir.join(format!("%04d.{out_ext}"));
    let final_audio = clip.join("audio/final_audio.wav");
    run_checked(
        Command::new("ffmpeg")
            .args(["-v", "error", "-y", "-framerate"])
            .arg(fps.to_string())
            .arg("-i")
            .arg(&frame_pattern)
            .args(["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium"])
            .arg(&silent),
        "ffmpeg encode",
    )?;
    run_checked(
        Command::new("ffmpeg")
            .args(["-v", "error", "-y", "-i"])
            .arg(&silent)
            .arg("-i")
            .arg(&final_audio)
            .args(["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest"])
            .arg(&out),
        "ffmpeg mux",
    )?;
    if std::env::var("TSE_CLEAN_AFTER_OUT").as_deref() == Ok("1") {
        let _ = fs::remove_dir_all(&fdir);
        let _ = fs::remove_file(&silent);
    }

    println!("done -> {}", out.display());
    Ok(())
}

fn cmd_post(root: &Path, args: &[String]) -> Result<(), String> {
    let mut name: Option<String> = None;
    let mut grade = "vivid".to_string();
    let mut music_db = 21.0_f64;
    let mut fps_opt: Option<u32> = None;
    let mut ambience = false;

    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--grade" => {
                i += 1;
                grade = args.get(i).ok_or("--grade requires a value")?.clone();
            }
            "--music-db" => {
                i += 1;
                let v = args.get(i).ok_or("--music-db requires a value")?;
                music_db = v.parse::<f64>().map_err(|_| format!("invalid --music-db '{v}'"))?;
            }
            "--fps" => {
                i += 1;
                let v = args.get(i).ok_or("--fps requires a value")?;
                fps_opt = Some(v.parse::<u32>().map_err(|_| format!("invalid --fps '{v}'"))?);
            }
            "--ambience" => ambience = true,
            flag if flag.starts_with('-') => return Err(format!("unknown flag '{flag}' for 'post'")),
            pos => {
                if name.is_none() {
                    name = Some(pos.to_string());
                } else {
                    return Err(format!("unexpected extra argument '{pos}' for 'post'"));
                }
            }
        }
        i += 1;
    }

    let name = name.ok_or_else(|| "usage: post <name> [--grade vivid] [--music-db 21]".to_string())?;
    let clip = clip_dir(root, &name);
    if !clip.is_dir() {
        return Err(format!("clip directory not found: {}", clip.display()));
    }
    let fps = match fps_opt {
        Some(f) => f,
        None => detect_fps(&clip).unwrap_or(24),
    };
    run_post_pipeline(root, &clip, fps, &grade, music_db, ambience)
}

fn detect_fps(clip: &Path) -> Option<u32> {
    let bake0 = clip.join("segs/0/bake.json");
    let raw = fs::read_to_string(bake0).ok()?;
    let v: Value = serde_json::from_str(&raw).ok()?;
    v.get("fps").and_then(|x| x.as_u64()).map(|x| x as u32)
}

#[allow(clippy::too_many_arguments)]
fn render_segments(
    root: &Path,
    clip: &Path,
    insp: &StoryInspect,
    res: &str,
    samples: u32,
    quality: Option<&str>,
    blur: Option<&str>,
    dof: Option<&str>,
    jobs: usize,
    resume: bool,
) -> Result<(), String> {
    let py = find_python(root);
    let run_py = root.join("bounce/run.py");
    let story_py = clip.join("story.py");

    let queue = Mutex::new(insp.segs.iter().collect::<VecDeque<_>>());
    let failed = Mutex::new(false);

    thread::scope(|scope| {
        for _ in 0..jobs.max(1) {
            scope.spawn(|| loop {
                let seg = {
                    let mut q = queue.lock().unwrap();
                    q.pop_front()
                };
                let Some(s) = seg else { break };

                let out = clip.join("segs").join(s.i.to_string());
                if resume {
                    let expected = s.f1.saturating_sub(s.f0);
                    let bake_ok = out.join("bake.json").is_file();
                    let cnt = fs::read_dir(out.join("frames"))
                        .map(|rd| {
                            rd.flatten()
                                .filter(|e| {
                                    e.path()
                                        .extension()
                                        .and_then(|x| x.to_str())
                                        .map(|x| {
                                            x.eq_ignore_ascii_case("png")
                                                || x.eq_ignore_ascii_case("jpg")
                                                || x.eq_ignore_ascii_case("jpeg")
                                        })
                                        .unwrap_or(false)
                                })
                                .count()
                        })
                        .unwrap_or(0);
                    if bake_ok && cnt == expected {
                        println!(
                            "segment {} {} skipped (resume: {cnt}/{expected} frames)",
                            s.i, s.name
                        );
                        continue;
                    }
                }

                let mut cmd = Command::new(&py);
                cmd.arg(&run_py)
                    .arg(&story_py)
                    .arg("--fps")
                    .arg(insp.fps.to_string())
                    .arg("--res")
                    .arg(res)
                    .arg("--samples")
                    .arg(samples.to_string())
                    .arg("--sheet-only")
                    .arg("--out")
                    .arg(&out)
                    .env("SEG", s.i.to_string());
                if let Some(q) = quality {
                    cmd.arg("--quality").arg(q);
                }
                if let Some(b) = blur {
                    cmd.arg("--blur").arg(b);
                }
                if let Some(d) = dof {
                    cmd.arg("--dof").arg(d);
                }

                match cmd.output() {
                    Ok(res_out) => {
                        let stdout = String::from_utf8_lossy(&res_out.stdout);
                        let ok = stdout.contains("done ->");
                        println!(
                            "segment {} {} {}",
                            s.i,
                            s.name,
                            if ok { "ok" } else { "FAILED" }
                        );
                        if !ok {
                            let stderr = String::from_utf8_lossy(&res_out.stderr);
                            let s_tail = tail_str(&stdout, 2000);
                            let e_tail = tail_str(&stderr, 2000);
                            eprintln!("{s_tail}\n{e_tail}");
                            *failed.lock().unwrap() = true;
                        }
                    }
                    Err(e) => {
                        eprintln!("segment {} {} FAILED to spawn: {e}", s.i, s.name);
                        *failed.lock().unwrap() = true;
                    }
                }
            });
        }
    });

    if *failed.lock().unwrap() {
        Err("one or more segments failed to render".into())
    } else {
        Ok(())
    }
}

fn tail_str(s: &str, max_bytes: usize) -> &str {
    if s.len() <= max_bytes {
        return s;
    }
    let mut idx = s.len() - max_bytes;
    while !s.is_char_boundary(idx) && idx < s.len() {
        idx += 1;
    }
    &s[idx..]
}

fn cmd_render_clip(root: &Path, args: &[String], mode: RenderMode) -> Result<(), String> {
    let mut name: Option<String> = None;
    let mut resume = false;
    let mut fast = false;
    let mut jobs: Option<usize> = None;
    let mut grade = "vivid".to_string();
    let mut music_db = 21.0_f64;
    let mut ambience = false;

    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--resume" => resume = true,
            "--fast" if mode == RenderMode::Preview => fast = true,
            "--jobs" => {
                i += 1;
                let v = args.get(i).ok_or("--jobs requires a value")?;
                jobs = Some(v.parse::<usize>().map_err(|_| format!("invalid --jobs '{v}'"))?);
            }
            "--grade" => {
                i += 1;
                grade = args.get(i).ok_or("--grade requires a value")?.clone();
            }
            "--music-db" => {
                i += 1;
                let v = args.get(i).ok_or("--music-db requires a value")?;
                music_db = v.parse::<f64>().map_err(|_| format!("invalid --music-db '{v}'"))?;
            }
            "--ambience" => ambience = true,
            flag if flag.starts_with('-') => {
                return Err(format!("unknown flag '{flag}'"));
            }
            pos => {
                if name.is_none() {
                    name = Some(pos.to_string());
                } else {
                    return Err(format!("unexpected extra argument '{pos}'"));
                }
            }
        }
        i += 1;
    }

    let label = if mode == RenderMode::Preview { "preview" } else { "final" };
    let name = name.ok_or_else(|| format!("usage: {label} <name> [--resume]"))?;
    let clip = clip_dir(root, &name);
    if !clip.is_dir() {
        return Err(format!("clip directory not found: {}", clip.display()));
    }

    let insp = inspect_story(root, &clip)?;
    write_segs_meta(&clip, &insp.segs)?;

    let (res, samples, quality, blur, dof) = match mode {
        RenderMode::Final => ("1080x1920", 24, Some("final"), None, None),
        RenderMode::Preview if fast => ("360x640", 4, None, Some("0"), Some("-1")),
        RenderMode::Preview => ("540x960", 8, None, None, None),
    };
    let jobs = jobs.unwrap_or_else(|| default_render_jobs(root));

    render_segments(root, &clip, &insp, res, samples, quality, blur, dof, jobs, resume)?;
    run_post_pipeline(root, &clip, insp.fps, &grade, music_db, ambience)
}

fn cmd_demo(root: &Path, args: &[String]) -> Result<(), String> {
    let mut is_final = false;
    let mut fast = false;
    let mut resume = false;
    let mut jobs: Option<usize> = None;

    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--final" => is_final = true,
            "--fast" => fast = true,
            "--resume" => resume = true,
            "--jobs" => {
                i += 1;
                let v = args.get(i).ok_or("--jobs requires a value")?;
                jobs = Some(v.parse::<usize>().map_err(|_| format!("invalid --jobs '{v}'"))?);
            }
            flag => return Err(format!("unknown flag '{flag}' for 'demo'")),
        }
        i += 1;
    }

    let clip = root.join("bounce/clips/demo");
    let audio_dir = clip.join("audio");
    fs::create_dir_all(&audio_dir).map_err(|e| format!("create audio dir: {e}"))?;
    for f in ["script.txt", "plan.json"] {
        fs::copy(root.join("examples/demo").join(f), clip.join(f))
            .map_err(|e| format!("copy examples/demo/{f}: {e}"))?;
    }
    if !clip.join("story.py").exists() {
        fs::write(clip.join("story.py"), STORY_STUB)
            .map_err(|e| format!("write story.py: {e}"))?;
    }

    let py = find_python(root);
    println!("1/3 making the voice...");
    let has_raw = fs::read_dir(&audio_dir)
        .map(|rd| {
            rd.flatten().any(|e| {
                e.file_name()
                    .to_str()
                    .map(|s| s.starts_with("vo_raw."))
                    .unwrap_or(false)
            })
        })
        .unwrap_or(false);
    if !has_raw {
        run_checked(
            Command::new(&py)
                .arg(root.join("audio_tools/make_voice.py"))
                .arg(&clip),
            "make_voice.py",
        )?;
    }
    run_checked(
        Command::new(&py)
            .arg(root.join("bounce/tools/vo_prep.py"))
            .arg(&clip)
            .arg(clip.join("script.txt"))
            .arg("15.0"),
        "vo_prep.py",
    )?;

    println!("2/3 checking the staging...");
    run_checked(
        Command::new(&py)
            .arg(root.join("make_video.py"))
            .arg("check")
            .arg("demo"),
        "make_video.py check demo",
    )?;

    println!("3/3 drawing the video (about 1-5 minutes)...");
    let insp = inspect_story(root, &clip)?;
    write_segs_meta(&clip, &insp.segs)?;

    let (res, samples, quality, blur, dof) = if is_final {
        ("1080x1920", 24, Some("final"), None, None)
    } else if fast {
        ("360x640", 4, None, Some("0"), Some("-1"))
    } else {
        ("540x960", 8, None, None, None)
    };
    let jobs = jobs.unwrap_or_else(|| default_render_jobs(root));

    render_segments(root, &clip, &insp, res, samples, quality, blur, dof, jobs, resume)?;
    run_post_pipeline(root, &clip, insp.fps, "vivid", 21.0, false)?;

    println!("\nYOUR TEST VIDEO IS READY: {}", clip.join("out.mp4").display());
    Ok(())
}
