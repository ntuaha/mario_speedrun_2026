"""A small autorouter for two copper layers, used by draw_pcb.py. A grid, and the cheapest path (A*) for each connection, 45 degree corners allowed.
A path may cross other nets at a high price; what it crosses is taken up and laid again. KiCad's own rule check judges the result, not this file."""
import heapq, math
G = 0.254                                                          # grid, mm
def route(size, pads, nets, keep, width=0.3, gap=0.25, via=0.8, edge=0.5, wide={}):
    """size: board (x0, y0, x1, y1). pads: [(x, y, radius, net or None, half)], through both layers; half is the half side of square pads. nets: names in the order to lay. keep: forbidden rectangles.
    Returns {net: [((x, y), (x, y), layer, width)]}, {net: [(x, y)] vias}."""
    X0, Y0, X1, Y1 = size; W = int((X1 - X0) / G) + 1; H = int((Y1 - Y0) / G) + 1; N = W * H; at = lambda i: (X0 + (i % N % W) * G, Y0 + (i % N // W) * G)
    near = lambda x, y: round((y - Y0) / G) * W + round((x - X0) / G)
    def disc(x, y, r):                                             # grid points closer than r
        cx, cy, k = (x - X0) / G, (y - Y0) / G, r / G
        for j in range(max(0, math.ceil(cy - k)), min(H - 1, math.floor(cy + k)) + 1):
            s = math.sqrt(max(0, k * k - (j - cy) ** 2))
            for i in range(max(0, math.ceil(cx - s)), min(W - 1, math.floor(cx + s)) + 1):
                if (i - cx) ** 2 + (j - cy) ** 2 < k * k - 1e-6: yield j * W + i
    def closed(w, hole):                                           # where a track of width w (or a via) may never be, per net
        wall = bytearray(N); owner = {}
        for j in range(H):
            for i in range(W):
                x, y = X0 + i * G, Y0 + j * G
                if min(x - X0, y - Y0, X1 - x, Y1 - y) < edge + w / 2 or any(a - w / 2 < x < c + w / 2 and b - w / 2 < y < d + w / 2 for a, b, c, d in keep): wall[j * W + i] = 1
        for x, y, r, n, _ in pads:
            for p in disc(x, y, r + w / 2 + gap): owner.setdefault(p, set()).add(n)
        return wall, owner
    shut = {w: closed(w, 0) for w in {width, via, *wide.values()}}
    laid = {}; done = {}                                           # laid[net] = (segments, vias); use[layer][point] = nets whose copper keeps others away
    def halo(n, segs, vias, w):
        out = set()
        for a, b, l in segs:
            m = max(1, int(math.dist(a, b) / G)); d = {width, *wide.values()}
            for k in range(m + 1): out |= {(l, p) for p in disc(a[0] + (b[0] - a[0]) * k / m, a[1] + (b[1] - a[1]) * k / m, wide.get(n, width) / 2 + w / 2 + gap)}
        for v in vias: out |= {(l, p) for l in (0, 1) for p in disc(*v, via / 2 + w / 2 + gap)}
        return out
    block = {w: {} for w in shut}                                  # width -> (layer, point) -> nets
    def put(n, sign):
        for w in block:
            for q in halo(n, *laid[n], w):
                s = block[w].setdefault(q, set()); s.add(n) if sign else s.discard(n)
    hist = {}; of = {}
    for p in pads: of.setdefault(p[3], []).append(p)
    def lay(n):
        w = wide.get(n, width); wall, owner = shut[w]; vwall, vowner = shut[via]; tb, vb = block[w], block[via]; goals = of[n]; joined = [goals[0]]; rest = goals[1:]; segs, vias, points = [], [], set()
        free = lambda p: not wall[p] and not (owner.get(p, E0) - {n}); vfree = lambda p: not vwall[p] and not (vowner.get(p, E0) - {n})
        while rest:
            rest.sort(key=lambda g: min(math.dist(g[:2], j[:2]) for j in joined)); g = rest.pop(0); goal = near(*g[:2]); gx, gy = goal % W, goal // W; start = {}
            for j in joined: p = near(*j[:2]); start[p] = start[p + N] = j[:2]
            for q in points: start[q] = None
            best = {q: 0 for q in start}; back = {}; h = lambda q: max(abs(q % N % W - gx), abs(q % N // W - gy)) + .414 * min(abs(q % N % W - gx), abs(q % N // W - gy)); Q = [(h(q), q, 0) for q in start]; heapq.heapify(Q); end = None; seen = set()
            while Q:
                _, q, d0 = heapq.heappop(Q)
                if q in seen: continue
                seen.add(q); l, p = divmod(q, N)
                if p == goal: end = q; break
                c0 = best[q]; i, j = p % W, p // W
                for di, dj, c in STEP:
                    if not (0 <= i + di < W and 0 <= j + dj < H): continue
                    r = p + di + dj * W
                    if not free(r) and r != goal: continue
                    k = tb.get((l, r)); d = di * 3 + dj; c += c0 + (0 if d == d0 or d0 == 0 else .3) + (len(k - {n}) * (8 + hist.get((l, r), 0)) if k else 0) + (.15 if (l == 0) == (abs(dj) > abs(di)) else 0); t = r + l * N
                    if c < best.get(t, 1e9): best[t] = c; back[t] = q; heapq.heappush(Q, (c + h(t), t, d))
                if vfree(p):
                    k = vb.get((l, p), E0) | vb.get((1 - l, p), E0); c = c0 + 10 + len(k - {n}) * 25; t = p + (1 - l) * N
                    if c < best.get(t, 1e9): best[t] = c; back[t] = q; heapq.heappush(Q, (c + h(t), t, 0))
            if end is None: raise SystemExit(f"no way for {n} to {g}")
            path = [end]
            while path[-1] in back: path.append(back[path[-1]])
            path.reverse(); points.update(path); pts = [(at(q), q // N) for q in path]; first = start.get(path[0])
            if first: pts[0] = (first, pts[0][1])
            pts[-1] = (g[:2], pts[-1][1]); a = pts[0]
            for k in range(1, len(pts)):
                b = pts[k]
                if b[1] != a[1]: vias.append(b[0]); a = b; continue
                c = pts[k + 1] if k + 1 < len(pts) else None
                if c and c[1] == b[1] and abs((b[0][0] - a[0][0]) * (c[0][1] - b[0][1]) - (b[0][1] - a[0][1]) * (c[0][0] - b[0][0])) < 1e-6 and (b[0][0] - a[0][0]) * (c[0][0] - b[0][0]) + (b[0][1] - a[0][1]) * (c[0][1] - b[0][1]) > 0: continue
                segs.append((a[0], b[0], a[1])); a = b
            joined.append(g)
        return segs, vias
    todo = list(nets); rounds = 0
    while todo:
        n = todo.pop(0); rounds += 1
        if rounds > 40 * len(nets): raise SystemExit("the router does not settle")
        laid[n] = lay(n); w = wide.get(n, width); hit = set()
        # who is in the way now? take it up and lay it again
        own = {(l, p) for a, b, l in laid[n][0] for k in range(int(math.dist(a, b) / G) + 2) for p in [near(a[0] + (b[0] - a[0]) * min(1, k * G / max(G, math.dist(a, b))), a[1] + (b[1] - a[1]) * min(1, k * G / max(G, math.dist(a, b))))]}
        for q in own:
            for m in block[w].get(q, E0) - {n}: hit.add(m); hist[q] = hist.get(q, 0) + 4
        for v in laid[n][1]:
            for l in (0, 1): hit |= block[via].get((l, near(*v)), E0) - {n}
        for m in sorted(hit): put(m, False); del laid[m]; todo.append(m)
        put(n, True)
    return {n: [(a, b, l, wide.get(n, width)) for a, b, l in s] for n, (s, _) in laid.items()}, {n: v for n, (_, v) in laid.items()}, rounds
E0 = frozenset(); STEP = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
