//! The list of button presses on the right: one lane for each button, and the longer a button is held the longer its bar. It slides past a fixed marker at an even speed.
use std::sync::Arc;
#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Run { pub start: usize, pub len: usize, pub pads: [u8; 2] }
/// Buttons in the order of their lanes.
pub const KEYS: [(u8, &str); 8] = [(2, "←"), (8, "↑"), (4, "↓"), (1, "→"), (64, "B"), (128, "A"), (32, "選"), (16, "始")];
pub struct Script { pub name: String, pub total: usize, pub runs: Vec<Run>, pub reads: bool, pub open: bool, pub lanes: Vec<(usize, usize)> } // reads: one entry for each time the console reads the pads, not one for each frame. lanes: (player, number in KEYS) of the buttons this file uses
impl Script {
    pub fn new(name: String, v: &[[u8; 2]], reads: bool) -> Arc<Self> {
        let mut runs: Vec<Run> = vec![]; for (i, &p) in v.iter().enumerate() { match runs.last_mut() { Some(r) if r.pads == p => r.len += 1, _ => runs.push(Run { start: i, len: 1, pads: p }) } } let lanes = (0..2).flat_map(|p| (0..8).map(move |k| (p, k))).filter(|&(p, k)| runs.iter().any(|r| r.pads[p] & KEYS[k].0 != 0)).collect(); Arc::new(Script { name, total: v.len(), runs, reads, open: false, lanes })
    }
    /// A list that is still growing: what has been pressed so far.
    pub fn open(name: &str, v: &[[u8; 2]]) -> Arc<Self> { let mut s = Script::new(name.into(), v, false); Arc::get_mut(&mut s).unwrap().open = true; s }
    /// .pads (console_rig/host/rig.py), .fm2 (FCEUX), or text with two hexadecimal numbers a line (data/final.txt). A=80 B=40 Select=20 Start=10 Up=8 Down=4 Left=2 Right=1.
    pub fn read(path: &str) -> Result<Arc<Self>, String> {
        let b = std::fs::read(path).map_err(|e| format!("{path}: {e}"))?; let name = path.rsplit('/').next().unwrap_or(path).to_string();
        if path.ends_with(".pads") {
            let n = b.iter().position(|&c| c == b'\n').ok_or(format!("{path}: no header line"))?; if !String::from_utf8_lossy(&b[..n]).replace(' ', "").contains("\"console\":\"fc\"") { return Err(format!("{path}: not made for this console (need fc)")); }
            if (b.len() - n - 1) % 4 != 0 { return Err(format!("{path}: cut off")); } return Ok(Script::new(name, &b[n + 1..].chunks(4).map(|c| [c[0], c[2]]).collect::<Vec<_>>(), true));
        }
        let t = String::from_utf8_lossy(&b); let mut v = vec![];
        if path.ends_with(".fm2") {
            for l in t.lines().filter(|l| l.starts_with('|')) { let q: Vec<&str> = l.split('|').collect(); let pad = |s: Option<&&str>| s.map_or(0, |s| s.chars().take(8).enumerate().filter(|(_, c)| !matches!(c, '.' | ' ')).fold(0u8, |a, (i, _)| a | 1 << i)); v.push([pad(q.get(2)), pad(q.get(3))]); }
        } else {
            for (i, l) in t.lines().enumerate().filter(|(_, l)| !l.trim().is_empty() && !l.starts_with('#')) { let q: Vec<u8> = l.split_whitespace().map(|x| u8::from_str_radix(x, 16)).collect::<Result<_, _>>().map_err(|_| format!("{path} line {}: expected two hexadecimal numbers", i + 1))?; if q.is_empty() || q.len() > 2 { return Err(format!("{path} line {}: expected two hexadecimal numbers", i + 1)); } v.push([q[0], *q.get(1).unwrap_or(&0)]); }
        }
        if v.is_empty() { return Err(format!("{path}: no button presses in it")); } Ok(Script::new(name, &v, false))
    }
    /// How long each button is held: (start, length) in one lane, for the part between two positions.
    pub fn bars(&self, (p, k): (usize, usize), from: f64, to: f64) -> Vec<(usize, usize)> {
        let mut o: Vec<(usize, usize)> = vec![]; let first = self.runs.partition_point(|r| ((r.start + r.len) as f64) <= from);
        for r in self.runs[first..].iter().take_while(|r| (r.start as f64) < to).filter(|r| r.pads[p] & KEYS[k].0 != 0) { match o.last_mut() { Some(b) if b.0 + b.1 == r.start => b.1 += r.len, _ => o.push((r.start, r.len)) } } o
    }
    /// Which line is being carried out at this position, and how far through it (0 to 1).
    pub fn find(&self, at: f64) -> (usize, f64) { let at = at.clamp(0., self.total as f64); let i = self.runs.partition_point(|r| r.start as f64 <= at).saturating_sub(1); let r = &self.runs[i]; (i, ((at - r.start as f64) / r.len as f64).clamp(0., 1.)) }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn lines_and_positions() {
        let s = Script::new("t".into(), &[[0, 0], [0, 0], [1, 0], [1, 0], [1, 0], [1, 128]], false);
        assert_eq!(s.runs, vec![Run { start: 0, len: 2, pads: [0, 0] }, Run { start: 2, len: 3, pads: [1, 0] }, Run { start: 5, len: 1, pads: [1, 128] }]);
        assert_eq!(s.find(0.), (0, 0.)); assert_eq!(s.find(2.), (1, 0.)); assert_eq!(s.find(3.5), (1, 0.5)); assert_eq!(s.find(5.5), (2, 0.5)); assert_eq!(s.find(99.), (2, 1.)); assert_eq!(s.lanes, vec![(0, 3), (1, 5)]);
    }
    #[test]
    fn a_button_held_through_other_changes_is_one_bar() { let s = Script::new("t".into(), &[[1, 0], [1, 0], [129, 0], [1, 0], [0, 0], [1, 0]], false); assert_eq!(s.bars((0, 3), 0., 9.), vec![(0, 4), (5, 1)]); assert_eq!(s.bars((0, 5), 0., 9.), vec![(2, 1)]); assert_eq!(s.bars((0, 3), 4., 5.), vec![]); }
    #[test]
    fn same_presses_from_every_format() {
        let d = concat!(env!("CARGO_MANIFEST_DIR"), "/../../data/"); let a = Script::read(&format!("{d}final.txt")).unwrap(); let b = Script::read(&format!("{d}reconstructed.fm2")).unwrap(); let n = a.total.min(b.total); println!("{} {}", a.total, b.total);
        let flat = |s: &Script| { let mut v = vec![]; for r in &s.runs { v.extend(std::iter::repeat(r.pads).take(r.len)); } v }; let (a, b) = (flat(&a), flat(&b)); assert_eq!(a[..n], b[..n]);
        let p = std::env::temp_dir().join("mario_view_test.pads"); let mut o = b"{\"console\": \"fc\", \"bits\": 8}\n".to_vec(); for x in &a { o.extend([x[0], 0, x[1], 0]); } std::fs::write(&p, o).unwrap(); let c = Script::read(p.to_str().unwrap()).unwrap(); assert!(c.reads); assert_eq!(flat(&c), a); std::fs::remove_file(p).unwrap();
    }
}
