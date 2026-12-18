use clap::{Parser, Subcommand};
use std::path::PathBuf;
use std::process;

#[derive(Parser)]
#[command(name = "tse-rs", about = "Town Story Engine fast native Rust pipeline")]
struct Cli {
    #[command(subcommand)]
    cmd: Cmd,
}

#[derive(Subcommand)]
enum Cmd {
    /// Grade frames in parallel (vivid / vivid_v1)
    Grade {
        src: PathBuf,
        dst: PathBuf,
        #[arg(long, default_value = "vivid")]
        preset: String,
    },
    /// Fused grade + flashes + captions + contact sheets + frame QC for a clip directory
    PostClip {
        clip: PathBuf,
        #[arg(long, default_value = "vivid")]
        grade: String,
        #[arg(long, default_value_t = 24)]
        fps: u32,
        #[arg(long, default_value = "assets/fonts")]
        fonts: PathBuf,
        #[arg(long)]
        pairs_json: Option<PathBuf>,
        #[arg(long)]
        caps_json: Option<PathBuf>,
        #[arg(long)]
        skip_grade: bool,
        #[arg(long)]
        skip_sheet: bool,
    },
    /// Scan rendered frames for flat/solid empty frames
    Qc {
        clip: PathBuf,
        #[arg(long, default_value_t = 6)]
        step: usize,
        #[arg(long, default_value_t = 24)]
        fps: u32,
    },
    /// Generate foley sfx.json and amb.json from baked segments
    Foley {
        clip: PathBuf,
        #[arg(long, default_value = "bounce/core")]
        core_dir: PathBuf,
    },
    /// Tighten silences in a voiceover wav file
    Tidy {
        input: PathBuf,
        output: PathBuf,
        #[arg(long, default_value_t = 0.22)]
        max_pause: f64,
    },
    /// Mix voice, music, foley SFX, and ambience -> audio/final_audio.wav
    Mix {
        clip: PathBuf,
        #[arg(long)]
        seconds: Option<f64>,
        #[arg(long, default_value = "assets/sfx")]
        sfx_dir: PathBuf,
        #[arg(long, default_value_t = 22.0)]
        music_db: f64,
    },
    /// Run native CLI actions (cast, new, check-plan, post, preview, final, demo)
    Run {
        #[arg(trailing_var_arg = true, allow_hyphen_values = true)]
        args: Vec<String>,
    },
}

fn main() {
    let cli = Cli::parse();
    let res = match cli.cmd {
        Cmd::Grade { src, dst, preset } => tse_rs::post_img::cmd_grade(&src, &dst, &preset),
        Cmd::PostClip {
            clip,
            grade,
            fps,
            fonts,
            pairs_json,
            caps_json,
            skip_grade,
            skip_sheet,
        } => tse_rs::post_img::cmd_post_clip(
            &clip,
            &grade,
            fps,
            &fonts,
            pairs_json.as_deref(),
            caps_json.as_deref(),
            skip_grade,
            skip_sheet,
        ),
        Cmd::Qc { clip, step, fps } => tse_rs::post_img::cmd_qc(&clip, step, fps),
        Cmd::Foley { clip, core_dir } => tse_rs::audio::cmd_foley(&clip, &core_dir),
        Cmd::Tidy { input, output, max_pause } => tse_rs::audio::cmd_tidy(&input, &output, max_pause),
        Cmd::Mix { clip, seconds, sfx_dir, music_db } => {
            tse_rs::audio::cmd_mix(&clip, seconds, &sfx_dir, music_db)
        }
        Cmd::Run { args } => tse_rs::cli_core::cmd_run(&args),
    };
    if let Err(e) = res {
        eprintln!("tse-rs error: {e}");
        process::exit(1);
    }
}
