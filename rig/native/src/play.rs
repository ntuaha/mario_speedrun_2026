//! --play: no capture card. You press keys, the presses travel through a drawing of the six wires to our emulator, and the game answers.
//! What a missing wire does follows the firmware (rig/arduino/pad.c) and the way the game reads its pads. It is a simulation: nothing here is measured on the console.
use crate::{core::Console, script::Script, ui::*};
use std::{io::Write, process::{Command, Stdio}, sync::{atomic::{AtomicBool, AtomicU32, AtomicU8, Ordering::Relaxed}, Arc, Mutex}};
pub static HELD: AtomicU32 = AtomicU32::new(0); // keys down now: 1P in the high byte, 2P in the low byte
pub static WIRES: AtomicU8 = AtomicU8::new(63); // bit 0 = wire ① … bit 5 = wire ⑥
pub static SWAP: AtomicBool = AtomicBool::new(false); // the wires of 1P and 2P are in each other's port
pub static AGAIN: AtomicBool = AtomicBool::new(false);
pub static REAL: AtomicBool = AtomicBool::new(false); // --pad: the keys go to the real console
static OUT: Mutex<Option<std::process::ChildStdin>> = Mutex::new(None);
/// Down now, on the keyboard or on a game pad.
fn down() -> u32 { HELD.load(Relaxed) | crate::gamepad::DOWN.load(Relaxed) }
/// Hand the keys that are down to keys.py.
pub fn tell() { if let Some(o) = &mut *OUT.lock().unwrap() { let k = down(); let _ = writeln!(o, "{:x} {:x}", k >> 8, k & 255); } }
/// Start keys.py. It lets every button go when this program ends, however it ends, because its input closes.
pub fn real(port: u16) {
    REAL.store(true, Relaxed); let f = concat!(env!("CARGO_MANIFEST_DIR"), "/../arduino/keys.py");
    let mut c = Command::new("python3").args([f, "--udp", &port.to_string()]).stdin(Stdio::piped()).spawn().unwrap_or_else(|e| crate::fail(&format!("python3 {f}: {e}"))); *OUT.lock().unwrap() = c.stdin.take();
    std::thread::spawn(move || loop { tell(); std::thread::sleep(std::time::Duration::from_millis(100)) });
}
pub fn let_go() { HELD.store(0, Relaxed); crate::gamepad::DOWN.store(0, Relaxed); tell(); }
/// Places on the keyboard, not letters, so a Chinese input method does not matter. (key code, player, button)
const KEYS: [(u16, u8, u8); 16] = [(126, 0, 8), (125, 0, 4), (123, 0, 2), (124, 0, 1), (6, 0, 64), (7, 0, 128), (49, 0, 32), (36, 0, 16), (13, 1, 8), (1, 1, 4), (0, 1, 2), (2, 1, 1), (3, 1, 64), (5, 1, 128), (15, 1, 32), (17, 1, 16)];
const DIGITS: [u16; 7] = [18, 19, 20, 21, 23, 22, 26]; // 1 … 7
/// Returns false if the key means nothing here.
pub fn key(code: u16, down: bool, again: bool) -> bool {
    if let Some(&(_, p, b)) = KEYS.iter().find(|k| k.0 == code) { let m = (b as u32) << if p == 0 { 8 } else { 0 }; if down { HELD.fetch_or(m, Relaxed); } else { HELD.fetch_and(!m, Relaxed); } if !again { tell(); } return true; } if REAL.load(Relaxed) { return false; }
    let n = DIGITS.iter().position(|&c| c == code); if n.is_none() && code != 29 { return false; }
    if down && !again { match n { Some(6) => { SWAP.fetch_xor(true, Relaxed); } Some(n) => { WIRES.fetch_xor(1 << n, Relaxed); } None => AGAIN.store(true, Relaxed) } } true
}
/// Everything the drawing shows.
#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Line { pub on: u8, pub swap: bool, pub held: [u8; 2], pub got: [u8; 2] }
impl Line {
    pub fn new(on: u8, swap: bool, held: [u8; 2]) -> Self {
        let has = |n: u8| on >> (n - 1) & 1 != 0;
        // No GND or Latch: the Uno never sees a reading start, so its Data pins stay inputs, and an open Data line counts as "not pressed".
        // No Clock: the Uno stays at the first button, A, and the console reads that one eight times.
        let pad = |p: u8, clock: u8, data: u8| if !(has(1) && has(2) && has(data)) { 0 } else if has(clock) { p } else if p & 128 != 0 { 255 } else { 0 };
        let (a, b) = (pad(held[0], 3, 5), pad(held[1], 4, 6)); Line { on, swap, held, got: if swap { [b, a] } else { [a, b] } }
    }
    fn has(&self, n: usize) -> bool { self.on >> (n - 1) & 1 != 0 }
    /// What to say about this state.
    fn words(&self) -> [String; 2] {
        let off: Vec<&str> = (1..=6).filter(|&n| !self.has(n)).map(|n| WIRE[n - 1].0).collect();
        if off.is_empty() && !self.swap { return ["六條線都接好，1P、2P 也沒插反。".into(), "按數字 1–6 可以拔掉那條線，按 7 把 1P、2P 對調。".into()]; }
        if off.is_empty() { return ["1P、2P 插反：按 1P 的鍵，遊戲當成 2P。".into(), "開始一人遊戲後，1P 按右，瑪利歐不會動。".into()]; }
        let why = if !self.has(1) { "沒有 GND：兩邊沒有共同基準，這裡當作全都收不到。" } else if !self.has(2) { "沒有 Latch：Uno 不知道何時開始送，兩支都沒反應。" } else if !self.has(5) && !self.has(6) { "沒接 Data：主機有在問，但收不到按鍵（①–④ 的階段就是這樣）。" } else if !self.has(5) { "1P 沒接 Data：主機收不到 1P 的按鍵。" } else if !self.has(6) { "2P 沒接 Data：主機收不到 2P 的按鍵。" } else if !self.has(3) { "1P 沒有 Clock：只送得出第一個鍵 A，按 A 會變成八個鍵全按。" } else { "2P 沒有 Clock：只送得出第一個鍵 A，按 A 會變成八個鍵全按。" };
        [format!("拔掉了 {}{}", off.join(" "), if self.swap { "，而且 1P、2P 插反" } else { "" }), why.into()]
    }
}
pub struct Play { console: Console, done: Vec<[u8; 2]>, pub list: Option<(Arc<Script>, f64)>, pub script: Option<Arc<Script>>, pub line: Line, n: usize }
impl Play {
    pub fn new(script: Option<Arc<Script>>) -> Self { Play { console: Console::new(), done: vec![], list: None, script, line: Line::new(63, false, [0; 2]), n: 0 } }
    /// One game frame. far: buttons that arrived on the UDP port.
    pub fn frame(&mut self, far: [u8; 2], img: &mut [u8], ram: &mut [u8], before: &mut [u8]) {
        if AGAIN.swap(false, Relaxed) { self.console = Console::new(); self.done.clear(); self.n = 0; }
        let k = down(); let mut h = [(k >> 8) as u8 | far[0], k as u8 | far[1]];
        if let Some(s) = &self.script { if self.n < s.total { let p = s.runs[s.find(self.n as f64).0].pads; h = [h[0] | p[0], h[1] | p[1]]; } }
        self.line = Line::new(WIRES.load(Relaxed), SWAP.load(Relaxed), h); before.copy_from_slice(self.console.ram()); self.console.frame(self.line.got[0], self.line.got[1]); self.console.render(img); ram.copy_from_slice(self.console.ram()); self.n += 1;
        if let Some(s) = &self.script { self.list = Some((s.clone(), self.n as f64)); return; }
        self.done.push(h); let s = if self.n % 3 == 1 || self.list.is_none() { Script::open("你按的鍵", &self.done) } else { self.list.as_ref().unwrap().0.clone() }; self.list = Some((s, self.n as f64));
    }
}
/// number, name, console end, breadboard, Uno end, colour, towards the Uno?
const WIRE: [(&str, &str, &str, &str, &str, u32, bool); 6] = [("①", "GND", "1P 孔 1 號", "i1 — j1", "GND", 0xc8c8ce, true), ("②", "Latch", "1P 孔 12 號", "a1 — e5", "D2", 0xff9440, true), ("③", "1P Clock", "1P 孔 9 號", "a7 — e11", "D3", 0x5b9dff, true), ("④", "2P Clock", "2P 孔 9 號", "a25 — e29", "D8", 0x5b9dff, true), ("⑤", "1P Data", "1P 孔 8 號", "a13 — e17", "D6", 0x4cc46e, false), ("⑥", "2P Data", "2P 孔 8 號", "a19 — e23", "D7", 0x4cc46e, false)];
const SENT: [&str; 8] = ["A", "B", "選", "始", "↑", "↓", "←", "→"];
pub fn names(b: u8) -> String { if b == 255 { return "八個鍵全按".into(); } let v: Vec<&str> = (0..8).filter(|i| b >> (7 - i) & 1 != 0).map(|i| ["A", "B", "Select", "Start", "上", "下", "左", "右"][i]).collect(); if v.is_empty() { "沒有按鍵".into() } else { v.join("、") } }
impl Sheet {
    /// The left half of the window: the wires, then one reading of both pads.
    pub fn wires(&mut self, l: &Line) {
        self.begin(0x17171a); let st = self.looks(); const DARK: u32 = 0x4a4a52;
        self.put(20., 12., "主機的插孔", &st.text); self.mid(330., 12., "麵包板", &st.text); self.right(620., 12., "Uno", &st.text);
        for (i, w) in WIRE.iter().enumerate() {
            let y = 40. + i as f64 * 41.; let on = l.has(i + 1); let c = if on { w.5 } else { DARK }; let port = if l.swap && i >= 2 { if w.2.starts_with("1P") { w.2.replacen("1P", "2P", 1) } else { w.2.replacen("2P", "1P", 1) } } else { w.2.to_string() };
            self.put(20., y, &format!("{} {}", w.0, w.1), if on { &st.head } else { &st.dim }); self.put(20., y + 19., &port, if l.swap && i >= 2 { &st.warn } else { &st.small });
            let m = y + 17.; if on { self.shape(122., m, 438., 5., 2.5, c); } else { self.shape(122., m, 50., 5., 2.5, c); self.shape(232., m, 328., 5., 2.5, c); self.mid(202., m - 6., "已拔掉", &st.warn); }
            self.shape(262., y + 5., 136., 29., 6., 0x2a2a30); self.mid(330., y + 11., w.3, if on { &st.text } else { &st.dim }); if i > 0 { self.put(404., y + 1., "1kΩ", &st.tiny); }
            self.shape(560., y + 5., 60., 29., 6., c); self.mid(590., y + 10., w.4, &st.dark);
            let a = if w.6 { "→" } else { "←" }; if i > 0 { self.mid(474., y - 2., a, if on { &st.text } else { &st.dim }); }
        }
        let (x0, cw, y0) = (122., 56., 318.); self.put(20., y0 - 22., "主機讀一次手把（每秒約 60 次）", &st.text); self.right(620., y0 - 20., "低電位＝按下", &st.small);
        for (i, t) in SENT.iter().enumerate() { self.mid(x0 + (i as f64 + 0.5) * cw + 24., y0, t, &st.dim); }
        let high = 20.; let whole = 498.; let start = l.has(1) && l.has(2);
        let y = y0 + 20.; self.put(20., y + 3., "Latch", &st.dim); let c = if start { WIRE[1].5 } else { DARK }; self.shape(x0, y + high, whole, 2., 0., c); if start { self.shape(x0 + 4., y, 14., high + 2., 0., c); }
        for p in 0..2 {
            let y = y0 + 54. + p as f64 * 82.; let from = if l.swap { 1 - p } else { p }; let clock = l.has(1) && l.has(3 + from); let data = start && l.has(5 + from); let got = l.got[p];
            self.put(20., y + 3., &format!("{}P Clock", p + 1), &st.dim); let c = if clock { WIRE[2].5 } else { DARK }; self.shape(x0, y, whole, 2., 0., c);
            if clock { for i in 0..8 { let x = x0 + 24. + (i as f64 + 0.62) * cw; self.shape(x, y, 12., 2., 0., 0x17171a); self.shape(x, y, 2., high, 0., c); self.shape(x, y + high - 2., 12., 2., 0., c); self.shape(x + 10., y, 2., high, 0., c); } }
            let y = y + 30.; self.put(20., y + 3., &format!("{}P Data", p + 1), &st.dim); let c = if data { WIRE[4].5 } else { DARK }; let mut was = false;
            for i in 0..8 { let low = got >> (7 - i) & 1 != 0; let x = x0 + 24. + i as f64 * cw; if low { self.shape(x, y, cw, high, 0., 0x5a211f); } self.shape(x, if low { y + high - 2. } else { y }, cw, 2., 0., if low { 0xff5a50 } else { c }); if low != was { self.shape(x, y, 2., high, 0., c); } was = low; }
            self.shape(x0, y, 24., 2., 0., c); if was { self.shape(x0 + 24. + 8. * cw, y, 2., high, 0., c); } self.shape(x0 + 24. + 8. * cw, y, whole - 24. - 8. * cw, 2., 0., c);
        }
        let y = y0 + 226.; for p in 0..2 { let x = 20. + p as f64 * 300.; let w = self.put(x, y - 4., &format!("遊戲收到的 {}P：", p + 1), &st.dim); self.put(x + w, y - 4., &names(l.got[p]), if l.got[p] != 0 { &st.good } else { &st.text }); }
        let [a, b] = l.words(); self.put(20., y + 17., &a, if l.on == 63 && !l.swap { &st.good } else { &st.warn }); self.put(20., y + 35., &b, &st.text); self.end();
    }
    /// The keys, where the comparison with the console normally is.
    pub fn keyboard(&self, x: f64, y: f64) {
        let st = self.looks(); self.put(x, y, "怎麼按", &st.head); self.put(x + 76., y + 26., "1P", &st.text); self.put(x + 148., y + 26., "2P", &st.text); self.put(x + 212., y + 26., "PS5 手把", &st.text);
        for (i, (a, b, c, d)) in [("方向", "↑ ↓ ← →", "W S A D", "十字鍵、左搖桿"), ("A（跳）", "X", "G", "✕ 或 ○"), ("B（跑）", "Z", "F", "□ 或 △"), ("Select", "空白鍵", "R", "Create"), ("Start", "Return", "T", "Options")].iter().enumerate() { let y = y + 46. + i as f64 * 19.; self.put(x, y, a, &st.dim); self.put(x + 76., y, b, &st.text); self.put(x + 148., y, c, &st.text); self.put(x + 212., y, d, &st.text); }
        if REAL.load(Relaxed) { for (i, (a, b)) in [("選單", "Select 換頁，Start 進遊戲"), ("Cmd+M", "靜音／恢復"), ("Cmd+S", "截圖（有加 --record 時）"), ("Cmd+Q", "結束，並放開所有按鍵")].iter().enumerate() { let y = y + 152. + i as f64 * 19.; self.put(x, y, a, &st.text); self.put(x + 76., y, b, &st.dim); } return; }
        for (i, (a, b)) in [("1 – 6", "拔掉／插回第 ①–⑥ 條線"), ("7", "把 1P、2P 對調（插反）"), ("0", "重新開機"), ("Cmd+Q", "結束")].iter().enumerate() { let y = y + 152. + i as f64 * 19.; self.put(x, y, a, &st.text); self.put(x + 76., y, b, &st.dim); }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    const A: u8 = 128; const RIGHT: u8 = 1;
    fn without(n: &[u8]) -> u8 { n.iter().fold(63, |w, n| w & !(1 << (n - 1))) }
    #[test]
    fn what_each_wire_does() {
        let h = [RIGHT | 64, A | 16]; let got = |w, s, h| Line::new(w, s, h).got;
        assert_eq!(got(63, false, h), h); assert_eq!(got(63, true, h), [h[1], h[0]]);
        assert_eq!(got(without(&[1]), false, h), [0, 0]); assert_eq!(got(without(&[2]), false, h), [0, 0]); assert_eq!(got(without(&[5, 6]), false, h), [0, 0]);
        assert_eq!(got(without(&[5]), false, h), [0, h[1]]); assert_eq!(got(without(&[6]), false, h), [h[0], 0]);
        assert_eq!(got(without(&[3]), false, h), [0, h[1]]); assert_eq!(got(without(&[4]), false, h), [h[0], 255]); assert_eq!(got(without(&[5]), true, h), [h[1], 0]);
    }
    #[test]
    fn keys_press_and_let_go() {
        assert!(key(124, true, false) && key(5, true, false)); assert_eq!(HELD.load(Relaxed), (RIGHT as u32) << 8 | A as u32); key(124, false, false); key(5, false, false); assert_eq!(HELD.load(Relaxed), 0);
        key(19, true, false); key(19, true, true); key(19, false, false); assert_eq!(WIRES.load(Relaxed), 61); key(19, true, false); assert_eq!(WIRES.load(Relaxed), 63); assert!(!key(12, true, false));
    }
    #[test]
    #[ignore] // needs a (pretend) Uno at UNO_PORT
    fn keys_reach_the_uno() {
        let wait = |n| std::thread::sleep(std::time::Duration::from_millis(n)); real(std::env::var("UDP").unwrap().parse().unwrap()); wait(4000);
        assert!(key(49, true, false)); wait(150); key(49, false, false); wait(150); key(124, true, false); key(7, true, false); wait(150); let_go(); wait(150); assert!(!key(18, true, false)); key(36, true, false); wait(150); // ends with Start still down
    }
}
