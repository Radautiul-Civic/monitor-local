"""Ilustrațiile județelor (site/assets/img/judete/<slug>.svg), desenate în SVG în stilul celor de la orașe (tools/ilustratii_orase.py):
cer, relief, case și reperele județului, stilizate. Rulare: python tools/ilustratii_judete.py [dosar]"""
import os
import random
import sys

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAD, "site", "assets", "img", "judete")
with open(os.path.join(RAD, "tools", "ilustratii_orase.py"), encoding="utf-8") as f:   # uneltele de desen comune: partea de sus a fișierului
    exec(f.read().split("random.seed(7)")[0].replace("os.makedirs(OUT, exist_ok=True)", "").replace("OUT = sys.argv", "_ = sys.argv"))   # noqa: S102
os.makedirs(OUT, exist_ok=True)
APA, APA2, AUR, PIATRA, PIATRA2, ORN = "#9cc6e6", "#7fb2da", "#c9a24a", "#e6dcc6", "#d3c6aa", "#fbf7ec"
R = random.Random(11)


def r(x, y, w, h, c, rx=0, **k):
    return f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" fill="{c}"' + (f' rx="{rx}"' if rx else "") + "".join(f' {a}="{v}"' for a, v in k.items()) + "/>"


def p(d, c, **k):
    return f'<path d="{d}" fill="{c}"' + "".join(f' {a.replace("_", "-")}="{v}"' for a, v in k.items()) + "/>"


def linie(d, c=DARK, w=2, **k):
    return p(d, "none", stroke=c, stroke_width=w, stroke_linecap="round", **k)


def munti(pts, c, zapada=0):
    s = p(f"M0 {H} L0 {pts[0][1]} " + " ".join(f"L{x} {y}" for x, y in pts) + f" L{W} {pts[-1][1]} L{W} {H} Z", c)
    for (x0, y0), (x, y), (x1, y1) in zip(pts, pts[1:], pts[2:]):
        if zapada and y < y0 and y < y1:
            a, b = min(1, zapada / max(1, y0 - y)), min(1, zapada / max(1, y1 - y))
            s += p(f"M{x} {y} L{x + (x0 - x) * a:.0f} {y + (y0 - y) * a:.0f} L{x - 5} {y + zapada * .7:.0f} L{x + 5} {y + zapada * 1.05:.0f} L{x + (x1 - x) * b:.0f} {y + (y1 - y) * b:.0f} Z", "#fff", opacity=".85")
    return s


def brazi(y, n=26, x0=0, x1=W, h=(34, 54)):
    return "".join(brad(x0 + (x1 - x0) * (i + .5) / n + R.randint(-10, 10), y + R.randint(-6, 8), R.randint(*h), R.choice(("#2f6b4f", "#3a7a5a", "#285e45"))) for i in range(n))


def copaci(y, L, c="#4f9170"):
    return "".join(copac(x, y, R.randint(13, 18), c) for x in L)


def case(y, L, **k):
    return "".join(casa(x, y, R.randint(42, 52), 28, roof=R.choice((ROOF, "#a94f35", ROOF2)), **k) for x in L)


def ferestre(x, y, w, n, h=14, lat=7, c=WIN, arc=False):
    s = ""
    for i in range(n):
        fx = x + (i + .5) * w / n - lat / 2
        s += p(f"M{fx:.1f} {y + h} L{fx:.1f} {y + lat / 2} Q{fx + lat / 2:.1f} {y - lat / 3:.1f} {fx + lat:.1f} {y + lat / 2} L{fx + lat:.1f} {y + h} Z", c) if arc else f'<rect x="{fx:.1f}" y="{y}" width="{lat}" height="{h}" rx="1" fill="{c}"/>'
    return s


def usa(x, y, w=16, h=26, c="#6b4a36"):
    return p(f"M{x - w / 2} {y} L{x - w / 2} {y - h + w / 2} Q{x} {y - h - 2} {x + w / 2} {y - h + w / 2} L{x + w / 2} {y} Z", c)


def cruce(x, y, s=1):
    return linie(f"M{x} {y} L{x} {y - 13 * s:.0f} M{x - 5 * s:.0f} {y - 8 * s:.0f} L{x + 5 * s:.0f} {y - 8 * s:.0f}", AUR, 2.4)


def turn(x, y, w, h, c=WALL, acop=ROOF, ha=34, ceas=False, bal=False, fer=2, cr=False):
    """Turn cu acoperiș ascuțit; x e mijlocul."""
    s = r(x - w / 2, y - h, w, h, c)
    s += p(f"M{x - w / 2 - 5} {y - h + 1} L{x} {y - h - ha} L{x + w / 2 + 5} {y - h + 1} Z", acop)
    for i in range(fer):
        s += p(f"M{x - 4} {y - h + 58 + i * 30} L{x - 4} {y - h + 46 + i * 30} Q{x} {y - h + 40 + i * 30} {x + 4} {y - h + 46 + i * 30} L{x + 4} {y - h + 58 + i * 30} Z", WIN) if y - h + 62 + i * 30 < y else ""
    if ceas:
        s += f'<circle cx="{x}" cy="{y - h + 20}" r="{min(11, w * .3):.0f}" fill="{ORN}" stroke="{AUR}" stroke-width="2"/>' + linie(f"M{x} {y - h + 20} L{x} {y - h + 14} M{x} {y - h + 20} L{x + 5} {y - h + 22}", DARK, 1.6)
    if bal:
        s += r(x - w / 2 - 6, y - h + 34, w + 12, 5, ORN)
    return s + (cruce(x, y - h - ha + 1) if cr else "")


def cetate(x, y, w, h=44, c=PIATRA, turnuri=(), dinti=True):
    s = r(x, y - h, w, h, c)
    if dinti:
        s += "".join(r(x + i * 20, y - h - 8, 11, 9, c) for i in range(int(w // 20) + 1) if i * 20 + 11 <= w)
    for tx, tw, th in turnuri:
        s += r(tx, y - th, tw, th, PIATRA2) + "".join(r(tx + i * 11, y - th - 7, 7, 8, PIATRA2) for i in range(int(tw // 11) + 1) if i * 11 + 7 <= tw) + r(tx + tw / 2 - 4, y - th + 14, 8, 13, DARK, 4, opacity=".5")
    return s


def turla(x, y, w=22, h=30, c=WALL, acop=ROOF2, bulb=False):
    s = r(x - w / 2, y - h, w, h, c) + ferestre(x - w / 2, y - h + 8, w, 2, 14, 4, arc=True)
    s += p(f"M{x - w / 2 - 4} {y - h + 1} Q{x - w / 2 - 6} {y - h - 14} {x} {y - h - 26} Q{x + w / 2 + 6} {y - h - 14} {x + w / 2 + 4} {y - h + 1} Z", acop) if bulb else p(f"M{x - w / 2 - 4} {y - h + 1} L{x} {y - h - 24} L{x + w / 2 + 4} {y - h + 1} Z", acop)
    return s + cruce(x, y - h - (25 if bulb else 23))


def manastire(x, y, w=170, h=52, turle=(.35, .7), c=WALL, acop=ROOF2, bulb=False, streasina=True, brau=None):
    s = r(x, y - h, w, h, c) + p(f"M{x + w} {y - h} Q{x + w + 26} {y - h + 4} {x + w + 26} {y - h / 2:.0f} L{x + w + 26} {y} L{x + w} {y} Z", WALL2 if c == WALL else c)
    if brau:
        s += r(x, y - h + 6, w + 14, h - 26, brau, opacity=".8")
    a = 14 if streasina else 4
    for t in turle:
        s += turla(x + w * t, y - h - 18, 24, 34, c if c != WALL2 else WALL, acop, bulb)
    s += p(f"M{x - a} {y - h + 2} L{x + 16} {y - h - 24} L{x + w + 4} {y - h - 24} L{x + w + 26 + a} {y - h + 4} Z", acop)
    s += ferestre(x + 34, y - h + 14, w - 34, 4, 20, 7, arc=True) + usa(x + 17, y, 15, 28)
    return s


def gotica(x, y, w=150, h=70, ht=120, c="#efe6d2", acop="#8c4a35"):
    s = r(x, y - h, w, h, c) + p(f"M{x - 5} {y - h + 1} L{x + 18} {y - h - 44} L{x + w - 10} {y - h - 44} L{x + w + 8} {y - h + 1} Z", acop)
    for i in range(6):
        s += r(x + 12 + i * (w - 10) / 6, y - h + 4, 4, h - 4, PIATRA2)
    s += ferestre(x + 8, y - h + 14, w - 8, 6, 34, 7, arc=True)
    return s + turn(x - 8, y, 40, ht, c, acop, 46, ceas=True, cr=True, fer=2) + usa(x - 8, y, 18, 30)


def palat(x, y, w, h=70, et=2, c="#f0e2c4", acop="#6f7f8c", cupola=0, fronton=True, turn_c=0, n=11, aripi=True):
    s = r(x, y - h, w, h, c) + p(f"M{x - 5} {y - h + 1} L{x + 12} {y - h - 18} L{x + w - 12} {y - h - 18} L{x + w + 5} {y - h + 1} Z", acop)
    for e in range(et):
        s += ferestre(x + 4, y - h + 12 + e * (h - 14) / et, w - 8, n, (h - 14) / et - 12, 7, arc=e == 0)
    s += r(x, y - h - 1, w, 4, ORN) + r(x, y - h / 2 - 2, w, 2.5, ORN)
    m = x + w / 2
    if aripi:
        for ax in (x - 6, x + w - 34):
            s += r(ax, y - h - 8, 40, h + 8, c) + p(f"M{ax - 4} {y - h - 7} L{ax + 20} {y - h - 32} L{ax + 44} {y - h - 7} Z", acop) + ferestre(ax + 3, y - h + 6, 34, 2, 20, 8, arc=True) + ferestre(ax + 3, y - 28, 34, 2, 16, 8)
    if fronton:
        s += r(m - 34, y - h - 10, 68, h + 10, ORN) + p(f"M{m - 40} {y - h - 9} L{m} {y - h - 32} L{m + 40} {y - h - 9} Z", c) + ferestre(m - 32, y - h + 6, 64, 3, 24, 8, arc=True) + usa(m, y, 20, 30)
    if cupola:
        s += r(m - cupola * .8, y - h - 40, cupola * 1.6, 14, ORN) + p(f"M{m - cupola} {y - h - 38} Q{m - cupola} {y - h - 38 - cupola * 1.2:.0f} {m} {y - h - 42 - cupola * 1.25:.0f} Q{m + cupola} {y - h - 38 - cupola * 1.2:.0f} {m + cupola} {y - h - 38} Z", acop) + linie(f"M{m} {y - h - 42 - cupola * 1.25:.0f} v-14", AUR, 2.5)
    if turn_c:
        s += turn(m, y - h, 42, turn_c, c, acop, 44, ceas=True, bal=True, fer=0)
        s += "".join(turn(m + d, y - h - turn_c + 30, 9, 26, c, acop, 16, fer=0) for d in (-24, 24))
    return s


def apa(y, c=APA, valuri=8, y1=H):
    s = r(0, y, W, y1 - y, c)
    for i in range(valuri):
        s += r(R.randint(20, 1080), y + 8 + (i * 17) % max(10, y1 - y - 12), R.randint(70, 180), 2.6, "#fff", 1.3, opacity=".65")
    return s


def rau(y0, y1, c=APA, g=20):
    return p(f"M0 {y0} Q300 {y0 - 26} 600 {(y0 + y1) / 2:.0f} Q900 {y1 + 18} 1200 {y1} L1200 {y1 + g} Q900 {y1 + 18 + g} 600 {(y0 + y1) / 2 + g:.0f} Q300 {y0 - 26 + g} 0 {y0 + g} Z", c)


def vapor(x, y, s=1, c="#c0583a"):
    return (f'<g transform="translate({x} {y}) scale({s})">' + p("M0 0 L150 0 L134 24 L14 24 Z", "#3b4a5c") + r(0, -3, 150, 5, c) + r(34, -28, 74, 26, ORN) + r(48, -46, 46, 19, ORN) + ferestre(36, -21, 70, 6, 9, 7) + ferestre(50, -40, 42, 3, 8, 8) + r(66, -66, 13, 21, c) + r(66, -60, 13, 5, "#fff") + linie("M20 0 L20 -40 L34 -28", DARK, 1.6) + "</g>")


def barca(x, y, s=1):
    return f'<g transform="translate({x} {y}) scale({s})">' + p("M0 0 Q40 14 84 -4 Q72 18 40 18 Q12 18 0 0 Z", "#4a3a30") + linie("M46 6 L78 -26", "#7a5a44", 2.4) + f'<circle cx="38" cy="-20" r="5" fill="#e8bd98"/>' + p("M30 4 L32 -14 L44 -14 L47 4 Z", "#c0583a") + p("M30 -22 L46 -22 L42 -27 L34 -27 Z", "#c9a24a") + "</g>"


def far(x, y, h=92):
    s = p(f"M{x - 13} {y} L{x - 8} {y - h} L{x + 8} {y - h} L{x + 13} {y} Z", ORN)
    for i in range(3):
        a = y - h + 14 + i * h / 3
        s += p(f"M{x - 9 - i * 1.7:.0f} {a:.0f} L{x + 9 + i * 1.7:.0f} {a:.0f} L{x + 10 + i * 1.7:.0f} {a + 13:.0f} L{x - 10 - i * 1.7:.0f} {a + 13:.0f} Z", ROOF)
    return s + r(x - 11, y - h - 4, 22, 5, DARK) + r(x - 7, y - h - 18, 14, 14, SUN) + p(f"M{x - 10} {y - h - 17} L{x} {y - h - 30} L{x + 10} {y - h - 17} Z", ROOF)


def stuf(L, y=H, h=54):
    s = ""
    for x in L:
        k = h + R.randint(-14, 12)
        s += linie(f"M{x} {y} Q{x - 4} {y - k * .6:.0f} {x + 3} {y - k}", "#4f9170", 3) + f'<ellipse cx="{x + 3}" cy="{y - k}" rx="3" ry="9" fill="{ROOF2}"/>' + linie(f"M{x} {y} Q{x + 8} {y - k * .5:.0f} {x + 16} {y - k * .7:.0f}", "#5a9e7a", 2.4)
    return s


def pelican(x, y, s=1):
    return f'<g transform="translate({x} {y}) scale({s})">' + p("M0 0 Q4 -18 30 -16 Q48 -14 52 -2 Q40 8 18 7 Q4 7 0 0 Z", "#fff") + p("M8 -6 Q-2 -22 6 -32 Q12 -38 16 -31 Q10 -22 18 -12 Z", "#fff") + p("M8 -33 L-22 -24 Q-6 -20 6 -26 Z", "#f0b24a") + '<circle cx="9" cy="-32" r="1.6" fill="#3b4148"/>' + p("M30 -12 L56 -6 L40 -1 Z", "#d9dee3") + "</g>"


def floarea(y, x0=0, x1=W, pas=34, s=1):
    out = ""
    for i in range(int((x1 - x0) / pas)):
        x, yy = x0 + i * pas + R.randint(-6, 6), y + R.randint(-6, 6)
        out += linie(f"M{x} {yy} L{x} {yy + 40 * s:.0f}", "#4f9170", 3) + p(f"M{x} {yy + 24 * s:.0f} q{12 * s:.0f} -10 {18 * s:.0f} 0 q-8 7 -18 0 Z", "#5a9e7a") + f'<circle cx="{x}" cy="{yy}" r="{12 * s:.0f}" fill="#f2c230"/><circle cx="{x}" cy="{yy}" r="{12.5 * s:.0f}" fill="none" stroke="#e0a91f" stroke-width="4" stroke-dasharray="4 3"/><circle cx="{x}" cy="{yy}" r="{5.5 * s:.0f}" fill="#7a4e3a"/>'
    return out


def lan(y, c="#ecd28a", c2="#dcbc66"):
    s = r(0, y, W, H - y, c)
    for i in range(1, 6):
        s += p(f"M0 {y + i * (H - y) / 6:.0f} Q600 {y + i * (H - y) / 6 - 9:.0f} 1200 {y + i * (H - y) / 6:.0f} L1200 {y + i * (H - y) / 6 + 3:.0f} Q600 {y + i * (H - y) / 6 - 6:.0f} 0 {y + i * (H - y) / 6 + 3:.0f} Z", c2)
    return s


def vie(x0, x1, y, randuri=4, c="#5a9e7a"):
    s = ""
    for k in range(randuri):
        yy = y + k * 17
        for x in range(x0 + (k % 2) * 12, x1, 26):
            s += r(x - 1, yy - 4, 2.5, 13, ROOF2) + f'<ellipse cx="{x}" cy="{yy - 6}" rx="{11 + k}" ry="{6 + k * .6:.1f}" fill="{c if (x // 26) % 2 else "#4f9170"}"/>' + (f'<circle cx="{x + 4}" cy="{yy - 1}" r="2.6" fill="#6b4a8a"/><circle cx="{x + 1}" cy="{yy + 2}" r="2.6" fill="#6b4a8a"/>' if (x + k) % 3 == 0 else "")
    return s


def eoliana(x, y, h=110):
    s = p(f"M{x - 3} {y} L{x - 1.5} {y - h} L{x + 1.5} {y - h} L{x + 3} {y} Z", "#f4f6f8")
    return s + "".join(f'<path d="M0 0 L4 -10 L0 -{h * .42:.0f} L-3 -10 Z" fill="#fff" transform="translate({x} {y - h}) rotate({a})"/>' for a in (15, 135, 255)) + f'<circle cx="{x}" cy="{y - h}" r="4" fill="#cfd5db"/>'


def pod_metal(x, y, n=4, w=130, h=46):
    s = r(x - 20, y, n * w + 40, 6, "#6f7f8c")
    for i in range(n):
        a = x + i * w
        s += p(f"M{a} {y} Q{a + w / 2} {y - h * 1.9:.0f} {a + w} {y} L{a + w - 6} {y} Q{a + w / 2} {y - h * 1.6:.0f} {a + 6} {y} Z", "#6f7f8c")
        s += linie("".join(f"M{a + w * t:.0f} {y} L{a + w * t:.0f} {y - h * 3.4 * t * (1 - t) + 2:.0f} " for t in (.2, .35, .5, .65, .8)), "#6f7f8c", 2)
        s += r(a - 7, y + 5, 14, 60, PIATRA2)
    return s + r(x + n * w - 7, y + 5, 14, 60, PIATRA2)


def pod_arc(x, y, n=3, w=80, h=30, c=PIATRA):
    s = r(x, y - h - 8, n * w, h + 8, c)
    for i in range(n):
        s += p(f"M{x + i * w + 10} {y} L{x + i * w + 10} {y - h * .4:.0f} Q{x + i * w + w / 2} {y - h * 1.15:.0f} {x + (i + 1) * w - 10} {y - h * .4:.0f} L{x + (i + 1) * w - 10} {y} Z", APA)
    return s + r(x - 6, y - h - 12, n * w + 12, 5, PIATRA2)


def biserica_lemn(x, y, s=1):
    L1, L2 = "#a8734f", "#5e3b2c"
    return (f'<g transform="translate({x} {y}) scale({s})">' + r(0, -34, 104, 34, L1) + "".join(r(0, -34 + i * 7, 104, 1.4, "#8d5d3e") for i in range(1, 5)) + p("M-14 -32 L10 -74 L94 -74 L118 -32 Z", L2) + p("M-6 -30 L4 -44 L100 -44 L110 -30 Z", "#6e4735")
            + r(12, -108, 26, 38, L1) + r(7, -112, 36, 7, L2) + p("M6 -111 L20 -134 L25 -206 L30 -134 L44 -111 Z", L2) + "".join(p(f"M{a} -111 L{a + 3} -132 L{a + 6} -111 Z", L2) for a in (4, 40)) + cruce(25, -204) + ferestre(14, -102, 22, 3, 14, 4) + ferestre(40, -26, 60, 3, 11, 8, "#e9d9b0") + usa(16, 0, 14, 24, L2) + "</g>")


def poarta_lemn(x, y, s=1):
    return f'<g transform="translate({x} {y}) scale({s})">' + "".join(r(a, -44, 7, 44, "#8d5d3e") for a in (0, 26, 72)) + r(-4, -50, 88, 8, "#a8734f") + p("M-12 -48 L-2 -64 L82 -64 L92 -48 Z", "#5e3b2c") + p("M33 -42 Q52 -58 72 -42 Z", "#a8734f") + '<circle cx="13" cy="-28" r="5" fill="none" stroke="#5e3b2c" stroke-width="2"/>' + "</g>"


def capite(L, y):
    return "".join(p(f"M{x - 15} {y} Q{x - 15} {y - 26} {x} {y - 38} Q{x + 15} {y - 26} {x + 15} {y} Z", "#dcbc66") + linie(f"M{x} {y - 36} L{x} {y - 46}", ROOF2, 2) for x in L)


def cula(x, y, s=1):
    return f'<g transform="translate({x} {y}) scale({s})">' + r(0, -96, 104, 96, WALL) + p("M-12 -94 L22 -128 L82 -128 L116 -94 Z", ROOF2) + r(10, -88, 84, 30, "#d9c9a6") + "".join(r(12 + i * 20, -88, 5, 30, ORN) for i in range(5)) + "".join(p(f"M{17 + i * 20} -88 L{32 + i * 20} -88 Q{24.5 + i * 20} -74 {17 + i * 20} -88 Z", ORN) for i in range(4)) + r(0, -58, 104, 4, "#d3c6aa") + ferestre(8, -46, 88, 3, 10, 6, DARK) + usa(30, 0, 18, 30) + "</g>"


def castel(x, y):
    """Castelul Corvinilor: ziduri, turnuri ascuțite, podul lung."""
    s = r(x, y - 78, 230, 78, "#dccfb4") + p(f"M{x - 4} {y - 77} L{x + 14} {y - 112} L{x + 216} {y - 112} L{x + 234} {y - 77} Z", "#9a4f3a")
    for a, w, h, k in ((x - 6, 34, 128, 58), (x + 62, 26, 146, 50), (x + 118, 30, 118, 46), (x + 176, 26, 150, 54), (x + 236, 40, 112, 60)):
        s += turn(a, y, w, h, PIATRA, "#9a4f3a", k, fer=2)
    s += ferestre(x + 20, y - 66, 190, 7, 26, 9, arc=True) + r(x + 14, y - 34, 200, 3, PIATRA2)
    for i in range(4):
        s += r(x + 268 + i * 44, y - 34, 10, 64, PIATRA2)
    return s + r(x + 252, y - 42, 190, 9, "#8d5d3e") + linie(f"M{x + 252} {y - 54} L{x + 440} {y - 54}", "#8d5d3e", 2)


def lebada(x, y):
    return p(f"M{x} {y} Q{x + 6} {y - 14} {x + 26} {y - 10} L{x + 34} {y - 14} Q{x + 32} {y + 5} {x + 12} {y + 5} Q{x} {y + 6} {x} {y} Z", "#fff") + linie(f"M{x + 4} {y - 3} Q{x - 6} {y - 14} {x + 1} {y - 22}", "#fff", 4)


def sonda(x, y, h=72):
    return linie(f"M{x - 16} {y} L{x} {y - h} L{x + 16} {y} M{x - 12} {y - h * .25:.0f} L{x + 12} {y - h * .25:.0f} M{x - 8} {y - h * .5:.0f} L{x + 8} {y - h * .5:.0f} M{x - 12} {y - h * .25:.0f} L{x + 8} {y - h * .5:.0f} M{x + 12} {y - h * .25:.0f} L{x - 8} {y - h * .5:.0f}", "#5d666e", 3)


def tren(x, y):
    s = r(x, y - 26, 58, 20, "#2f4858", 4) + r(x + 44, y - 38, 24, 32, "#c0583a", 2) + r(x + 49, y - 33, 13, 11, "#dcebf8") + r(x + 8, y - 40, 8, 15, "#2f4858") + f'<g fill="#fff" opacity=".85"><circle cx="{x + 4}" cy="{y - 50}" r="8"/><circle cx="{x + 18}" cy="{y - 60}" r="11"/><circle cx="{x + 38}" cy="{y - 66}" r="9"/></g>'
    for i in range(3):
        s += r(x + 74 + i * 58, y - 32, 52, 26, ("#c0583a", "#f2d27a", "#4f7f6d")[i], 3) + ferestre(x + 76 + i * 58, y - 26, 48, 4, 10, 8, "#dcebf8")
    return s + "".join(f'<circle cx="{x + a}" cy="{y - 4}" r="5" fill="{DARK}"/>' for a in (10, 26, 42, 58, 82, 116, 140, 174, 198, 232))


def viaduct(y, x0, x1, pas=64, h=70):
    s = r(x0, y, x1 - x0, 10, PIATRA)
    for x in range(x0, x1, pas):
        s += r(x, y, 12, h, PIATRA) + p(f"M{x + 12} {y + 8} L{x + pas} {y + 8} L{x + pas} {y + 34} Q{x + 12 + (pas - 12) / 2} {y - 2} {x + 12} {y + 34} Z", PIATRA)
    return s


def tramvai(x, y):
    return r(x, y - 34, 130, 28, "#c0392f", 7) + r(x, y - 20, 130, 4, ORN) + ferestre(x + 4, y - 31, 122, 7, 11, 13, "#dcebf8") + linie(f"M{x + 60} {y - 34} L{x + 70} {y - 48} L{x + 84} {y - 48}", DARK, 2) + "".join(f'<circle cx="{x + a}" cy="{y - 4}" r="5" fill="{DARK}"/>' for a in (22, 36, 94, 108))


def cer(x=1040, y=70, *nori):
    return soare(x, y, 30) + "".join(nor(*n) for n in (nori or ((180, 60, .9), (600, 44, .8))))


O = {}


def pune(slug, b, titlu):
    O[slug] = svg(b, titlu + ", ilustrație")


b = cer(1070, 60, (200, 50), (720, 40, .8)) + munti([(0, 180), (160, 120), (300, 170), (470, 110), (650, 175), (840, 118), (1000, 168), (1200, 126)], "#b9d6c6") + val(224, 9, 7, G2, 1)
b += gotica(620, 262, 190, 74, 138, "#efe6d2", "#6f7f8c") + cetate(300, 262, 260, 40, "#d9a184") + r(392, 192, 76, 70, ORN) + p("M386 194 L430 168 L474 194 Z", ORN) + usa(430, 262, 34, 50, "#8d7a5c") + ferestre(394, 200, 72, 3, 12, 8) + case(262, (60, 124, 190, 900, 966, 1040)) + copaci(260, (30, 270, 580, 860, 1120, 1170)) + sol(262, "#8cc39f")
pune("alba", b, "Județul Alba: poarta cetății Alba Carolina, catedrala și Munții Apuseni")
b = cer(160, 64, (420, 46, .9), (980, 50)) + val(200, 18, 4, G1, 2.6, 14) + p("M860 230 Q950 160 1010 162 Q1080 164 1180 232 Z", "#bfdccb") + cetate(944, 170, 130, 24, PIATRA2, ((944, 24, 42), (1050, 26, 54))) + val(236, 8, 7, G2, 2)
b += palat(420, 264, 320, 78, 2, "#f3e3c0", "#7f8c97", turn_c=78, n=13) + case(264, (70, 140, 210, 860, 1100)) + copaci(262, (40, 280, 350, 800, 830, 1000, 1060)) + sol(264, "#8cc39f") + rau(278, 284, APA, 14)
pune("arad", b, "Județul Arad: palatul primăriei cu turn, Mureșul și cetatea de pe deal")
b = cer(1080, 56, (240, 60), (760, 36, .7)) + munti([(0, 150), (130, 86), (260, 140), (400, 60), (540, 128), (700, 54), (860, 130), (1010, 72), (1200, 134)], "#b7cfe0", 26) + munti([(0, 206), (220, 172), (460, 204), (700, 168), (960, 202), (1200, 176)], "#8fbfa6") + brazi(232, 28)
x, y = 470, 264
b += r(x, y - 66, 210, 66, ORN) + r(x, y - 44, 210, 5, AUR) + ferestre(x + 40, y - 38, 160, 6, 26, 8, arc=True) + ferestre(x + 6, y - 60, 198, 14, 10, 7, "#d3c6aa", arc=True) + p(f"M{x - 5} {y - 65} L{x + 10} {y - 80} L{x + 200} {y - 80} L{x + 215} {y - 65} Z", "#7d8a94")
for a, k in ((36, 50), (76, 50), (106, 80), (158, 62)):
    b += turla(x + a, y - 74, 24 if k < 60 else 30, k - 12, ORN, "#c9a24a", True)
b += usa(x + 18, y, 18, 32) + copaci(262, (420, 440, 720, 750), "#3f8462") + case(264, (120, 190, 880, 950)) + sol(264, "#8cc39f")
pune("arges", b, "Județul Argeș: mănăstirea Curtea de Argeș și Munții Făgăraș")
b = cer(1050, 66) + munti([(0, 176), (180, 130), (340, 178), (520, 120), (700, 172), (900, 124), (1200, 170)], "#a9cdb8") + brazi(214, 30) + r(0, 216, W, 90, G3)
b += manastire(470, 262, 160, 50, (.3, .66), "#e9cbb0", ROOF2) + turn(420, 262, 34, 86, PIATRA, ROOF2, 34, cr=True) + case(262, (90, 160, 230, 760, 830, 900, 1060)) + brazi(262, 6, 960, 1200) + brazi(262, 3, 0, 80) + rau(282, 276, APA, 16)
pune("bacau", b, "Județul Bacău: biserica Precista, dealurile și valea Bistriței")
b = cer(170, 60, (460, 46, .8), (1000, 56)) + val(196, 16, 5, G1, 1, 12) + val(232, 8, 8, G2, .4) + cetate(60, 262, 220, 46, "#d9a184", ((60, 34, 66), (246, 34, 66)))
for i, (a, c, w) in enumerate(((330, "#f0c9b8", 92), (424, "#cfe0c3", 80), (506, "#f2d27a", 100), (608, "#cddff0", 92), (702, "#f0dcc0", 96))):
    h = 96 + (i % 2) * 12
    b += r(a, 264 - h, w, h, c) + p(f"M{a} {265 - h} Q{a + w * .2:.0f} {258 - h} {a + w * .28:.0f} {246 - h} Q{a + w / 2:.0f} {222 - h} {a + w * .72:.0f} {246 - h} Q{a + w * .8:.0f} {258 - h} {a + w} {265 - h} Z", ORN if i % 2 else c) + "".join(ferestre(a + 4, 264 - h + 10 + e * 30, w - 8, 3 + i % 2, 18, 9, arc=e == 0) for e in range(3)) + r(a, 262 - h, w, 3, ORN)
b += turn(850, 264, 44, 122, "#f3e3c0", "#6f7f8c", 40, ceas=True, bal=True) + case(264, (920, 990, 1090)) + copaci(262, (300, 900, 1060, 1160)) + sol(264, "#8cc39f") + rau(276, 284, APA, 14)
pune("bihor", b, "Județul Bihor: palatele din Oradea, cetatea și Crișul Repede")
b = cer(1060, 60) + munti([(0, 170), (170, 96), (320, 156), (500, 84), (690, 150), (880, 78), (1060, 146), (1200, 104)], "#b7cfe0", 20) + munti([(0, 212), (260, 184), (520, 210), (800, 178), (1200, 206)], "#8fbfa6") + brazi(226, 24) + r(0, 230, W, 80, G3)
b += gotica(560, 264, 170, 66, 158, ORN, "#7a4e3a") + "".join(r(a, 214, 54, 50, c) + p(f"M{a - 3} 215 L{a + 27} 190 L{a + 57} 215 Z", ROOF) + ferestre(a + 4, 222, 46, 3, 12, 8) + usa(a + 27, 264, 22, 22, "#8d7a5c") for a, c in ((250, "#f2d27a"), (306, "#f0c9b8"), (362, "#cddff0"), (418, "#fbe9c6"))) + case(264, (90, 160, 830, 900, 1010)) + brazi(264, 5, 1060, 1200) + sol(264, "#8cc39f")
pune("bistrita-nasaud", b, "Județul Bistrița-Năsăud: turnul bisericii evanghelice, Sugălete și Munții Rodnei")
b = cer(150, 70, (420, 50, .9), (900, 60)) + val(206, 9, 6, G1, 1.6, 8) + val(226, 6, 8, G2, .2) + r(0, 236, W, 70, "#8cc39f")
for i, (a, c) in enumerate(((330, "#f0c9b8"), (412, "#f2d27a"), (494, "#cfe0c3"), (576, "#f0dcc0"), (658, "#cddff0"))):
    b += r(a, 184, 80, 78, c) + r(a - 2, 180, 84, 6, ORN) + p(f"M{a + 22} 181 L{a + 40} 166 L{a + 58} 181 Z", c) + ferestre(a + 4, 194, 72, 4, 20, 9, arc=True) + ferestre(a + 4, 232, 72, 3, 22, 13, "#6f8ba6")
b += manastire(820, 262, 130, 46, (.5,), WALL, "#4f7f6d", True) + case(262, (60, 130, 200, 1040, 1110)) + copaci(260, (30, 280, 310, 770, 1010, 1170)) + apa(278, APA, 5) + stuf((40, 70, 96, 1100, 1130, 1160), H, 34)
pune("botosani", b, "Județul Botoșani: centrul vechi și iazurile")
b = cer(1060, 60) + val(196, 5, 6, G1, 1, 4) + r(0, 204, W, 30, "#8cc39f") + copaci(206, (40, 90, 1100, 1160)) + turn(560, 214, 40, 104, "#f3e3c0", "#6f7f8c", 34, ceas=True, bal=True)
b += r(286, 134, 64, 80, "#d9a184") + r(278, 120, 80, 26, "#e9c3ae") + p("M274 121 L318 96 L362 121 Z", ROOF2) + ferestre(288, 150, 60, 4, 40, 6, "#8c4a35", True) + "".join(r(a, 166, 70, 48, c) + p(f"M{a - 3} 167 L{a + 35} 146 L{a + 73} 167 Z", ROOF) + ferestre(a + 4, 176, 62, 4, 14, 8) for a, c in ((120, "#f0c9b8"), (194, "#f2d27a"), (640, "#cddff0"), (716, "#f0dcc0"), (792, "#cfe0c3"))) + case(214, (900, 970, 1040)) + apa(214, APA, 12) + vapor(420, 252, 1.05) + barca(180, 262) + vapor(900, 238, .6, "#4f7f6d")
pune("braila", b, "Județul Brăila: orașul vechi, castelul de apă și portul de la Dunăre")
b = cer(160, 56, (420, 44, .8), (1030, 50)) + munti([(0, 190), (180, 130), (360, 176), (620, 40), (800, 120), (960, 90), (1200, 170)], "#8fbfa6") + brazi(180, 22, 380, 980, (22, 34)) + r(566, 74, 118, 0, "#fff")
b += gotica(640, 264, 220, 86, 150, "#b9b2a6", "#9a4f3a") + r(420, 206, 104, 58, "#f2d27a") + p("M414 207 L440 182 L504 182 L530 207 Z", ROOF) + ferestre(424, 218, 96, 5, 18, 9, arc=True) + turn(472, 206, 32, 64, "#f2d27a", ROOF, 34, ceas=True, bal=True, fer=0) + case(264, (80, 150, 220, 290, 350, 900, 970, 1040, 1110)) + copaci(262, (50, 390, 560, 1170)) + sol(264, "#d9d2c2") + r(0, 278, W, 30, "#c9c0ad")
pune("brasov", b, "Județul Brașov: Biserica Neagră, Casa Sfatului și Tâmpa")
b = cer(1090, 54, (150, 50), (840, 40, .7))
b += "".join(bloc(a, 262, w_, h_, max(4, h_ // 17), 4, c) for a, w_, h_, c in ((20, 66, 96, "#eef0f2"), (92, 60, 122, "#e6ebf0"), (980, 70, 130, "#eef0f2"), (1058, 64, 104, "#e6ebf0"), (1130, 66, 140, "#eef0f2")))
x, y = 440, 264
b += r(x, y - 60, 340, 60, "#f3e8d2") + r(x, y - 62, 340, 5, ORN) + ferestre(x + 4, y - 48, 116, 4, 26, 9, arc=True) + ferestre(x + 220, y - 48, 116, 4, 26, 9, arc=True)
b += f'<ellipse cx="{x + 170}" cy="{y - 74}" rx="92" ry="12" fill="#f3e8d2"/>' + r(x + 78, y - 100, 184, 30, "#f3e8d2") + "".join(f'<circle cx="{x + 94 + i * 25}" cy="{y - 86}" r="7" fill="{WIN}"/>' for i in range(7)) + p(f"M{x + 72} {y - 98} Q{x + 86} {y - 172} {x + 170} {y - 180} Q{x + 254} {y - 172} {x + 268} {y - 98} Z", "#6f8f9c") + "".join(linie(f"M{x + 170} {y - 180} Q{x + 170 + d} {y - 160} {x + 170 + d * 1.25:.0f} {y - 98}", "#5d7a86", 1.6) for d in (-60, -30, 0, 30, 60)) + r(x + 160, y - 196, 20, 17, ORN) + linie(f"M{x + 170} {y - 196} v-12", AUR, 3)
b += p(f"M{x + 104} {y - 62} L{x + 170} {y - 94} L{x + 236} {y - 62} Z", ORN) + "".join(r(x + 108 + i * 23, y - 62, 8, 62, ORN) for i in range(6)) + r(x + 100, y - 4, 140, 6, "#d9d2c2")
b += r(240, 180, 104, 84, PIATRA) + r(234, 172, 116, 10, ORN) + r(246, 158, 92, 15, PIATRA) + p("M270 264 L270 220 Q292 188 314 220 L314 264 Z", SKY) + copaci(262, (190, 215, 380, 405, 820, 850, 900, 940), "#4f9170") + sol(264, "#d9d2c2") + r(0, 278, W, 30, "#9aa1a8") + linie("M0 289 L1200 289", "#eef0f2", 2, stroke_dasharray="18 14")
pune("bucuresti", b, "București: Ateneul Român și Arcul de Triumf")
b = cer(170, 60) + munti([(0, 190), (200, 140), (420, 186), (640, 136), (860, 182), (1200, 140)], "#a9cdb8") + val(224, 8, 8, G2, 1) + palat(330, 262, 280, 70, 2, "#f0d9b8", "#8c4a35", turn_c=86, n=11)
b += r(700, 236, 500, 70, "#cfc7b6") + "".join(p(f"M{a - k} 262 Q{a - k * .3:.0f} {262 - k * .8:.0f} {a - 7} {262 - k * .86:.0f} L{a + 7} {262 - k * .86:.0f} Q{a + k * .3:.0f} {262 - k * .8:.0f} {a + k} 262 Z", c) + f'<ellipse cx="{a}" cy="{262 - k * .86:.0f}" rx="8" ry="3" fill="#8d8577"/>' + linie(f"M{a + 4} {262 - k * .84:.0f} Q{a + k * .3:.0f} {262 - k * .5:.0f} {a + k * .4:.0f} 262", "#a69d8c", 3) for a, k, c in ((800, 62, "#bdb4a2"), (930, 84, "#c6bdab"), (1080, 58, "#bdb4a2"))) + case(262, (60, 130, 200, 262)) + copaci(260, (30, 640, 672)) + r(0, 262, 690, 50, "#8cc39f") + r(690, 262, 510, 50, "#d6cebd")
pune("buzau", b, "Județul Buzău: Palatul Comunal și Vulcanii Noroioși")
b = cer(1050, 66) + val(200, 5, 6, G1, 2, 4) + r(0, 208, W, 100, "#a9d3ba") + case(224, (120, 190, 260, 620, 690, 760, 1000)) + manastire(430, 224, 110, 38, (.5,), WALL, "#4f7f6d", True) + copaci(222, (90, 330, 390, 590, 850, 900, 1080, 1140)) + r(0, 224, W, 18, G3) + apa(236, APA, 7, 262) + barca(820, 244, .8) + p("M0 262 Q600 252 1200 262 L1200 300 L0 300 Z", "#7dba97") + floarea(268, 0, W, 40, .9)
pune("calarasi", b, "Județul Călărași: Borcea, câmpia și floarea-soarelui")
b = cer(1080, 54, (260, 50, .8)) + munti([(0, 160), (180, 80), (340, 150), (520, 66), (700, 140), (900, 74), (1080, 144), (1200, 100)], "#a9cdb8") + munti([(0, 206), (300, 176), (640, 204), (960, 172), (1200, 196)], "#8fbfa6") + brazi(206, 26, h=(26, 40)) + viaduct(214, 240, 980, 62, 60) + tren(480, 214) + r(0, 268, W, 40, G3) + rau(276, 280, APA, 16) + case(264, (60, 130, 1040, 1110)) + brazi(268, 3, 0, 50) + brazi(268, 3, 1000, 1040)
pune("caras-severin", b, "Județul Caraș-Severin: calea ferată de munte și Cheile Nerei")
b = cer(150, 60, (420, 46), (1050, 56, .9)) + val(190, 18, 4, G1, 1, 14) + case(206, (880, 940, 1000, 1070)) + val(228, 8, 7, G2, .4) + gotica(540, 264, 210, 84, 156, "#e6dcc6", "#9a4f3a")
b += "".join(r(a, 264 - h, w, h, c) + r(a - 2, 261 - h, w + 4, 5, ORN) + "".join(ferestre(a + 3, 264 - h + 12 + e * 28, w - 6, n, 17, 8, arc=e == 0) for e in range(3)) for a, w, h, c, n in ((190, 84, 98, "#f2d27a", 4), (276, 78, 90, "#f0c9b8", 4), (356, 88, 102, "#cddff0", 4), (800, 86, 96, "#f0dcc0", 4), (888, 80, 104, "#cfe0c3", 4))) + case(264, (60, 120, 1000, 1070)) + copaci(262, (30, 460, 480, 780, 1150)) + sol(264, "#d9d2c2")
pune("cluj", b, "Județul Cluj: biserica Sfântul Mihail din Cluj-Napoca și dealurile")
b = cer(1010, 62, (200, 50), (620, 40, .7)) + r(0, 190, W, 120, APA2) + apa(196, APA2, 14, 262)
x, y = 470, 236
b += p(f"M{x - 90} {y + 26} L{x - 60} {y} L{x + 330} {y} L{x + 360} {y + 26} Z", PIATRA) + r(x, y - 66, 270, 66, ORN) + ferestre(x + 4, y - 54, 90, 4, 40, 13, "#6f8ba6", True) + ferestre(x + 176, y - 54, 90, 4, 40, 13, "#6f8ba6", True) + p(f"M{x + 92} {y - 4} Q{x + 135} {y - 112} {x + 178} {y - 4} Z", "#8fb3cc") + linie(f"M{x + 92} {y - 4} Q{x + 135} {y - 112} {x + 178} {y - 4}", ORN, 7) + "".join(linie(f"M{x + 135} {y - 4} L{x + 135 + d} {y - 52 + abs(d) * .7:.0f}", ORN, 2.5) for d in (-28, -14, 0, 14, 28)) + r(x - 4, y - 72, 278, 7, "#d9c9a6")
b += "".join(p(f"M{a - 20} {y - 71} Q{a - 16} {y - 98} {a} {y - 104} Q{a + 16} {y - 98} {a + 20} {y - 71} Z", "#8c9aa5") for a in (x + 26, x + 244)) + far(230, 236, 96) + p("M190 262 L206 234 L258 234 L276 262 Z", PIATRA) + vapor(860, 214, .7, "#4f7f6d") + "".join(linie(f"M{a} {c} q7 -8 13 0 q7 -8 13 0", "#5d6b78", 2) for a, c in ((340, 90), (400, 70), (800, 96), (860, 120))) + r(0, 262, W, 40, "#f0dfb6") + "".join(p(f"M{a} 278 L{a + 24} 250 L{a + 48} 278 Z", c) + linie(f"M{a + 24} 250 L{a + 24} 292", ROOF2, 2.4) for a, c in ((60, "#c0583a"), (980, "#1c5cab"), (1090, "#f2c230")))
pune("constanta", b, "Județul Constanța: Cazinoul, farul și Marea Neagră")
b = cer(1060, 60) + munti([(0, 170), (200, 112), (420, 164), (640, 104), (880, 160), (1200, 116)], "#a9cdb8") + brazi(200, 32) + r(0, 204, W, 100, G3) + cetate(120, 214, 150, 24, PIATRA2, ((120, 22, 40), (246, 24, 48)))
b += r(520, 214, 120, 50, WALL) + "".join(r(516 + i * 24, 206, 6, 58, "#8d5d3e") for i in range(6)) + p("M500 208 L580 160 L660 208 Z", "#5e3b2c") + turn(580, 176, 26, 26, "#a8734f", "#5e3b2c", 26, fer=0) + poarta_lemn(760, 264, 1.1) + poarta_lemn(330, 264, .9) + case(264, (60, 230, 900, 970), wall="#fbf3e0") + brazi(264, 6, 1040, 1200) + brazi(264, 3, 440, 500) + sol(264, "#8cc39f") + rau(280, 276, APA, 14)
pune("covasna", b, "Județul Covasna: pavilionul izvoarelor minerale, porțile sculptate și pădurile")
b = cer(160, 58) + munti([(0, 170), (200, 110), (380, 160), (560, 92), (760, 158), (960, 104), (1200, 164)], "#b7cfe0", 16) + val(214, 8, 7, G2, 1) + cetate(560, 262, 260, 40, "#d9a184")
x = 470
b += p(f"M{x - 38} 262 L{x - 32} 214 L{x + 32} 214 L{x + 38} 262 Z", PIATRA) + r(x - 24, 98, 48, 118, PIATRA) + "".join(r(x - 30, c, 60, 5, ORN) for c in (212, 160, 104)) + "".join(r(x - 30 + i * 12, 90, 8, 10, PIATRA) for i in range(5)) + ferestre(x - 22, 176, 44, 2, 20, 7, arc=True) + ferestre(x - 22, 122, 44, 2, 20, 7, arc=True) + usa(x, 262, 20, 30)
b += manastire(640, 262, 130, 46, (.5,), "#e9cbb0", ROOF2) + case(262, (80, 150, 220, 290, 900, 970, 1050)) + copaci(260, (40, 380, 850, 1120, 1170)) + sol(262, "#8cc39f")
pune("dambovita", b, "Județul Dâmbovița: Turnul Chindiei și Curtea Domnească din Târgoviște")
b = cer(1060, 62) + val(206, 6, 6, G1, 1, 6) + palat(380, 246, 300, 76, 2, "#f6ead0", "#6f7f8c", cupola=0, n=13) + copaci(246, (60, 100, 150, 330, 740, 1130, 1170), "#4f9170") + copaci(246, (300, 780, 200, 1080), "#5a9e7a") + r(0, 246, W, 60, "#8cc39f") + apa(258, APA, 6)
b += "".join(turn(a, 262, 22, 78, PIATRA, ROOF2, 22, fer=0) for a in (840, 1040)) + linie("M780 250 Q810 230 840 196 Q940 262 1040 196 Q1070 230 1110 250", "#7a5a44", 2.5) + r(780, 250, 330, 5, "#8d5d3e") + "".join(linie(f"M{860 + i * 20} 250 L{860 + i * 20} {250 - 50 * (abs(i - 4) / 4) ** 2:.0f}", "#7a5a44", 1.4) for i in range(9)) + lebada(560, 276) + lebada(620, 284) + barca(240, 276, .8)
pune("dolj", b, "Județul Dolj: Palatul Jean Mihail și podul suspendat din Parcul Romanescu")
b = cer(170, 60, (460, 50), (1000, 44, .8)) + val(188, 5, 6, G1, 1, 4) + "".join(bloc(a, 212, 62, h, 5, 4) for a, h in ((80, 84), (150, 96), (900, 90), (970, 76), (1040, 98))) + r(0, 212, W, 20, "#8cc39f")
b += p("M604 212 L612 60 L620 60 L628 212 Z", "#dfe4e8") + p("M590 82 L598 64 L634 64 L642 82 L632 96 L600 96 Z", "#c9d1d8") + ferestre(596, 74, 40, 6, 9, 5) + linie("M616 60 L616 24", "#c0583a", 3) + palat(280, 212, 220, 58, 2, "#f0d9b8", "#8c4a35", cupola=0, n=9) + copaci(210, (250, 530, 560, 680, 720, 780, 840)) + r(0, 224, W, 8, PIATRA) + apa(232, APA, 12) + vapor(700, 258, 1, "#1c5cab") + vapor(200, 250, .7) + barca(980, 268)
pune("galati", b, "Județul Galați: faleza Dunării, turnul și portul")
b = cer(1060, 58) + val(200, 6, 6, G1, 1, 4) + r(0, 206, W, 26, "#8cc39f") + r(250, 170, 60, 56, PIATRA) + turn(280, 176, 34, 82, PIATRA, ROOF2, 26, ceas=True, bal=True, fer=0) + case(226, (60, 130, 190, 340, 400)) + copaci(224, (30, 460, 490)) + apa(226, APA, 12) + pod_metal(560, 200, 5, 124, 40) + barca(220, 262) + vapor(400, 262, .7)
pune("giurgiu", b, "Județul Giurgiu: Turnul cu ceas și Podul Prieteniei peste Dunăre")
b = cer(170, 60) + munti([(0, 160), (160, 90), (320, 150), (500, 64), (680, 140), (860, 72), (1040, 146), (1200, 96)], "#b7cfe0", 22) + munti([(0, 208), (240, 180), (520, 206), (820, 176), (1200, 204)], "#8fbfa6") + r(0, 220, W, 90, G3) + cula(520, 264, 1.12) + case(264, (80, 160, 240, 760, 840, 1000), wall="#fbf3e0") + copaci(262, (320, 380, 440, 690, 920, 960, 1100, 1160), "#4f9170") + linie("M300 262 L500 262 M660 262 L740 262", "#8d5d3e", 0) + rau(282, 276, APA, 14)
pune("gorj", b, "Județul Gorj: cula de piatră și Munții Parâng")
b = cer(1060, 60) + munti([(0, 150), (220, 90), (460, 142), (760, 84), (1000, 140), (1200, 96)], "#8fbfa6") + brazi(182, 34) + brazi(204, 34) + f'<ellipse cx="600" cy="258" rx="470" ry="44" fill="{APA2}"/><ellipse cx="600" cy="262" rx="440" ry="36" fill="{APA}"/>' + r(560, 152, 90, 54, ORN) + p("M552 153 L604 128 L658 153 Z", ROOF) + turn(560, 206, 22, 82, ORN, ROOF, 28, cr=True, fer=1) + turn(650, 206, 22, 82, ORN, ROOF, 28, cr=True, fer=1) + usa(604, 206, 16, 26) + "".join(r(a, c, 90, 3, "#fff", 1.5, opacity=".7") for a, c in ((400, 250), (620, 270), (740, 246))) + barca(480, 268, .8) + brazi(290, 8, 0, 170, (46, 62)) + brazi(290, 8, 1040, 1200, (46, 62))
pune("harghita", b, "Județul Harghita: lacul vulcanic, pădurile de brad și biserica din Șumuleu")
b = cer(1080, 56) + munti([(0, 160), (180, 96), (360, 154), (560, 80), (760, 150), (960, 86), (1200, 150)], "#a9cdb8") + val(222, 8, 7, G2, 1) + brazi(236, 8, 0, 300) + brazi(236, 5, 960, 1200) + p("M330 300 Q400 214 480 214 L760 214 Q860 220 900 300 Z", "#a89f8d") + castel(430, 226) + r(0, 270, W, 40, G3) + rau(284, 280, APA, 14)
pune("hunedoara", b, "Județul Hunedoara: Castelul Corvinilor")
b = cer(170, 64, (460, 46), (900, 56)) + val(204, 4, 6, G1, 1, 4) + r(0, 210, W, 30, "#a9d3ba") + apa(222, APA, 6, 262) + pod_metal(420, 200, 6, 118, 42) + eoliana(100, 224, 120) + eoliana(200, 222, 100) + eoliana(300, 226, 112) + p("M0 258 Q600 246 1200 258 L1200 300 L0 300 Z", "#ecd28a") + floarea(266, 0, W, 44, .85)
pune("ialomita", b, "Județul Ialomița: podul peste Borcea de la Fetești și lanurile din Bărăgan")
b = cer(1070, 56, (180, 60), (820, 40, .7)) + val(200, 14, 5, G1, 2, 10) + p("M900 250 Q980 196 1050 200 Q1130 204 1200 246 L1200 300 L900 300 Z", "#bfdccb") + manastire(990, 210, 90, 30, (.5,), WALL, "#4f7f6d", True) + val(236, 6, 8, G2, 1)
x, y = 330, 264
b += r(x, y - 78, 460, 78, "#dfd6c4") + p(f"M{x - 4} {y - 77} L{x + 14} {y - 106} L{x + 446} {y - 106} L{x + 464} {y - 77} Z", "#5f6d78") + ferestre(x + 6, y - 66, 180, 8, 26, 8, arc=True) + ferestre(x + 274, y - 66, 180, 8, 26, 8, arc=True) + ferestre(x + 6, y - 30, 180, 8, 18, 8) + ferestre(x + 274, y - 30, 180, 8, 18, 8)
b += turn(x + 230, y, 66, 168, "#dfd6c4", "#5f6d78", 52, ceas=True, bal=True, fer=0) + "".join(turn(x + 230 + d, y - 138, 12, 40, "#dfd6c4", "#5f6d78", 26, fer=0) for d in (-36, 36)) + usa(x + 230, y, 34, 52) + p(f"M{x + 206} {y - 76} L{x + 206} {y - 104} Q{x + 230} {y - 130} {x + 254} {y - 104} L{x + 254} {y - 76} Z", WIN) + "".join(turn(x + a, y, 34, 112, "#d3c9b4", "#5f6d78", 44, fer=2) for a in (0, 460)) + copaci(262, (60, 110, 230, 270, 860, 910, 1130), "#4f9170") + case(264, (140, 960, 1040)) + sol(264, "#8cc39f")
pune("iasi", b, "Județul Iași: Palatul Culturii")
b = cer(170, 60) + val(206, 6, 6, G1, 1, 5) + copaci(236, (40, 80, 120, 170, 900, 950, 1000, 1050, 1100, 1160), "#4f9170")
x, y = 420, 244
b += r(x, y - 80, 330, 80, "#c9805f") + p(f"M{x - 8} {y - 79} L{x + 20} {y - 112} L{x + 310} {y - 112} L{x + 338} {y - 79} Z", ROOF2) + r(x + 110, y - 74, 110, 40, "#e9c3ae") + "".join(p(f"M{x + 114 + i * 26} {y - 36} L{x + 114 + i * 26} {y - 58} Q{x + 125 + i * 26} {y - 74} {x + 136 + i * 26} {y - 58} L{x + 136 + i * 26} {y - 36} Z", "#7a4e3a") for i in range(4)) + ferestre(x + 6, y - 66, 100, 4, 24, 9, arc=True) + ferestre(x + 224, y - 66, 100, 4, 24, 9, arc=True) + "".join(p(f"M{x + 10 + i * 45} {y} L{x + 10 + i * 45} {y - 14} Q{x + 26 + i * 45} {y - 30} {x + 42 + i * 45} {y - 14} L{x + 42 + i * 45} {y} Z", "#9a5a40") for i in range(7)) + r(x, y - 34, 330, 4, ORN)
b += turn(800, 244, 30, 72, "#c9805f", ROOF2, 26, fer=1) + r(0, 244, W, 20, "#8cc39f") + apa(258, APA, 8) + lebada(300, 280) + lebada(860, 276) + stuf((30, 56, 84, 1120, 1150, 1180), H, 36)
pune("ilfov", b, "Județul Ilfov: Palatul Mogoșoaia pe malul lacului")
b = cer(1070, 58) + munti([(0, 160), (180, 100), (380, 152), (600, 88), (800, 146), (1000, 92), (1200, 142)], "#a9cdb8") + val(212, 12, 6, G2, 1, 6) + r(0, 236, W, 70, G3) + biserica_lemn(560, 264, 1.12) + poarta_lemn(300, 264, 1.15) + "".join(casa(a, 264, 58, 28, roof="#5e3b2c", wall="#b98a63") for a in (120, 800, 1010)) + capite((60, 230, 440, 900, 950, 1130), 262) + brazi(262, 3, 1080, 1120) + copaci(262, (500, 760)) + sol(264, "#8cc39f")
pune("maramures", b, "Maramureș: biserica de lemn, poarta sculptată și căpițele de fân")
b = cer(600, 58, (240, 50), (930, 46)) + p("M0 300 L0 90 L120 70 L260 100 L380 150 L470 230 L500 300 Z", "#a9b3a2") + p("M1200 300 L1200 80 L1080 62 L920 104 L820 160 L730 236 L700 300 Z", "#9fab9a") + p("M0 300 L0 150 L180 140 L320 190 L420 262 L440 300 Z", "#7dba97") + p("M1200 300 L1200 146 L1000 150 L880 206 L790 264 L770 300 Z", "#7dba97") + brazi(176, 7, 20, 260, (24, 36)) + brazi(184, 7, 960, 1190, (24, 36)) + apa(240, APA2, 10) + manastire(890, 238, 86, 30, (.5,), WALL, "#4f7f6d", True) + barca(540, 262, 1.1) + "".join(r(a, 236 - h, 18, h + 20, PIATRA2) for a, h in ((130, 44), (210, 34), (290, 24)))
pune("mehedinti", b, "Județul Mehedinți: Cazanele Dunării")
b = cer(1080, 60) + val(200, 14, 5, G1, 1, 10) + p("M250 300 Q360 176 560 172 Q800 170 930 300 Z", "#a9d3ba") + case(196, (420, 480, 700, 750)) + cetate(400, 214, 380, 22, PIATRA2) + turn(600, 214, 52, 108, WALL, "#5a8f6a", 60, ceas=True, bal=True) + "".join(turn(600 + d, 108, 9, 14, WALL, "#c9a24a", 18, fer=0) for d in (-28, 28)) + turn(830, 236, 30, 60, PIATRA, ROOF, 28, fer=1)
b += "".join(r(a, 264 - 46, 50, 46, c) + p(f"M{a - 4} 219 L{a + 25} 190 L{a + 54} 219 Z", ROOF) + ferestre(a + 4, 228, 42, 3, 12, 8) for a, c in ((330, "#f2d27a"), (384, "#f0c9b8"), (438, "#cddff0"), (492, "#cfe0c3"), (680, "#fbe9c6"), (734, "#e9c3ae"), (788, "#cddff0"))) + case(264, (80, 150, 220, 930, 1000, 1080)) + copaci(262, (50, 290, 560, 640, 870, 1150)) + sol(264, "#8cc39f") + rau(282, 278, APA, 13)
pune("mures", b, "Județul Mureș: Turnul cu Ceas din cetatea Sighișoara")
b = cer(160, 56) + munti([(0, 190), (200, 150), (420, 178), (640, 70), (700, 96), (760, 50), (820, 84), (880, 62), (1000, 150), (1200, 180)], "#b7c3cc", 14) + munti([(0, 214), (300, 188), (620, 206), (900, 180), (1200, 206)], "#8fbfa6") + brazi(222, 32) + p("M200 300 Q280 196 400 196 Q520 200 580 300 Z", "#7dba97") + cetate(300, 208, 170, 34, PIATRA, ((292, 28, 58), (372, 28, 66), (450, 30, 58))) + brazi(262, 6, 190, 300) + r(0, 246, W, 0, G3) + apa(250, APA2, 9) + p("M0 300 L0 262 Q120 250 230 300 Z", G4) + brazi(276, 3, 10, 120, (40, 56)) + manastire(1010, 250, 100, 34, (.4,), WALL, ROOF2)
pune("neamt", b, "Județul Neamț: Ceahlăul, Cetatea Neamț și lacul Bicaz")
b = cer(1060, 62) + val(204, 7, 6, G1, 1, 5) + r(0, 222, W, 80, "#a9d3ba") + cula(300, 262, 1) + manastire(620, 262, 140, 46, (.35, .72), WALL, ROOF2) + case(262, (80, 150, 460, 520, 860, 930, 1000)) + copaci(260, (40, 240, 580, 820, 1080, 1130)) + rau(268, 262, APA, 18) + p("M0 290 Q600 276 1200 290 L1200 300 L0 300 Z", "#ecd28a")
pune("olt", b, "Județul Olt: cula boierească, mănăstirea și râul Olt")
b = cer(1090, 54, (180, 46)) + munti([(0, 120), (160, 60), (330, 116), (500, 40), (690, 104), (860, 46), (1040, 110), (1200, 66)], "#b7cfe0", 24) + munti([(0, 200), (300, 164), (600, 196), (900, 160), (1200, 190)], "#6fa98a") + brazi(214, 34) + r(0, 222, W, 80, G3)
x, y = 430, 262
b += r(x, y - 60, 280, 60, "#f0e2c4") + "".join(linie(f"M{x + 6 + i * 20} {y - 58} L{x + 6 + i * 20} {y - 30} M{x + 6 + i * 20} {y - 44} L{x + 26 + i * 20} {y - 58}", "#7a4e3a", 2.4) for i in range(13)) + p(f"M{x - 6} {y - 59} L{x + 24} {y - 98} L{x + 256} {y - 98} L{x + 286} {y - 59} Z", "#5f4a40") + ferestre(x + 6, y - 24, 268, 11, 17, 8, arc=True) + turn(x + 140, y, 36, 150, "#f0e2c4", "#5f4a40", 66, bal=True, fer=2) + turn(x + 30, y, 28, 100, "#f0e2c4", "#5f4a40", 46, fer=1) + turn(x + 236, y, 30, 112, "#f0e2c4", "#5f4a40", 50, fer=1) + usa(x + 140, y, 22, 32)
b += sonda(930, 262, 88) + sonda(1010, 262, 70) + case(262, (100, 170, 1060, 1120)) + brazi(262, 6, 250, 420) + brazi(262, 3, 760, 860) + sol(262, "#8cc39f")
pune("prahova", b, "Județul Prahova: Castelul Peleș, Bucegii și sondele de petrol")
b = cer(170, 60) + val(196, 18, 5, G1, 1, 12) + val(228, 8, 7, G2, 2) + r(300, 206, 600, 56, PIATRA2, opacity=".55")
b += "".join(r(a, 158, 84, 106, PIATRA) + r(a - 5, 152, 94, 9, PIATRA2) + ferestre(a + 6, 170, 72, 3, 22, 10, "#8d8168", True) for a in (450, 650)) + r(534, 158, 116, 32, PIATRA) + r(528, 152, 128, 9, PIATRA2) + "".join(p(f"M{a} 264 L{a} 218 Q{a + 22} 186 {a + 44} 218 L{a + 44} 264 Z", "#a9d3ba") for a in (542, 598)) + "".join(r(300 + i * 26, 236 - (i % 3) * 5, 25, 28 + (i % 3) * 5, PIATRA) for i in range(6)) + "".join(r(740 + i * 26, 238 - (i % 2) * 7, 25, 26 + (i % 2) * 7, PIATRA) for i in range(6)) + case(264, (70, 140, 980, 1050)) + copaci(262, (40, 230, 270, 930, 1130, 1170)) + sol(264, "#8cc39f")
pune("salaj", b, "Județul Sălaj: poarta castrului roman Porolissum")
b = cer(1060, 60) + val(208, 5, 6, G1, 1, 4) + turn(600, 262, 40, 150, "#d9a184", "#6f7f8c", 34, bal=True, fer=4) + "".join(r(a, 262 - h, w, h, c) + r(a - 2, 259 - h, w + 4, 5, ORN) + "".join(ferestre(a + 3, 262 - h + 12 + e * 28, w - 6, 4, 17, 8, arc=e == 0) for e in range(h // 34)) for a, w, h, c in ((360, 90, 78, "#f2d27a"), (454, 100, 92, "#f0dcc0"), (660, 96, 86, "#cddff0"), (760, 90, 76, "#f0c9b8"))) + manastire(920, 262, 120, 44, (.2, .8), "#f6e3b4", "#6f7f8c", True) + case(262, (80, 150, 220, 290, 1100)) + copaci(260, (40, 330, 880, 1080)) + sol(262, "#8cc39f") + rau(276, 284, APA, 14)
pune("satu-mare", b, "Județul Satu Mare: Turnul Pompierilor și Someșul")
b = cer(1080, 56) + munti([(0, 150), (150, 80), (310, 140), (480, 58), (660, 130), (840, 62), (1020, 134), (1200, 84)], "#b7cfe0", 26) + val(220, 8, 7, G2, 1)
for i, (a, w, h, c) in enumerate(((250, 84, 62, "#f2d27a"), (338, 90, 70, "#cfe0c3"), (432, 82, 62, "#f0c9b8"), (640, 92, 68, "#cddff0"), (736, 86, 62, "#fbe9c6"), (826, 90, 72, "#e9c3ae"))):
    b += r(a, 264 - h, w, h, c) + p(f"M{a - 5} {265 - h} L{a + 10} {265 - h - 44} L{a + w - 10} {265 - h - 44} L{a + w + 5} {265 - h} Z", R.choice((ROOF, "#a94f35"))) + "".join(p(f"M{a + w * t - 11:.0f} {265 - h - 18} Q{a + w * t:.0f} {265 - h - 33} {a + w * t + 11:.0f} {265 - h - 18} Z", DARK) + r(a + w * t - 5, 265 - h - 23, 10, 4, "#dcebf8") for t in (.3, .7)) + ferestre(a + 4, 264 - h + 12, w - 8, 4, 16, 8) + usa(a + w / 2, 264, 20, 24)
b += turn(574, 264, 56, 140, WALL, ROOF, 48, ceas=True, bal=True) + usa(574, 264, 26, 34, "#8d7a5c") + gotica(980, 264, 110, 56, 120, "#e6dcc6", "#7a4e3a") + case(264, (60, 130, 190)) + copaci(262, (30, 930, 1140)) + sol(264, "#d9d2c2")
pune("sibiu", b, "Județul Sibiu: Turnul Sfatului, casele cu ochi și Munții Făgăraș")
b = cer(1060, 60) + munti([(0, 176), (200, 120), (420, 170), (660, 112), (900, 166), (1200, 122)], "#a9cdb8") + brazi(206, 34) + r(0, 212, W, 90, G3) + cetate(330, 262, 440, 26, PIATRA, (), False) + r(330, 232, 440, 6, ROOF2) + turn(350, 262, 34, 58, PIATRA, ROOF2, 28, fer=0) + manastire(460, 256, 190, 58, (.42,), "#f1e9d8", "#5e4336", brau="#5b8fc0") + case(262, (90, 170, 860, 940), wall="#fbf3e0") + capite((250, 290, 1030, 1070), 262) + brazi(262, 4, 1100, 1200) + brazi(262, 2, 20, 80) + sol(262, "#8cc39f")
pune("suceava", b, "Județul Suceava: mănăstirile pictate din Bucovina")
b = cer(180, 66, (480, 50), (980, 46, .9)) + val(206, 4, 6, G1, 1, 4) + r(0, 212, W, 20, "#a9d3ba") + case(228, (330, 400, 470, 700, 770, 840)) + manastire(570, 228, 86, 34, (.5,), WALL, "#4f7f6d", True) + copaci(226, (290, 540, 680, 900, 950, 1100)) + "".join(plop(a, 230, 60) for a in (60, 90, 120, 150, 1000, 1030)) + lan(228) + "".join(f'<circle cx="{R.randint(10, 1190)}" cy="{R.randint(250, 294)}" r="3.6" fill="#d9483a"/>' for _ in range(46))
pune("teleorman", b, "Județul Teleorman: satul de câmpie și lanurile de grâu cu maci")
b = cer(1080, 58) + val(206, 5, 6, G1, 1, 4)
x, y = 480, 262
b += r(x, y - 74, 240, 74, "#e9cf9f") + "".join(r(x, y - 74 + i * 14, 240, 5, "#d59f6e") for i in range(6)) + ferestre(x + 20, y - 62, 200, 6, 44, 10, arc=True) + "".join(turn(x + a, y, 34 if a in (30, 210) else 44, h, "#e9cf9f", "#5a8f6a", k, cr=True, fer=2) for a, h, k in ((0, 104, 40), (240, 104, 40), (62, 124, 46), (178, 124, 46), (120, 144, 60))) + usa(x + 120, y, 26, 42)
b += "".join(r(a, 262 - h, w, h, c) + p(f"M{a} {263 - h} Q{a + w / 2} {232 - h} {a + w} {263 - h} Z", c) + "".join(ferestre(a + 3, 262 - h + 8 + e * 28, w - 6, 4, 17, 8, arc=e == 0) for e in range(3)) + r(a, 260 - h, w, 3, ORN) for a, w, h, c in ((190, 92, 88, "#f0c9b8"), (286, 96, 94, "#f2d27a"), (820, 94, 90, "#cddff0"), (918, 90, 86, "#cfe0c3"))) + copaci(260, (150, 410, 440, 760, 790, 1040, 1080, 1140)) + case(262, (60,)) + r(0, 262, W, 40, "#d9d2c2") + r(0, 283, W, 3, "#8d8577") + tramvai(330, 288) + tramvai(880, 288)
pune("timis", b, "Județul Timiș: catedrala din Timișoara, palatele și tramvaiul")
b = cer(200, 66, (520, 48), (960, 56, .9)) + r(0, 186, W, 120, APA2) + r(0, 180, W, 12, "#7dba97") + copaci(184, (40, 70, 110, 400, 440, 760, 800, 1120, 1160), "#4f9170") + far(960, 196, 110) + "".join(casa(a, 194, 44, 22, roof="#b59a5c") for a in (240, 300, 620)) + apa(194, APA, 16) + barca(330, 246, 1.25) + pelican(620, 262, 1.3) + pelican(730, 246, 1) + pelican(820, 268, 1.2) + "".join(linie(f"M{a} {c} q8 -9 15 0 q8 -9 15 0", "#5d6b78", 2.2) for a, c in ((430, 96), (490, 76), (560, 104), (760, 84))) + "".join(f'<ellipse cx="{a}" cy="{c}" rx="17" ry="5" fill="#5a9e7a"/><circle cx="{a + 3}" cy="{c - 4}" r="4.5" fill="#fff"/><circle cx="{a + 3}" cy="{c - 4}" r="1.8" fill="#f2c230"/>' for a, c in ((250, 284), (300, 292), (560, 290), (930, 282), (980, 292))) + stuf(range(8, 200, 17), H, 74) + stuf(range(1040, 1200, 16), H, 80)
pune("tulcea", b, "Județul Tulcea: Delta Dunării, cu pelicani, stuf și lotci")
b = cer(1070, 56) + munti([(0, 110), (170, 60), (340, 130), (520, 170), (640, 172), (800, 120), (980, 56), (1200, 116)], "#a9bfae", 0) + munti([(0, 180), (260, 160), (520, 214), (700, 214), (940, 156), (1200, 172)], "#7fb394") + brazi(206, 14, 0, 420) + brazi(206, 14, 780, 1200) + r(0, 226, W, 80, G3) + manastire(500, 250, 170, 50, (.36,), "#f1e9d8", ROOF2) + r(500, 214, 170, 4, "#c0583a") + r(500, 226, 170, 3, "#c0583a") + r(440, 226, 50, 24, WALL) + p("M434 227 L465 208 L496 227 Z", ROOF) + r(706, 226, 60, 24, WALL) + p("M700 227 L736 208 L772 227 Z", ROOF) + apa(254, APA2, 9)
pune("valcea", b, "Județul Vâlcea: mănăstirea Cozia pe malul Oltului")
b = cer(170, 60) + val(196, 14, 5, G1, 1, 10) + val(224, 9, 7, G2, 2.4) + manastire(330, 246, 130, 46, (.5,), "#e9cbb0", ROOF2) + turn(290, 246, 28, 74, "#e9cbb0", ROOF2, 28, cr=True, fer=1) + case(246, (70, 140, 210, 520, 580, 1050)) + copaci(244, (40, 260, 490, 660, 1000, 1130, 1170)) + r(0, 246, W, 60, "#8cc39f") + rau(262, 268, APA, 20) + pod_arc(700, 276, 4, 66, 32)
pune("vaslui", b, "Județul Vaslui: biserica domnească, podul de piatră și dealurile Moldovei")
b = cer(1060, 58) + munti([(0, 150), (180, 96), (360, 146), (560, 86), (760, 142), (960, 90), (1200, 136)], "#a9cdb8") + val(200, 12, 5, G2, 1, 8) + r(0, 214, W, 90, G3) + case(224, (120, 200, 860, 940, 1080)) + palat(500, 226, 180, 48, 1, "#f0e2c4", "#8c4a35", n=7, aripi=False) + copaci(222, (80, 280, 440, 740, 800, 1020)) + vie(10, 1200, 240, 4)
pune("vrancea", b, "Județul Vrancea: podgoriile și Munții Vrancei")
b = cer(1080, 56) + munti([(0, 170), (200, 110), (420, 162), (640, 96), (860, 158), (1200, 110)], "#b7cfe0", 16) + val(216, 9, 7, G2, 1) + palat(150, 264, 230, 66, 2, "#f0e2c4", "#6f7f8c", n=9) + palat(480, 264, 250, 72, 2, "#f0c9b8", "#8c4a35", turn_c=74, n=9) + palat(830, 264, 230, 66, 2, "#cddff0", "#5a8f6a", cupola=26, n=9) + copaci(262, (60, 110, 420, 450, 760, 800, 1100, 1150)) + sol(264, "#d9d2c2")
pune("consilii-judetene", b, "Consiliile județene: palate administrative")

# toată țara, pe prima pagină: munții și mănăstirea la stânga, cetatea și orașul la mijloc, câmpul și marea la dreapta
b = cer(640, 62, (190, 52), (470, 34, .8), (900, 48, .9), (1100, 34, .7)) + munti([(0, 150), (90, 96), (190, 148), (300, 74), (420, 142), (520, 104), (640, 178), (860, 214), (1200, 222)], "#b7cfe0", 20)
b += munti([(0, 200), (150, 172), (330, 204), (520, 180), (760, 214), (980, 232), (1200, 236)], "#cfe5d6") + brazi(226, 17, 0, 420) + r(860, 226, 340, 60, APA) + "".join(r(x, y, w, 2.4, "#fff", 1, opacity=".7") for x, y, w in ((900, 234, 70), (1010, 242, 90), (1120, 233, 60))) + vapor(1010, 236, .8) + val(238, 6, 7, G2, 1)
b += manastire(96, 264, 128, 44, (.35, .7), "#bcd3e6", ROOF2) + case(264, (20, 262, 318)) + cetate(372, 262, 96, 40, PIATRA, ((372, 26, 66), (442, 26, 66))) + gotica(498, 264, 104, 58, 104) + palat(640, 264, 190, 62, 2, "#f3e3c0", "#6f7f8c", turn_c=54, n=9) + case(264, (858, 912, 966))
b += p("M1010 268 Q1090 246 1200 250 L1200 300 L1010 300 Z", "#ecd9ac") + far(1150, 256, 84) + copaci(262, (70, 250, 484, 618, 846, 1026)) + sol(264, "#8cc39f") + p("M1000 300 Q1080 262 1200 262 L1200 300 Z", "#ecd9ac")
pune("romania", b, "România: munții și mănăstirile, cetățile și orașele, câmpia și marea")

if __name__ == "__main__":
    for k, v in O.items():
        with open(os.path.join(OUT, k + ".svg"), "w", encoding="utf-8") as f:
            f.write(v)
    print(len(O), "ilustrații;", sum(len(v) for v in O.values()) // len(O), "octeți în medie")
