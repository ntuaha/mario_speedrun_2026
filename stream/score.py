"""score.py DIR : reads the LilyPond text of Vivaldi's "Summer", third movement (Presto), as typeset for Mutopia, into plain notes.
DIR holds summer3.ly (solo), summer3a.ly (violin 1), 3b (violin 2), 3c (viola), 3d (cello). Only the few LilyPond features used there are understood.
A voice is a list of (start, length, pitches): times in sixteenths, pitches as MIDI numbers, lowest first."""
import re, sys
from fractions import Fraction as Fr
STEP = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11); LET = "cdefgab"
TOK = re.compile(r"\\relative|\\context\s+\w+\s*=\s*\w+|\\\w+|<<|>>|[<>{}~|()\[\]]|[a-gRrs](?:(?:is|es|s)(?![a-z]))*[',]*[!?]?(?:\d+\.*)?(?:\*\d+)?|\d+\.*")
def read(path):
    t = re.sub(r"%.*", "", open(path).read()); t = t[t.index("{"):]; t = re.sub(r'[_^-]?"[^"]*"', " ", t); t = re.sub(r"\\key \w+ \\\w+|\\time \S+|\\clef \w+|\\mark|\\bar|[_^]\\fermata|\\(stemUp|stemDown|tieDown)", " ", t); T = TOK.findall(t); left = re.sub(r"\s", "", TOK.sub("", t)); assert not left, (path, left[:60])
    i = 0; V = [[], []]; now = Fr(0); dur = Fr(4)
    def length(s): m = re.match(r"(\d+)(\.*)", s); d = Fr(16, int(m[1])); return d * (2 - Fr(1, 2 ** len(m[2])))
    def pitch(s, ref):                                  # ref: (octave * 7 + letter) of the note before, or None
        m = re.match(r"([a-g])((?:is|es|s)*)([',]*)", s); l = LET.index(m[1]); up = m[3].count("'") - m[3].count(",")
        if ref is None: p = 4 * 7 + l - 7 + 7 * up       # plain c is MIDI 48
        else: p = ref - ref % 7 + l; p += 7 * ((ref - p + 3) // 7); p += 7 * up
        return p, 12 * (p // 7 + 1) + STEP[m[1]] + m[2].count("is") - (len(re.findall("es|s", m[2])) if "is" not in m[2] else 0)
    def block(ref, rel, v):                              # from behind "{" to "}"
        nonlocal i, now, dur; tie = False
        while True:
            k = T[i]; i += 1
            if k == "}": return
            if k in "|()[]": continue
            if k == "\\relative":
                r = None
                if T[i] != "{": r = pitch(T[i], None)[0]; i += 1
                i += 1; block(r, True, v); continue
            if k == "{": block(ref, rel, v); continue
            if k == "<<":
                t0 = now; ends = []; j = 0
                while T[i] != ">>": assert T[i].startswith("\\context") and T[i + 1] == "{", T[i:i + 3]; i += 2; now = t0; block(None, False, j); ends.append(now); j += 1
                i += 1; assert len(set(ends)) == 1, ends; continue
            if k == "~": tie = True; continue
            if k == "<":
                N = []
                while T[i] != ">": N.append(pitch(T[i], None)[1]); i += 1
                i += 1
                if re.match(r"\d", T[i]): dur = length(T[i]); i += 1
            else:
                d = re.search(r"(\d+\.*)(?:\*(\d+))?$", k)
                if d: dur = length(d[1])
                if k[0] in "Rrs": now += dur * int(d[2] if d and d[2] else 1); tie = False; continue
                p, n = pitch(k, ref if rel else None); N = [n]
                if rel: ref = p
            if tie and V[v] and V[v][-1][2] == N: a = V[v].pop(); V[v].append((a[0], a[1] + dur, N))
            else: V[v].append((now, dur, sorted(N)))
            tie = False; now += dur
    i = 1; block(None, False, 0); return V, now
NAMES = dict(solo="summer3", vn1="summer3a", vn2="summer3b", va="summer3c", vc="summer3d")
def parts(d):
    o = {}
    for n, f in NAMES.items():
        V, end = read(f"{d}/{f}.ly"); assert end == 130 * 12, (n, float(end) / 12)
        for v in V: assert all(x[0].denominator == x[1].denominator == 1 for x in v)
        o[n] = [[(int(a), int(b), c) for a, b, c in v] for v in V]
    return o
if __name__ == "__main__":
    nm = "C C# D Eb E F F# G Ab A Bb B".split()
    for n, V in parts(sys.argv[1]).items():
        p = [x for v in V for a in v for x in a[2]]; print(n, [len(v) for v in V], "range", min(p), max(p), "|", " ".join(nm[a[2][0] % 12] + str(a[2][0] // 12 - 1) for a in V[0] if 9 * 12 <= a[0] < 11 * 12))
