import ctypes as C, numpy as np, os
H = os.path.dirname(os.path.abspath(__file__)) + "/../"; L = C.CDLL(H + "emu/libnes.so"); ROM = os.environ.get("SMB1_ROM", H + "smb1.nes")   # 自備 ROM
L.L_ram.restype = C.c_void_p; assert L.L_load(ROM.encode()) == 0
class Nes:
    def __init__(s): s.b = C.create_string_buffer(L.L_size()); L.L_power(s.b); s.ram = np.ctypeslib.as_array(C.cast(L.L_ram(s.b), C.POINTER(C.c_uint8)), (2048,)); s.o = np.zeros((240, 256), np.uint8)
    def frame(s, a=0, b=0): L.L_frame(s.b, a, b)
    def ppu(s): p = s.ram.ctypes.data; return np.ctypeslib.as_array(C.cast(p + 0x800, C.POINTER(C.c_uint8)), (0x820,))   # nt[0x800] + pal[32]
    def snap(s, a, b, pc, x=-1):   # 從目前狀態試跑一幀 (不改變自己)，回傳執行到 pc 當下的 RAM
        t = C.create_string_buffer(s.b.raw, len(s.b)); o = np.zeros(0x800, np.uint8); assert L.L_snap(t, a, b, pc, x, o.ctypes.data_as(C.c_void_p)), hex(pc); return o
    def img(s): L.L_render(s.b, s.o.ctypes.data_as(C.c_void_p)); return s.o.copy()
def fm2(f):
    r = []
    for l in open(f):
        if l[0] == "|": r.append(sum(1 << i for i, c in enumerate(l.split("|")[2]) if c not in ". "))
    return r
