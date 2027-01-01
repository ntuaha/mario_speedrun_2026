"""live.py PACKETS OUT.pads [OUT.pk] : the list for a console in which the streaming program is already running (something was played before). No need to switch it off: silence, black colours, both halves of the background emptied (7 s), then PACKETS. Start it with "run 0"."""
import json, sys
def packets():
    P = lambda a, t, fl=0x80: bytes([fl, 0xF0, 0, a >> 8, a & 255, *t]); o = [bytes([0xC0, 0xF0, 0, 1, 1, 255, 0, 0xB0, 0x70, 0])] + [P(a, [0x0F] * 5) for a in (0x3F00, 0x3F05, 0x3F0A, 0x3F0F, 0x3F14, 0x3F19, 0x3F1B, 0x3F00)]
    return o + [P(t + a, [0x24] * 5) for t in (0x2000, 0x2400) for a in range(0, 960, 5)] + [P(t + min(a, 59), [0] * 5) for t in (0x23C0, 0x27C0) for a in range(0, 64, 5)]
if __name__ == "__main__":
    b = bytes(2 * 60) + b"".join(packets()) + open(sys.argv[1], "rb").read() + bytes(20); n = len(b) // 2
    open(sys.argv[2], "wb").write(json.dumps({"console": "fc", "bits": 8, "entries": n, "ahead": 200, "source": "live"}).encode() + b"\n" + b"".join(bytes([b[2 * i], 0, b[2 * i + 1], 0]) for i in range(n))); print(n, "entries")
    if len(sys.argv) > 3: open(sys.argv[3], "wb").write(b)
