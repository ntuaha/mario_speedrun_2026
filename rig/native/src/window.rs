//! Capture card -> graphics chip -> window. The capture is never copied: the card's picture is used as a texture directly.
//! Both sides are drawn in the same pass, so they always change together.
use crate::{core::*, fail, record, script::Script, ui::*, Args, CAP};
use block2::RcBlock;
use objc2::{define_class, msg_send, rc::Retained, runtime::{AnyObject, Bool, NSObject, NSObjectProtocol, ProtocolObject}, sel, AllocAnyThread, DefinedClass, MainThreadMarker, MainThreadOnly};
use objc2_app_kit::*;
use objc2_av_foundation::*;
use objc2_core_foundation::{CFRetained, CGSize};
use objc2_core_media::*;
use objc2_core_video::*;
use objc2_foundation::*;
use objc2_metal::*;
use objc2_quartz_core::*;
use std::{collections::VecDeque, ffi::c_void, io::Write, ptr::NonNull, sync::{Arc, Mutex}};

const SHADER: &str = r#"
#include <metal_stdlib>
using namespace metal;
struct V { float4 p [[position]]; float2 t; };
struct Q { float4 at; float4 from; };   // where on screen (left right top bottom), which part of the picture
vertex V vs(uint i [[vertex_id]], constant Q& q [[buffer(0)]]) { float2 c = float2(i & 1, i >> 1); V o; o.p = float4(mix(q.at.x, q.at.y, c.x), mix(q.at.z, q.at.w, c.y), 0, 1); o.t = float2(mix(q.from.x, q.from.y, c.x), mix(q.from.z, q.from.w, c.y)); return o; }
fragment float4 video(V i [[stage_in]], texture2d<float> y [[texture(0)]], texture2d<float> c [[texture(1)]]) {
  if (any(i.t < 0) || any(i.t > 1)) return float4(0, 0, 0, 1); constexpr sampler s(filter::linear);
  float l = (y.sample(s, i.t).r - 16. / 255.) * 255. / 219.; float2 d = (c.sample(s, i.t).rg - 128. / 255.) * 255. / 224.;
  return float4(l + 1.5748 * d.y, l - 0.1873 * d.x - 0.4681 * d.y, l + 1.8556 * d.x, 1); }
fragment float4 sheet(V i [[stage_in]], texture2d<float> t [[texture(0)]]) { constexpr sampler s(filter::nearest); return float4(t.sample(s, i.t).rgb, 1); }
fragment float4 list(V i [[stage_in]], texture2d<float> t [[texture(0)]], constant float& now [[buffer(0)]]) { constexpr sampler s(filter::linear, address::clamp_to_zero); float4 c = t.sample(s, i.t); return float4(c.rgb / max(c.a, .001), i.t.y < now ? c.a * .4 : c.a); }   // done: faded
struct B { float4 size; float4 col; };   // width, height, corner radius in screen pixels
fragment float4 button(V i [[stage_in]], constant B& b [[buffer(0)]]) { float2 h = b.size.xy / 2, p = abs(i.t * b.size.xy - h) - h + b.size.z; float d = length(max(p, 0)) + min(max(p.x, p.y), 0.) - b.size.z; return float4(b.col.rgb, saturate(.5 - d)); }
fragment float4 indexed(V i [[stage_in]], texture2d<uint> t [[texture(0)]], constant float4* col [[buffer(0)]]) { float2 z = float2(t.get_width(), t.get_height()); return col[t.read(uint2(clamp(i.t * z, float2(0), z - 1))).r & 63]; }
"#;
type Tex = Retained<ProtocolObject<dyn MTLTexture>>;
struct Gpu { dev: Retained<ProtocolObject<dyn MTLDevice>>, q: Retained<ProtocolObject<dyn MTLCommandQueue>>, video: Retained<ProtocolObject<dyn MTLRenderPipelineState>>, idx: Retained<ProtocolObject<dyn MTLRenderPipelineState>>, sheet: Retained<ProtocolObject<dyn MTLRenderPipelineState>>, button: Retained<ProtocolObject<dyn MTLRenderPipelineState>>, list: Retained<ProtocolObject<dyn MTLRenderPipelineState>>, rows: Vec<Tex>, layer: Retained<CAMetalLayer>, cache: CFRetained<CVMetalTextureCache>, emu: Vec<Tex>, ui: Vec<Tex>, left: Vec<Tex> }
fn now() -> f64 { CACurrentMediaTime() }
fn region(w: usize, h: usize) -> MTLRegion { MTLRegion { origin: MTLOrigin { x: 0, y: 0, z: 0 }, size: MTLSize { width: w, height: h, depth: 1 } } }
impl Gpu {
    fn new() -> Self {
        let dev = MTLCreateSystemDefaultDevice().unwrap_or_else(|| fail("no Metal graphics")); let q = dev.newCommandQueue().unwrap();
        let lib = dev.newLibraryWithSource_options_error(&NSString::from_str(SHADER), None).unwrap_or_else(|e| fail(&format!("shader: {e}"))); let f = |n: &str| lib.newFunctionWithName(&NSString::from_str(n)).unwrap();
        let pipe = |n: &str| { let d = MTLRenderPipelineDescriptor::new(); d.setVertexFunction(Some(&f("vs"))); d.setFragmentFunction(Some(&f(n))); let a = unsafe { d.colorAttachments().objectAtIndexedSubscript(0) }; a.setPixelFormat(MTLPixelFormat::BGRA8Unorm); a.setBlendingEnabled(true); a.setSourceRGBBlendFactor(MTLBlendFactor::SourceAlpha); a.setDestinationRGBBlendFactor(MTLBlendFactor::OneMinusSourceAlpha); dev.newRenderPipelineStateWithDescriptor_error(&d).unwrap_or_else(|e| fail(&format!("pipeline: {e}"))) };
        let layer = CAMetalLayer::new(); layer.setDevice(Some(&dev)); layer.setPixelFormat(MTLPixelFormat::BGRA8Unorm); layer.setDrawableSize(CGSize { width: WIDE as f64 * 2., height: UH as f64 * 2. });
        layer.setDisplaySyncEnabled(false); layer.setMaximumDrawableCount(3); layer.setFramebufferOnly(true); unsafe { layer.setContentsGravity(kCAGravityResizeAspect) };
        let mut c: *mut CVMetalTextureCache = std::ptr::null_mut(); let r = unsafe { CVMetalTextureCache::create(None, None, &dev, None, NonNull::from(&mut c)) }; if r != 0 { fail(&format!("texture cache: {r}")) } let cache = unsafe { CFRetained::from_raw(NonNull::new(c).unwrap()) };
        let tex = |w, h, f| -> Vec<Tex> { (0..3).map(|_| { let d = unsafe { MTLTextureDescriptor::texture2DDescriptorWithPixelFormat_width_height_mipmapped(f, w, h, false) }; d.setStorageMode(MTLStorageMode::Shared); dev.newTextureWithDescriptor(&d).unwrap() }).collect() }; let rows = tex(LIST.1 * 2, TALL * 2, MTLPixelFormat::RGBA8Unorm); let (emu, ui, left) = (tex(W, H, MTLPixelFormat::R8Uint), tex(UW * 2, INK * 2, MTLPixelFormat::RGBA8Unorm), tex(PIC.0 * 2, PIC.1 * 2, MTLPixelFormat::RGBA8Unorm));
        Gpu { video: pipe("video"), idx: pipe("indexed"), sheet: pipe("sheet"), button: pipe("button"), list: pipe("list"), rows, q, layer, cache, emu, ui, left, dev }
    }
    fn plane(&self, b: &CVImageBuffer, p: usize, f: MTLPixelFormat, w: usize, h: usize) -> Option<(CFRetained<CVMetalTexture>, Tex)> {
        let mut o: *mut CVMetalTexture = std::ptr::null_mut(); unsafe { CVMetalTextureCache::create_texture_from_image(None, &self.cache, b, None, f, w, h, p, NonNull::from(&mut o)) }; let t = unsafe { CFRetained::from_raw(NonNull::new(o)?) }; let m = CVMetalTextureGetTexture(&t)?; Some((t, m))
    }
}
#[derive(Default)]
struct Times { seen: Vec<[f64; 6]> } // card time, arrival, drawn, on screen, round frame, fit
/// The console's sound, straight from the card to the speakers in its own session, so it cannot hold up the picture.
struct Sound { _session: Retained<AVCaptureSession>, out: Retained<AVCaptureAudioPreviewOutput>, _ear: Option<(Retained<AVCaptureAudioDataOutput>, Retained<Ear>)> }
unsafe impl Send for Sound {} // levels and volume may be read and set from any thread
static MUTE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
impl Sound {
    fn start(name: &str) -> Result<Self, String> {
        unsafe {
            let v = AVMediaTypeAudio.unwrap(); if !allowed(v) { return Err("no microphone permission".into()); }
            let all = AVCaptureDeviceDiscoverySession::discoverySessionWithDeviceTypes_mediaType_position(&NSArray::from_slice(&[AVCaptureDeviceTypeMicrophone, AVCaptureDeviceTypeExternal]), Some(v), AVCaptureDevicePosition::Unspecified).devices();
            let d = all.iter().find(|d| d.localizedName().to_string() == name).ok_or("card sound not found")?; let i = AVCaptureDeviceInput::deviceInputWithDevice_error(&d).map_err(|e| e.to_string())?; let s = AVCaptureSession::new(); let o = AVCaptureAudioPreviewOutput::new();
            if !s.canAddInput(&i) || !s.canAddOutput(&o) { return Err("cannot open the sound".into()); } s.addInput(&i); s.addOutput(&o); o.setVolume(1.);
            let ear = record::TAPE.get().map(|_| { let d = AVCaptureAudioDataOutput::new(); let e: Retained<Ear> = msg_send![Ear::alloc(), init]; let q = dispatch2::DispatchQueue::new("sound", dispatch2::DispatchQueueAttr::SERIAL); if s.canAddOutput(&d) { s.addOutput(&d); } else { eprintln!("the film has no sound"); } d.setSampleBufferDelegate_queue(Some(ProtocolObject::from_ref(&*e)), Some(&q)); (d, e) });
            s.startRunning(); Ok(Sound { _session: s, out: o, _ear: ear })
        }
    }
    /// Loudest channel in dB below full scale. Also applies the mute key.
    fn level(&self) -> f32 { unsafe { let v = if MUTE.load(std::sync::atomic::Ordering::Relaxed) { 0. } else { 1. }; if self.out.volume() != v { self.out.setVolume(v); } self.out.connections().iter().flat_map(|c| c.audioChannels().to_vec()).map(|c| c.averagePowerLevel()).fold(-120., f32::max) } }
}
define_class!(
    /// The console's sound for the film.
    #[unsafe(super(NSObject))]
    #[name = "MarioViewEar"]
    struct Ear;
    unsafe impl NSObjectProtocol for Ear {}
    unsafe impl AVCaptureAudioDataOutputSampleBufferDelegate for Ear {
        #[unsafe(method(captureOutput:didOutputSampleBuffer:fromConnection:))]
        fn got(&self, _o: &AVCaptureOutput, s: &CMSampleBuffer, _c: &AVCaptureConnection) { if let Some(t) = record::TAPE.get() { t.hear(s); } }
    }
);
fn allowed(v: &AVMediaType) -> bool {
    unsafe { if AVCaptureDevice::authorizationStatusForMediaType(v) == AVAuthorizationStatus::Authorized { return true; } let (tx, rx) = std::sync::mpsc::channel(); let b = RcBlock::new(move |ok: Bool| { let _ = tx.send(ok.as_bool()); }); AVCaptureDevice::requestAccessForMediaType_completionHandler(v, &b); rx.recv_timeout(std::time::Duration::from_secs(60)).unwrap_or(false) }
}
const NTSC: f64 = 39375000. / 655171.; // 60.0988 game frames a second
struct Papers(Vec<Tex>);
unsafe impl Send for Papers {} // Metal textures may be written from any thread
type Rows = Arc<Mutex<Option<(usize, f64, Arc<Script>)>>>; // which list picture is ready, the position at its top, and of which list
struct State { script: Option<Arc<Script>>, list: Option<(Arc<Script>, f64)>, rows: Rows, took: Arc<Mutex<f64>>, sound: Result<Sound, String>, loud: f32, gpu: Gpu, area: Area, follow: Option<Follower>, play: Option<crate::play::Play>, info: Arc<Mutex<Info>>, sheet: Arc<std::sync::atomic::AtomicUsize>, base: Option<(f64, f64)>, quirk: bool, img: Vec<u8>, pads: Arc<Pads>, times: Arc<Mutex<Times>>, k: usize, last: f64, held: u32, skipped: u32, lost: u32, dropped: u32, gaps: VecDeque<f64>, work: f64, delay: f64, log: Option<std::io::BufWriter<std::fs::File>>, shot: Option<String>, at: usize, start: f64, seconds: f64 }
impl State {
    /// One game frame of --play: keys -> wires -> emulator -> picture.
    fn step(&mut self) {
        let far = self.pads.now().unwrap_or([0, 0]); let t = now(); let p = self.play.as_mut().unwrap();
        { let mut f = self.info.lock().unwrap(); let f = &mut *f; p.frame(far, &mut self.img, &mut f.ram, &mut f.before); f.play = Some(p.line); } self.draw(None, 0., t);
    }
    fn draw(&mut self, b: Option<&CVImageBuffer>, card: f64, arrive: f64) {
        let mut m = None; let (w, h) = CAP;
        if let (Some(b), Some(follow)) = (b, &mut self.follow) {
            let gap = if self.last > 0. { card - self.last } else { 1. / 60. }; self.last = card; self.gaps.push_back(gap); if self.gaps.len() > 120 { self.gaps.pop_front(); } let lost = ((gap * 60.).round() as i64 - 1).clamp(0, 30) as u32; if self.k > 120 { self.lost += lost; }
            unsafe { CVPixelBufferLockBaseAddress(b, CVPixelBufferLockFlags::ReadOnly) };
            let s = CVPixelBufferGetBytesPerRowOfPlane(b, 0); let y = CVPixelBufferGetBaseAddressOfPlane(b, 0) as *const u8;
            if !y.is_null() { let l = unsafe { std::slice::from_raw_parts(y, s * h) }; let r = follow.step(l, s, lost); if r.sure { let mut f = self.info.lock().unwrap(); let f = &mut *f; follow.show(&r, self.quirk, &mut self.img, &mut f.ram, &mut f.before); if r.step == 0 { self.held += 1 } else if r.step > 1 && r.step < 12 { self.skipped += r.step as u32 - 1 } } else { self.img.fill(15); } m = Some(r); }
            unsafe { CVPixelBufferUnlockBaseAddress(b, CVPixelBufferLockFlags::ReadOnly) };
        }
        let mean = self.gaps.iter().sum::<f64>() / self.gaps.len().max(1) as f64; if self.k % 6 == 0 { if let Ok(s) = &self.sound { self.loud = s.level(); } }
        // A free-running emulator at the standard speed, started where the console was. base: when it started, and how many game frames the console has shown since. It follows very slowly, because no two clocks agree exactly.
        let mut gap = f32::NAN;
        if let Some(r) = m.as_ref().filter(|r| r.sure) { let (t0, at) = match self.base { Some((t0, at)) if r.step != JUMP => (t0, at + r.step as f64), _ => (card, 0.) }; let g = at - (card - t0) * NTSC; self.base = Some((t0 - g / NTSC * 0.003, at)); gap = g as f32; } else if b.is_some() { self.base = None; }
        self.list = match &self.script { _ if self.play.is_some() => self.play.as_ref().unwrap().list.clone(), Some(s) => Some((s.clone(), self.pads.used().unwrap_or(0.))), None => m.as_ref().filter(|r| r.sure).map(|r| (self.follow.as_ref().unwrap().script(r), r.frame as f64 + 0.5)) };
        if let Ok(mut f) = self.info.lock() {
            f.list = self.list.clone(); f.rec = record::TAPE.get().and_then(|t| t.at(card.max(self.last)));
            f.seen = b.is_some(); f.k = self.k; f.rate = 1. / mean.max(1e-6); if b.is_none() { f.rate = 0.; } f.hist.push_back(gap); if f.hist.len() > 600 { f.hist.pop_front(); } if !gap.is_nan() { f.gap = f.gap * 0.9 + gap * 0.1; } else { f.gap = 0.; }
            f.at = m.as_ref().filter(|r| r.sure).map(|r| (r.round, r.frame, r.of, r.fit)); f.skipped = self.skipped; f.held = self.held; f.lost = self.lost + self.dropped; f.work = self.work; f.delay = self.delay;
            f.sound = match &self.sound { Err(e) => e.clone(), Ok(_) if MUTE.load(std::sync::atomic::Ordering::Relaxed) => "已靜音".into(), Ok(_) => format!("{:.0} dB", self.loud) };
            if let Some(r) = m.as_ref().filter(|r| r.sure) { self.follow.as_ref().unwrap().difference(r, &mut f.diff); }
        }
        let i = self.k % 3; self.k += 1; let g = &self.gpu;
        unsafe { g.emu[i].replaceRegion_mipmapLevel_withBytes_bytesPerRow(region(W, H), 0, NonNull::new(self.img.as_ptr() as *mut c_void).unwrap(), W); }
        let video = b.and_then(|b| Some((g.plane(b, 0, MTLPixelFormat::R8Unorm, w, h)?, g.plane(b, 1, MTLPixelFormat::RG8Unorm, w / 2, h / 2)?)));
        let Some(d) = g.layer.nextDrawable() else { return }; let c = g.q.commandBuffer().unwrap(); self.pass(&c, &d.texture(), video.as_ref().map(|v| (&v.0 .1, &v.1 .1)), i);
        // the same picture once more, for the film
        let film = record::TAPE.get().filter(|_| b.is_some()).and_then(|t| { let p = t.sheet()?; let x = g.plane(&p, 0, MTLPixelFormat::BGRA8Unorm, WIDE * 2, UH * 2)?; self.pass(&c, &x.1, video.as_ref().map(|v| (&v.0 .1, &v.1 .1)), i); Some((t, p, x)) });
        if let Some((t, p, x)) = film { let x = std::cell::RefCell::new(Some(x)); let h = RcBlock::new(move |_: NonNull<ProtocolObject<dyn MTLCommandBuffer>>| { x.borrow_mut().take(); t.picture(&p, card); }); unsafe { c.addCompletedHandler(RcBlock::as_ptr(&h)) };
            let k = self.pads.now().unwrap_or([0, 0]); let told = self.pads.told(); let get = |k: &str| told.as_ref().and_then(|v| v.iter().find(|x| x.0 == k)).map_or("", |x| &x.1); t.note(card, format!("{},{},{}", crate::play::names(k[0]), crate::play::names(k[1]), get("state")), get("latches")); }
        let keep = std::cell::RefCell::new(Some(video)); let done = RcBlock::new(move |_: NonNull<ProtocolObject<dyn MTLCommandBuffer>>| { keep.borrow_mut().take(); }); unsafe { c.addCompletedHandler(RcBlock::as_ptr(&done)) }; // the card's picture stays until the graphics chip has used it
        let commit = Arc::new(Mutex::new(0f64)); if b.is_some() { let (t, e, cm) = (self.times.clone(), m.as_ref().map_or((-1., 0.), |r| (if r.sure { r.frame as f64 } else { -1. }, r.fit as f64)), commit.clone()); let shown = RcBlock::new(move |d: NonNull<ProtocolObject<dyn MTLDrawable>>| { let p = unsafe { d.as_ref() }.presentedTime(); t.lock().unwrap().seen.push([card, arrive, *cm.lock().unwrap(), p, e.0, e.1]); }); unsafe { d.addPresentedHandler(RcBlock::as_ptr(&shown)) }; }
        let x: &ProtocolObject<dyn MTLDrawable> = ProtocolObject::from_ref(&*d); c.presentDrawable(x); c.commit(); let t = now(); *commit.lock().unwrap() = t;
        if b.is_some() { self.work = self.work * 0.95 + (t - arrive) * 1000. * 0.05; }
        let seen = std::mem::take(&mut self.times.lock().unwrap().seen); for s in seen { if s[3] > 0. { self.delay = self.delay * 0.95 + (s[3] - s[0]) * 1000. * 0.05; } if let Some(l) = &mut self.log { let _ = writeln!(l, "{:.6},{:.6},{:.6},{:.6},{},{:.3}", s[0], s[1], s[2], s[3], s[4], s[5]); } }
        if record::SNAP.swap(false, std::sync::atomic::Ordering::Relaxed) { if let Some((t, at)) = record::TAPE.get().and_then(|t| Some((t, t.at(card)?))) { let p = self.pixels(i, b); let f = format!("{}/shot_{at:07.2}.png", t.dir); std::thread::spawn(move || record::png(&f, &p, WIDE * 2, UH * 2)); } }
        if self.k == self.at { if let Some(p) = self.shot.take() { self.save(&p, i, b); } }
        if self.seconds > 0. && now() - self.start > self.seconds { if let Some(l) = &mut self.log { let _ = l.flush(); } eprintln!("sound: {}", match &self.sound { Ok(_) => format!("playing, last level {:.0} dB", self.loud), Err(e) => e.clone() }); eprintln!("{} pictures, skipped {}, held {}, lost {}, late {}, work {:.2} ms, card to screen {:.1} ms, text sheet {:.1} ms", self.k, self.skipped, self.held, self.lost, self.dropped, self.work, self.delay, *self.took.lock().unwrap()); record::finish(); std::process::exit(0) }
    }
    fn pass(&self, c: &ProtocolObject<dyn MTLCommandBuffer>, to: &ProtocolObject<dyn MTLTexture>, video: Option<(&Tex, &Tex)>, i: usize) {
        let d = MTLRenderPassDescriptor::new(); let a = unsafe { d.colorAttachments().objectAtIndexedSubscript(0) }; a.setTexture(Some(to)); a.setLoadAction(MTLLoadAction::Clear); a.setClearColor(MTLClearColor { red: 0.0706, green: 0.0706, blue: 0.0784, alpha: 1. }); a.setStoreAction(MTLStoreAction::Store); let e = c.renderCommandEncoderWithDescriptor(&d).unwrap();
        let quad = |x: f64, y: f64, w: f64, h: f64, f: [f64; 4]| { let q: [f32; 8] = [(x / WIDE as f64 * 2. - 1.) as f32, ((x + w) / WIDE as f64 * 2. - 1.) as f32, (1. - y / UH as f64 * 2.) as f32, (1. - (y + h) / UH as f64 * 2.) as f32, f[0] as f32, f[1] as f32, f[2] as f32, f[3] as f32]; unsafe { e.setVertexBytes_length_atIndex(NonNull::from(&q).cast(), 32, 0); e.drawPrimitives_vertexStart_vertexCount(MTLPrimitiveType::TriangleStrip, 0, 4) } };
        let (pw, ph, px, py) = (PIC.0 as f64, PIC.1 as f64, 0., TOP as f64);
        if let Some((y, uv)) = video { let r = &self.area.0; e.setRenderPipelineState(&self.gpu.video); unsafe { e.setFragmentTexture_atIndex(Some(y), 0); e.setFragmentTexture_atIndex(Some(uv), 1) }; quad(px, py, pw, ph, [r[0] / CAP.0 as f64, r[1] / CAP.0 as f64, r[2] / CAP.1 as f64, r[3] / CAP.1 as f64]); }
        if self.play.is_some() { e.setRenderPipelineState(&self.gpu.sheet); unsafe { e.setFragmentTexture_atIndex(Some(&self.gpu.left[self.sheet.load(std::sync::atomic::Ordering::Acquire)]), 0) }; quad(px, py, pw, ph, [0., 1., 0., 1.]); }
        e.setRenderPipelineState(&self.gpu.idx); let pal = palette(); unsafe { e.setFragmentTexture_atIndex(Some(&self.gpu.emu[i]), 0); e.setFragmentBytes_length_atIndex(NonNull::from(&pal).cast(), 1024, 0) }; quad(RIGHT as f64, py, pw, ph, [0., 1., 0., 1.]);
        e.setRenderPipelineState(&self.gpu.sheet); unsafe { e.setFragmentTexture_atIndex(Some(&self.gpu.ui[self.sheet.load(std::sync::atomic::Ordering::Acquire)]), 0) }; let cut = TOP as f64 / INK as f64; quad(0., 0., UW as f64, py, [0., 1., 0., cut]); quad(0., py + ph, UW as f64, LOW as f64, [0., 1., cut, 1.]);
        if let Some(h) = self.play.as_ref().map(|p| p.line.held).or_else(|| self.pads.now()) { e.setRenderPipelineState(&self.gpu.button); for (held, (x0, y0)) in h.iter().zip(PADS) { for (bit, x, y, w, h, r) in BUTTONS { if held & bit != 0 { let v: [f32; 8] = [w as f32 * 2., h as f32 * 2., r as f32 * 2., 0., 1., 0.27, 0.23, 1.]; unsafe { e.setFragmentBytes_length_atIndex(NonNull::from(&v).cast(), 32, 0) }; quad(x0 + x, y0 + y, w, h, [0., 1., 0., 1.]); } } } }
        // the list of presses: marker first, then the bars, moved to the present position
        if let (Some((s, at)), Some((n, base, of))) = (&self.list, self.rows.lock().unwrap().clone()) { if Arc::ptr_eq(s, &of) || s.open {
            let k = s.find(*at).0; let (x, w, top, whole) = (LIST.0 as f64, LIST.1 as f64, TOP as f64, TALL as f64); let mark = top + ABOVE; let rows = (UH - TOP) as f64;
            let block = |x: f64, y: f64, w: f64, h: f64, r: f64, c: [f32; 3]| { e.setRenderPipelineState(&self.gpu.button); let v: [f32; 8] = [w as f32 * 2., h as f32 * 2., r as f32 * 2., 0., c[0], c[1], c[2], 1.]; unsafe { e.setFragmentBytes_length_atIndex(NonNull::from(&v).cast(), 32, 0) }; quad(x, y, w, h, [0., 1., 0., 1.]) };
            let r = &s.runs[k]; block(x - 4., mark - (*at - r.start as f64) * EACH, w + 8., r.len as f64 * EACH, 4., [0.13, 0.22, 0.38]); block(x - 4., mark - 1., w + 8., 2., 1., [0.95, 0.70, 0.27]);
            let gone = (*at - base) * EACH; let (first, now) = (gone - ABOVE, (top + gone) / whole); e.setRenderPipelineState(&self.gpu.list); unsafe { e.setFragmentTexture_atIndex(Some(&self.gpu.rows[n]), 0) };
            let faded = |v: f64| { let v = v as f32; unsafe { e.setFragmentBytes_length_atIndex(NonNull::from(&v).cast(), 4, 0) } }; faded(now); quad(x, top, w, rows, [0., 1., (top + first) / whole, (top + first + rows) / whole]);
            block(x - 4., 0., w + 8., top, 0., [0.0706, 0.0706, 0.0784]); e.setRenderPipelineState(&self.gpu.list); faded(-1.); quad(x, 0., w, top, [0., 1., 0., top / whole]);
        } }
        e.endEncoding();
    }
    /// The present window as blue green red alpha.
    fn pixels(&self, i: usize, b: Option<&CVImageBuffer>) -> Vec<u8> {
        let (w, h) = (WIDE * 2, UH * 2); let d = unsafe { MTLTextureDescriptor::texture2DDescriptorWithPixelFormat_width_height_mipmapped(MTLPixelFormat::BGRA8Unorm, w, h, false) }; d.setStorageMode(MTLStorageMode::Shared); d.setUsage(MTLTextureUsage::RenderTarget); let t = self.gpu.dev.newTextureWithDescriptor(&d).unwrap(); let c = self.gpu.q.commandBuffer().unwrap();
        let v = b.and_then(|b| Some((self.gpu.plane(b, 0, MTLPixelFormat::R8Unorm, CAP.0, CAP.1)?, self.gpu.plane(b, 1, MTLPixelFormat::RG8Unorm, CAP.0 / 2, CAP.1 / 2)?))); self.pass(&c, &t, v.as_ref().map(|v| (&v.0 .1, &v.1 .1)), i); c.commit(); c.waitUntilCompleted(); let mut p = vec![0u8; w * h * 4]; unsafe { t.getBytes_bytesPerRow_fromRegion_mipmapLevel(NonNull::new(p.as_mut_ptr() as *mut c_void).unwrap(), w * 4, region(w, h), 0) }; p
    }
    fn save(&self, path: &str, i: usize, b: Option<&CVImageBuffer>) {
        let (w, h) = (WIDE * 2, UH * 2); let p = self.pixels(i, b); let mut o = format!("P6 {w} {h} 255\n").into_bytes(); for x in p.chunks(4) { o.extend([x[2], x[1], x[0]]); } if let Err(e) = std::fs::write(path, o) { eprintln!("{path}: {e}") }
    }
}
struct Runner(State);
unsafe impl Send for Runner {} // used by one thread only, as the capture queue does
struct Shared(Mutex<State>);
define_class!(
    #[unsafe(super(NSObject))]
    #[name = "MarioViewReceiver"]
    #[ivars = Shared]
    struct Receiver;
    unsafe impl NSObjectProtocol for Receiver {}
    unsafe impl AVCaptureVideoDataOutputSampleBufferDelegate for Receiver {
        #[unsafe(method(captureOutput:didOutputSampleBuffer:fromConnection:))]
        fn got(&self, _o: &AVCaptureOutput, s: &CMSampleBuffer, _c: &AVCaptureConnection) { let t = now(); let card = unsafe { s.presentation_time_stamp().seconds() }; if let Some(b) = unsafe { s.image_buffer() } { self.ivars().0.lock().unwrap().draw(Some(&b), card, t); } }
        #[unsafe(method(captureOutput:didDropSampleBuffer:fromConnection:))]
        fn missed(&self, _o: &AVCaptureOutput, _s: &CMSampleBuffer, _c: &AVCaptureConnection) { self.ivars().0.lock().unwrap().dropped += 1; }
    }
);
define_class!(
    #[unsafe(super(NSObject))]
    #[thread_kind = MainThreadOnly]
    #[name = "MarioViewApp"]
    struct Quitter;
    unsafe impl NSObjectProtocol for Quitter {}
    unsafe impl NSApplicationDelegate for Quitter {
        #[unsafe(method(applicationShouldTerminateAfterLastWindowClosed:))]
        fn last(&self, _a: &NSApplication) -> bool { true }
        #[unsafe(method(applicationWillTerminate:))]
        fn end(&self, _n: &NSNotification) { crate::play::let_go(); record::finish(); }
        #[unsafe(method(applicationDidResignActive:))]
        fn away(&self, _n: &NSNotification) { crate::play::let_go(); } // another window took the keyboard: we would miss the key going up
    }
    impl Quitter {
        #[unsafe(method(snap:))]
        fn snap(&self, _s: Option<&AnyObject>) { record::SNAP.store(true, std::sync::atomic::Ordering::Relaxed); }
        #[unsafe(method(toggleSound:))]
        fn toggle(&self, _s: Option<&AnyObject>) { MUTE.fetch_xor(true, std::sync::atomic::Ordering::Relaxed); }
    }
);
fn camera(name: &str) -> (Retained<AVCaptureSession>, Retained<AVCaptureVideoDataOutput>, Retained<AVCaptureDevice>) {
    unsafe {
        let v = AVMediaTypeVideo.unwrap();
        if !allowed(v) { fail("no camera permission. Start this from a terminal and allow the camera.") }
        let all = AVCaptureDeviceDiscoverySession::discoverySessionWithDeviceTypes_mediaType_position(&NSArray::from_slice(&[AVCaptureDeviceTypeExternal]), Some(v), AVCaptureDevicePosition::Unspecified).devices();
        let d = all.iter().find(|d| d.localizedName().to_string() == name).unwrap_or_else(|| fail(&format!("capture card \"{name}\" not found"))); let s = AVCaptureSession::new(); s.beginConfiguration();
        let i = AVCaptureDeviceInput::deviceInputWithDevice_error(&d).unwrap_or_else(|e| fail(&format!("{e}"))); if !s.canAddInput(&i) { fail("cannot use the capture card") } s.addInput(&i);
        let o = AVCaptureVideoDataOutput::new(); let k = NSString::from_str("PixelFormatType"); let n = NSNumber::new_u32(kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange); let set = NSDictionary::from_slices(&[&*k], &[&*n as &AnyObject]); o.setVideoSettings(Some(&set)); o.setAlwaysDiscardsLateVideoFrames(true); if !s.canAddOutput(&o) { fail("cannot read the capture card") } s.addOutput(&o);
        let f = d.formats(); let best = f.iter().find(|f| { let z = CMVideoFormatDescriptionGetDimensions(&f.formatDescription()); z.width as usize == CAP.0 && z.height as usize == CAP.1 && f.videoSupportedFrameRateRanges().iter().any(|r| r.maxFrameRate() > 59.) }).unwrap_or_else(|| fail("the card has no 1920x1080 60 mode"));
        d.lockForConfiguration().unwrap_or_else(|e| fail(&format!("{e}"))); d.setActiveFormat(&best); let r = best.videoSupportedFrameRateRanges(); let r = r.iter().max_by(|a, b| a.maxFrameRate().total_cmp(&b.maxFrameRate())).unwrap(); d.setActiveVideoMinFrameDuration(r.minFrameDuration()); s.commitConfiguration(); (s, o, d)
    }
}
pub fn run(a: Args, area: Area, follow: Option<Follower>) {
    let mtm = MainThreadMarker::new().unwrap(); let app = NSApplication::sharedApplication(mtm); app.setActivationPolicy(NSApplicationActivationPolicy::Regular); let q: Retained<Quitter> = unsafe { msg_send![Quitter::alloc(mtm), init] }; app.setDelegate(Some(ProtocolObject::from_ref(&*q)));
    let menu = NSMenu::new(mtm); let item = NSMenuItem::new(mtm); let sub = NSMenu::new(mtm); unsafe { sub.addItemWithTitle_action_keyEquivalent(&NSString::from_str("結束"), Some(sel!(terminate:)), &NSString::from_str("q")) }; let m = unsafe { sub.addItemWithTitle_action_keyEquivalent(&NSString::from_str("靜音／恢復"), Some(sel!(toggleSound:)), &NSString::from_str("m")) }; unsafe { m.setTarget(Some(&q)) }; if let Some(d) = &a.record { let _ = record::TAPE.set(record::Tape::start(d)); let m = unsafe { sub.addItemWithTitle_action_keyEquivalent(&NSString::from_str("截圖"), Some(sel!(snap:)), &NSString::from_str("s")) }; unsafe { m.setTarget(Some(&q)) }; } item.setSubmenu(Some(&sub)); menu.addItem(&item); app.setMainMenu(Some(&menu));
    let cam = if a.play { None } else { Some(camera(&a.device)) }; let gpu = Gpu::new(); let size = NSSize::new(WIDE as f64, UH as f64);
    let win = unsafe { NSWindow::initWithContentRect_styleMask_backing_defer(NSWindow::alloc(mtm), NSRect::new(NSPoint::new(0., 0.), size), NSWindowStyleMask::Titled | NSWindowStyleMask::Closable | NSWindowStyleMask::Miniaturizable, NSBackingStoreType::Buffered, false) }; unsafe { win.setReleasedWhenClosed(false) }; win.setTitle(&NSString::from_str(if a.play { "模擬器：按鍵經過六條線進遊戲" } else if a.pad { "用鍵盤或手把玩實機" } else { "左：實機　右：模擬器" })); win.setContentAspectRatio(size);
    let view = win.contentView().unwrap(); view.setLayer(Some(&gpu.layer)); view.setWantsLayer(true); win.center(); win.makeKeyAndOrderFront(None);
    let log = a.log.as_ref().map(|p| { let mut f = std::io::BufWriter::new(std::fs::File::create(p).unwrap_or_else(|e| fail(&format!("{p}: {e}")))); let _ = writeln!(f, "card,arrive,commit,shown,frame,fit"); f });
    let info = Arc::new(Mutex::new(Info { rom: a.rom.rsplit('/').next().unwrap_or("").to_string(), device: a.device.clone(), seen: false, k: 0, rate: 0., at: None, gap: 0., hist: VecDeque::new(), skipped: 0, held: 0, lost: 0, work: 0., delay: 0., sound: "—".into(), list: None, ram: vec![0; 2048], before: vec![0; 2048], diff: vec![], play: None, pad: a.pad, rec: None })); let pads = Pads::listen(a.port); let sheet = Arc::new(std::sync::atomic::AtomicUsize::new(0));
    let paper: Vec<Tex> = gpu.ui.clone(); let share = Papers(paper); let lines = Papers(gpu.rows.clone()); let left = Papers(gpu.left.clone()); let pause = if a.play { 0.04 } else { 0.1 }; let rows: Rows = Default::default(); let r2 = rows.clone(); let (i2, p2, s2) = (info.clone(), pads.clone(), sheet.clone()); let took = Arc::new(Mutex::new(0f64)); let took2 = took.clone();
    std::thread::spawn(move || { let (share, lines, left) = (share, lines, left); let mut w = Sheet::new(PIC.0, PIC.1); let mut s = Sheet::new(UW, INK); let mut l = Sheet::new(LIST.1, TALL); let mut n = 0; loop { let t = now(); objc2::rc::autoreleasepool(|_| { let f = i2.lock().unwrap().clone(); s.draw(&f, &p2); if let Some(p) = &f.play { w.wires(p); let i = (n + 1) % 3; unsafe { left.0[i].replaceRegion_mipmapLevel_withBytes_bytesPerRow(region(PIC.0 * 2, PIC.1 * 2), 0, NonNull::new(w.pixels() as *mut c_void).unwrap(), PIC.0 * 8) }; } if let Some((q, at)) = &f.list { let base = at.floor() - (ABOVE + SPARE) / EACH; l.list(q, *at, base); let i = (n + 1) % 3; unsafe { lines.0[i].replaceRegion_mipmapLevel_withBytes_bytesPerRow(region(LIST.1 * 2, TALL * 2), 0, NonNull::new(l.pixels() as *mut c_void).unwrap(), LIST.1 * 8) }; *r2.lock().unwrap() = Some((i, base, q.clone())); } }); n = (n + 1) % 3; unsafe { share.0[n].replaceRegion_mipmapLevel_withBytes_bytesPerRow(region(UW * 2, INK * 2), 0, NonNull::new(s.pixels() as *mut c_void).unwrap(), UW * 8) }; s2.store(n, std::sync::atomic::Ordering::Release); let e = now() - t; { let mut k = took2.lock().unwrap(); *k = *k * 0.9 + e * 100.; } std::thread::sleep(std::time::Duration::from_secs_f64((pause - e).max(0.01))); } });
    let script = a.script.as_ref().map(|p| Script::read(p).unwrap_or_else(|e| fail(&e)));
    let mut st = State { play: if a.play { Some(crate::play::Play::new(script.clone())) } else { None }, script, list: None, rows, took, sound: if a.play { Err("模擬器沒有聲音".into()) } else if a.mute { Err("off".into()) } else { Sound::start(&a.sound) }, loud: -120., gpu, area, follow, info, sheet, base: None, quirk: !a.original, img: vec![15; W * H], pads, times: Default::default(), k: 0, last: 0., held: 0, skipped: 0, lost: 0, dropped: 0, gaps: VecDeque::new(), work: 0., delay: 0., log, shot: a.shot, at: a.at, start: now(), seconds: a.seconds }; st.draw(None, 0., 0.);
    // The keyboard. Presses we know do not go further, so the Mac does not beep.
    if a.pad { crate::play::real(a.port); }
    let b = RcBlock::new(|e: NonNull<NSEvent>| -> *mut NSEvent { let v = unsafe { e.as_ref() }; if v.modifierFlags().contains(NSEventModifierFlags::Command) { return e.as_ptr(); } let down = v.r#type() == NSEventType::KeyDown; if crate::play::key(v.keyCode(), down, down && v.isARepeat()) { std::ptr::null_mut() } else { e.as_ptr() } });
    let _keep = if a.play || a.pad { unsafe { NSEvent::addLocalMonitorForEventsMatchingMask_handler(NSEventMask::KeyDown | NSEventMask::KeyUp, &b) } } else { None };
    if a.play || a.pad { crate::gamepad::start(); }
    let Some((session, output, device)) = cam else {
        let st = Runner(st);
        std::thread::spawn(move || { let mut st = { let r = st; r.0 }; let mut next = now(); loop { objc2::rc::autoreleasepool(|_| st.step()); next += 1. / NTSC; let left = next - now(); if left > 0. { std::thread::sleep(std::time::Duration::from_secs_f64(left)) } else if left < -0.2 { next = now() } } });
        app.activate(); app.run(); return;
    };
    let r = Receiver::alloc().set_ivars(Shared(Mutex::new(st))); let r: Retained<Receiver> = unsafe { msg_send![super(r), init] };
    let dq = dispatch2::DispatchQueue::new("capture", dispatch2::DispatchQueueAttr::SERIAL); unsafe { output.setSampleBufferDelegate_queue(Some(ProtocolObject::from_ref(&*r)), Some(&dq)); session.startRunning(); device.unlockForConfiguration() }; // unlocking earlier lets macOS put the card back to 20 pictures a second
    app.activate(); app.run();
}
