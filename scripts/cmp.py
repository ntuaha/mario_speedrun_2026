"""cmp.py 輸入檔 影格... : 影片 | 重播 | 差異 並排"""
import sys; from nes import *; from PIL import Image
v = np.load(H + "data/v60.npy", mmap_mode="r"); m = [tuple(int(x, 16) for x in l.split()) for l in open(sys.argv[1])]; want = [int(x) for x in sys.argv[2:-1]]; n = Nes(); rows = []
MES = np.array([int(x, 16) for x in "666666 002A88 1412A7 3B00A4 5C007E 6E0040 6C0600 561D00 333500 0B4800 005200 004F08 00404D 0 0 0 ADADAD 155FD9 4240FF 7527FE A01ACC B71E7B B53120 994E00 6B6D00 388700 0C9300 008F32 007C8D 0 0 0 FFFEFF 64B0FF 9290FF C676FF F36AFF FE6ECC FE8170 EA9E22 BCBE00 88D800 5CE430 45E082 48CDDE 4F4F4F 0 0 FFFEFF C0DFFF D3D2FF E8C8FF FBC2FF FEC4EA FECCC5 F7D8A5 E4E594 CFEF96 BDF4AB B3F3CC B5EBF2 B8B8B8 0 0".split()]); MES = np.stack([MES >> 16, MES >> 8 & 255, MES & 255], 1).astype(np.uint8)
for i in range(2, len(m)):
    n.frame(*m[i])
    k = round((i - 33) / 1.0016472)
    if k in want and int(33.5 + 1.0016472 * k) == i: r = MES[n.img()]; d = np.abs(r.astype(int) - v[k]).sum(2) > 150; rows.append(np.concatenate([v[k], r, np.repeat((d * 255).astype(np.uint8)[..., None], 3, 2)], 1)); print(k, i, d.sum(), "x", int(n.ram[0x6d]) * 256 + int(n.ram[0x86]))
Image.fromarray(np.concatenate(rows)).save(sys.argv[-1])
