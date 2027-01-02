//! Game pads that macOS knows, such as the PS5 DualSense, by Bluetooth or cable. Apple's GameController reads them; their buttons join the keys in play.rs.
//! The first pad plays 1P, the second 2P. All of this runs on the main thread.
use block2::RcBlock;
use objc2::{class, msg_send, rc::Retained, runtime::AnyObject};
use objc2_foundation::{NSArray, NSString};
use std::{cell::RefCell, ptr::NonNull, sync::{atomic::{AtomicU32, Ordering::Relaxed}, Mutex}};
#[link(name = "GameController", kind = "framework")]
extern "C" {}
pub static DOWN: AtomicU32 = AtomicU32::new(0); // buttons down now, as HELD in play.rs: 1P in the high byte, 2P in the low byte
/// For the window: name of the pad of 1P and 2P, and its charge in per cent.
pub static WHO: Mutex<[Option<(String, Option<u8>)>; 2]> = Mutex::new([None, None]);
type Pad = Retained<AnyObject>;
thread_local! { static SLOTS: RefCell<[Option<Pad>; 2]> = const { RefCell::new([None, None]) }; }
const SIDE: f32 = 0.4; const TALL: f32 = 0.6; // the stick must go further for up and down, so running does not turn into crouching

/// Cross and circle = A (jump), square and triangle = B (run). Opposite directions never go out together: the cross pad wins over the stick.
fn buttons(face: [bool; 4], select: bool, start: bool, cross: [bool; 4], stick: (f32, f32)) -> u8 {
    let [south, east, west, north] = face; let [mut u, mut d, mut l, mut r] = cross;
    if !(l || r) { l = stick.0 < -SIDE; r = stick.0 > SIDE; } if !(u || d) { u = stick.1 > TALL; d = stick.1 < -TALL; }
    if l && r { l = false; r = false; } if u && d { u = false; d = false; }
    [south || east, west || north, select, start, u, d, l, r].iter().fold(0, |b, &x| b << 1 | x as u8)
}
macro_rules! part { ($o:expr, $n:ident) => { { let p: Option<Retained<AnyObject>> = unsafe { msg_send![&*$o, $n] }; p } } }
fn on(b: Option<Pad>) -> bool { b.is_some_and(|b| unsafe { msg_send![&*b, isPressed] }) }
fn read(c: &AnyObject) -> u8 {
    let Some(g) = part!(c, extendedGamepad) else { return 0 }; let (Some(d), Some(s)) = (part!(g, dpad), part!(g, leftThumbstick)) else { return 0 };
    let axis = |a: Option<Pad>| -> f32 { a.map_or(0., |a| unsafe { msg_send![&*a, value] }) };
    buttons([on(part!(g, buttonA)), on(part!(g, buttonB)), on(part!(g, buttonX)), on(part!(g, buttonY))], on(part!(g, buttonOptions)), on(part!(g, buttonMenu)), [on(part!(d, up)), on(part!(d, down)), on(part!(d, left)), on(part!(d, right))], (axis(part!(s, xAxis)), axis(part!(s, yAxis))))
}
/// A new pad: show its player number on its lights, keep macOS from using Create and Options itself, and wake us at every change.
fn greet(c: &AnyObject, player: isize) {
    let Some(g) = part!(c, extendedGamepad) else { return };
    let _: () = unsafe { msg_send![c, setPlayerIndex: player] }; for b in [part!(g, buttonOptions), part!(g, buttonMenu)].into_iter().flatten() { let _: () = unsafe { msg_send![&*b, setPreferredSystemGestureState: 2isize] }; }
    let h = RcBlock::new(|_: NonNull<AnyObject>, _: NonNull<AnyObject>| look()); unsafe { let _: () = msg_send![&*g, setValueChangedHandler: &*h]; }
}
fn same(a: &Pad, b: &Pad) -> bool { Retained::as_ptr(a) == Retained::as_ptr(b) }
fn about(c: &AnyObject) -> (String, Option<u8>) {
    let name: Option<Retained<NSString>> = unsafe { msg_send![c, vendorName] }; let level = part!(c, battery).and_then(|b| { let (v, s): (f32, isize) = unsafe { (msg_send![&*b, batteryLevel], msg_send![&*b, batteryState]) }; (s >= 0).then_some((v * 100.).round() as u8) });
    (name.map_or("手把".into(), |n| n.to_string()), level)
}
/// Which pads are there, and what is down on them. Returns true if the buttons changed.
fn update(all: &[Pad], active: bool) -> bool {
    SLOTS.with_borrow_mut(|slots| {
        for s in slots.iter_mut() { if s.as_ref().is_some_and(|p| !all.iter().any(|q| same(p, q))) { *s = None; } } // a pad that is gone lets everything go
        for c in all { if part!(c, extendedGamepad).is_some() && !slots.iter().flatten().any(|p| same(p, c)) { if let Some(i) = slots.iter().position(|s| s.is_none()) { greet(c, i as isize); slots[i] = Some(c.clone()); } } }
        *WHO.lock().unwrap() = [0, 1].map(|i| slots[i].as_ref().map(|c| about(c)));
        let k = if active { slots.iter().fold(0, |k, s| k << 8 | s.as_ref().map_or(0, |c| read(c)) as u32) } else { 0 }; DOWN.swap(k, Relaxed) != k
    })
}
fn look() {
    let all: Retained<NSArray<AnyObject>> = unsafe { msg_send![class!(GCController), controllers] }; let app: Retained<AnyObject> = unsafe { msg_send![class!(NSApplication), sharedApplication] };
    if update(&all.to_vec(), unsafe { msg_send![&*app, isActive] }) { crate::play::tell(); }
}
/// From now on: at every change of a pad, and five times a second for pads that come and go.
pub fn start() {
    look(); let h = RcBlock::new(|_: NonNull<AnyObject>| look());
    let _: Pad = unsafe { msg_send![class!(NSTimer), scheduledTimerWithTimeInterval: 0.2f64, repeats: true, block: &*h] };
}
/// What moves this player: "鍵盤", or with a pad its name and charge too.
pub fn label(i: usize) -> String { match &WHO.lock().unwrap()[i] { Some((n, c)) => format!("鍵盤＋{}{}", if n.contains("DualSense") { "PS5 手把" } else { "手把" }, c.map_or(String::new(), |c| format!(" {c}%"))), None => "鍵盤".into() } }
#[cfg(test)]
pub mod tests {
    use super::*;
    const A: u8 = 128; const B: u8 = 64; const SELECT: u8 = 32; const START: u8 = 16; const UP: u8 = 8; const DOWN_: u8 = 4; const LEFT: u8 = 2; const RIGHT: u8 = 1;
    /// A pad without hardware, made by Apple's own library.
    pub fn pretend() -> Pad { unsafe { msg_send![class!(GCController), controllerWithExtendedGamepad] } }
    macro_rules! push { ($c:expr, $n:ident, $v:expr) => { { let g = part!($c, extendedGamepad).unwrap(); let b = part!(g, $n).unwrap(); let _: () = unsafe { msg_send![&*b, setValue: $v as f32] }; } } }
    fn tilt(c: &Pad, cross: bool, x: f32, y: f32) { let g = part!(c, extendedGamepad).unwrap(); let p = if cross { part!(g, dpad) } else { part!(g, leftThumbstick) }.unwrap(); let _: () = unsafe { msg_send![&*p, setValueForXAxis: x, yAxis: y] }; }
    #[test]
    fn every_button() {
        let c = pretend(); assert_eq!(read(&c), 0);
        macro_rules! one { ($n:ident, $want:expr) => { push!(c, $n, 1.); assert_eq!(read(&c), $want, stringify!($n)); push!(c, $n, 0.); assert_eq!(read(&c), 0); } }
        one!(buttonA, A); one!(buttonB, A); one!(buttonX, B); one!(buttonY, B); one!(buttonOptions, SELECT); one!(buttonMenu, START);
        for (x, y, want) in [(0., 1., UP), (0., -1., DOWN_), (-1., 0., LEFT), (1., 0., RIGHT), (1., 1., UP | RIGHT)] { for cross in [true, false] { tilt(&c, cross, x, y); assert_eq!(read(&c), want, "{x} {y} {cross}"); tilt(&c, cross, 0., 0.); } }
        push!(c, buttonX, 1.); push!(c, buttonA, 1.); tilt(&c, true, 1., 0.); assert_eq!(read(&c), A | B | RIGHT); // run, jump and right together
    }
    #[test]
    fn stick() {
        let s = |x, y| buttons([false; 4], false, false, [false; 4], (x, y)); assert_eq!(s(0.2, -0.3), 0); assert_eq!(s(0.9, -0.5), RIGHT); assert_eq!(s(0.5, -0.9), RIGHT | DOWN_);
        assert_eq!(buttons([false; 4], false, false, [false, false, true, false], (1., 0.)), LEFT); assert_eq!(buttons([false; 4], false, false, [true; 4], (0., 0.)), 0);
    }
    #[test]
    fn two_pads_come_and_go() {
        let (a, b, c) = (pretend(), pretend(), pretend()); let down = || DOWN.load(Relaxed);
        push!(a, buttonA, 1.); push!(b, buttonX, 1.); push!(c, buttonMenu, 1.); assert!(update(&[a.clone(), b.clone(), c.clone()], true)); assert_eq!(down(), (A as u32) << 8 | B as u32); assert!(!update(&[a.clone(), b.clone()], true));
        assert!(update(&[b.clone()], true)); assert_eq!(down(), B as u32); // 1P is gone: 2P stays 2P
        assert!(update(&[b.clone(), c.clone()], true)); assert_eq!(down(), (START as u32) << 8 | B as u32); // the next pad becomes 1P
        assert!(update(&[b.clone(), c.clone()], false)); assert_eq!(down(), 0); assert!(label(0).starts_with("鍵盤＋手把")); // another program is in front: nothing goes out
        update(&[], true); assert_eq!((label(0), label(1)), ("鍵盤".into(), "鍵盤".into()));
    }
    #[test]
    #[ignore] // needs a (pretend) Uno at UNO_PORT
    fn a_pad_reaches_the_uno() {
        let wait = |n| std::thread::sleep(std::time::Duration::from_millis(n)); let send = |p: &[Pad]| if update(p, true) { crate::play::tell(); }; let (a, b) = (pretend(), pretend()); let all = [a.clone(), b.clone()];
        crate::play::real(std::env::var("UDP").unwrap().parse().unwrap()); wait(4000); push!(a, buttonX, 1.); tilt(&a, true, 1., 0.); send(&all); wait(150); push!(a, buttonA, 1.); send(&all); wait(150); push!(b, buttonMenu, 1.); send(&all); wait(150); send(&all[1..]); wait(150); crate::play::let_go(); wait(150);
    }
}
