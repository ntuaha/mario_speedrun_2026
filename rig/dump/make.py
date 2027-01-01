"""SMB1_ROM=your.nes python rig/dump/make.py OUT.txt : the pad list that types the program in (same way in as music/make.py)."""
import os, sys; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + "/../../music"]
import program; sys.modules["player"] = program; import make as m
if __name__ == "__main__":
    out, code = m.make(); n = m.Nes()
    for a, b in out[2:] + [(0, 0)] * 30: n.frame(a, b)
    ok = n.ram[program.ORG:program.ORG + len(code)].tobytes() == code; print("program in memory:", "right" if ok else "WRONG"); open(sys.argv[1], "w").writelines(f"{a:02x} {b:02x}\n" for a, b in out + [(0, 0)] * 60); sys.exit(not ok)
