"""pads.py READINGS OUT.pads [PACKETS] : the list for the Uno from what play.c wrote (every reading since power-on). It begins 41 readings before the first button, like the lists that already worked on the real console, and ends after the last packet."""
import json, sys
E = open(sys.argv[1], "rb").read(); E = [E[i:i + 2] for i in range(0, len(E), 2)]; a = next(i for i, x in enumerate(E) if any(x)) - 41; z = max(i for i, x in enumerate(E) if any(x)); z += 10; E = [bytes(2)] * max(0, -a) + E[max(0, a):z + 1]
open(sys.argv[2], "wb").write(json.dumps({"console": "fc", "bits": 8, "entries": len(E), "ahead": 200, "source": "stream"}).encode() + b"\n" + b"".join(bytes([x[0], 0, x[1], 0]) for x in E)); print(len(E), "entries")
