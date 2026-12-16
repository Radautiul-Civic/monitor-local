"""Ilustrațiile orașelor (site/assets/img/orase/<slug>.svg), desenate în SVG în același stil: cer, dealuri, case și câte un reper stilizat.

Rulare: python tools/ilustratii_orase.py [dosar]. Un oraș nou primește un bloc al lui mai jos, cu cheia = slug-ul din surse/uat/uat.json."""
import os, random, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site", "assets", "img", "orase")
os.makedirs(OUT, exist_ok=True)
W, H = 1200, 300
SKY, SUN = "#dcebf8", "#fff1c9"
G1, G2, G3, G4 = "#cfe5d6", "#a9d3ba", "#7dba97", "#5a9e7a"
WALL, WALL2, ROOF, ROOF2, WIN, DARK = "#fffaf0", "#f1e9d8", "#c0583a", "#7a4e3a", "#3d6a99", "#3b4148"

def svg(body, titlu):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice" role="img" aria-label="{titlu}">'
            f'<title>{titlu}</title><rect width="{W}" height="{H}" fill="{SKY}"/>{body}</svg>')
def nor(x, y, s=1):
    return (f'<g fill="#fff" opacity=".9"><ellipse cx="{x}" cy="{y}" rx="{34*s:.0f}" ry="{13*s:.0f}"/>'
            f'<ellipse cx="{x+22*s:.0f}" cy="{y-9*s:.0f}" rx="{24*s:.0f}" ry="{14*s:.0f}"/><ellipse cx="{x-18*s:.0f}" cy="{y-5*s:.0f}" rx="{18*s:.0f}" ry="{11*s:.0f}"/></g>')
def soare(x=1040, y=78, r=34): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{SUN}"/><circle cx="{x}" cy="{y}" r="{r+14}" fill="{SUN}" opacity=".45"/>'
def deal(pts, cul):
    d = f"M0 {H} " + " ".join(f"L{x} {y}" for x, y in pts) + f" L{W} {H} Z"
    return f'<path d="{d}" fill="{cul}"/>'
def val(y0, amp, n, cul, faza=0, sus=0):
    # deal ondulat, cu curbe
    import math
    pts = [(int(i * W / n), int(y0 - amp * math.sin(i * 1.7 + faza) - sus * math.sin(i * 0.6 + faza))) for i in range(n + 1)]
    d = f"M0 {H} L0 {pts[0][1]} "
    for (x0, y0_), (x1, y1) in zip(pts, pts[1:]):
        cx = (x0 + x1) / 2
        d += f"Q{x0 + (x1 - x0) / 4:.0f} {y0_} {cx:.0f} {(y0_ + y1) / 2:.0f} "
    d += f"L{W} {pts[-1][1]} L{W} {H} Z"
    return f'<path d="{d}" fill="{cul}"/>'
def copac(x, y, r=16, cul="#5a9e7a"):
    return f'<rect x="{x-2}" y="{y}" width="4" height="{r*0.9:.0f}" fill="{ROOF2}"/><circle cx="{x}" cy="{y-r*0.3:.0f}" r="{r}" fill="{cul}"/>'
def plop(x, y, h=60, cul="#4f9170"):
    return f'<rect x="{x-1.5}" y="{y-6}" width="3" height="10" fill="{ROOF2}"/><ellipse cx="{x}" cy="{y-h/2:.0f}" rx="{h*0.16:.0f}" ry="{h/2:.0f}" fill="{cul}"/>'
def brad(x, y, h=50, cul="#2f6b4f"):
    w = h * 0.42
    return (f'<path d="M{x} {y-h} L{x+w*0.55:.0f} {y-h*0.45:.0f} L{x+w*0.3:.0f} {y-h*0.45:.0f} L{x+w*0.7:.0f} {y:.0f} L{x-w*0.7:.0f} {y:.0f} L{x-w*0.3:.0f} {y-h*0.45:.0f} L{x-w*0.55:.0f} {y-h*0.45:.0f} Z" fill="{cul}"/>'
            f'<rect x="{x-2}" y="{y}" width="4" height="6" fill="{ROOF2}"/>')
def casa(x, y, w=46, h=30, roof=ROOF, wall=WALL, ferestre=2):
    s = f'<rect x="{x}" y="{y-h}" width="{w}" height="{h}" fill="{wall}"/>'
    s += f'<path d="M{x-5} {y-h+1} L{x+w/2:.0f} {y-h-w*0.42:.0f} L{x+w+5} {y-h+1} Z" fill="{roof}"/>'
    for i in range(ferestre):
        fx = x + (i + 1) * w / (ferestre + 1) - 4
        s += f'<rect x="{fx:.0f}" y="{y-h+9}" width="8" height="10" rx="1.5" fill="{WIN}"/>'
    return s
def bloc(x, y, w=70, h=80, et=5, col=4, cul="#eef0f2"):
    s = f'<rect x="{x}" y="{y-h}" width="{w}" height="{h}" fill="{cul}"/><rect x="{x}" y="{y-h}" width="{w}" height="5" fill="#cfd5db"/>'
    for r in range(et):
        for c in range(col):
            s += f'<rect x="{x+6+c*(w-12)/col:.0f}" y="{y-h+12+r*(h-16)/et:.0f}" width="{(w-12)/col-5:.0f}" height="{(h-16)/et-6:.0f}" fill="#9fb8d1"/>'
    return s
def sol(y, cul=G4): return f'<rect x="0" y="{y}" width="{W}" height="{H-y}" fill="{cul}"/>'

random.seed(7)
O = {}

# ---------------- Rădăuți: câmpia Bucovinei, Biserica Bogdana cu clopotnița, case
b = soare() + nor(180, 70, 1.1) + nor(700, 52, .8) + nor(930, 96, .7)
b += val(205, 10, 6, G1, 0.3, 12) + val(228, 8, 8, G2, 1.2)
# câmpuri
b += '<path d="M0 250 L1200 238 L1200 300 L0 300 Z" fill="#9fcc8a"/><path d="M0 266 L1200 258 L1200 300 L0 300 Z" fill="#7fb46f"/>'
b += '<path d="M0 282 L1200 276 L1200 300 L0 300 Z" fill="#e8d9a0"/>'
# Bogdana: navă lungă, acoperiș foarte înalt, absida rotunjită, clopotniță separată
bx, by = 520, 246
b += f'<rect x="{bx}" y="{by-58}" width="190" height="58" fill="{WALL}"/>'
b += f'<path d="M{bx+190} {by-58} Q{bx+236} {by-58} {bx+236} {by-24} L{bx+236} {by} L{bx+190} {by} Z" fill="{WALL2}"/>'
b += f'<path d="M{bx-16} {by-54} L{bx+34} {by-128} L{bx+196} {by-128} L{bx+252} {by-54} Z" fill="{ROOF2}"/>'
b += f'<path d="M{bx+34} {by-128} L{bx+196} {by-128}" stroke="#5e3b2c" stroke-width="3"/><path d="M{bx-16} {by-54} L{bx+252} {by-54}" stroke="#5e3b2c" stroke-width="3"/>'
b += f'<path d="M{bx+108} {by-128} L{bx+108} {by-150} M{bx+100} {by-142} L{bx+116} {by-142}" stroke="#c9a24a" stroke-width="3"/>'
for i in range(4):
    b += f'<path d="M{bx+22+i*44} {by-16} L{bx+22+i*44} {by-34} Q{bx+28+i*44} {by-42} {bx+34+i*44} {by-34} L{bx+34+i*44} {by-16} Z" fill="{WIN}"/>'
b += f'<path d="M{bx+18} {by} L{bx+18} {by-26} Q{bx+30} {by-40} {bx+42} {by-26} L{bx+42} {by} Z" fill="#6b4a36"/>'
tx = 430
b += f'<rect x="{tx}" y="{by-92}" width="44" height="92" fill="{WALL}"/><path d="M{tx-8} {by-90} L{tx+22} {by-140} L{tx+52} {by-90} Z" fill="{ROOF2}"/>'
b += f'<path d="M{tx+15} {by-60} L{tx+15} {by-74} Q{tx+22} {by-82} {tx+29} {by-74} L{tx+29} {by-60} Z" fill="{WIN}"/>'
b += f'<path d="M{tx+22} {by-140} L{tx+22} {by-158} M{tx+15} {by-151} L{tx+29} {by-151}" stroke="#c9a24a" stroke-width="3"/>'
for x in (360, 395, 800, 840, 1110): b += plop(x, 250, random.randint(58, 76))
for x, w in ((90, 52), (160, 46), (230, 56), (900, 50), (970, 46), (1040, 54)): b += casa(x, 256, w, 30)
for x in (40, 300, 870, 1160): b += copac(x, 252, 17)
O["radauti"] = svg(b, "Rădăuți, ilustrație: câmpia Bucovinei și Biserica Bogdana")

# ---------------- Suceava: Cetatea de Scaun pe deal, blocuri și case
b = soare(980, 70) + nor(140, 80) + nor(520, 50, .9) + nor(1110, 110, .7)
b += val(190, 12, 5, G1, 2.0, 10)
b += '<path d="M260 300 Q420 150 640 160 Q860 170 980 300 Z" fill="#a9d3ba"/>'
cx, cy = 470, 178
b += f'<rect x="{cx}" y="{cy-46}" width="250" height="46" fill="#e9dcc3"/>'
for i in range(12): b += f'<rect x="{cx+i*21}" y="{cy-54}" width="12" height="9" fill="#e9dcc3"/>'
for tx_, h_ in ((cx-10, 78), (cx+95, 96), (cx+230, 74)):
    b += f'<rect x="{tx_}" y="{cy-h_}" width="34" height="{h_}" fill="#dfd0b2"/>'
    for i in range(3): b += f'<rect x="{tx_+i*12}" y="{cy-h_-8}" width="8" height="9" fill="#dfd0b2"/>'
    b += f'<rect x="{tx_+12}" y="{cy-h_+16}" width="9" height="14" rx="4" fill="{DARK}" opacity=".55"/>'
b += f'<path d="M{cx+95+17} {cy-104} L{cx+95+17} {cy-130} L{cx+95+40} {cy-123} L{cx+95+17} {cy-116}" fill="#c0583a" stroke="{DARK}" stroke-width="2"/>'
b += f'<path d="M{cx+40} {cy} L{cx+40} {cy-20} Q{cx+52} {cy-34} {cx+64} {cy-20} L{cx+64} {cy} Z" fill="{DARK}" opacity=".5"/>'
b += val(250, 6, 8, G3, .5)
for x, w_, h_ in ((40, 66, 92), (118, 74, 112), (1000, 70, 104), (1080, 80, 86)): b += bloc(x, 262, w_, h_, 6 if h_ > 100 else 5, 4)
for x in (210, 270, 860, 930): b += casa(x, 270, 48, 28)
for x in (330, 380, 800, 960, 1170): b += copac(x, 268, 18, "#4f9170")
b += sol(276, "#5a9e7a")
O["suceava"] = svg(b, "Suceava, ilustrație: Cetatea de Scaun pe deal, blocuri și case")

# ---------------- Fălticeni: lacul Nada Florilor, orașul pe mal, dealuri
b = soare(150, 74) + nor(420, 60) + nor(860, 76, .9) + nor(1090, 50, .7)
b += val(178, 14, 5, G1, 4.0, 8) + val(205, 9, 7, G2, 2.2)
b += f'<rect x="0" y="214" width="{W}" height="20" fill="{G3}"/>'
for x, w in ((80, 50), (150, 44), (215, 52), (680, 48), (745, 54), (815, 46), (1000, 50), (1070, 48)): b += casa(x, 226, w, 28)
ch = 430
b += f'<rect x="{ch}" y="160" width="120" height="66" fill="{WALL}"/>'
b += f'<path d="M{ch-8} 162 L{ch+60} 128 L{ch+128} 162 Z" fill="#4f7f6d"/>'
for tx_ in (ch+8, ch+84):
    b += f'<rect x="{tx_}" y="118" width="28" height="44" fill="{WALL}"/><path d="M{tx_-3} 120 Q{tx_+14} 86 {tx_+31} 120 Z" fill="#4f7f6d"/>'
    b += f'<path d="M{tx_+14} 98 L{tx_+14} 84 M{tx_+8} 90 L{tx_+20} 90" stroke="#c9a24a" stroke-width="2.5"/>'
b += f'<path d="M{ch+48} 226 L{ch+48} 200 Q{ch+60} 186 {ch+72} 200 L{ch+72} 226 Z" fill="#6b4a36"/>'
for x in (370, 600, 640, 930, 1150, 30): b += copac(x, 224, 16)
b += f'<rect x="0" y="232" width="{W}" height="{H-232}" fill="#9cc6e6"/>'
for x, y_, w in ((120, 248, 160), (520, 262, 220), (880, 252, 140), (300, 278, 120), (980, 284, 170)):
    b += f'<rect x="{x}" y="{y_}" width="{w}" height="3" rx="1.5" fill="#fff" opacity=".7"/>'
b += '<path d="M640 232 L640 262 M700 232 L700 262 M760 232 L760 262" stroke="#7a4e3a" stroke-width="4"/><rect x="620" y="238" width="170" height="8" fill="#a8734f"/>'
for x in (20, 46, 70, 1120, 1146, 1175):
    b += f'<path d="M{x} 300 Q{x-4} 268 {x+2} 248" stroke="#4f9170" stroke-width="3" fill="none"/><ellipse cx="{x+2}" cy="250" rx="3" ry="8" fill="#7a4e3a"/>'
O["falticeni"] = svg(b, "Fălticeni, ilustrație: lacul Nada Florilor și orașul pe mal")

# ---------------- Câmpulung Moldovenesc: Rarăul cu Pietrele Doamnei, brazi, râul Moldova, case de lemn
b = soare(1060, 66, 30) + nor(250, 60, .9) + nor(640, 44, .8)
b += '<path d="M0 300 L0 200 L180 130 L330 170 L470 70 L560 92 L640 58 L760 120 L900 96 L1040 150 L1200 120 L1200 300 Z" fill="#b9d6c6"/>'
for x, h_, w in ((520, 64, 26), (556, 80, 30), (596, 58, 24)):
    b += f'<path d="M{x-w/2:.0f} {100} L{x-w/2+4:.0f} {100-h_} Q{x} {100-h_-12} {x+w/2-3:.0f} {100-h_} L{x+w/2:.0f} {100} Z" fill="#a3aab1"/>'
    b += f'<path d="M{x-3} {100-h_+6} L{x-3} {96}" stroke="#8a9198" stroke-width="2"/>'
b += '<path d="M0 300 L0 210 L160 170 L300 196 L430 150 L620 182 L760 160 L930 190 L1080 168 L1200 186 L1200 300 Z" fill="#8fbfa6"/>'
for i in range(26):
    x = 20 + i * 46 + random.randint(-10, 10); y = 214 + random.randint(-12, 10)
    b += brad(x, y, random.randint(42, 60), random.choice(("#2f6b4f", "#3a7a5a", "#285e45")))
b += f'<rect x="0" y="226" width="{W}" height="{H-226}" fill="{G3}"/>'
b += '<path d="M0 276 Q300 250 600 268 Q900 286 1200 262 L1200 286 Q900 306 600 288 Q300 270 0 296 Z" fill="#9cc6e6"/>'
for x, w in ((120, 50), (260, 46), (700, 52), (830, 48), (960, 50)): b += casa(x, 254, w, 30, roof="#5e3b2c", wall="#d9b48a")
for x in (60, 200, 360, 1100, 1160): b += brad(x, 256, 46)
O["campulung"] = svg(b, "Câmpulung Moldovenesc, ilustrație: Rarăul cu Pietrele Doamnei, brazi și râul Moldova")

# ---------------- Vatra Dornei: munții, telescaunul, Cazinoul în parc
b = soare(160, 70, 30) + nor(480, 56, .9) + nor(1000, 64)
b += '<path d="M0 300 L0 150 L140 110 L300 140 L460 60 L620 120 L760 80 L900 128 L1060 70 L1200 118 L1200 300 Z" fill="#b9d6c6"/>'
b += '<path d="M0 300 L0 190 L200 160 L380 186 L560 140 L760 176 L960 150 L1200 180 L1200 300 Z" fill="#8fbfa6"/>'
b += '<path d="M690 236 L1130 84" stroke="#3b4148" stroke-width="2"/>'
for t in (0.2, 0.45, 0.7):
    x = 690 + t * 440; y = 236 - t * 152
    b += f'<path d="M{x:.0f} {y:.0f} L{x:.0f} {y+14:.0f}" stroke="#3b4148" stroke-width="2"/><rect x="{x-8:.0f}" y="{y+13:.0f}" width="16" height="7" rx="2" fill="#c0583a"/>'
for x in (760, 940, 1100): b += f'<path d="M{x} {236-(x-690)*0.345:.0f} L{x-6} {260} M{x} {236-(x-690)*0.345:.0f} L{x+6} {260}" stroke="#6b7076" stroke-width="3"/>'
for i in range(20):
    x = 30 + i * 60 + random.randint(-12, 12)
    b += brad(x, 214 + random.randint(-8, 8), random.randint(40, 56), random.choice(("#2f6b4f", "#3a7a5a")))
b += f'<rect x="0" y="232" width="{W}" height="{H-232}" fill="#7dba97"/>'
cz, cy = 380, 262
b += f'<rect x="{cz}" y="{cy-58}" width="300" height="58" fill="#f3e2b5"/><rect x="{cz}" y="{cy-62}" width="300" height="6" fill="#e2cc95"/>'
b += f'<rect x="{cz+110}" y="{cy-92}" width="80" height="92" fill="#f6e7c0"/><path d="M{cz+104} {cy-90} Q{cz+150} {cy-140} {cz+196} {cy-90} Z" fill="#5f8f86"/>'
b += f'<path d="M{cz+150} {cy-128} L{cz+150} {cy-142}" stroke="#c9a24a" stroke-width="3"/>'
for i in range(10):
    x = cz + 12 + i * 29
    if cz + 104 < x < cz + 190: continue
    b += f'<path d="M{x} {cy-14} L{x} {cy-38} Q{x+6} {cy-46} {x+12} {cy-38} L{x+12} {cy-14} Z" fill="{WIN}"/>'
for i in range(3): b += f'<path d="M{cz+122+i*20} {cy-20} L{cz+122+i*20} {cy-58} Q{cz+130+i*20} {cy-68} {cz+138+i*20} {cy-58} L{cz+138+i*20} {cy-20} Z" fill="{WIN}"/>'
b += f'<rect x="{cz+136}" y="{cy-20}" width="28" height="20" fill="#6b4a36"/>'
b += f'<rect x="0" y="{cy}" width="{W}" height="{H-cy}" fill="#5a9e7a"/><path d="M{cz+130} {H} L{cz+140} {cy} L{cz+160} {cy} L{cz+170} {H} Z" fill="#e8d9a0"/>'
for x in (60, 130, 250, 320, 740, 820, 900, 1120): b += copac(x, 270, 18, random.choice(("#4f9170", "#3f8462")))
O["vatradornei"] = svg(b, "Vatra Dornei, ilustrație: munții, telescaunul și Cazinoul în parc")

for k, v in O.items():
    open(os.path.join(OUT, k + ".svg"), "w", encoding="utf-8").write(v)
    print(k, len(v))
