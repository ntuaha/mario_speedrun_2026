//! --record: the whole window and the console's sound in one film (H.264), with every key that was sent and when. The film is written in pieces of 2 s, so it can be played even if the program is stopped hard.
//! DIR/<date_time>/film.mov, keys.csv (seconds in the film), shot_<seconds>.png (Cmd+S).
use crate::{fail, ui::{UH, WIDE}};
use objc2::{rc::Retained, runtime::AnyObject, AllocAnyThread};
use objc2_app_kit::*;
use objc2_av_foundation::*;
use objc2_core_foundation::CFRetained;
use objc2_core_media::*;
use objc2_core_video::*;
use objc2_foundation::*;
use std::{io::Write, ptr::NonNull, sync::{atomic::AtomicBool, Arc, Mutex, OnceLock}};
pub static TAPE: OnceLock<Arc<Tape>> = OnceLock::new();
pub static SNAP: AtomicBool = AtomicBool::new(false);
type Dict = Retained<NSDictionary<NSString, AnyObject>>;
fn dict(v: &[(&str, &AnyObject)]) -> Dict { let k: Vec<_> = v.iter().map(|x| NSString::from_str(x.0)).collect(); NSDictionary::from_slices(&k.iter().map(|k| &**k).collect::<Vec<_>>(), &v.iter().map(|x| x.1).collect::<Vec<_>>()) }
fn num(n: u32) -> Retained<NSNumber> { NSNumber::new_u32(n) }
/// One film file. If the system stops writing it, the next one goes on in a new file.
struct Deck { w: Retained<AVAssetWriter>, film: Retained<AVAssetWriterInput>, to: Retained<AVAssetWriterInputPixelBufferAdaptor>, sound: Retained<AVAssetWriterInput>, begun: bool, heard: f64 } // no sound in the first 0.6 s: the card's first piece is sometimes damaged, and that stops the whole film
struct Now { deck: Deck, begun: f64, last: f64, films: u32, missed: u32, broken: u32, over: bool, keys: std::io::BufWriter<std::fs::File>, line: String }
pub struct Tape { pub dir: String, now: Mutex<Now> }
/// The system's error with the number below it, which says the real reason.
fn why(w: &AVAssetWriter) -> String { unsafe { w.error() }.map_or("no reason given".into(), |e| { let u = e.userInfo().objectForKey(unsafe { NSUnderlyingErrorKey }); format!("{} {}, {:?}", e.code(), e.localizedDescription(), u.and_then(|u| u.downcast::<NSError>().ok()).map(|u| (u.domain().to_string(), u.code()))) }) }
impl Deck {
    fn open(path: &str) -> Result<Self, String> {
        unsafe {
            let w = AVAssetWriter::assetWriterWithURL_fileType_error(&NSURL::fileURLWithPath(&NSString::from_str(path)), AVFileTypeQuickTimeMovie.unwrap()).map_err(|e| format!("{path}: {e}"))?;
            let s = |x: Option<&'static NSString>| x.unwrap().to_string(); let colour = dict(&[(&s(AVVideoColorPrimariesKey), AVVideoColorPrimaries_ITU_R_709_2.unwrap()), (&s(AVVideoTransferFunctionKey), AVVideoTransferFunction_ITU_R_709_2.unwrap()), (&s(AVVideoYCbCrMatrixKey), AVVideoYCbCrMatrix_ITU_R_709_2.unwrap())]);
            let rate = dict(&[(&s(AVVideoAverageBitRateKey), &num(16_000_000))]); let (wide, tall) = (num(WIDE as u32 * 2), num(UH as u32 * 2));
            let film = AVAssetWriterInput::assetWriterInputWithMediaType_outputSettings(AVMediaTypeVideo.unwrap(), Some(&dict(&[(&s(AVVideoCodecKey), AVVideoCodecTypeH264.unwrap()), (&s(AVVideoWidthKey), &wide), (&s(AVVideoHeightKey), &tall), (&s(AVVideoColorPropertiesKey), &colour), (&s(AVVideoCompressionPropertiesKey), &rate)])));
            let none = dict(&[]); let to = AVAssetWriterInputPixelBufferAdaptor::assetWriterInputPixelBufferAdaptorWithAssetWriterInput_sourcePixelBufferAttributes(&film, Some(&dict(&[("PixelFormatType", &num(kCVPixelFormatType_32BGRA)), ("Width", &wide), ("Height", &tall), ("MetalCompatibility", &NSNumber::new_bool(true)), ("IOSurfaceProperties", &none)])));
            let sound = AVAssetWriterInput::assetWriterInputWithMediaType_outputSettings(AVMediaTypeAudio.unwrap(), Some(&dict(&[("AVFormatIDKey", &num(0x61616320)), ("AVSampleRateKey", &NSNumber::new_f64(48000.)), ("AVNumberOfChannelsKey", &num(2)), ("AVEncoderBitRateKey", &num(192_000))])));
            for i in [&film, &sound] { i.setExpectsMediaDataInRealTime(true); if !w.canAddInput(i) { return Err("cannot record this kind of film".into()); } w.addInput(i); } w.setMovieFragmentInterval(CMTime::with_seconds(2., 600)); if !w.startWriting() { return Err(format!("cannot start the film: {}", why(&w))); }
            Ok(Deck { w, film, to, sound, begun: false, heard: 0. })
        }
    }
}
unsafe impl Send for Tape {} // every use goes through the lock
unsafe impl Sync for Tape {}
impl Tape {
    pub fn start(dir: &str) -> Arc<Self> {
        let f = NSDateFormatter::new(); f.setDateFormat(Some(&NSString::from_str("yyyy-MM-dd_HHmmss"))); let dir = format!("{}/{}", dir.trim_end_matches('/'), f.stringFromDate(&NSDate::now())); std::fs::create_dir_all(&dir).unwrap_or_else(|e| fail(&format!("{dir}: {e}")));
        let mut keys = std::io::BufWriter::new(std::fs::File::create(format!("{dir}/keys.csv")).unwrap_or_else(|e| fail(&format!("{dir}: {e}")))); let _ = writeln!(keys, "影片秒數,1P,2P,狀態,主機讀取次數");
        let deck = Deck::open(&format!("{dir}/film.mov")).unwrap_or_else(|e| fail(&e)); eprintln!("recording to {dir}");
        Arc::new(Tape { dir, now: Mutex::new(Now { deck, begun: 0., last: 0., films: 0, missed: 0, broken: 0, over: false, keys, line: String::new() }) })
    }
    /// An empty picture to draw on.
    pub fn sheet(&self) -> Option<CFRetained<CVPixelBuffer>> { unsafe { let to = self.now.lock().unwrap().deck.to.clone(); let p = to.pixelBufferPool()?; let mut b: *mut CVPixelBuffer = std::ptr::null_mut(); CVPixelBufferPool::create_pixel_buffer(None, &p, NonNull::from(&mut b)); Some(CFRetained::from_raw(NonNull::new(b)?)) } }
    pub fn picture(&self, b: &CVPixelBuffer, t: f64) {
        let mut n = self.now.lock().unwrap(); if n.over || t <= n.last { return; }
        if n.begun == 0. { n.begun = t; } n.last = t; let at = unsafe { CMTime::with_seconds(t, 1_000_000) };
        unsafe { if !n.deck.begun { n.deck.w.startSessionAtSourceTime(at); n.deck.begun = true; n.deck.heard = t + 0.6; } if n.deck.film.isReadyForMoreMediaData() && n.deck.to.appendPixelBuffer_withPresentationTime(b, at) { n.films += 1; return; } } n.missed += 1;
        if unsafe { n.deck.w.status() } == AVAssetWriterStatus::Failed && n.broken < 20 {
            n.broken += 1; let path = format!("{}/film_from_{:07.2}.mov", self.dir, t - n.begun); eprintln!("the film stopped at {:.2} s: {}; going on in {path}", t - n.begun, why(&n.deck.w)); match Deck::open(&path) { Ok(d) => n.deck = d, Err(e) => { eprintln!("{e}"); n.broken = 20; } }
        }
    }
    pub fn hear(&self, s: &CMSampleBuffer) { let mut n = self.now.lock().unwrap(); unsafe { let t = s.presentation_time_stamp().seconds(); if !n.over && n.deck.begun && t > n.deck.heard && n.deck.sound.isReadyForMoreMediaData() { n.deck.heard = t; self.check(n.deck.sound.appendSampleBuffer(s), t - n.begun); } } }
    fn check(&self, ok: bool, t: f64) { if !ok { eprintln!("sound not written at {t:.2} s"); } }
    /// Seconds since the first picture.
    pub fn at(&self, t: f64) -> Option<f64> { let n = self.now.lock().unwrap(); (n.begun > 0. && !n.over).then(|| t - n.begun) }
    /// One line in keys.csv when anything but the counter changes.
    pub fn note(&self, t: f64, line: String, count: &str) { let Some(at) = self.at(t) else { return }; let mut n = self.now.lock().unwrap(); if n.line != line { let _ = writeln!(n.keys, "{at:.3},{line},{count}"); let _ = n.keys.flush(); n.line = line; } }
    pub fn finish(&self) {
        let mut n = self.now.lock().unwrap(); if n.over { return; } n.over = true; let _ = n.keys.flush();
        #[allow(deprecated)] unsafe { n.deck.film.markAsFinished(); n.deck.sound.markAsFinished(); if !n.deck.begun || !n.deck.w.finishWriting() { eprintln!("the film is not complete: {}", why(&n.deck.w)); } } eprintln!("{}: {:.1} s, {} pictures, {} missed", self.dir, n.last - n.begun, n.films, n.missed);
    }
}
pub fn finish() { if let Some(t) = TAPE.get() { t.finish(); } }
/// Screen pixels (blue green red alpha) to a picture file.
pub fn png(path: &str, p: &[u8], w: usize, h: usize) {
    let r = unsafe { NSBitmapImageRep::initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel(NSBitmapImageRep::alloc(), std::ptr::null_mut(), w as isize, h as isize, 8, 4, true, false, NSDeviceRGBColorSpace, w as isize * 4, 32) }.unwrap(); let o = unsafe { std::slice::from_raw_parts_mut(r.bitmapData(), w * h * 4) };
    for (o, p) in o.chunks_mut(4).zip(p.chunks(4)) { o.copy_from_slice(&[p[2], p[1], p[0], 255]); } let d = unsafe { r.representationUsingType_properties(NSBitmapImageFileType::PNG, &NSDictionary::new()) }; if !d.is_some_and(|d| std::fs::write(path, d.to_vec()).is_ok()) { eprintln!("cannot write {path}"); }
}
