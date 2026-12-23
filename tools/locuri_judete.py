"""surse/locuri-judete.json: {județ: {localitate: [latitudine, longitudine, [vecinii din județ]]}}, din aceleași limite ca hărțile
(vezi tools/harti_judete.py). Pentru vreme (monitor_colector/vreme.py) și știrile din localitățile vecine.

    python tools/locuri_judete.py <dosarul clonat harta-romania-uat>
"""
import glob
import json
import os
import sys

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def arie_centru(P):
    a = cx = cy = 0
    for (x1, y1), (x2, y2) in zip(P, P[1:]):
        f = x1 * y2 - x2 * y1
        a, cx, cy = a + f, cx + (x1 + x2) * f, cy + (y1 + y2) * f
    return abs(a), (cx / (3 * a), cy / (3 * a)) if a else P[0]


def main(dosar):
    with open(os.path.join(dosar, "data", "lau", "ro_admin_lau_simplified_polygon.topojson"), encoding="utf-8") as f:
        T = json.load(f)
    (sx, sy), (tx, ty), arce = T["transform"]["scale"], T["transform"]["translate"], []
    for a in T["arcs"]:
        x = y = 0
        P = []
        for dx, dy in a:
            x, y = x + dx, y + dy
            P.append((x * sx + tx, y * sy + ty))
        arce.append(P)
    geo = {str(g["properties"]["natCode"]): g for g in next(iter(T["objects"].values()))["geometries"]}
    ies = {}
    for cale in sorted(glob.glob(os.path.join(RAD, "surse", "judete", "*.json"))):
        j = os.path.basename(cale)[:-5]
        if j in ("index", "adrese-de-verificat", "consilii-judetene"):
            continue
        with open(cale, encoding="utf-8") as f:
            U = json.load(f)["uat"]
        cine, C = {}, {}
        for u in U:
            g = geo[str(u["siruta"])]
            R = [r for p in (g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]) for r in p]
            inele = []
            for r in R:
                P = []
                for a in r:
                    cine.setdefault(a if a >= 0 else ~a, set()).add(u["slug"])
                    Q = arce[a] if a >= 0 else arce[~a][::-1]
                    P += Q[1:] if P else Q
                inele.append(P)
            C[u["slug"]] = max(map(arie_centru, inele))[1]
        V = {s: set() for s in C}
        for s in cine.values():
            for x in s:
                V[x] |= s - {x}
        ies[j] = {s: [round(la, 3), round(lo, 3), sorted(V[s])] for s, (lo, la) in C.items()}
    with open(os.path.join(RAD, "surse", "locuri-judete.json"), "w", encoding="utf-8") as f:
        json.dump(ies, f, ensure_ascii=False, separators=(",", ":"))
    print(len(ies), "județe,", sum(map(len, ies.values())), "localități")


if __name__ == "__main__":
    main(sys.argv[1])
