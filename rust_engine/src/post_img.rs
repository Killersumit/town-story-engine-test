use std::cell::RefCell;
use std::collections::{BTreeSet, HashMap};
use std::fs::{self, File};
use std::io::BufWriter;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use image::codecs::jpeg::JpegEncoder;
use image::codecs::png::{CompressionType, FilterType as PngFilterType, PngEncoder};
use image::imageops::{resize, thumbnail, FilterType};
use image::{ExtendedColorType, GrayImage, ImageEncoder, RgbImage};
use rayon::prelude::*;
use serde::Deserialize;
use swash::scale::{Render, ScaleContext, Source};
use swash::shape::ShapeContext;
use swash::text::Script;
use swash::zeno::{Cap, Format, Join, Stroke, Style};
use swash::{CacheKey, FontRef};

// ---------------------------------------------------------------------------
// 1. Color grading (matches bounce/tools/grade.py)
// ---------------------------------------------------------------------------

#[derive(Clone, Copy)]
struct GradePreset {
    clarity: f32,
    clarity_sigma: f32,
    contrast: f32,
    black: f32,
    gamma: f32,
    vibrance: f32,
    sat: f32,
    warm: f32,
    shadow_cool: f32,
    green_damp: f32,
    green_warm: f32,
}

fn get_preset(name: &str) -> Result<GradePreset, String> {
    match name {
        "vivid" => Ok(GradePreset {
            clarity: 0.35,
            clarity_sigma: 0.022,
            contrast: 0.30,
            black: 0.012,
            gamma: 0.93,
            vibrance: 0.55,
            sat: 1.05,
            warm: 0.04,
            shadow_cool: 0.0,
            green_damp: 0.3,
            green_warm: 0.10,
        }),
        "vivid_v1" => Ok(GradePreset {
            clarity: 0.45,
            clarity_sigma: 0.022,
            contrast: 0.42,
            black: 0.025,
            gamma: 1.0,
            vibrance: 0.75,
            sat: 1.12,
            warm: 0.05,
            shadow_cool: 0.0,
            green_damp: 0.3,
            green_warm: 0.10,
        }),
        _ => Err(format!("unknown grade preset: {name}")),
    }
}

#[inline]
fn reflect_101(mut idx: isize, len: usize) -> usize {
    if len <= 1 {
        return 0;
    }
    let last = len as isize - 1;
    while idx < 0 || idx >= len as isize {
        if idx < 0 {
            idx = -idx;
        }
        if idx >= len as isize {
            idx = 2 * last - idx;
        }
    }
    idx as usize
}

fn gaussian_kernel_1d(sigma: f32) -> (usize, Vec<f32>) {
    let radius = (sigma * 3.5).ceil().max(1.0) as usize;
    let mut kernel = Vec::with_capacity(radius * 2 + 1);
    let inv_two_sig2 = 1.0 / (2.0 * sigma * sigma);
    let mut sum = 0.0f32;
    for d in -(radius as isize)..=(radius as isize) {
        let df = d as f32;
        let v = (-df * df * inv_two_sig2).exp();
        kernel.push(v);
        sum += v;
    }
    let inv_sum = 1.0 / sum;
    for v in &mut kernel {
        *v *= inv_sum;
    }
    (radius, kernel)
}

fn gaussian_blur_f32(src: &[f32], w: usize, h: usize, sigma: f32) -> Vec<f32> {
    if w == 0 || h == 0 || sigma <= 0.01 {
        return src.to_vec();
    }
    let (radius, kernel) = gaussian_kernel_1d(sigma);
    let mut tmp = vec![0.0f32; w * h];
    let mut dst = vec![0.0f32; w * h];

    // Horizontal pass
    for y in 0..h {
        let row = &src[y * w..(y + 1) * w];
        let out_row = &mut tmp[y * w..(y + 1) * w];
        for x in 0..w {
            let mut acc = 0.0f32;
            if x >= radius && x + radius < w {
                let start = x - radius;
                for (k, &kw) in kernel.iter().enumerate() {
                    acc += row[start + k] * kw;
                }
            } else {
                for (k, &kw) in kernel.iter().enumerate() {
                    let sx = reflect_101(x as isize + k as isize - radius as isize, w);
                    acc += row[sx] * kw;
                }
            }
            out_row[x] = acc;
        }
    }

    // Vertical pass
    for y in 0..h {
        let out_row = &mut dst[y * w..(y + 1) * w];
        if y >= radius && y + radius < h {
            for (k, &kw) in kernel.iter().enumerate() {
                let sy = y - radius + k;
                let in_row = &tmp[sy * w..(sy + 1) * w];
                for x in 0..w {
                    out_row[x] += in_row[x] * kw;
                }
            }
        } else {
            for (k, &kw) in kernel.iter().enumerate() {
                let sy = reflect_101(y as isize + k as isize - radius as isize, h);
                let in_row = &tmp[sy * w..(sy + 1) * w];
                for x in 0..w {
                    out_row[x] += in_row[x] * kw;
                }
            }
        }
    }

    dst
}

fn apply_grade(rgb: &mut [u8], w: usize, h: usize, p: &GradePreset) {
    let n = w * h;
    if n == 0 {
        return;
    }
    let mut lum = Vec::with_capacity(n);
    let inv255 = 1.0f32 / 255.0;
    for px in rgb.chunks_exact(3) {
        let r = px[0] as f32 * inv255;
        let g = px[1] as f32 * inv255;
        let b = px[2] as f32 * inv255;
        lum.push(0.2126 * r + 0.7152 * g + 0.0722 * b);
    }

    let sig = p.clarity_sigma * w as f32;
    let blur = gaussian_blur_f32(&lum, w, h, sig);
    let inv_one_minus_black = 1.0 / (1.0 - p.black);

    for (i, px) in rgb.chunks_exact_mut(3).enumerate() {
        let l = lum[i];
        let b_lum = blur[i];
        let ln = (l + p.clarity * (l - b_lum) * (1.0 - (2.0 * l - 1.0).abs())).clamp(0.0, 1.0);
        let clarity_scale = (ln + 1e-4) / (l + 1e-4);

        let mut r = (px[0] as f32 * inv255) * clarity_scale;
        let mut g = (px[1] as f32 * inv255) * clarity_scale;
        let mut b = (px[2] as f32 * inv255) * clarity_scale;

        // 2. Contrast S-curve + black point + gamma
        let s_r = r * r * (3.0 - 2.0 * r);
        let s_g = g * g * (3.0 - 2.0 * g);
        let s_b = b * b * (3.0 - 2.0 * b);
        r = ((r + p.contrast * (s_r - r) - p.black) * inv_one_minus_black)
            .clamp(0.0, 1.0)
            .powf(p.gamma);
        g = ((g + p.contrast * (s_g - g) - p.black) * inv_one_minus_black)
            .clamp(0.0, 1.0)
            .powf(p.gamma);
        b = ((b + p.contrast * (s_b - b) - p.black) * inv_one_minus_black)
            .clamp(0.0, 1.0)
            .powf(p.gamma);

        // 3. Vibrance + saturation + green_damp/green_warm
        let l2 = 0.2126 * r + 0.7152 * g + 0.0722 * b;
        let mx = r.max(g).max(b);
        let mn = r.min(g).min(b);
        let sat = (mx - mn) / (mx + 1e-4);
        let green = ((g - r.max(b)) * 4.0).clamp(0.0, 1.0);
        let k = p.sat * (1.0 + p.vibrance * 4.0 * sat * (1.0 - sat)) - p.green_damp * green;
        r = l2 + (r - l2) * k;
        g = l2 + (g - l2) * k;
        b = l2 + (b - l2) * k;
        r += p.green_warm * green * g;

        // 4. Warm non-sky, cool deep shadows
        let sky = ((b - r.max(g)) * 5.0).clamp(0.0, 1.0);
        let warm_w = p.warm * (1.0 - sky) * (l2 * 2.0).clamp(0.0, 1.0);
        r *= 1.0 + warm_w;
        b *= 1.0 - warm_w;
        let sh = p.shadow_cool * (1.0 - l2 * 3.0).clamp(0.0, 1.0);
        b += sh;

        px[0] = (r.clamp(0.0, 1.0) * 255.0 + 0.5) as u8;
        px[1] = (g.clamp(0.0, 1.0) * 255.0 + 0.5) as u8;
        px[2] = (b.clamp(0.0, 1.0) * 255.0 + 0.5) as u8;
    }
}

fn is_frame_ext(p: &Path) -> bool {
    p.extension()
        .and_then(|s| s.to_str())
        .map(|s| s.eq_ignore_ascii_case("png") || s.eq_ignore_ascii_case("jpg") || s.eq_ignore_ascii_case("jpeg"))
        .unwrap_or(false)
}

fn write_fast_frame(path: &Path, raw: &[u8], w: u32, h: u32) -> Result<(), String> {
    let file = File::create(path).map_err(|e| format!("create {}: {e}", path.display()))?;
    let mut writer = BufWriter::new(file);
    let is_jpg = path
        .extension()
        .and_then(|s| s.to_str())
        .map(|s| s.eq_ignore_ascii_case("jpg") || s.eq_ignore_ascii_case("jpeg"))
        .unwrap_or(false);
    if is_jpg {
        let mut enc = JpegEncoder::new_with_quality(&mut writer, 95);
        enc.encode(raw, w, h, ExtendedColorType::Rgb8)
            .map_err(|e| format!("encode jpg {}: {e}", path.display()))
    } else {
        let enc = PngEncoder::new_with_quality(writer, CompressionType::Fast, PngFilterType::Sub);
        enc.write_image(raw, w, h, ExtendedColorType::Rgb8)
            .map_err(|e| format!("encode png {}: {e}", path.display()))
    }
}

fn list_sorted_frames(dir: &Path) -> Result<Vec<PathBuf>, String> {
    let entries = fs::read_dir(dir).map_err(|e| format!("read_dir {}: {e}", dir.display()))?;
    let mut files = Vec::new();
    for ent in entries {
        let ent = ent.map_err(|e| format!("dir entry {}: {e}", dir.display()))?;
        let p = ent.path();
        if is_frame_ext(&p) && p.is_file() {
            files.push(p);
        }
    }
    files.sort();
    Ok(files)
}

pub fn cmd_grade(src: &Path, dst: &Path, preset: &str) -> Result<(), String> {
    let p = get_preset(preset)?;
    let pairs: Vec<(PathBuf, PathBuf)> = if src.is_file() {
        if let Some(parent) = dst.parent() {
            if !parent.as_os_str().is_empty() {
                fs::create_dir_all(parent)
                    .map_err(|e| format!("create_dir_all {}: {e}", parent.display()))?;
            }
        }
        vec![(src.to_path_buf(), dst.to_path_buf())]
    } else {
        fs::create_dir_all(dst).map_err(|e| format!("create_dir_all {}: {e}", dst.display()))?;
        let files = list_sorted_frames(src)?;
        files
            .into_iter()
            .filter_map(|f| f.file_name().map(|name| (f.clone(), dst.join(name))))
            .collect()
    };

    pairs.par_iter().try_for_each(|(s, d)| -> Result<(), String> {
        let img = image::open(s)
            .map_err(|e| format!("open {}: {e}", s.display()))?
            .to_rgb8();
        let (w, h) = img.dimensions();
        let mut raw = img.into_raw();
        apply_grade(&mut raw, w as usize, h as usize, &p);
        write_fast_frame(d, &raw, w, h)
    })?;

    println!("graded {}", pairs.len());
    Ok(())
}

// ---------------------------------------------------------------------------
// 2. Flashes, Captions (swash + sprite cache), Contact Sheets, QC
// ---------------------------------------------------------------------------

#[derive(Clone, Copy)]
enum FontRole {
    Title,
    Word,
}

#[derive(Clone, Copy)]
struct CaptionStyle {
    name: &'static str,
    role: FontRole,
    cap: f32,
    base: f32,
    below: Option<f32>,
    pitch: f32,
    stroke: f32,
    track: f32,
    wrap: f32,
    color: [u8; 3],
    pop: bool,
    order: u8,
}

fn style_spec(style: &str) -> CaptionStyle {
    match style {
        "sub" => CaptionStyle {
            name: "sub",
            role: FontRole::Title,
            cap: 16.0 / 540.0,
            base: 226.0 / 960.0,
            below: Some(33.5 / 960.0),
            pitch: 30.0 / 960.0,
            stroke: 2.6 / 540.0,
            track: -0.03,
            wrap: 0.80,
            color: [255, 255, 255],
            pop: false,
            order: 3,
        },
        "voice" => CaptionStyle {
            name: "voice",
            role: FontRole::Title,
            cap: 30.0 / 540.0,
            base: 228.0 / 960.0,
            below: None,
            pitch: 50.0 / 960.0,
            stroke: 2.5 / 540.0,
            track: 0.0,
            wrap: 0.80,
            color: [255, 255, 255],
            pop: true,
            order: 2,
        },
        "scream" => CaptionStyle {
            name: "scream",
            role: FontRole::Title,
            cap: 34.0 / 540.0,
            base: 230.0 / 960.0,
            below: None,
            pitch: 54.0 / 960.0,
            stroke: 2.5 / 540.0,
            track: 0.0,
            wrap: 0.80,
            color: [232, 48, 58],
            pop: true,
            order: 2,
        },
        "big" => CaptionStyle {
            name: "big",
            role: FontRole::Title,
            cap: 30.0 / 540.0,
            base: 0.64,
            below: None,
            pitch: 56.0 / 960.0,
            stroke: 4.0 / 540.0,
            track: -0.02,
            wrap: 0.85,
            color: [255, 255, 255],
            pop: false,
            order: 1,
        },
        "word" => CaptionStyle {
            name: "word",
            role: FontRole::Word,
            cap: 34.0 / 540.0,
            base: 0.61,
            below: None,
            pitch: 56.0 / 960.0,
            stroke: 5.0 / 540.0,
            track: 0.0,
            wrap: 0.90,
            color: [255, 255, 255],
            pop: true,
            order: 9,
        },
        _ => CaptionStyle {
            name: "title",
            role: FontRole::Title,
            cap: 22.5 / 540.0,
            base: 192.5 / 960.0,
            below: None,
            pitch: 39.0 / 960.0,
            stroke: 3.0 / 540.0,
            track: -0.035,
            wrap: 0.72,
            color: [255, 255, 255],
            pop: false,
            order: 0,
        },
    }
}

struct FontEntry {
    data: Vec<u8>,
    offset: u32,
    key: CacheKey,
    vars: Vec<(&'static str, f32)>,
    h_at_100: f32,
}

impl FontEntry {
    fn as_ref(&self) -> FontRef<'_> {
        FontRef {
            data: &self.data,
            offset: self.offset,
            key: self.key,
        }
    }

    fn load(path: &Path, vars: Vec<(&'static str, f32)>) -> Option<Self> {
        let data = fs::read(path).ok()?;
        let (offset, key) = {
            let fr = FontRef::from_index(&data, 0)?;
            (fr.offset, fr.key)
        };
        let mut entry = Self {
            data,
            offset,
            key,
            vars,
            h_at_100: 72.0,
        };
        entry.h_at_100 = measure_cap_h_at_100(&entry);
        Some(entry)
    }
}

fn measure_cap_h_at_100(font: &FontEntry) -> f32 {
    let fr = font.as_ref();
    let gid = fr.charmap().map('H');
    let mut ctx = ScaleContext::new();
    let mut scaler = ctx
        .builder(fr)
        .size(100.0)
        .hint(false)
        .variations(font.vars.iter().copied())
        .build();
    if let Some(img) = Render::new(&[Source::Outline])
        .format(Format::Alpha)
        .render(&mut scaler, gid)
    {
        if img.placement.height > 0 {
            return img.placement.height as f32;
        }
    }
    let m = fr.metrics(&[]);
    if m.cap_height > 0.0 && m.units_per_em > 0 {
        (m.cap_height / m.units_per_em as f32) * 100.0
    } else {
        72.0
    }
}

struct FontBank {
    word: FontEntry,
    title: FontEntry,
}

impl FontBank {
    fn load(fonts_dir: &Path) -> Result<Self, String> {
        let mut dirs = vec![fonts_dir.to_path_buf()];
        let fallback_dir = Path::new("assets/fonts");
        if fonts_dir != fallback_dir {
            dirs.push(fallback_dir.to_path_buf());
        }

        let try_candidates = |candidates: &[(&str, &[(&'static str, f32)])]| -> Option<FontEntry> {
            for d in &dirs {
                for &(name, vars) in candidates {
                    let p = d.join(name);
                    if p.exists() {
                        if let Some(fe) = FontEntry::load(&p, vars.to_vec()) {
                            return Some(fe);
                        }
                    }
                }
            }
            None
        };

        let word = try_candidates(&[
            ("Fredoka-var.ttf", &[("wght", 700.0), ("wdth", 100.0)]),
            ("Montserrat-800.ttf", &[]),
            ("Montserrat-900.ttf", &[]),
        ])
        .ok_or_else(|| format!("no caption font found in {}", fonts_dir.display()))?;

        let title = try_candidates(&[
            ("Montserrat-800.ttf", &[]),
            ("Montserrat-900.ttf", &[]),
            ("Fredoka-var.ttf", &[("wght", 700.0), ("wdth", 100.0)]),
        ])
        .ok_or_else(|| format!("no title font found in {}", fonts_dir.display()))?;

        Ok(Self { word, title })
    }

    fn get(&self, role: FontRole) -> &FontEntry {
        match role {
            FontRole::Word => &self.word,
            FontRole::Title => &self.title,
        }
    }
}

thread_local! {
    static SWASH_CTX: RefCell<(ShapeContext, ScaleContext)> =
        RefCell::new((ShapeContext::new(), ScaleContext::new()));
}

struct PositionedGlyph {
    id: u16,
    x: f32,
    y: f32,
}

fn shape_line(
    shape_ctx: &mut ShapeContext,
    font: &FontEntry,
    text: &str,
    ppem: f32,
    track_px: f32,
) -> (Vec<PositionedGlyph>, f32) {
    let fr = font.as_ref();
    let mut shaper = shape_ctx
        .builder(fr)
        .script(Script::Latin)
        .size(ppem)
        .variations(font.vars.iter().copied())
        .build();
    shaper.add_str(text);

    let mut glyphs = Vec::new();
    let mut pen_x = 0.0f32;
    let mut cluster_idx = 0usize;
    shaper.shape_with(|cluster| {
        if cluster_idx > 0 {
            pen_x += track_px;
        }
        cluster_idx += 1;
        for g in cluster.glyphs {
            glyphs.push(PositionedGlyph {
                id: g.id,
                x: pen_x + g.x,
                y: g.y,
            });
            pen_x += g.advance;
        }
    });
    (glyphs, pen_x)
}

fn wrap_lines(
    shape_ctx: &mut ShapeContext,
    font: &FontEntry,
    text: &str,
    ppem: f32,
    track_px: f32,
    max_w: f32,
) -> Vec<String> {
    let mut lines = Vec::new();
    for para in text.split('\n') {
        let mut cur = String::new();
        for w in para.split(' ') {
            let cand = if cur.is_empty() {
                w.to_string()
            } else if w.is_empty() {
                format!("{cur} ")
            } else {
                format!("{cur} {w}")
            };
            if !cur.is_empty() {
                let (_, width) = shape_line(shape_ctx, font, &cand, ppem, track_px);
                if width > max_w {
                    lines.push(cur);
                    cur = w.to_string();
                    continue;
                }
            }
            cur = cand;
        }
        lines.push(cur);
    }
    lines
}

#[derive(Hash, Eq, PartialEq, Clone)]
struct SpriteKey {
    text: String,
    style: &'static str,
    scale_q: u32,
    frame_w: u32,
    frame_h: u32,
}

struct CaptionSprite {
    x: i32,
    y_offset: i32,
    w: u32,
    h: u32,
    rgba_premul: Vec<u8>,
    last_line_offset_y: f32,
}

struct RasterizedGlyph {
    gx: i32,
    gy: i32,
    fill_left: i32,
    fill_top: i32,
    fill_w: u32,
    fill_h: u32,
    fill_data: Vec<u8>,
    stroke_left: i32,
    stroke_top: i32,
    stroke_w: u32,
    stroke_h: u32,
    stroke_data: Vec<u8>,
}

fn rasterize_caption_sprite(
    fonts: &FontBank,
    text: &str,
    st: CaptionStyle,
    scale_q: u32,
    frame_w: u32,
    frame_h: u32,
) -> CaptionSprite {
    let scale = scale_q as f32 / 25.0;
    let font = fonts.get(st.role);
    let cap_px = ((st.cap * frame_w as f32 * scale) * 4.0).round() / 4.0;
    let ppem = (100.0 * cap_px / font.h_at_100).round().max(6.0);
    let track_px = st.track * ppem;
    let sw = (st.stroke * frame_w as f32 * scale).round().max(1.0) as i32;

    SWASH_CTX.with(|cell| {
        let (shape_ctx, scale_ctx) = &mut *cell.borrow_mut();
        let lines = wrap_lines(
            shape_ctx,
            font,
            text,
            ppem,
            track_px,
            st.wrap * frame_w as f32,
        );
        let num_lines = lines.len();
        let last_line_offset_y = if num_lines > 0 {
            (num_lines - 1) as f32 * st.pitch * frame_h as f32
        } else {
            0.0
        };

        let fr = font.as_ref();
        let mut scaler = scale_ctx
            .builder(fr)
            .size(ppem)
            .hint(false)
            .variations(font.vars.iter().copied())
            .build();

        let fill_renderer = {
            let mut r = Render::new(&[Source::Outline]);
            r.format(Format::Alpha);
            r
        };
        let mut stroke_style = Stroke::new(2.0 * sw as f32);
        stroke_style.join(Join::Round).cap(Cap::Round);
        let stroke_renderer = {
            let mut r = Render::new(&[Source::Outline]);
            r.format(Format::Alpha);
            r.style(Style::Stroke(stroke_style));
            r
        };

        let mut glyphs_out = Vec::new();
        for (li, line) in lines.iter().enumerate() {
            let (shaped, line_w) = shape_line(shape_ctx, font, line, ppem, track_px);
            let line_x = (frame_w as f32 - line_w) * 0.5;
            let line_y = li as f32 * st.pitch * frame_h as f32;

            for g in shaped {
                let gx = (line_x + g.x).round() as i32;
                let gy = (line_y - g.y).round() as i32;

                let fill_img = fill_renderer.render(&mut scaler, g.id);
                let stroke_img = stroke_renderer.render(&mut scaler, g.id);

                if fill_img.is_none() && stroke_img.is_none() {
                    continue;
                }
                let (fill_left, fill_top, fill_w, fill_h, fill_data) = match fill_img {
                    Some(im) if im.placement.width > 0 && im.placement.height > 0 => (
                        im.placement.left,
                        im.placement.top,
                        im.placement.width,
                        im.placement.height,
                        im.data,
                    ),
                    _ => (0, 0, 0, 0, Vec::new()),
                };
                let (stroke_left, stroke_top, stroke_w, stroke_h, stroke_data) = match stroke_img {
                    Some(im) if im.placement.width > 0 && im.placement.height > 0 => (
                        im.placement.left,
                        im.placement.top,
                        im.placement.width,
                        im.placement.height,
                        im.data,
                    ),
                    _ => (0, 0, 0, 0, Vec::new()),
                };

                if fill_w == 0 && stroke_w == 0 {
                    continue;
                }

                glyphs_out.push(RasterizedGlyph {
                    gx,
                    gy,
                    fill_left,
                    fill_top,
                    fill_w,
                    fill_h,
                    fill_data,
                    stroke_left,
                    stroke_top,
                    stroke_w,
                    stroke_h,
                    stroke_data,
                });
            }
        }

        if glyphs_out.is_empty() {
            return CaptionSprite {
                x: 0,
                y_offset: 0,
                w: 0,
                h: 0,
                rgba_premul: Vec::new(),
                last_line_offset_y,
            };
        }

        let sh_dx = (sw as f32 * 0.5).round() as i32;
        let sh_dy = (sw as f32 * 1.2).round() as i32;
        let blur_sigma = (sw as f32 * 1.1).max(1.0);
        let blur_pad = (blur_sigma * 3.5).ceil() as i32 + 1;

        let mut min_x = i32::MAX;
        let mut min_y = i32::MAX;
        let mut max_x = i32::MIN;
        let mut max_y = i32::MIN;

        for g in &glyphs_out {
            if g.fill_w > 0 {
                let fx0 = g.gx + g.fill_left;
                let fy0 = g.gy - g.fill_top;
                let fx1 = fx0 + g.fill_w as i32;
                let fy1 = fy0 + g.fill_h as i32;
                min_x = min_x.min(fx0).min(fx0 + sh_dx - blur_pad);
                min_y = min_y.min(fy0).min(fy0 + sh_dy - blur_pad);
                max_x = max_x.max(fx1).max(fx1 + sh_dx + blur_pad);
                max_y = max_y.max(fy1).max(fy1 + sh_dy + blur_pad);
            }
            if g.stroke_w > 0 {
                let sx0 = g.gx + g.stroke_left;
                let sy0 = g.gy - g.stroke_top;
                let sx1 = sx0 + g.stroke_w as i32;
                let sy1 = sy0 + g.stroke_h as i32;
                min_x = min_x.min(sx0).min(sx0 + sh_dx - blur_pad);
                min_y = min_y.min(sy0).min(sy0 + sh_dy - blur_pad);
                max_x = max_x.max(sx1).max(sx1 + sh_dx + blur_pad);
                max_y = max_y.max(sy1).max(sy1 + sh_dy + blur_pad);
            }
        }

        let cw = (max_x - min_x).max(1) as usize;
        let ch = (max_y - min_y).max(1) as usize;
        let mut shadow_a = vec![0.0f32; cw * ch];
        let mut stroke_a = vec![0u8; cw * ch];
        let mut fill_a = vec![0u8; cw * ch];

        let blit_mask_max = |dst: &mut [u8], x0: i32, y0: i32, mw: u32, mh: u32, mask: &[u8]| {
            if mw == 0 || mh == 0 {
                return;
            }
            for row in 0..mh as usize {
                let dy = (y0 - min_y) + row as i32;
                if dy < 0 || dy >= ch as i32 {
                    continue;
                }
                let d_row = dy as usize * cw;
                let m_row = row * mw as usize;
                for col in 0..mw as usize {
                    let dx = (x0 - min_x) + col as i32;
                    if dx < 0 || dx >= cw as i32 {
                        continue;
                    }
                    let idx = d_row + dx as usize;
                    let src = mask[m_row + col];
                    if src > dst[idx] {
                        dst[idx] = src;
                    }
                }
            }
        };

        let sh_alpha = 110.0f32 / 255.0;
        let blit_shadow_over =
            |dst: &mut [f32], x0: i32, y0: i32, mw: u32, mh: u32, mask: &[u8]| {
                if mw == 0 || mh == 0 {
                    return;
                }
                for row in 0..mh as usize {
                    let dy = (y0 - min_y) + row as i32;
                    if dy < 0 || dy >= ch as i32 {
                        continue;
                    }
                    let d_row = dy as usize * cw;
                    let m_row = row * mw as usize;
                    for col in 0..mw as usize {
                        let dx = (x0 - min_x) + col as i32;
                        if dx < 0 || dx >= cw as i32 {
                            continue;
                        }
                        let m = mask[m_row + col] as f32 / 255.0;
                        if m > 0.0 {
                            let sa = m * sh_alpha;
                            let idx = d_row + dx as usize;
                            dst[idx] = sa + dst[idx] * (1.0 - sa);
                        }
                    }
                }
            };

        for g in &glyphs_out {
            if g.stroke_w > 0 {
                let sx0 = g.gx + g.stroke_left;
                let sy0 = g.gy - g.stroke_top;
                blit_mask_max(&mut stroke_a, sx0, sy0, g.stroke_w, g.stroke_h, &g.stroke_data);
                blit_shadow_over(
                    &mut shadow_a,
                    sx0 + sh_dx,
                    sy0 + sh_dy,
                    g.stroke_w,
                    g.stroke_h,
                    &g.stroke_data,
                );
            }
            if g.fill_w > 0 {
                let fx0 = g.gx + g.fill_left;
                let fy0 = g.gy - g.fill_top;
                blit_mask_max(&mut stroke_a, fx0, fy0, g.fill_w, g.fill_h, &g.fill_data);
                blit_mask_max(&mut fill_a, fx0, fy0, g.fill_w, g.fill_h, &g.fill_data);
                blit_shadow_over(
                    &mut shadow_a,
                    fx0 + sh_dx,
                    fy0 + sh_dy,
                    g.fill_w,
                    g.fill_h,
                    &g.fill_data,
                );
            }
        }

        let blurred_shadow = gaussian_blur_f32(&shadow_a, cw, ch, blur_sigma);
        let mut rgba_premul = vec![0u8; cw * ch * 4];
        let cr = st.color[0] as f32;
        let cg = st.color[1] as f32;
        let cb = st.color[2] as f32;

        for i in 0..cw * ch {
            let sh_a = blurred_shadow[i].clamp(0.0, 1.0);
            let st_a = stroke_a[i] as f32 / 255.0;
            let fl_a = fill_a[i] as f32 / 255.0;
            let bg_a = st_a + sh_a * (1.0 - st_a);
            let out_a = fl_a + bg_a * (1.0 - fl_a);
            let oi = i * 4;
            rgba_premul[oi] = (cr * fl_a + 0.5).min(255.0) as u8;
            rgba_premul[oi + 1] = (cg * fl_a + 0.5).min(255.0) as u8;
            rgba_premul[oi + 2] = (cb * fl_a + 0.5).min(255.0) as u8;
            rgba_premul[oi + 3] = (out_a * 255.0 + 0.5).min(255.0) as u8;
        }

        CaptionSprite {
            x: min_x,
            y_offset: min_y,
            w: cw as u32,
            h: ch as u32,
            rgba_premul,
            last_line_offset_y,
        }
    })
}

fn composite_sprite(frame: &mut [u8], fw: u32, fh: u32, sprite: &CaptionSprite, base_y: f32) {
    if sprite.w == 0 || sprite.h == 0 {
        return;
    }
    let sx = sprite.x;
    let sy = base_y.round() as i32 + sprite.y_offset;
    let sw = sprite.w as i32;
    let sh = sprite.h as i32;
    let fw_i = fw as i32;
    let fh_i = fh as i32;

    let x_start = 0.max(-sx);
    let y_start = 0.max(-sy);
    let x_end = sw.min(fw_i - sx);
    let y_end = sh.min(fh_i - sy);
    if x_start >= x_end || y_start >= y_end {
        return;
    }

    for py in y_start..y_end {
        let fy = (sy + py) as usize;
        let s_row = py as usize * sprite.w as usize;
        let f_row = fy * fw as usize;
        for px in x_start..x_end {
            let si = (s_row + px as usize) * 4;
            let sa = sprite.rgba_premul[si + 3];
            if sa == 0 {
                continue;
            }
            let di = (f_row + (sx + px) as usize) * 3;
            if sa == 255 {
                frame[di] = sprite.rgba_premul[si];
                frame[di + 1] = sprite.rgba_premul[si + 1];
                frame[di + 2] = sprite.rgba_premul[si + 2];
            } else {
                let inv = 255u16 - sa as u16;
                frame[di] = (sprite.rgba_premul[si] as u16 + (frame[di] as u16 * inv + 127) / 255)
                    .min(255) as u8;
                frame[di + 1] = (sprite.rgba_premul[si + 1] as u16
                    + (frame[di + 1] as u16 * inv + 127) / 255)
                    .min(255) as u8;
                frame[di + 2] = (sprite.rgba_premul[si + 2] as u16
                    + (frame[di + 2] as u16 * inv + 127) / 255)
                    .min(255) as u8;
            }
        }
    }
}

// ---------------------------------------------------------------------------
// JSON inputs & flash helper
// ---------------------------------------------------------------------------

#[derive(Clone)]
struct CaptionItem {
    t0: f64,
    t1: f64,
    text: String,
    style: String,
}

#[derive(Clone)]
struct FlashEffect {
    t: f64,
    color: [u8; 3],
    half: f64,
    peak: f64,
    frames: f64,
}

#[derive(Deserialize)]
struct CapsFile {
    fps: Option<u32>,
    #[serde(default)]
    captions: Vec<serde_json::Value>,
    #[serde(default)]
    effects: Vec<EffectRaw>,
}

#[derive(Deserialize)]
struct EffectRaw {
    kind: Option<String>,
    t: Option<f64>,
    color: Option<String>,
    half: Option<f64>,
    peak: Option<f64>,
    frames: Option<f64>,
}

#[derive(Deserialize)]
struct TimingsFile {
    #[serde(default)]
    words: Vec<String>,
    #[serde(default)]
    times: Vec<Vec<f64>>,
    duration: Option<f64>,
}

fn parse_hex_color(s: &str) -> [u8; 3] {
    let hex = s.trim_start_matches('#');
    if hex.len() >= 6 {
        let r = u8::from_str_radix(&hex[0..2], 16).unwrap_or(255);
        let g = u8::from_str_radix(&hex[2..4], 16).unwrap_or(255);
        let b = u8::from_str_radix(&hex[4..6], 16).unwrap_or(255);
        [r, g, b]
    } else {
        [255, 255, 255]
    }
}

fn load_captions_and_effects(
    clip: &Path,
    fps_arg: u32,
    caps_json: Option<&Path>,
) -> Result<(u32, Vec<CaptionItem>, Vec<FlashEffect>), String> {
    if let Some(cp) = caps_json {
        let raw = fs::read_to_string(cp).map_err(|e| format!("read {}: {e}", cp.display()))?;
        let parsed: CapsFile =
            serde_json::from_str(&raw).map_err(|e| format!("parse {}: {e}", cp.display()))?;
        let eff_fps = parsed.fps.filter(|&f| f > 0).unwrap_or(fps_arg);
        let mut caps = Vec::with_capacity(parsed.captions.len());
        for v in parsed.captions {
            if let Some(arr) = v.as_array() {
                if arr.len() >= 3 {
                    let t0 = arr[0].as_f64().unwrap_or(0.0);
                    let t1 = arr[1].as_f64().unwrap_or(0.0);
                    let text = arr[2].as_str().unwrap_or("").to_string();
                    let style = arr
                        .get(3)
                        .and_then(|s| s.as_str())
                        .unwrap_or("title")
                        .to_string();
                    caps.push(CaptionItem { t0, t1, text, style });
                }
            }
        }
        let mut flashes = Vec::new();
        for e in parsed.effects {
            if e.kind.as_deref() == Some("flash") {
                if let Some(t) = e.t {
                    flashes.push(FlashEffect {
                        t,
                        color: parse_hex_color(e.color.as_deref().unwrap_or("#ffffff")),
                        half: e.half.unwrap_or(3.0),
                        peak: e.peak.unwrap_or(1.0),
                        frames: e.frames.unwrap_or(30.0),
                    });
                }
            }
        }
        return Ok((eff_fps, caps, flashes));
    }

    let tm_path = clip.join("timings.json");
    let cp_path = clip.join("captions.json");
    if !tm_path.exists() && !cp_path.exists() {
        return Ok((fps_arg, Vec::new(), Vec::new()));
    }

    let tm_opt: Option<TimingsFile> = if tm_path.exists() {
        let raw =
            fs::read_to_string(&tm_path).map_err(|e| format!("read {}: {e}", tm_path.display()))?;
        Some(
            serde_json::from_str(&raw)
                .map_err(|e| format!("parse {}: {e}", tm_path.display()))?,
        )
    } else {
        None
    };

    let cp_opt: Option<TimingsFile> = if cp_path.exists() {
        let raw =
            fs::read_to_string(&cp_path).map_err(|e| format!("read {}: {e}", cp_path.display()))?;
        Some(
            serde_json::from_str(&raw)
                .map_err(|e| format!("parse {}: {e}", cp_path.display()))?,
        )
    } else {
        None
    };

    let duration = tm_opt
        .as_ref()
        .and_then(|t| t.duration)
        .or_else(|| cp_opt.as_ref().and_then(|c| c.duration))
        .unwrap_or(0.0);

    let (words, times) = match (cp_opt, tm_opt) {
        (Some(c), _) => (c.words, c.times),
        (None, Some(t)) => (t.words, t.times),
        (None, None) => (Vec::new(), Vec::new()),
    };

    let mut caps = Vec::with_capacity(words.len());
    for (k, w) in words.iter().enumerate() {
        let t0 = times.get(k).and_then(|v| v.first().copied()).unwrap_or(0.0);
        let t1 = if k + 1 < words.len() {
            times
                .get(k + 1)
                .and_then(|v| v.first().copied())
                .unwrap_or(duration)
        } else {
            duration
        };
        let text = w
            .trim_matches(|c: char| "\".,!?;:¿¡".contains(c))
            .to_lowercase();
        if !text.is_empty() {
            caps.push(CaptionItem {
                t0,
                t1,
                text,
                style: "word".to_string(),
            });
        }
    }

    Ok((fps_arg, caps, Vec::new()))
}

fn flash_alpha(effects: &[FlashEffect], t: f64) -> (f32, [u8; 3]) {
    let mut a = 0.0f64;
    let mut col = [255u8; 3];
    for e in effects {
        let dt = (t - e.t) * 30.0;
        if dt < -1e-6 {
            continue;
        }
        let mut v = e.peak * 0.5f64.powf(dt / e.half.max(0.1));
        if dt > e.frames {
            v = 0.0;
        }
        if v > a {
            a = v;
            col = e.color;
        }
    }
    if a >= 0.02 {
        (a.min(1.0) as f32, col)
    } else {
        (0.0, col)
    }
}

fn apply_flash(raw: &mut [u8], alpha: f32, col: [u8; 3]) {
    let inv = 1.0 - alpha;
    let fr = col[0] as f32 * alpha;
    let fg = col[1] as f32 * alpha;
    let fb = col[2] as f32 * alpha;
    for px in raw.chunks_exact_mut(3) {
        px[0] = (px[0] as f32 * inv + fr + 0.5).min(255.0) as u8;
        px[1] = (px[1] as f32 * inv + fg + 0.5).min(255.0) as u8;
        px[2] = (px[2] as f32 * inv + fb + 0.5).min(255.0) as u8;
    }
}

// ---------------------------------------------------------------------------
// Crisp 5x7 pixel font for contact sheet timestamps
// ---------------------------------------------------------------------------

fn glyph_5x7(ch: char) -> [u8; 7] {
    match ch {
        '0' => [0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110],
        '1' => [0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110],
        '2' => [0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111],
        '3' => [0b11110, 0b00001, 0b00001, 0b01110, 0b00001, 0b00001, 0b11110],
        '4' => [0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010],
        '5' => [0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110],
        '6' => [0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110],
        '7' => [0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000],
        '8' => [0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110],
        '9' => [0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00010, 0b01100],
        '.' => [0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b01100, 0b01100],
        's' => [0b00000, 0b00000, 0b01111, 0b10000, 0b01110, 0b00001, 0b11110],
        '-' => [0b00000, 0b00000, 0b00000, 0b11111, 0b00000, 0b00000, 0b00000],
        _ => [0; 7],
    }
}

fn draw_pixel_text(buf: &mut [u8], stride_w: usize, x0: usize, y0: usize, text: &str, col: [u8; 3]) {
    let mut cx = x0;
    for ch in text.chars() {
        let rows = glyph_5x7(ch);
        for (ry, &bits) in rows.iter().enumerate() {
            let py = y0 + ry;
            for rx in 0..5usize {
                if (bits >> (4 - rx)) & 1 != 0 {
                    let px = cx + rx;
                    if px < stride_w {
                        let di = (py * stride_w + px) * 3;
                        if di + 2 < buf.len() {
                            buf[di] = col[0];
                            buf[di + 1] = col[1];
                            buf[di + 2] = col[2];
                        }
                    }
                }
            }
        }
        cx += 6;
    }
}

// ---------------------------------------------------------------------------
// QC helpers (matches bounce/tools/frame_qc.py)
// ---------------------------------------------------------------------------

fn qc_stddev_from_luma_54x96(resized_54x96: &[u8]) -> f64 {
    let count = 54usize * 70usize;
    let slice = &resized_54x96[..count.min(resized_54x96.len())];
    if slice.is_empty() {
        return 0.0;
    }
    let n = slice.len() as f64;
    let sum: u64 = slice.iter().map(|&v| v as u64).sum();
    let mean = sum as f64 / n;
    let mut var = 0.0f64;
    for &v in slice {
        let d = v as f64 - mean;
        var += d * d;
    }
    (var / n).sqrt()
}

fn qc_stddev_from_rgb(raw: &[u8], w: u32, h: u32) -> f64 {
    let mut gray_raw = Vec::with_capacity((w * h) as usize);
    for px in raw.chunks_exact(3) {
        let l = (0.299 * px[0] as f32 + 0.587 * px[1] as f32 + 0.114 * px[2] as f32 + 0.5)
            .min(255.0) as u8;
        gray_raw.push(l);
    }
    let gray = GrayImage::from_raw(w, h, gray_raw).expect("luma dimensions match");
    let small = resize(&gray, 54, 96, FilterType::Triangle);
    qc_stddev_from_luma_54x96(small.as_raw())
}

fn finish_qc_report(bad: &[(f64, f64)], step: usize, fps: u32) {
    let mut runs: Vec<[f64; 2]> = Vec::new();
    let max_gap = step as f64 / fps as f64 + 0.01;
    for &(t, _sd) in bad {
        if let Some(last) = runs.last_mut() {
            if t - last[1] <= max_gap {
                last[1] = t;
                continue;
            }
        }
        runs.push([t, t]);
    }
    for [a, b] in &runs {
        println!(
            "FRAME {a:.1}-{b:.1}s: almost a single flat colour (camera inside something, or aimed at nothing)"
        );
    }
    println!("{} empty-frame problem(s)", runs.len());
}

pub fn cmd_qc(clip: &Path, step: usize, fps: u32) -> Result<(), String> {
    let fd = clip.join("frames");
    let files = list_sorted_frames(&fd)?;
    let step = step.max(1);
    let indices: Vec<usize> = (0..files.len()).step_by(step).collect();

    let mut bad: Vec<(f64, f64)> = indices
        .par_iter()
        .map(|&i| -> Result<Option<(f64, f64)>, String> {
            let luma = image::open(&files[i])
                .map_err(|e| format!("open {}: {e}", files[i].display()))?
                .to_luma8();
            let small = resize(&luma, 54, 96, FilterType::Triangle);
            let sd = qc_stddev_from_luma_54x96(small.as_raw());
            if sd < 9.0 {
                Ok(Some((i as f64 / fps as f64, sd)))
            } else {
                Ok(None)
            }
        })
        .collect::<Result<Vec<_>, _>>()?
        .into_iter()
        .flatten()
        .collect();

    bad.sort_by(|a, b| a.0.total_cmp(&b.0));
    finish_qc_report(&bad, step, fps);
    Ok(())
}

// ---------------------------------------------------------------------------
// 3. Fused post_clip pipeline
// ---------------------------------------------------------------------------

struct FrameOutput {
    frame_num: usize,
    thumb: Option<RgbImage>,
    qc_bad: Option<(f64, f64)>,
}

fn parse_frame_num(path: &Path, fallback_idx: usize) -> usize {
    path.file_stem()
        .and_then(|s| s.to_str())
        .and_then(|s| s.parse::<usize>().ok())
        .unwrap_or(fallback_idx + 1)
}

#[allow(clippy::too_many_arguments)]
pub fn cmd_post_clip(
    clip: &Path,
    grade: &str,
    fps: u32,
    fonts: &Path,
    pairs_json: Option<&Path>,
    caps_json: Option<&Path>,
    skip_grade: bool,
    skip_sheet: bool,
) -> Result<(), String> {
    let mut pairs: Vec<(PathBuf, PathBuf)> = if let Some(pj) = pairs_json {
        let raw = fs::read_to_string(pj).map_err(|e| format!("read {}: {e}", pj.display()))?;
        let arr: Vec<[PathBuf; 2]> =
            serde_json::from_str(&raw).map_err(|e| format!("parse {}: {e}", pj.display()))?;
        arr.into_iter().map(|[s, d]| (s, d)).collect()
    } else {
        let files = list_sorted_frames(&clip.join("frames"))?;
        files.into_iter().map(|f| (f.clone(), f)).collect()
    };

    if pairs.is_empty() {
        println!("0 empty-frame problem(s)");
        return Ok(());
    }

    // Ensure sorted order by destination path so sheet tiles and QC indices match frame order.
    pairs.sort_by(|a, b| a.1.cmp(&b.1));

    let mut parent_dirs = BTreeSet::new();
    for (_, d) in &pairs {
        if let Some(p) = d.parent() {
            if !p.as_os_str().is_empty() {
                parent_dirs.insert(p.to_path_buf());
            }
        }
    }
    for d in parent_dirs {
        fs::create_dir_all(&d).map_err(|e| format!("create_dir_all {}: {e}", d.display()))?;
    }

    let preset_opt = if skip_grade || grade == "none" {
        None
    } else {
        Some(get_preset(grade)?)
    };

    let (eff_fps, captions, flashes) = load_captions_and_effects(clip, fps, caps_json)?;
    let font_bank: Option<FontBank> = if captions.is_empty() {
        None
    } else {
        Some(FontBank::load(fonts)?)
    };
    let sprite_cache: Mutex<HashMap<SpriteKey, Arc<CaptionSprite>>> = Mutex::new(HashMap::new());
    let qc_step = 6usize;
    let tile_w = 120u32;

    let results: Vec<FrameOutput> = pairs
        .par_iter()
        .enumerate()
        .map(|(idx, (src, dst))| -> Result<FrameOutput, String> {
            let img = image::open(src)
                .map_err(|e| format!("open {}: {e}", src.display()))?
                .to_rgb8();
            let (w, h) = img.dimensions();
            let mut raw = img.into_raw();

            if let Some(ref p) = preset_opt {
                apply_grade(&mut raw, w as usize, h as usize, p);
            }

            let frame_num = parse_frame_num(dst, idx);
            let t = (frame_num.saturating_sub(1)) as f64 / eff_fps.max(1) as f64;

            let (fa, fcol) = flash_alpha(&flashes, t);
            if fa > 0.0 {
                apply_flash(&mut raw, fa, fcol);
            }

            if let Some(ref bank) = font_bank {
                let mut live: Vec<&CaptionItem> = captions
                    .iter()
                    .filter(|c| c.t0 <= t + 1e-6 && t < c.t1)
                    .collect();

                if !live.is_empty() {
                    live.sort_by_key(|c| style_spec(&c.style).order);
                    let mut last_title_base: Option<f32> = None;

                    for c in live {
                        let st = style_spec(&c.style);
                        let mut scale = 1.0f32;
                        if st.pop {
                            let k = (t - c.t0) * 30.0;
                            if k < 3.0 {
                                let u = (k / 3.0).clamp(0.0, 1.0) as f32;
                                scale = 0.78 + 0.22 * (1.0 - (1.0 - u) * (1.0 - u));
                            }
                        }
                        let scale_q = (scale * 25.0).round() as u32;
                        let key = SpriteKey {
                            text: c.text.clone(),
                            style: st.name,
                            scale_q,
                            frame_w: w,
                            frame_h: h,
                        };

                        let cached = {
                            let guard = sprite_cache.lock().unwrap();
                            guard.get(&key).cloned()
                        };
                        let sprite = match cached {
                            Some(sp) => sp,
                            None => {
                                let sp = Arc::new(rasterize_caption_sprite(
                                    bank,
                                    &c.text,
                                    st,
                                    scale_q,
                                    w,
                                    h,
                                ));
                                let mut guard = sprite_cache.lock().unwrap();
                                guard.entry(key).or_insert_with(|| Arc::clone(&sp)).clone()
                            }
                        };

                        let base_y = if st.name == "sub" {
                            if let (Some(lb), Some(below)) = (last_title_base, st.below) {
                                lb + below * h as f32
                            } else {
                                st.base * h as f32
                            }
                        } else {
                            st.base * h as f32
                        };

                        if st.name == "title" {
                            last_title_base = Some(base_y + sprite.last_line_offset_y);
                        }

                        composite_sprite(&mut raw, w, h, &sprite, base_y);
                    }
                }
            }

            write_fast_frame(dst, &raw, w, h)?;

            let qc_bad = if idx % qc_step == 0 {
                let sd = qc_stddev_from_rgb(&raw, w, h);
                if sd < 9.0 {
                    Some((idx as f64 / eff_fps.max(1) as f64, sd))
                } else {
                    None
                }
            } else {
                None
            };

            let thumb = if !skip_sheet {
                let tile_h = ((h as f32 * tile_w as f32) / w.max(1) as f32).max(1.0) as u32;
                let rgb_buf = RgbImage::from_raw(w, h, raw).expect("rgb buffer dimensions match");
                Some(thumbnail(&rgb_buf, tile_w, tile_h))
            } else {
                None
            };

            Ok(FrameOutput {
                frame_num,
                thumb,
                qc_bad,
            })
        })
        .collect::<Result<Vec<_>, _>>()?;

    if !skip_sheet && !results.is_empty() {
        let per = (eff_fps.max(1) * 3) as usize;
        let cols = 8usize;
        let bar_h = 14u32;
        let label_col = [255u8, 255, 80];
        let tile_h = results[0]
            .thumb
            .as_ref()
            .map(|t| t.height())
            .unwrap_or(1);
        let cell_h = bar_h + tile_h;

        let chunks: Vec<&[FrameOutput]> = results.chunks(per).collect();
        chunks
            .par_iter()
            .enumerate()
            .try_for_each(|(chunk_idx, chunk)| -> Result<(), String> {
                let rows = (chunk.len() + cols - 1) / cols;
                let sheet_w = cols as u32 * tile_w;
                let sheet_h = rows as u32 * cell_h;
                let mut sheet_buf = vec![0u8; (sheet_w * sheet_h * 3) as usize];

                for (ti, item) in chunk.iter().enumerate() {
                    let r = ti / cols;
                    let c = ti % cols;
                    let ox = c * tile_w as usize;
                    let oy = r * cell_h as usize;

                    let secs = (item.frame_num.saturating_sub(1)) as f64 / eff_fps.max(1) as f64;
                    let label = format!("{} {:.2}s", item.frame_num, secs);
                    draw_pixel_text(&mut sheet_buf, sheet_w as usize, ox + 2, oy + 4, &label, label_col);

                    if let Some(ref thumb) = item.thumb {
                        let tw = thumb.width() as usize;
                        let th = thumb.height() as usize;
                        let traw = thumb.as_raw();
                        for py in 0..th {
                            let dst_start = ((oy + bar_h as usize + py) * sheet_w as usize + ox) * 3;
                            let src_start = py * tw * 3;
                            let row_bytes = tw * 3;
                            sheet_buf[dst_start..dst_start + row_bytes]
                                .copy_from_slice(&traw[src_start..src_start + row_bytes]);
                        }
                    }
                }

                let sheet_path = clip.join(format!("sheet_{:02}.jpg", chunk_idx + 1));
                let file = File::create(&sheet_path)
                    .map_err(|e| format!("create {}: {e}", sheet_path.display()))?;
                let mut writer = BufWriter::new(file);
                let mut enc = JpegEncoder::new_with_quality(&mut writer, 85);
                enc.encode(&sheet_buf, sheet_w, sheet_h, ExtendedColorType::Rgb8)
                    .map_err(|e| format!("encode {}: {e}", sheet_path.display()))
            })?;
    }

    let bad: Vec<(f64, f64)> = results.iter().filter_map(|r| r.qc_bad).collect();
    finish_qc_report(&bad, qc_step, eff_fps.max(1));
    Ok(())
}
