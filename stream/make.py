"""SMB1_ROM=your.nes python stream/make.py OUT.txt : the pad list (one line for every picture) that types the streaming program in, the same way in as music/make.py."""
import importlib.util, os, sys; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + "/../music"]
import program; sys.modules["player"] = program
q = importlib.util.spec_from_file_location("typing_in", H + "/../music/make.py"); m = importlib.util.module_from_spec(q); q.loader.exec_module(m)
if __name__ == "__main__":
    out, code = m.make(); n = m.Nes()
    for a, b in out[2:] + [(0, 0)] * 3: n.frame(a, b)
    ok = n.ram[program.ORG:program.ORG + len(code)].tobytes() == code; print("program in memory:", "right" if ok else "WRONG"); open(sys.argv[1], "w").writelines(f"{a:02x} {b:02x}\n" for a, b in out); sys.exit(not ok)
