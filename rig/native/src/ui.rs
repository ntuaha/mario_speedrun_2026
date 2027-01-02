//! Everything outside the two game pictures: names, controllers, gap, emulator memory, Arduino. Drawn with the system font at full screen resolution
//! ten times a second on its own thread, so it never holds up the picture. Pressed buttons are drawn with every picture instead (window.rs).
//! All positions are in points from the top left; one point = 2 x 2 screen pixels.
use objc2::{rc::Retained, runtime::AnyObject, AllocAnyThread};
use objc2_app_kit::*;
use objc2_foundation::*;
use crate::script::{Script, KEYS};
use std::{collections::VecDeque, sync::{atomic::{AtomicU32, AtomicU64, Ordering::Relaxed}, Arc, Mutex}};
pub const UW: usize = 1288;
pub const WIDE: usize = 1508; // the whole window: pictures and lower part, then the list of presses
pub const LIST: (usize, usize) = (1296, 204); // x, width
pub const EACH: f64 = 3.; // height of one frame in the list, so x64 is exactly twice as long as x32
pub const ABOVE: f64 = 198.; // from the heading to the marker: the last 66 frames
pub const SPARE: f64 = 150.; // drawn but hidden above those, room to slide
pub const TALL: usize = TOP + 1320; // height of the drawn list; 852 are visible
pub const TOP: usize = 44;
pub const PIC: (usize, usize) = (640, 600); // 1280 x 1200 screen pixels: every game pixel is exactly 5 x 5
pub const RIGHT: usize = 648;
pub const LOW: usize = 252;
pub const UH: usize = TOP + PIC.1 + LOW;
pub const INK: usize = TOP + LOW; // height of the drawn sheet: top strip, then lower part

/// What arrives on this computer's UDP port:
///   2 bytes: buttons of player 1 and 2. A=128 B=64 Select=32 Start=16 Up=8 Down=4 Left=2 Right=1.
///   text "arduino name=value name=value ...": the Arduino's own report. Names as in console_rig/host/rig.py: latches used under clk1 clk2 room mode, also port.
/// Nothing for one second = not connected.
#[derive(Default)]
pub struct Pads { held: AtomicU32, when: AtomicU64, count: AtomicU32, told: Mutex<(u64, Vec<(String, String)>)> }
pub fn ms() -> u64 { std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_millis() as u64 }
impl Pads {
    pub fn listen(port: u16) -> Arc<Self> {
        let p = Arc::new(Pads::default()); let q = p.clone();
        match std::net::UdpSocket::bind(("127.0.0.1", port)) {
            Ok(s) => { std::thread::spawn(move || { let mut b = [0u8; 1024]; while let Ok(n) = s.recv(&mut b) {
                if n == 2 { q.held.store((b[0] as u32) << 8 | b[1] as u32, Relaxed); q.when.store(ms(), Relaxed); q.count.fetch_add(1, Relaxed); }
                else if let Some(t) = std::str::from_utf8(&b[..n]).ok().and_then(|t| t.strip_prefix("arduino ")) { *q.told.lock().unwrap() = (ms(), t.split_whitespace().filter_map(|x| x.split_once('=')).map(|(a, b)| (a.to_string(), b.chars().take(24).collect())).collect()); }
            } }); }
            Err(e) => eprintln!("no button input: port {port}: {e}"),
        }
        p
    }
    pub fn now(&self) -> Option<[u8; 2]> { if ms().saturating_sub(self.when.load(Relaxed)) > 1000 { return None; } let h = self.held.load(Relaxed); Some([(h >> 8) as u8, h as u8]) }
    /// How many presses the Arduino has handed over. It reports 8 times a second; between reports the console's steady reading is assumed, for at most 0.2 s.
    pub fn used(&self) -> Option<f64> { let t = self.told.lock().unwrap(); let age = ms().saturating_sub(t.0) as f64 / 1000.; if age > 1. { return None; } let n: f64 = t.1.iter().find(|x| x.0 == "used")?.1.parse().ok()?; Some(if n > 0. { n + age.min(0.2) * 60.0988 } else { 0. }) }
    pub fn told(&self) -> Option<Vec<(String, String)>> { let t = self.told.lock().unwrap(); (ms().saturating_sub(t.0) <= 1000).then(|| t.1.clone()) }
}
/// Buttons on the drawn controller: bit, x, y, width, height, corner radius.
pub const BUTTONS: [(u8, f64, f64, f64, f64, f64); 8] = [(8, 34., 14., 19., 21., 4.), (4, 34., 53., 19., 21., 4.), (2, 14., 34.5, 21., 19., 4.), (1, 52., 34.5, 21., 19., 4.), (32, 84., 52., 26., 9., 4.5), (16, 123., 52., 26., 9., 4.5), (64, 160., 38., 28., 28., 14.), (128, 196., 38., 28., 28., 14.)];
pub const PADS: [(f64, f64); 2] = [(16., (TOP + PIC.1) as f64 + 32.), (16., (TOP + PIC.1) as f64 + 154.)];
const PAD: (f64, f64) = (236., 88.);

/// One reading of everything shown. The capture thread fills it in, the drawing thread reads it.
#[derive(Clone)]
pub struct Info { pub rom: String, pub device: String, pub seen: bool, pub k: usize, pub rate: f64, pub at: Option<(usize, usize, usize, f32)>, pub gap: f32, pub hist: VecDeque<f32>, pub skipped: u32, pub held: u32, pub lost: u32, pub work: f64, pub delay: f64, pub sound: String, pub list: Option<(Arc<Script>, f64)>, pub ram: Vec<u8>, pub before: Vec<u8>, pub diff: Vec<f32>, pub play: Option<crate::play::Line>, pub pad: bool, pub rec: Option<f64> }
pub type Attr = Retained<NSDictionary<NSString, AnyObject>>;
fn rgb(c: u32) -> Retained<NSColor> { NSColor::colorWithDeviceRed_green_blue_alpha((c >> 16 & 255) as f64 / 255., (c >> 8 & 255) as f64 / 255., (c & 255) as f64 / 255., 1.) }
fn style(size: f64, bold: bool, c: u32) -> Attr { unsafe { let f = NSFont::monospacedDigitSystemFontOfSize_weight(size, if bold { NSFontWeightSemibold } else { NSFontWeightRegular }); NSDictionary::from_retained_objects(&[NSFontAttributeName, NSForegroundColorAttributeName], &[Retained::cast_unchecked::<AnyObject>(f), Retained::cast_unchecked::<AnyObject>(rgb(c))]) } }
const BACK: u32 = 0x121214;
const FAINT: u32 = 0x2c2c31;
pub struct Sheet { wide: usize, tall: usize, rep: Retained<NSBitmapImageRep>, ctx: Retained<NSGraphicsContext>, big: Attr, head: Attr, text: Attr, dim: Attr, small: Attr, tiny: Attr, good: Attr, warn: Attr, packets: (u64, u32, u32) }
/// Text styles, for play.rs.
pub struct Looks { pub head: Attr, pub text: Attr, pub dim: Attr, pub small: Attr, pub tiny: Attr, pub good: Attr, pub warn: Attr, pub dark: Attr }
impl Sheet {
    pub fn looks(&self) -> Looks { Looks { head: self.head.clone(), text: self.text.clone(), dim: self.dim.clone(), small: self.small.clone(), tiny: self.tiny.clone(), good: self.good.clone(), warn: self.warn.clone(), dark: style(13., true, 0x121214) } }
    pub fn begin(&self, c: u32) { NSGraphicsContext::setCurrentContext(Some(&self.ctx)); self.shape(0., 0., self.wide as f64, self.tall as f64, 0., c); }
    pub fn end(&self) { self.ctx.flushGraphics(); }
    pub fn new(wide: usize, tall: usize) -> Self {
        let rep = unsafe { NSBitmapImageRep::initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel(NSBitmapImageRep::alloc(), std::ptr::null_mut(), wide as isize * 2, tall as isize * 2, 8, 4, true, false, NSDeviceRGBColorSpace, wide as isize * 8, 32) }.expect("drawing sheet");
        rep.setSize(NSSize::new(wide as f64, tall as f64)); let ctx = NSGraphicsContext::graphicsContextWithBitmapImageRep(&rep).expect("drawing context");
        Sheet { wide, tall, rep, ctx, big: style(26., true, 0xffffff), head: style(15., true, 0xffffff), text: style(12., false, 0xe6e6ea), dim: style(12., false, 0x9a9aa2), small: style(10.5, false, 0x85858d), tiny: style(9., false, 0x85858d), good: style(12., true, 0x5fd07a), warn: style(12., true, 0xf2b445), packets: (0, 0, 0) }
    }
    pub fn pixels(&self) -> *const u8 { self.rep.bitmapData() }
    pub fn put(&self, x: f64, y: f64, t: &str, a: &Attr) -> f64 { let s = NSString::from_str(t); unsafe { let z = s.sizeWithAttributes(Some(a)); s.drawAtPoint_withAttributes(NSPoint::new(x, self.tall as f64 - y - z.height), Some(a)); z.width } }
    pub fn right(&self, x: f64, y: f64, t: &str, a: &Attr) { let s = NSString::from_str(t); unsafe { let z = s.sizeWithAttributes(Some(a)); s.drawAtPoint_withAttributes(NSPoint::new(x - z.width, self.tall as f64 - y - z.height), Some(a)) } }
    pub fn mid(&self, x: f64, y: f64, t: &str, a: &Attr) { let s = NSString::from_str(t); unsafe { let z = s.sizeWithAttributes(Some(a)); s.drawAtPoint_withAttributes(NSPoint::new(x - z.width / 2., self.tall as f64 - y - z.height), Some(a)) } }
    fn row(&self, x: f64, y: f64, w: f64, name: &str, value: &str) { self.put(x, y, name, &self.dim); self.right(x + w, y, value, &self.text); }
    pub fn shape(&self, x: f64, y: f64, w: f64, h: f64, r: f64, c: u32) { rgb(c).setFill(); let q = NSRect::new(NSPoint::new(x, self.tall as f64 - y - h), NSSize::new(w, h)); if r > 0. { NSBezierPath::bezierPathWithRoundedRect_xRadius_yRadius(q, r, r).fill() } else { NSRectFill(q) } }
    /// Fill cells of a small map straight into the pixels. scale is in screen pixels.
    fn cells(&self, x: usize, y: usize, w: usize, scale: usize, v: impl Iterator<Item = [u8; 3]>) {
        let p = self.rep.bitmapData(); for (i, c) in v.enumerate() { let (cx, cy) = (x * 2 + i % w * scale, y * 2 + i / w * scale); for r in cy..cy + scale { for q in cx..cx + scale { if q < self.wide * 2 && r < self.tall * 2 { unsafe { std::ptr::copy_nonoverlapping([c[0], c[1], c[2], 255].as_ptr(), p.add((r * self.wide * 2 + q) * 4), 4) } } } } }
    }
    pub fn draw(&mut self, f: &Info, pads: &Pads) {
        NSGraphicsContext::setCurrentContext(Some(&self.ctx)); self.shape(0., 0., UW as f64, INK as f64, 0., BACK); let live = f.at.is_some() && f.seen; let play = f.play.is_some();
        let told = pads.told(); let get = |k: &str| told.as_ref().and_then(|v| v.iter().find(|x| x.0 == k)).map_or("—".to_string(), |x| x.1.clone()); let state = get("state"); let go = state == "ready";
        // names above the pictures
        let w = self.put(16., 12., if play { "模擬接線" } else { "實機" }, &self.head); self.put(24. + w, 15., &if play { "照韌體的規則畫的，不是從實機量到的訊號".into() } else if f.seen { format!("擷取卡 {}　1920 × 1080　第 {} 張", f.device, f.k) } else { "等待擷取卡…".into() }, &self.dim);
        let x = RIGHT as f64 + 16.; let w = self.put(x, 12., "模擬器", &self.head); self.put(x + 8. + w, 15., &match f.at { _ if play => "按鍵要經過左邊的線，才會進到遊戲".into(), None if f.pad => "玩實機時，模擬器先停著".into(), Some((_, n, of, _)) if live => format!("本專案自寫的 NROM 核心　示範第 {n} ／ {of} 幀"), _ => "目前畫面不在標題示範裡，或還在尋找".into() }, &self.dim);
        if let Some(r) = f.rec { self.right(624., 15., &format!("● 錄影 {}:{:02}", r as u32 / 60, r as u32 % 60), &self.warn); }
        let t0 = TOP as f64; let y0 = t0 + 10.; for x in [262., 586., 1030.] { self.shape(x, y0, 1., LOW as f64 - 20., 0., FAINT); }
        // controllers
        for (i, (px, py)) in PADS.iter().enumerate() {
            let y = py - PIC.1 as f64; self.put(*px, y - 19., ["1P 手把", "2P 手把"][i], &self.head); let by = crate::gamepad::label(i); if play { self.right(px + PAD.0, y - 17., &by, &self.good) } else if f.pad { if go { self.right(px + PAD.0, y - 17., &by, &self.good) } else { self.right(px + PAD.0, y - 17., "還不能按", &self.warn) } } else if pads.now().is_some() { self.right(px + PAD.0, y - 17., "已連接", &self.good) } else { self.right(px + PAD.0, y - 17., "未連接", &self.warn) }
            self.shape(*px, y, PAD.0, PAD.1, 12., 0x3a3a40); self.shape(px + 1., y + 1., PAD.0 - 2., PAD.1 - 2., 11., 0x222226); self.shape(px + 34., y + 34.5, 19., 19., 0., 0x55555d);
            for (_, x, by, w, h, r) in BUTTONS { self.shape(px + x, y + by, w, h, r, 0x55555d); }
            for (x, by, t) in [(97., 37., "SELECT"), (136., 37., "START"), (174., 68., "B"), (210., 68., "A")] { self.mid(px + x, y + by, t, if by > 60. { &self.dim } else { &self.tiny }); }
        }
        // gap between console and emulator
        if play || f.pad { self.keyboard(278., y0); if f.pad { let (t, a) = match state.as_str() { "ready" => ("可以按了", &self.good), "wait" => ("等主機開機…", &self.warn), "noclock" => ("有 Latch，沒有 1P Clock", &self.warn), "nouno" => ("找不到 Uno：檢查 USB", &self.warn), _ => ("正在連 Uno…", &self.warn) }; self.right(570., y0 + 2., t, a); } } else {
        let (x, w) = (278., 292.); self.put(x, y0, "實機與模擬器的差距", &self.head);
        let d = if live { format!("{:+.1} 幀", if f.gap.abs() < 0.05 { 0. } else { f.gap }) } else { "—".into() }; let bw = self.put(x, y0 + 20., &d, &self.big); self.put(x + bw + 10., y0 + 25., "模擬器固定以每秒 60.0988 幀", &self.small); self.put(x + bw + 10., y0 + 38., "自己跑，實機領先為正", &self.small);
        let (gy, gh) = (y0 + 58., 44.); self.shape(x, gy, w, gh, 4., 0x1b1b1f); self.shape(x, gy + gh / 2., w, 1., 0., 0x3d3d44); self.put(x + 4., gy + 2., "+3", &self.small); self.put(x + 4., gy + gh - 15., "−3", &self.small); self.right(x + w - 4., gy + gh - 15., "最近 10 秒", &self.small);
        rgb(0x5fd07a).setStroke(); let p = NSBezierPath::bezierPath(); p.setLineWidth(1.25); let mut pen = false; for (i, v) in f.hist.iter().enumerate() { if v.is_nan() { pen = false; continue; } let q = NSPoint::new(x + w * i as f64 / 600., INK as f64 - (gy + gh / 2. - v.clamp(-3., 3.) as f64 / 3. * (gh / 2. - 2.))); if pen { p.lineToPoint(q) } else { p.moveToPoint(q); pen = true; } } p.stroke();
        let y = gy + gh + 9.; let rw = 158.; self.row(x, y, rw, "畫面吻合", &f.at.filter(|_| live).map_or("—".into(), |a| format!("{:.0}%", a.3 * 100.))); self.row(x, y + 17., rw, "實機跳過", &format!("{} 幀", f.skipped)); self.row(x, y + 34., rw, "實機重複", &format!("{} 幀", f.held)); self.row(x, y + 51., rw, "擷取卡漏張", &format!("{} 張", f.lost));
        self.row(x, y + 68., rw, "擷取卡速度", &format!("{:.2} 張／秒", f.rate)); self.row(x, y + 85., rw, "處理時間", &format!("{:.1} ms", f.work)); self.row(x, y + 102., rw, "擷取到螢幕", &format!("{:.0} ms", f.delay));
        self.put(x + 172., y, "哪裡不同（越亮越不同）", &self.small); }
        // emulator and its memory
        let (x, w) = (602., 206.); self.put(x, y0, "模擬器", &self.head); let y = y0 + 22.; let r = |a: usize| f.ram[a]; let sg = |v: u8| v as i8;
        let mut rows: Vec<(String, String)> = vec![("核心".into(), "自寫 emu/nes.h（NTSC）".into()), ("遊戲檔".into(), f.rom.clone())];
        let gy = y0 + 58.; let gh = 44.; let live = live || play;
        if live { let e: Vec<String> = (0..5).filter(|i| r(0xf + i) != 0).map(|i| (r(0x6e + i) as usize * 256 + r(0x87 + i) as usize).to_string()).collect();
            rows.extend([("畫面計數 $09".into(), r(9).to_string()), ("21 格計時 $077F".into(), r(0x77f).to_string()), ("示範動作 $0717".into(), format!("第 {} 個，剩 {} 幀", r(0x717), r(0x718))), ("瑪利歐 X $6D $86".into(), format!("{} + {}/256", r(0x6d) as usize * 256 + r(0x86) as usize, r(0x400))), ("瑪利歐 Y $CE".into(), r(0xce).to_string()), ("水平速度 $57".into(), sg(r(0x57)).to_string()), ("動作狀態 $0E".into(), r(0x0e).to_string()), ("捲動 $071A $071C".into(), (r(0x71a) as usize * 256 + r(0x71c) as usize).to_string()), ("敵人 X $87".into(), if e.is_empty() { "沒有".into() } else { e.join(" ") }), ("亂數 $07A7".into(), (0..5).map(|i| format!("{:02X}", r(0x7a7 + i))).collect::<Vec<_>>().join(" "))]); }
        for (i, (a, b)) in rows.iter().enumerate() { self.row(x, y + i as f64 * 17., w, a, b); }
        if !live && f.pad { self.put(x, y + 50., "畫面是標題示範時才會對照。", &self.small); } else if !live { self.put(x, y + 50., "現在的畫面不是標題示範，模擬器跟不上，", &self.small); self.put(x, y + 65., "所以沒有對應的記憶體。接上手把訊號後，", &self.small); self.put(x, y + 80., "兩邊吃同一份按鍵，就能一直同步。", &self.small); }
        let mx = 828.; self.put(mx, y0 + 3., "記憶體 2 KB", &self.text); let ch = f.ram.iter().zip(&f.before).filter(|(a, b)| a != b).count(); if live { self.right(mx + 192., y0 + 3., &format!("這一幀改了 {ch} 個"), &self.small); }
        self.put(mx, y0 + 122., "一格一個位元組，左上是 $0000", &self.small); self.put(mx, y0 + 136., "越亮數值越大，橘色＝這一幀有變", &self.small); self.row(mx, y0 + 160., 192., "聲音", &f.sound); if !play { self.put(mx, y0 + 177., "（只有實機；Cmd+M 靜音）", &self.small); }
        // Arduino
        let (x, w) = (1046., 226.); self.put(x, y0, if play { "真的 Arduino" } else { "Arduino" }, &self.head); let any = get("port") != "—" || !play && !f.pad && (told.is_some() || pads.now().is_some()); if any { self.right(x + w, y0 + 2., "已連接", &self.good) } else { self.right(x + w, y0 + 2., "未連接", &self.warn) }
        let n = pads.count.load(Relaxed); let t = ms(); if t.saturating_sub(self.packets.0) >= 1000 { self.packets = (t, n, ((n - self.packets.1) as u64 * 1000 / t.saturating_sub(self.packets.0).max(1)) as u32); }
        for (i, (a, b)) in [("連接埠", get("port")), ("模式", get("mode")), ("主機讀取次數", get("latches")), ("已送出按鍵", get("used")), ("斷貨次數", get("under")), ("緩衝剩餘", get("room")), ("每次讀取的時脈 1P", get("clk1")), ("每次讀取的時脈 2P", get("clk2")), ("收到按鍵", if any { format!("{} 次／秒", self.packets.2) } else { "—".into() })].iter().enumerate() { self.row(x, y0 + 22. + i as f64 * 17., w, a, b); }
        if !any { self.put(x, y0 + 186., "接上後，這裡會顯示它回報的狀態", &self.small); }
        self.ctx.flushGraphics();
        // maps go in last, dot by dot
        if live {
            self.cells(mx as usize, y0 as usize + 22, 64, 6, f.ram.iter().zip(&f.before).map(|(&a, &b)| if a != b { [242, 150 + a / 4, 50] } else { let v = 30 + (a as u32 * 150 / 255) as u8; [v, v, v + 12] }));
            if !f.pad { self.cells(450, gy as usize + gh as usize + 26, 60, 4, f.diff.iter().map(|&d| { let v = (d * 5200.).clamp(0., 255.) as u8; [v, (v as u32 * 3 / 4) as u8, 40 + v / 4] })); }
        }
    }
    /// The list: a heading, then one lane for each button used. Position `base` is at the top. See-through, because the marker lies underneath.
    pub fn list(&mut self, s: &Script, at: f64, base: f64) {
        NSGraphicsContext::setCurrentContext(Some(&self.ctx)); unsafe { std::ptr::write_bytes(self.rep.bitmapData(), 0, self.wide * self.tall * 16) }; let w = self.wide as f64;
        let n = (at as usize).min(s.total); self.put(0., 0., "指令表", &self.head); self.right(w, 3., &format!("{n} ／ {} {}", s.total, if s.reads { "次" } else { "幀" }), &self.text);
        let c: Vec<char> = s.name.chars().collect(); let name: String = if c.len() > 30 { c[..29].iter().chain(&['…']).collect() } else { c.iter().collect() }; self.put(0., 18., &name, &self.small);
        let (left, right, gap) = (46., w - 38., 18.); let two = s.lanes.iter().any(|l| l.0 == 1) && s.lanes.iter().any(|l| l.0 == 0); let step = ((right - left - if two { gap } else { 0. }) / s.lanes.len().max(1) as f64).min(20.); let bar = (step - 3.).min(12.);
        let y = |f: f64| TOP as f64 + (f - base) * EACH; let end = base + (self.tall - TOP) as f64 / EACH; let last = end.min(s.total as f64);
        for sec in (base.max(0.) / 60.).ceil() as usize..=(last / 60.) as usize { self.shape(left - 2., y(sec as f64 * 60.), right - left + 2., 0.5, 0., 0x3a3a42); }
        for (i, &(p, k)) in s.lanes.iter().enumerate() {
            let x = left + i as f64 * step + if two && p == 1 { gap } else { 0. }; if i == 0 || s.lanes[i - 1].0 != p { self.right(x - 3., 31., if p == 0 { "1P" } else { "2P" }, &self.tiny); }
            self.put(x + bar / 2. - if k > 5 { 4.5 } else { 3.5 }, 31., KEYS[k].1, &self.tiny); let col = match k { 5 => 0xff5a50, 4 => 0xffb340, 0..=3 => 0xe4e4ea, _ => 0x8fb7ff };
            for (f, len) in s.bars((p, k), base, end) { let (a, b) = ((f as f64).max(base), ((f + len) as f64).min(end)); self.shape(x, y(a), bar, (b - a) * EACH, if len > 1 { 2. } else { 1. }, col); }
        }
        let first = s.find(base).0; for r in s.runs[first..].iter().take_while(|r| (r.start as f64) < end) {
            if r.len >= 4 && r.start as f64 >= base { self.right(38., y(r.start as f64), &r.start.to_string(), &self.small); self.right(w, y(r.start as f64), &format!("×{}", r.len), &self.small); }
            for left in (1..).map(|i| i * 60).take_while(|i| i + 30 < r.len) { let f = (r.start + left) as f64; if f >= base && f < end { self.right(w, y(f), &format!("剩 {}", r.len - left), &self.tiny); } } // a long wait: how much is left, once a second
        }
        if (s.total as f64) < end && !s.open { self.put(left, y(s.total as f64) + 4., "結束", &self.dim); }
        self.ctx.flushGraphics();
    }
}
