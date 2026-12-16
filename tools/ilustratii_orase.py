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

# ---------------- Rădăuți: Primăria (după fotografie), cu stema pe fronton, statuia lui Bogdan I, Biserica Bogdana, fațade austriece
def fatada(x, y, w, h, cul, et=2, acop="#6f7f8c", fronton=False, ornament="#fffaf0"):
    s = f'<rect x="{x}" y="{y-h}" width="{w}" height="{h}" fill="{cul}"/>'
    s += f'<rect x="{x-3}" y="{y-h-6}" width="{w+6}" height="7" fill="{ornament}"/>'
    s += f'<path d="M{x+2} {y-h-6} L{x+12} {y-h-30} L{x+w-12} {y-h-30} L{x+w-2} {y-h-6} Z" fill="{acop}"/>'
    if fronton:
        cx = x + w / 2
        s += (f'<path d="M{cx-24:.0f} {y-h-6} Q{cx-24:.0f} {y-h-26} {cx-11:.0f} {y-h-28} L{cx-7:.0f} {y-h-38} Q{cx:.0f} {y-h-48} {cx+7:.0f} {y-h-38} '
              f'L{cx+11:.0f} {y-h-28} Q{cx+24:.0f} {y-h-26} {cx+24:.0f} {y-h-6} Z" fill="{cul}"/><circle cx="{cx:.0f}" cy="{y-h-23}" r="5" fill="{ornament}"/>')
    else:
        n = max(1, int(w // 38))
        for i in range(n): s += f'<rect x="{x + 16 + i * (w - 24) / n:.0f}" y="{y-h-24}" width="9" height="12" rx="4" fill="{ornament}"/>'
    col = max(2, int(w // 24))
    for r in range(et):
        yy = y - h + 12 + r * (h - 30) / et
        for c in range(col):
            fx = x + 8 + c * (w - 16) / col + ((w - 16) / col - 10) / 2
            s += f'<path d="M{fx:.0f} {yy+18:.0f} L{fx:.0f} {yy+5:.0f} Q{fx+5:.0f} {yy-1:.0f} {fx+10:.0f} {yy+5:.0f} L{fx+10:.0f} {yy+18:.0f} Z" fill="{WIN}"/>'
    s += f'<rect x="{x}" y="{y-20}" width="{w}" height="3" fill="{ornament}"/>'
    n = max(1, int(w // 30))
    for c in range(n):
        dx = x + 8 + c * (w - 16) / n + ((w - 16) / n - 14) / 2
        s += f'<path d="M{dx:.0f} {y} L{dx:.0f} {y-11} Q{dx+7:.0f} {y-17} {dx+14:.0f} {y-11} L{dx+14:.0f} {y} Z" fill="#6b4a36" opacity=".85"/>'
    return s
def felinar(x, y):
    return (f'<rect x="{x-1.5}" y="{y-42}" width="3" height="42" fill="#3b4148"/><path d="M{x-6} {y-42} L{x+6} {y-42} L{x+4} {y-52} L{x-4} {y-52} Z" fill="#3b4148"/>'
            f'<rect x="{x-3}" y="{y-50}" width="6" height="7" fill="#ffe7a3"/>')
def stema(cx, cy, s=1.0):
    # stema municipiului, simplificată: scut negru cu capul de bour auriu, steaua între coarne, coroana murală argintie
    g = f'<g transform="translate({cx} {cy}) scale({s})">'
    g += '<path d="M-11 -7 L-11 -12 L-8 -12 L-8 -10 L-5 -10 L-5 -13 L-2 -13 L-2 -10 L2 -10 L2 -13 L5 -13 L5 -10 L8 -10 L8 -12 L11 -12 L11 -7 Z" fill="#c9ccd1"/>'
    g += '<path d="M-11 -6 L11 -6 L11 6 Q11 14 0 18 Q-11 14 -11 6 Z" fill="#222"/>'
    g += '<path d="M-6 -1 Q-8 -5 -5 -6 Q-4 -3 -3 -2 L3 -2 Q4 -3 5 -6 Q8 -5 6 -1 L4 0 L4 7 Q4 11 0 12 Q-4 11 -4 7 L-4 0 Z" fill="#f2c230"/>'
    g += '<path d="M0 -5.5 L0.9 -3.6 L2.8 -3.4 L1.4 -2.2 L1.8 -0.3 L0 -1.3 L-1.8 -0.3 L-1.4 -2.2 L-2.8 -3.4 L-0.9 -3.6 Z" fill="#f2c230"/>'
    return g + "</g>"
def molid(x, y, h=90, cul="#2e5d50"):
    s = ""
    for i in range(5):
        w = h * (0.12 + i * 0.06); yy = y - h + i * h * 0.17
        s += f'<path d="M{x} {yy:.0f} L{x+w:.0f} {yy+h*0.26:.0f} L{x-w:.0f} {yy+h*0.26:.0f} Z" fill="{cul}"/>'
    return s + f'<rect x="{x-2}" y="{y-6}" width="4" height="8" fill="{ROOF2}"/>'

b = soare(860, 52, 26) + nor(140, 56, .9) + nor(520, 40, .8) + nor(1110, 70, .8)
b += val(204, 10, 6, G1, 0.3, 10) + val(226, 7, 8, G2, 1.2)
y0 = 262
# stânga: Biserica Bogdana, cu clopotnița
bx, by = 70, 240
b += f'<rect x="{bx}" y="{by-30}" width="96" height="30" fill="{WALL}"/>'
b += f'<path d="M{bx+96} {by-30} Q{bx+118} {by-30} {bx+118} {by-12} L{bx+118} {by} L{bx+96} {by} Z" fill="{WALL2}"/>'
b += f'<path d="M{bx-8} {by-28} L{bx+18} {by-64} L{bx+100} {by-64} L{bx+128} {by-28} Z" fill="{ROOF2}"/>'
b += f'<path d="M{bx+58} {by-64} L{bx+58} {by-76} M{bx+53} {by-71} L{bx+63} {by-71}" stroke="#c9a24a" stroke-width="2.5"/>'
for i in range(3): b += f'<path d="M{bx+16+i*26} {by-7} L{bx+16+i*26} {by-18} Q{bx+20+i*26} {by-23} {bx+24+i*26} {by-18} L{bx+24+i*26} {by-7} Z" fill="{WIN}"/>'
tx = 24
b += f'<rect x="{tx}" y="{by-50}" width="26" height="50" fill="{WALL}"/><path d="M{tx-5} {by-49} L{tx+13} {by-78} L{tx+31} {by-49} Z" fill="{ROOF2}"/>'
b += f'<path d="M{tx+13} {by-78} L{tx+13} {by-89} M{tx+8} {by-85} L{tx+18} {by-85}" stroke="#c9a24a" stroke-width="2.5"/>'
b += plop(206, 242, 64)
# fațade austriece lângă primărie
b += fatada(226, y0, 76, 96, "#f0c9b8", 2)
b += fatada(304, y0, 72, 104, "#f2d27a", 3, fronton=True)
# Primăria: bej, parter cu bosaje, ferestre cu frontoane triunghiulare, rezalit central cu intrare în arc, coloane, balcon și stema pe fronton
px, pw, ph = 384, 400, 128
CREM, CREM2, SOCLU, ORN = "#efe2c0", "#e6d5ab", "#e9cbb6", "#faf4e2"
b += f'<rect x="{px}" y="{y0-ph}" width="{pw}" height="{ph}" fill="{CREM}"/>'
b += f'<rect x="{px}" y="{y0-58}" width="{pw}" height="58" fill="{SOCLU}"/>'
for i in range(1, 5): b += f'<rect x="{px}" y="{y0-58+i*11.5:.0f}" width="{pw}" height="1.5" fill="#d8b49e"/>'
b += f'<rect x="{px-4}" y="{y0-ph-8}" width="{pw+8}" height="9" fill="{ORN}"/><rect x="{px}" y="{y0-62}" width="{pw}" height="5" fill="{ORN}"/>'
# rezalitele laterale și cel central
for rx, rw in ((px, 52), (px + pw - 52, 52)):
    b += f'<rect x="{rx}" y="{y0-ph-6}" width="{rw}" height="{ph-58+6}" fill="{CREM2}"/>'
    b += f'<path d="M{rx-3} {y0-ph-8} L{rx+rw/2:.0f} {y0-ph-24} L{rx+rw+3} {y0-ph-8} Z" fill="{ORN}"/>'
cx0, cw = px + pw / 2 - 58, 116
b += f'<rect x="{cx0:.0f}" y="{y0-ph-14}" width="{cw}" height="{ph+14}" fill="{CREM2}"/>'
b += f'<path d="M{cx0-4:.0f} {y0-ph-12} Q{cx0+cw/2:.0f} {y0-ph-58} {cx0+cw+4:.0f} {y0-ph-12} Z" fill="{CREM}"/>'
b += f'<path d="M{cx0-4:.0f} {y0-ph-12} Q{cx0+cw/2:.0f} {y0-ph-58} {cx0+cw+4:.0f} {y0-ph-12}" fill="none" stroke="{ORN}" stroke-width="4"/>'
b += stema(px + pw / 2, y0 - ph - 30, 1.05)
# ferestrele etajului, cu frontoane triunghiulare
def fer(x, y, w=18, h=30):
    return (f'<path d="M{x-3} {y-3} L{x+w/2:.0f} {y-12} L{x+w+3} {y-3} Z" fill="{ORN}"/><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{WIN}"/>'
            f'<rect x="{x+w/2-0.75:.1f}" y="{y}" width="1.5" height="{h}" fill="{ORN}"/><rect x="{x-2}" y="{y+h}" width="{w+4}" height="3" fill="{ORN}"/>')
ys = y0 - ph + 22
for x in (px + 17, px + 70, px + 106, px + 142, px + pw - 160, px + pw - 124, px + pw - 88, px + pw - 35):
    b += fer(x, ys)
b += fer(px + pw / 2 - 10, ys - 2, 20, 34)
for x in (px + 17, px + 70, px + 106, px + 142, px + pw - 160, px + pw - 124, px + pw - 88, px + pw - 35):
    b += f'<rect x="{x}" y="{y0-50}" width="18" height="30" rx="2" fill="{WIN}" opacity=".9"/>'
# intrarea: arc, două coloane, balcon cu grilaj
dx0 = px + pw / 2
b += f'<rect x="{dx0-30:.0f}" y="{y0-62}" width="60" height="8" fill="{ORN}"/>'
for i in range(9): b += f'<rect x="{dx0-28+i*7:.0f}" y="{y0-74}" width="1.5" height="12" fill="#3b4148"/>'
b += f'<rect x="{dx0-30:.0f}" y="{y0-75}" width="60" height="2" fill="#3b4148"/>'
b += f'<rect x="{dx0-30:.0f}" y="{y0-54}" width="7" height="54" fill="#fbf7ec"/><rect x="{dx0+23:.0f}" y="{y0-54}" width="7" height="54" fill="#fbf7ec"/>'
b += f'<path d="M{dx0-14:.0f} {y0} L{dx0-14:.0f} {y0-30} Q{dx0:.0f} {y0-48} {dx0+14:.0f} {y0-30} L{dx0+14:.0f} {y0} Z" fill="#6b4a36"/>'
b += f'<path d="M{dx0-1:.0f} {y0-40} L{dx0-1:.0f} {y0}" stroke="#4e3527" stroke-width="2"/>'
# steagul
b += f'<path d="M{dx0+40:.0f} {y0-70} L{dx0+62:.0f} {y0-100}" stroke="#3b4148" stroke-width="2"/>'
b += f'<path d="M{dx0+62:.0f} {y0-100} L{dx0+74:.0f} {y0-92} L{dx0+66:.0f} {y0-82} L{dx0+54:.0f} {y0-90} Z" fill="#f2c230"/>'
b += f'<path d="M{dx0+62:.0f} {y0-100} L{dx0+66:.0f} {y0-97.3:.1f} L{dx0+58:.0f} {y0-87.3:.1f} L{dx0+54:.0f} {y0-90} Z" fill="#1f4e9c"/>'
b += f'<path d="M{dx0+70:.0f} {y0-94.7:.1f} L{dx0+74:.0f} {y0-92} L{dx0+66:.0f} {y0-82} L{dx0+62:.0f} {y0-84.7:.1f} Z" fill="#c9342e"/>'
# cei doi brazi din fața primăriei
b += molid(px + pw / 2 - 96, y0 + 2, 108) + molid(px + pw / 2 + 98, y0 + 2, 100)
# dreapta: o fațadă, apoi statuia lui Bogdan I în parc (pilon alb cu stemă și steag, călărețul alb, soclu de piatră)
b += fatada(790, y0, 70, 92, "#cddff0", 2)
for x in (880, 1176): b += copac(x, 246, 18, "#3f8462")
b += f'<path d="M870 {y0} L870 236 Q1030 224 1200 232 L1200 {y0} Z" fill="#9fcc8a"/>'
sx = 1020
b += f'<path d="M{sx+18} {y0-36} L{sx+22} {y0-190} L{sx+31} {y0-206} L{sx+40} {y0-190} L{sx+44} {y0-36} Z" fill="#f6f3ec"/>'
b += f'<path d="M{sx+31} {y0-206} L{sx+40} {y0-190} L{sx+44} {y0-36} L{sx+36} {y0-36} Z" fill="#e4dfd3"/>'
b += f'<path d="M{sx+27} {y0-172} L{sx+35} {y0-172} L{sx+35} {y0-163} Q{sx+31} {y0-158} {sx+27} {y0-163} Z" fill="#d8c48a"/>'
b += f'<path d="M{sx+31} {y0-206} L{sx+31} {y0-236}" stroke="#3b4148" stroke-width="2"/>'
b += f'<rect x="{sx+31}" y="{y0-236}" width="7" height="14" fill="#1f4e9c"/><rect x="{sx+38}" y="{y0-236}" width="7" height="14" fill="#f2c230"/><rect x="{sx+45}" y="{y0-236}" width="7" height="14" fill="#c9342e"/>'
b += f'<path d="M{sx+44} {y0-36} L{sx+44} {y0-110} Q{sx+70} {y0-90} {sx+76} {y0-36} Z" fill="#ebe6da"/>'
b += f'<rect x="{sx-62}" y="{y0-36}" width="146" height="36" fill="#dccbab"/>'
for i in range(1, 3): b += f'<rect x="{sx-62}" y="{y0-36+i*12}" width="146" height="1.5" fill="#c9b48e"/>'
for i in range(3): b += f'<rect x="{sx+50}" y="{y0-28+i*8}" width="{28-i*6}" height="2" fill="#8d7a5c"/>'
# călărețul: calul pășind spre stânga, Bogdan cu mâna ridicată
hx, hy = sx - 10, y0 - 36
b += (f'<g transform="translate({hx} {hy}) scale(-1.05 1.05)" fill="#f4f1ea" stroke="#c9c2b3" stroke-width="1.2">'
      '<path d="M-24 -32 Q-26 -42 -15 -44 L16 -44 Q27 -44 28 -34 L28 -26 Q26 -19 16 -19 L-15 -19 Q-26 -19 -24 -32 Z"/>'
      '<path d="M16 -42 L26 -62 Q29 -68 35 -66 L41 -59 Q43 -55 39 -53 L32 -53 L24 -37 Z"/>'
      '<rect x="-21" y="-23" width="6" height="23" rx="2"/><rect x="-11" y="-23" width="6" height="23" rx="2"/><rect x="13" y="-23" width="6" height="23" rx="2" transform="rotate(-12 16 -23)"/><rect x="22" y="-23" width="6" height="23" rx="2"/>'
      '<path d="M-24 -36 Q-36 -32 -34 -12 Q-30 -24 -25 -28 Z"/>'
      '<path d="M-6 -44 L-4 -66 Q0 -72 6 -68 L8 -44 Z"/><circle cx="1" cy="-75" r="6"/><path d="M-3 -82 L1 -88 L5 -82 Z"/>'
      '<path d="M5 -66 L18 -80 L21 -77 L9 -62 Z"/><path d="M-4 -60 L-14 -50 L-11 -47 L-2 -55 Z"/></g>')
for x in (1105, 1150): b += plop(x, 250, 70, "#3f8462")
# strada, trotuarul, felinarele
b += f'<rect x="0" y="{y0}" width="{W}" height="{H-y0}" fill="#d9d2c2"/><rect x="0" y="{y0+12}" width="{W}" height="{H-y0-12}" fill="#9aa1a8"/>'
b += f'<path d="M0 {y0+26} L{W} {y0+26}" stroke="#eef0f2" stroke-width="2" stroke-dasharray="18 14"/>'
for x in (220, 380, 788, 866): b += felinar(x, y0 + 10)
O["radauti"] = svg(b, "Rădăuți, ilustrație: Primăria cu stema orașului, statuia lui Bogdan I, Biserica Bogdana și clădiri austriece")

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
