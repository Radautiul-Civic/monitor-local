"""Hărțile județelor, din limitele administrative geo-spatial.org / ANCPI (CC BY-SA 4.0): site/assets/harti/<județ>.json
(conturul județului și fiecare localitate, ca trasee SVG) și site/assets/harti/romania.json (toate județele, într-un singur sistem).

    git clone --depth 1 https://github.com/National-Youth-Foundation/harta-romania-uat
    python tools/harti_judete.py <dosarul clonat>

Localitățile se leagă de listele noastre prin codul SIRUTA. Arcele comune se simplifică o singură dată, deci vecinii rămân lipiți.
"""
import glob
import json
import math
import os
import sys

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IES = os.path.join(RAD, "site", "assets", "harti")
K = math.cos(math.radians(45.9))


def dp(P, tol):
    """Douglas-Peucker; capetele arcului rămân pe loc."""
    if len(P) < 3:
        return P
    tine, st = {0, len(P) - 1}, [(0, len(P) - 1)]
    if P[0] == P[-1]:   # insulă: o tăiem în două, ca să nu dispară
        m = max(range(len(P)), key=lambda i: (P[i][0] - P[0][0]) ** 2 + (P[i][1] - P[0][1]) ** 2)
        tine.add(m)
        st = [(0, m), (m, len(P) - 1)]
    while st:
        a, b = st.pop()
        (x1, y1), (x2, y2) = P[a], P[b]
        dx, dy = x2 - x1, y2 - y1
        L, mx, mi = math.hypot(dx, dy), 0, 0
        for i in range(a + 1, b):
            x, y = P[i]
            d = abs(dy * (x - x1) - dx * (y - y1)) / L if L else math.hypot(x - x1, y - y1)
            if d > mx:
                mx, mi = d, i
        if mx > tol:
            tine.add(mi)
            st += [(a, mi), (mi, b)]
    return [P[i] for i in sorted(tine)]


def traseu(P, inchis=True):
    o, (px, py) = [f"M{P[0][0]} {P[0][1]}"], P[0]
    for x, y in P[1:]:
        if (x, y) == (px, py):
            continue
        o.append(f"l{x - px} {y - py}")
        px, py = x, y
    return "".join(o) + ("z" if inchis else "")


def arie(P):
    return sum(P[i][0] * P[i + 1][1] - P[i + 1][0] * P[i][1] for i in range(len(P) - 1)) / 2


def centru(P):
    a = arie(P)
    if not a:
        return [round(sum(p[i] for p in P) / len(P)) for i in (0, 1)]
    return [round(sum((P[i][k] + P[i + 1][k]) * (P[i][0] * P[i + 1][1] - P[i + 1][0] * P[i][1]) for i in range(len(P) - 1)) / (6 * a)) for k in (0, 1)]


def inele(g):
    return [r for p in (g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]) for r in p]


def leaga(ids, A):
    """Arcele de margine, înnodate în contururi închise."""
    st, B = {}, {i: A[i] for i in ids}
    for i, P in B.items():
        st.setdefault(P[0], []).append(i)
        st.setdefault(P[-1], []).append(i)
    C = []
    while B:
        i, P = B.popitem()
        P = list(P)
        while P[0] != P[-1]:
            j = next((k for k in st.get(P[-1], []) if k in B), None)
            if j is None:
                break
            Q = B.pop(j)
            P += Q[1:] if Q[0] == P[-1] else Q[::-1][1:]
        C.append(P)
    return C


def harta(G, arce, latime, tol):
    """G: [(cheie, geometrie)]. Întoarce (l, h, [(cheie, traseu, centru)], contur)."""
    nr = {}
    for _, g in G:
        for r in inele(g):
            for a in r:
                i = a if a >= 0 else ~a
                nr[i] = nr.get(i, 0) + 1
    X = [x for i in nr for x, _ in arce[i]]
    Y = [y for i in nr for _, y in arce[i]]
    x0, y1, s = min(X), max(Y), latime / (max(X) - min(X))
    A = {i: [(round((x - x0) * s), round((y1 - y) * s)) for x, y in dp(arce[i], tol / s)] for i in nr}
    out = []
    for k, g in G:
        R = []
        for r in inele(g):
            P = []
            for a in r:
                Q = A[a] if a >= 0 else A[~a][::-1]
                P += Q if not P else Q[1:]
            R.append(P)
        out.append((k, "".join(traseu(P) for P in R if len(P) > 3), centru(max(R, key=lambda P: abs(arie(P))))))
    margine = leaga([i for i, n in nr.items() if n == 1], A)
    return latime, round((y1 - min(Y)) * s), out, "".join(traseu(P, P[0] == P[-1]) for P in margine if len(P) > 3)


def main(dosar):
    with open(os.path.join(dosar, "data", "lau", "ro_admin_lau_simplified_polygon.topojson"), encoding="utf-8") as f:
        T = json.load(f)
    (sx, sy), (tx, ty) = T["transform"]["scale"], T["transform"]["translate"]
    arce = []
    for a in T["arcs"]:
        x = y = 0
        P = []
        for dx, dy in a:
            x, y = x + dx, y + dy
            P.append(((x * sx + tx) * K, y * sy + ty))
        arce.append(P)
    geo = {str(g["properties"]["natCode"]): g for g in next(iter(T["objects"].values()))["geometries"]}
    os.makedirs(IES, exist_ok=True)
    tara, tot = [], 0
    for cale in sorted(glob.glob(os.path.join(RAD, "surse", "judete", "*.json"))):
        j = os.path.basename(cale)[:-5]
        if j in ("index", "adrese-de-verificat", "consilii-judetene"):
            continue
        with open(cale, encoding="utf-8") as f:
            U = json.load(f)["uat"]
        l, h, L, c = harta([(u, geo[str(u["siruta"])]) for u in U], arce, 1600, 1.6)
        D = {"l": l, "h": h, "contur": c, "uat": [{"s": u["slug"], "c": ce, "d": d} for u, d, ce in L]}
        ies = os.path.join(IES, j + ".json")
        with open(ies, "w", encoding="utf-8") as f:
            json.dump(D, f, separators=(",", ":"))
        tot += os.path.getsize(ies)
        nr = {}
        for u in U:
            for r in inele(geo[str(u["siruta"])]):
                for a in r:
                    i = a if a >= 0 else ~a
                    nr[i] = nr.get(i, 0) + 1
        tara.append((j, {"type": "Polygon", "arcs": [[i] for i, n in nr.items() if n == 1]}))
    # țara: conturul fiecărui județ din arcele lui de margine
    X = [x for _, g in tara for r in g["arcs"] for x, _ in arce[r[0]]]
    Y = [y for _, g in tara for r in g["arcs"] for _, y in arce[r[0]]]
    x0, y1, s = min(X), max(Y), 1600 / (max(X) - min(X))
    A = {r[0]: [(round((x - x0) * s), round((y1 - y) * s)) for x, y in dp(arce[r[0]], 1.2 / s)] for _, g in tara for r in g["arcs"]}
    J = []
    for j, g in tara:
        C = [P for P in leaga([r[0] for r in g["arcs"]], A) if len(P) > 3]
        m = max(C, key=lambda P: abs(arie(P)))
        xs, ys = [p[0] for P in C for p in P], [p[1] for P in C for p in P]
        J.append({"s": j, "c": centru(m), "b": [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)], "d": "".join(traseu(P) for P in C)})
    with open(os.path.join(IES, "romania.json"), "w", encoding="utf-8") as f:
        json.dump({"l": 1600, "h": round((y1 - min(Y)) * s), "judete": J}, f, separators=(",", ":"))
    print(len(J), "județe;", round(tot / 1024), "KB în total;", round(os.path.getsize(os.path.join(IES, "romania.json")) / 1024), "KB țara")


if __name__ == "__main__":
    main(sys.argv[1])
