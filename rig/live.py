#!/usr/bin/env python3
"""live.py [--file CAPTURE.mkv --save OUT.mp4 | --port 8765] [--rom out/cart.nes] [--device "USB3.0 UHD"]
Console on the left, our emulator on the right, at the same moment of the game.
Without --file: reads the capture card and shows a page at http://localhost:8765 (needs camera permission: run it in a terminal).
With --file: does the same for a recording. --save writes a video.

For now both sides play the title screen and demo (nobody presses buttons). The emulator side is found by looking: which moment of the
demo round (1,584 frames) fits the last few console pictures best. The picture position comes from cartridge.py (OUT_tiles.npz)."""
import argparse, collections, http.server, os, socketserver, threading, time
import cv2, numpy as np
from common import *
from analyze import IW, IH, DW, DH, sample, desc, gray, edges
LOOP = 1584; SLIP = .25      # SLIP: how much better a skip or a repeat must fit before we believe it

class Follower:
    """Follows the demo round. score[j]: how badly the last pictures fit if the console shows round frame j now."""
    def __init__(s, rom, phase=1):
        c0 = 0; full = reference(LOOP * 2, rom, phase=phase); s.ref = full[LOOP:]; PL = gray(PAL); s.ok = np.ones((DH, DW), bool); s.ok[:4] = 0; s.ok[-3:] = 0; s.ok[:, 60:] = 0      # the console draws nothing at the far right
        s.G = np.stack([s.d(PL[x]) for x in s.ref]); s.score = np.zeros(LOOP, np.float32); s.n = 0
    def d(s, luma): return desc(edges(luma.astype(np.float32), 1.5), s.ok)
    def step(s, pic, gap=1):
        for _ in range(gap): r = np.roll(s.score, 1); s.score = np.minimum(r, np.minimum(np.roll(s.score, 2), s.score) + SLIP)
        c = 1 - s.G @ s.d(gray(pic)); s.score = s.score * .99 + c; s.score -= s.score.min(); s.n += 1; j = int(s.score.argmin()); return j, float(c[j])

def source(a, geo):
    """Yields (time, 256x240 picture). Only the picture area is cut out by ffmpeg; the exact position is done here."""
    if a.file: t, w, h = probe(a.file); inp = ["-i", a.file]
    else: t = None; w, h = 1920, 1080; inp = ["-f", "avfoundation", "-thread_queue_size", "64", "-framerate", "60", "-video_size", f"{w}x{h}", "-pixel_format", "nv12", "-i", a.device]
    L, R = max(0, int(geo[0])) & ~1, min(w, int(np.ceil(geo[1]))); T, B = max(0, int(geo[2])) & ~1, min(h, int(np.ceil(geo[3]))); cw, ch = (R - L) & ~1, (B - T) & ~1; g = np.array([(geo[0] - L) * IW / cw, (geo[1] - L) * IW / cw, (geo[2] - T) * IH / ch, (geo[3] - T) * IH / ch])
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", *([] if a.file else ["-fflags", "nobuffer"]), *inp, "-vf", f"crop={cw}:{ch}:{L}:{T},scale={IW}:{IH}:flags=area", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=IW * IH * 3); i = 0; n = IW * IH * 3
    try:
        while len(b := p.stdout.read(n)) == n: yield (t[i] if t is not None else time.time()), sample(np.frombuffer(b, np.uint8).reshape(IH, IW, 3), g); i += 1
    finally: p.stdout.close(); p.terminate()

class View:
    def __init__(s, a, geo): s.a = a; s.geo = geo; s.f = Follower(a.rom); s.jpg = None; s.log = []; s.new = threading.Condition(); s.sizes = collections.deque(maxlen=120); s.busy = collections.deque(maxlen=120)
    def text(s, im, x, y, t, k=.62): cv2.putText(im, t, (x, y), cv2.FONT_HERSHEY_SIMPLEX, k, (0, 0, 0), 4, cv2.LINE_AA); cv2.putText(im, t, (x, y), cv2.FONT_HERSHEY_SIMPLEX, k, (255, 255, 255), 1, cv2.LINE_AA)
    def run(s, sink=None):
        last = None; prev = None; t0 = None; lost = held = skipped = 0; good = 0; hist = collections.deque(maxlen=1800); total = 0
        for i, (t, pic) in enumerate(source(s.a, s.geo)):
            w0 = time.perf_counter(); t0 = t if t0 is None else t0
            if t - t0 < s.a.skip: last = t; continue
            gap = max(1, round((t - last) * 60)) if s.a.file else 1; lost += gap - 1; s.sizes.append(t - last); last = t; j, bad = s.f.step(pic, gap); sure = bad < .5 and s.f.n > 60
            if sure and prev is not None:
                adv = (j - prev + LOOP // 2) % LOOP - LOOP // 2; adv, hist = (adv, hist) if abs(adv) < 12 else (1, hist.clear() or hist); total += adv; hist.append(total - NES_FPS * (t - t0)); off = hist[-1] - np.median(hist); held += adv == 0; skipped += max(0, adv - 1)
            else: off = 0.; hist.clear()
            prev = j if sure else None; r = PAL[s.f.ref[j]]; big = np.zeros((608, 1540, 3), np.uint8); big[64:576, :768] = cv2.resize(pic, (768, 512), interpolation=cv2.INTER_CUBIC); big[64:576, 772:] = cv2.resize(r, (768, 512), interpolation=cv2.INTER_NEAREST)
            s.text(big, 10, 26, "CONSOLE (capture card)", .8); s.text(big, 782, 26, "EMULATOR (same moment)", .8); s.text(big, 10, 54, f"picture {i}   {1 / max(1e-6, np.mean(s.sizes)):.2f} per second"); s.text(big, 782, 54, f"demo frame {j} of {LOOP}" if sure else "searching..."); s.busy.append(time.perf_counter() - w0)
            s.text(big, 10, 598, f"timing against a steady clock: {off:+.1f} frames    game frames skipped {skipped}  repeated {held}    fit {1 - bad:.2f}    work {np.mean(s.busy) * 1000:.1f} ms per picture")
            if sink: sink.write(big.tobytes())
            else:
                j_ = cv2.imencode(".jpg", big[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()
                with s.new: s.jpg = j_; s.new.notify_all()
            s.log.append((t - t0, j, off, bad))
            if s.a.seconds and t - t0 > s.a.seconds: break
        if s.a.file: np.save(os.path.splitext(s.a.file)[0] + "_follow.npy", np.array(s.log))
        print(f"pictures {i + 1}, skipped {skipped}, repeated {held}, lost by the card {lost}, work {np.mean(s.busy) * 1000:.1f} ms per picture")

def main():
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q.add_argument("--file"); q.add_argument("--save"); q.add_argument("--rom", default=ROOT + "/out/cart.nes"); q.add_argument("--device", default="USB3.0 UHD"); q.add_argument("--port", type=int, default=8765); q.add_argument("--skip", type=float, default=2); q.add_argument("--seconds", type=float, default=0); a = q.parse_args()
    geo = np.load(os.path.splitext(a.rom)[0] + "_tiles.npz")["geo"]; v = View(a, geo)
    if a.save: 
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1540x608", "-r", "60", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.save], stdin=subprocess.PIPE); v.run(p.stdin); p.stdin.close(); p.wait(); return
    class Page(http.server.BaseHTTPRequestHandler):
        def log_message(s, *x): pass
        def do_GET(s):
            if s.path != "/video": b = b"<!doctype html><title>Console and emulator</title><body style='margin:0;background:#111'><img src=/video style='width:100%'>"; s.send_response(200); s.send_header("Content-Type", "text/html"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b); return
            s.send_response(200); s.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f"); s.end_headers()
            try:
                while True:
                    with v.new: v.new.wait(5); b = v.jpg
                    if b: s.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(b) + b + b"\r\n")
            except (BrokenPipeError, ConnectionResetError): pass
    class Server(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True; allow_reuse_address = True
    srv = Server(("127.0.0.1", a.port), Page); threading.Thread(target=srv.serve_forever, daemon=True).start(); print(f"open http://localhost:{a.port}", flush=True); v.run()
if __name__ == "__main__": main()
