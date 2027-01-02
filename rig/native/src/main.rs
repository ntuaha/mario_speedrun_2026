//! mario-view: the console (capture card) and our emulator at the same moment, side by side, in one native window.
//! mario-view [--rom out/cart.nes] [--device "USB3.0 UHD"] [--port 8766] [--seconds N] [--log FILE.csv] [--shot FILE.ppm] [--sound "USB3.0 Audio"] [--mute] [--original] [--script FILE]
//! --script: show this button file in the list on the right; it moves with the Arduino's "used" count. Without it the list shows the title demo.
//! --original: an unchanged game cartridge, without our cartridge's tiny difference (see cartridge_quirk in common.py)
//! mario-view --play [--script FILE] [--wires 1234]: no capture card. Keyboard -> drawing of the six wires -> emulator. --wires: only these are plugged in at the start; a 7 among them = 1P and 2P in each other's port. --shot-at N: take the --shot picture at picture N (300)
//! mario-view --pad: play the real console with the keyboard: keys -> rig/arduino/keys.py -> Uno -> console. Any cartridge; the emulator only follows when the title demo of the --rom game is on screen.
//! With --play and --pad, game pads that macOS knows (PS5 DualSense and others) work beside the keyboard: see gamepad.rs.
//! --record DIR: film of the window with the console's sound, list of keys with times, pictures with Cmd+S (record.rs). Not with --play.
//! mario-view --stdin : read 1920x1080 brightness pictures from standard input and print the matches (test without a camera)
mod core;
mod gamepad;
mod play;
mod record;
mod script;
mod ui;
mod window;
use std::io::Read;
pub struct Args { pub rom: String, pub device: String, pub port: u16, pub seconds: f64, pub log: Option<String>, pub shot: Option<String>, pub stdin: bool, pub sound: String, pub mute: bool, pub original: bool, pub script: Option<String>, pub play: bool, pub pad: bool, pub record: Option<String>, pub at: usize }
pub const CAP: (usize, usize) = (1920, 1080);
fn main() {
    let mut a = Args { rom: "out/cart.nes".into(), device: "USB3.0 UHD".into(), port: 8766, seconds: 0., log: None, shot: None, stdin: false, sound: "USB3.0 Audio".into(), mute: false, original: false, script: None, play: false, pad: false, record: None, at: 300 }; let mut i = std::env::args().skip(1);
    while let Some(k) = i.next() {
        let mut v = || i.next().unwrap_or_else(|| fail(&format!("{k} needs a value")));
        match k.as_str() { "--rom" => a.rom = v(), "--device" => a.device = v(), "--port" => a.port = v().parse().unwrap_or_else(|_| fail("bad port")), "--seconds" => a.seconds = v().parse().unwrap_or_else(|_| fail("bad seconds")), "--log" => a.log = Some(v()), "--shot" => a.shot = Some(v()), "--stdin" => a.stdin = true, "--play" => a.play = true, "--pad" => a.pad = true, "--record" => a.record = Some(v()), "--shot-at" => a.at = v().parse().unwrap_or_else(|_| fail("bad picture number")), "--wires" => { let w = v(); let r = std::sync::atomic::Ordering::Relaxed; play::SWAP.store(w.contains('7'), r); play::WIRES.store(w.bytes().filter(|c| (b'1'..=b'6').contains(c)).fold(0, |w, c| w | 1 << (c - b'1')), r) } "--sound" => a.sound = v(), "--mute" => a.mute = true, "--script" => a.script = Some(v()), "--original" => a.original = true, _ => fail("options: --rom --device --port --seconds --log --shot --sound NAME --mute --original --script FILE --stdin --play --wires 1234 --pad --record DIR") }
    }
    if a.play && a.pad { fail("--play is the simulator, --pad the real console: choose one") } if a.play && a.record.is_some() { fail("--record needs the capture card") } core::load_rom(&a.rom).unwrap_or_else(|e| fail(&e)); if a.play { window::run(a, core::Area([0.; 4]), None); return; } let area = core::Area::read(&(a.rom.trim_end_matches(".nes").to_string() + ".geo")).unwrap_or_else(|e| fail(&e)); let t = std::time::Instant::now();
    let mut f = core::Follower::new(&area, CAP.0, CAP.1, !a.original); eprintln!("demo ready in {:.2} s", t.elapsed().as_secs_f64()); if a.stdin { eprintln!("rounds (timer value: frames -> next): {}", f.lines()); }
    if a.stdin {
        let mut b = vec![0u8; CAP.0 * CAP.1]; let mut s = std::io::stdin().lock(); let (mut n, mut us, mut most) = (0, 0., 0f64); let mut img = vec![0u8; core::W * core::H]; let (mut r1, mut r2) = (vec![0; 2048], vec![0; 2048]);
        while s.read_exact(&mut b).is_ok() { let t = std::time::Instant::now(); let m = f.step(&b, CAP.0, 0); f.show(&m, !a.original, &mut img, &mut r1, &mut r2); let e = t.elapsed().as_secs_f64() * 1e6; us += e; if n > 100 { most = most.max(e); } println!("{n} {} {} {:.3} {} {}", m.round, m.frame, m.fit, m.sure as u8, m.step); n += 1; }
        eprintln!("{n} pictures, {:.0} us each, slowest {most:.0} us", us / n as f64); return;
    }
    window::run(a, area, Some(f));
}
pub fn fail(m: &str) -> ! { eprintln!("mario-view: {m}"); std::process::exit(1) }
