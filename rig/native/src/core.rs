//! The emulator (our C core) and the follower that finds which moment of the demo the console shows.
use std::ffi::{c_char, c_int, c_void, CString};
extern "C" {
    fn L_load(f: *const c_char) -> c_int;
    fn L_size() -> c_int;
    fn L_power(n: *mut c_void);
    fn L_frame(n: *mut c_void, a: u8, b: u8);
    fn L_render(n: *mut c_void, o: *mut u8);
    fn L_ram(n: *mut c_void) -> *mut u8;
}
pub const W: usize = 256;
pub const H: usize = 240;
pub fn load_rom(path: &str) -> Result<(), String> {
    let p = CString::new(path).unwrap();
    if unsafe { L_load(p.as_ptr()) } == 0 { Ok(()) } else { Err(format!("cannot load {path}")) }
}
#[derive(Clone)]
pub struct Console(Box<[u64]>);
impl Console {
    pub fn new() -> Self {
        let mut b = vec![0u64; unsafe { L_size() } as usize / 8 + 1].into_boxed_slice();
        unsafe { L_power(b.as_mut_ptr() as _) };
        Console(b)
    }
    /// One game frame with the buttons of both pads (A=128 B=64 Select=32 Start=16 Up=8 Down=4 Left=2 Right=1).
    pub fn frame(&mut self, p1: u8, p2: u8) { unsafe { L_frame(self.0.as_mut_ptr() as _, p1, p2) } }
    pub fn render(&mut self, o: &mut [u8]) { assert!(o.len() == W * H); unsafe { L_render(self.0.as_mut_ptr() as _, o.as_mut_ptr()) } }
    pub fn ram(&mut self) -> &mut [u8] { unsafe { std::slice::from_raw_parts_mut(L_ram(self.0.as_mut_ptr() as _), 2048) } }
    /// Our cartridge's tiny difference: see cartridge_quirk() in common.py.
    fn step(&mut self, quirk: bool) { if quirk { self.quirk(); } self.frame(0, 0); }
    fn quirk(&mut self) { let r = self.ram(); if r[0x770] == 0 && r[0x717] == 0 && r[0x0e] == 8 { r[0x400] = 24; } }
    /// Start of a title round (see console() in common.py). What happens in the round then depends only on the game's 21-step timer, $077F.
    fn title() -> Self {
        let mut c = Console::new(); let mut p = (9, 9);
        loop {
            c.frame(0, 0); let r = c.ram(); let q = (r[0x770], r[0x772]);
            if p == (0, 0) && q == (0, 1) && r[9] == 0 && r[0x7a7] != 0x52 { return c; }
            p = q;
        }
    }
}
const HEX: [u32; 64] = [0x666666,0x002A88,0x1412A7,0x3B00A4,0x5C007E,0x6E0040,0x6C0600,0x561D00,0x333500,0x0B4800,0x005200,0x004F08,0x00404D,0,0,0,0xADADAD,0x155FD9,0x4240FF,0x7527FE,0xA01ACC,0xB71E7B,0xB53120,0x994E00,0x6B6D00,0x388700,0x0C9300,0x008F32,0x007C8D,0,0,0,0xFFFEFF,0x64B0FF,0x9290FF,0xC676FF,0xF36AFF,0xFE6ECC,0xFE8170,0xEA9E22,0xBCBE00,0x88D800,0x5CE430,0x45E082,0x48CDDE,0x4F4F4F,0,0,0xFFFEFF,0xC0DFFF,0xD3D2FF,0xE8C8FF,0xFBC2FF,0xFEC4EA,0xFECCC5,0xF7D8A5,0xE4E594,0xCFEF96,0xBDF4AB,0xB3F3CC,0xB5EBF2,0xB8B8B8,0,0];
pub fn palette() -> [[f32; 4]; 64] { std::array::from_fn(|i| [(HEX[i] >> 16 & 255) as f32 / 255., (HEX[i] >> 8 & 255) as f32 / 255., (HEX[i] & 255) as f32 / 255., 1.]) }

// Small picture used for matching: 64 x 60 cells of brightness, each minus its surroundings, so uneven light does not matter.
const CW: usize = 64;
const CH: usize = 60;
const X1: usize = 60; // the console draws nothing at the far right
const Y0: usize = 4;
const Y1: usize = 57;
const N: usize = X1 * (Y1 - Y0);
fn describe(c: &[f32; CW * CH], out: &mut [f32]) {
    let mut s = [0f32; (CW + 1) * (CH + 1)];
    for y in 0..CH { let mut r = 0.; for x in 0..CW { r += c[y * CW + x]; s[(y + 1) * (CW + 1) + x + 1] = s[y * (CW + 1) + x + 1] + r; } }
    let mut k = 0; let mut sum = 0.;
    for y in Y0..Y1 { for x in 0..X1 {
        let (a, b, l, r) = (y - 2, (y + 3).min(CH), x.saturating_sub(2), (x + 3).min(CW)); let g = |y: usize, x: usize| s[y * (CW + 1) + x];
        let v = c[y * CW + x] - (g(b, r) - g(a, r) - g(b, l) + g(a, l)) / ((b - a) * (r - l)) as f32; out[k] = v; sum += v; k += 1;
    } }
    let m = sum / N as f32; let mut n = 0.; for v in out.iter_mut() { *v -= m; n += *v * *v; } let n = 1. / (n.sqrt() + 20.); for v in out.iter_mut() { *v *= n; }
}
/// Where the game picture sits in the capture: left, right, top, bottom in capture pixels.
pub struct Area(pub [f64; 4]);
impl Area {
    pub fn read(path: &str) -> Result<Self, String> {
        let t = std::fs::read_to_string(path).map_err(|e| format!("{path}: {e} (run cartridge.py first)"))?; let v: Vec<f64> = t.split_whitespace().filter_map(|x| x.parse().ok()).collect(); v.try_into().map(Area).map_err(|_| format!("{path}: need 4 numbers"))
    }
}
pub struct Moment { pub round: usize, pub frame: usize, pub of: usize, pub fit: f32, pub sure: bool, pub step: i32 } // step: game frames since the last picture, JUMP = found again elsewhere
pub const JUMP: i32 = 9999;
/// One demo round. There are 21, one for each value the 21-step timer can have at its start; next = the round that follows it.
struct Round { from: usize, len: usize, next: usize, d: Vec<i8>, keep: Vec<Console>, script: std::sync::Arc<crate::script::Script> }
/// Follows the untouched title demo. score[j] = how badly the last pictures fit if the console shows moment j now.
pub struct Follower { rounds: Vec<Round>, score: Vec<f32>, old: Vec<f32>, cost: Vec<f32>, place: Vec<usize>, n: u32, bad: u32, last: Option<(usize, usize)>, xs: Vec<[usize; 7]>, ys: Vec<[usize; 6]>, me: Vec<f32>, me8: Vec<i8>, unit: f32, now: Console, at: Option<(usize, usize)> }
const SLIP: f32 = 0.25; // how much better a skip or a repeat must fit before we believe it
const STAY: f32 = 0.6; // how much better another place must fit before we leave the line we follow
const REACH: i64 = 24;
const KEEP: usize = 8; // a full copy of the emulator is kept every 8 frames; the ones between are played again when needed
const ONE: f32 = 1000.; // brightness numbers are kept as whole numbers, 1/1000 each
fn whole(a: &[f32], o: &mut Vec<i8>) { o.extend(a.iter().map(|v| (v * ONE).round().clamp(-127., 127.) as i8)); }
fn dot(a: &[i8], b: &[i8]) -> f32 { a.iter().zip(b).map(|(&x, &y)| x as i32 * y as i32).sum::<i32>() as f32 }
impl Round {
    fn play(start: &Console, phase: u8, quirk: bool, bright: &[f32; 64]) -> Round {
        let mut c = start.clone(); c.ram()[0x77f] = phase; let mut r = Round { from: 0, len: 0, next: 0, d: vec![], keep: vec![], script: crate::script::Script::new(String::new(), &[], false) }; let mut held = vec![]; let (mut p, mut img, mut f) = ((9, 9), vec![0u8; W * H], vec![0f32; N]);
        loop {
            if r.len % KEEP == 0 { r.keep.push(c.clone()); }
            c.step(quirk); c.render(&mut img); let mut g = [0f32; CW * CH]; for y in 0..H { for x in 0..W { g[y / 4 * CW + x / 4] += bright[(img[y * W + x] & 63) as usize] / 16.; } }
            describe(&g, &mut f); whole(&f, &mut r.d); r.len += 1; let m = c.ram(); let q = (m[0x770], m[0x772]); held.push([if m[0x717] > 0 { m[0x6fc] } else { 0 }, 0]); if p == (0, 0) && q == (0, 1) { r.next = m[0x77f] as usize; r.script = crate::script::Script::new("標題示範".into(), &held, false); return r; } p = q;
        }
    }
}
impl Follower {
    pub fn new(area: &Area, w: usize, h: usize, quirk: bool) -> Self {
        let bright = palette().map(|c| 255. * (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2])); let start = Console::title();
        let mut rounds: Vec<Round> = std::thread::scope(|s| { let t: Vec<_> = (0..7).map(|k| { let (start, bright) = (start.clone(), &bright); s.spawn(move || (0..3).map(|i| Round::play(&start, k * 3 + i, quirk, bright)).collect::<Vec<_>>()) }).collect(); t.into_iter().flat_map(|t| t.join().unwrap()).collect() });
        let mut m = 0; for r in &mut rounds { r.from = m; m += r.len; }
        let a = &area.0; let at = |lo: f64, hi: f64, n: usize, i: usize, k: usize, m: usize, max: usize| (lo + (hi - lo) * (i as f64 + (k as f64 + 0.5) / m as f64) / n as f64).clamp(0., max as f64 - 1.) as usize;
        let xs = (0..CW).map(|i| std::array::from_fn(|k| at(a[0], a[1], CW, i, k, 7, w))).collect(); let ys = (0..CH).map(|i| std::array::from_fn(|k| at(a[2], a[3], CH, i, k, 6, h))).collect();
        Follower { rounds, score: vec![0.; m], old: vec![0.; m], cost: vec![0.; m], place: vec![0; 21], n: 0, bad: 0, last: None, xs, ys, me: vec![0.; N], me8: vec![], unit: 1., now: start, at: None }
    }
    /// luma: the brightness plane of the capture. lost: pictures the card dropped just before this one.
    pub fn step(&mut self, luma: &[u8], stride: usize, lost: u32) -> Moment {
        let mut g = [0f32; CW * CH];
        for y in 0..CH { for &r in &self.ys[y] { let row = &luma[r * stride..]; for x in 0..CW { let mut s = 0u32; for &c in &self.xs[x] { s += row[c] as u32; } g[y * CW + x] += s as f32 / 42.; } } }
        describe(&g, &mut self.me); self.me8.clear(); whole(&self.me, &mut self.me8); self.unit = 1. / (ONE * ONE);
        let settled = self.n > 60;                      // then look only near the best place of each of the 21 rounds. All stay alive, so a wrong guess is corrected as soon as something moves.
        for _ in 0..=lost {                             // one game frame passes: normally +1, at the price of SLIP also 0 or +2. A round is followed by the one its timer leads to.
            std::mem::swap(&mut self.score, &mut self.old); let o = &self.old;
            for r in &self.rounds { let s = &mut self.score[r.from..r.from + r.len]; let v = &o[r.from..r.from + r.len]; for j in 2..r.len { s[j] = v[j - 1].min(v[j - 2].min(v[j]) + SLIP); } s[0] = v[0] + SLIP; s[1] = v[0].min(v[1] + SLIP); }
            for q in &self.rounds { let r = &self.rounds[q.next]; let e = q.from + q.len; let s = &mut self.score[r.from..]; s[0] = s[0].min(o[e - 1].min(o[e - 2] + SLIP)); s[1] = s[1].min(o[e - 1] + SLIP); }
        }
        for (k, r) in self.rounds.iter().enumerate() {
            let c = &mut self.cost[r.from..r.from + r.len]; let one = |j: usize| 1. - dot(&self.me8, &r.d[j * N..(j + 1) * N]) * self.unit;
            if settled { c.fill(4.); let l = self.place[k] as i64; for x in -REACH..=REACH { let j = (l + 1 + lost as i64 + x).rem_euclid(r.len as i64) as usize; c[j] = one(j); } } else { for (j, v) in c.iter_mut().enumerate() { *v = one(j); } }
            let s = &mut self.score[r.from..r.from + r.len]; let (mut at, mut lo) = (0, f32::MAX); for (j, (v, c)) in s.iter_mut().zip(c.iter()).enumerate() { *v = *v * 0.99 + c; if *v < lo { lo = *v; at = j; } } self.place[k] = at;
        }
        let (mut b, mut lo) = ((0, 0), f32::MAX); for (k, r) in self.rounds.iter().enumerate() { let v = self.score[r.from + self.place[k]]; if v < lo { lo = v; b = (k, self.place[k]); } }
        // Several rounds look the same while nothing moves: stay on the line we are on unless another is clearly better.
        if let Some((k, j)) = self.last { let mut best = (b, lo + STAY); for d in 0..=(2 + lost as usize * 2) { let (mut k2, mut j2) = (k, j + d); if j2 >= self.rounds[k].len { j2 -= self.rounds[k].len; k2 = self.rounds[k].next; } let v = self.score[self.rounds[k2].from + j2]; if v < best.1 { best = ((k2, j2), v); } } b = best.0; }
        for v in &mut self.score { *v = (*v - lo).min(50.); }
        let r = &self.rounds[b.0]; self.n += 1; let fit = 1. - self.cost[r.from + b.1]; self.bad = if fit < 0.7 { self.bad + 1 } else { 0 };
        let step = match self.last { None => 1, Some((k, j)) => { let d = if self.rounds[k].next == b.0 && b.1 < 60 && j + 60 > self.rounds[k].len { (self.rounds[k].len - j + b.1) as i32 } else if k == b.0 { b.1 as i32 - j as i32 } else { JUMP }; if (0..=2 * (lost as i32 + 1)).contains(&d) { d } else { JUMP } } };
        let m = Moment { round: b.0, frame: b.1, of: r.len, fit, sure: self.n > 60 && fit >= 0.6, step }; self.last = Some(b); if self.bad > 45 { self.n = 0; self.bad = 0; self.last = None; self.score.fill(0.); } m
    }
    /// Bring the emulator to this moment, from the nearest kept copy or simply by playing on.
    fn seek(&mut self, k: usize, j: usize, quirk: bool) { if self.at == Some((k, j)) { return; } let near = matches!(self.at, Some((a, b)) if a == k && b < j && j - b <= KEEP); if !near { self.now = self.rounds[k].keep[j / KEEP].clone(); } let from = if near { self.at.unwrap().1 + 1 } else { j / KEEP * KEEP }; for _ in from..=j { self.now.step(quirk); } self.at = Some((k, j)); }
    /// The emulator's picture and its 2 KB of memory at this moment, and the memory one frame earlier.
    pub fn show(&mut self, m: &Moment, quirk: bool, img: &mut [u8], ram: &mut [u8], before: &mut [u8]) { if m.frame > 0 { self.seek(m.round, m.frame - 1, quirk); } else { let k = (0..21).find(|&k| self.rounds[k].next == m.round).unwrap_or(m.round); self.seek(k, self.rounds[k].len - 1, quirk); } before.copy_from_slice(self.now.ram()); self.seek(m.round, m.frame, quirk); ram.copy_from_slice(self.now.ram()); self.now.render(img); }
    /// Where the two pictures differ: 60 x 53 cells.
    pub fn difference(&self, m: &Moment, out: &mut Vec<f32>) { let d = &self.rounds[m.round].d[m.frame * N..(m.frame + 1) * N]; out.clear(); out.extend(self.me.iter().zip(d).map(|(a, &b)| (a - b as f32 / ONE).abs())); }
    /// The buttons the game presses by itself in this round.
    pub fn script(&self, m: &Moment) -> std::sync::Arc<crate::script::Script> { self.rounds[m.round].script.clone() }
    pub fn lines(&self) -> String { self.rounds.iter().enumerate().map(|(k, r)| format!("{k}:{}->{}", r.len, r.next)).collect::<Vec<_>>().join(" ") }
}
