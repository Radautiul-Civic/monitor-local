"""Localitățile cu hotărâri, dar fără niciuna din anul în curs: unde se opresc? Doar citește, ca la colectare.

  python tools/fara_an.py <dosar> [parte/total] [un număr = atâtea, la întâmplare | județ/localitate ...]

Pentru fiecare: ce găsește colectorul acum, documentele din anul în curs pe care nu le recunoaște, paginile rămase necitite, registrul de pe alt site,
data celui mai nou document încărcat (WordPress). Rezumatul e în jurnal, fără titluri care numesc persoane; restul, într-un JSON (docs/PLAN.md, grupa c).
"""
import collections
import json
import os
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote, urlparse

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
sys.path.insert(0, os.path.join(RAD, "tools"))
from fara_hotarari import scurt  # noqa: E402
from monitor_colector import national as n  # noqa: E402

n.MAX_PAGINI, n.MAX_SECUNDE = 70, 150   # ca la colectare (fara_hotarari.py le micșorează)
SEDINTA = re.compile(r"(?:hotarar\w*|\bhcl)\b.{0,25}\bsedint|sedint\w*.{0,30}\b(?:hotarar|hcl)")   # „Hotărârile ședinței din 20.11.2026”: toate într-un document

AN = str(n.AN_VAZUT)
SUBIECT = re.compile(r"hotar|\bh\.?\s?c\.?\s?l|consili|sedint|monitor|deliberat|legislat|transparen")


def curat(t):
    """În jurnal (public) nu ajung titluri și nume de fișiere care numesc persoane: nici scrise cu cratime („Popescu-Ion-DA-2022”)."""
    s = re.sub(r"[_\-+]+", " ", t)
    return "[omis]" if n.PERSONALE.search(n.norm(s)) or n.numeste_persoana(s) or n.numeste_persoana(s.title()) or re.search(r"\b(ofert\w* .*(teren|vanz)|somati|titlu\w* executor|declarat\w*|d[ai] 20\d\d)", n.norm(s)) else t


def lista_fara_an():
    from monitor_colector.intern_ftp import Intern
    with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
        L = [j["slug"] for j in json.load(f)["judete"] if not j.get("consilii")]

    def judet(j):
        with Intern() as I:
            return [(f"{j}/{u['slug']}", max(u.get("ani") or {"?": 0})) for u in (I.json(f"accessinfo/judete/date/{j}/judet.json", None) or {}).get("uat") or []
                    if u.get("hcl") and u.get("site") and not u.get("inrolat") and not (u.get("ani") or {}).get(AN)]
    with ThreadPoolExecutor(3) as ex:
        return [x for L2 in ex.map(judet, L) for x in L2]


def una(x):
    cheie, ultimul = x
    j, s = cheie.split("/")
    u = next((y for y in n.lista(j)["uat"] if y["slug"] == s), None)
    if not u or not u.get("site"):
        return None
    c = n.Colectare(u)
    P, DOCS, PAG, wp = [], {}, {}, [0, ""]
    html0, link0, get0 = c.ses.html, c.link, c.ses.s.get

    def html(url):
        r = html0(url)
        P.append((url, len(r)))
        return r

    def link(url, t, sect, rand, pag="", an_pag=None, din_lista=False):
        k = link0(url, t, sect, rand, pag, an_pag, din_lista)
        tot = n.norm(" ".join((t, rand[:330], unquote(url))))
        if n.DOC.search(url):
            if not k and (AN in tot or an_pag == n.AN_VAZUT) and len(DOCS) < 400:
                DOCS.setdefault(url, [t[:140], rand[:200], sect[:60], pag[:60]])
        elif c.al_nostru(url) and (AN in tot or SUBIECT.search(n.norm(t + " " + unquote(urlparse(url).path)))):
            PAG.setdefault(url, t[:70])
        return k

    def get(url, **kw):
        r = get0(url, **kw)
        if "/wp-json/wp/v2/media" in url and r.status_code == 200:
            try:
                D = [m.get("date") or "" for m in r.json()]
                wp[0], wp[1] = wp[0] + len(D), max([wp[1]] + D)
            except (ValueError, AttributeError):
                pass
        return r
    c.ses.html, c.link, c.ses.s.get = html, link, get
    try:
        r = c.ruleaza()
    except Exception as e:   # noqa: BLE001
        return {"k": cheie, "site": u["site"], "ultimul": ultimul, "stare": type(e).__name__, "ani": {}, "docs": [], "pag": [], "citite": len(P)}
    citite = {re.sub(r"^https?://(www\.)?", "", a).rstrip("/") for a, _ in P}
    return {"k": cheie, "site": u["site"], "ultimul": ultimul, "stare": r["stare"], "ani": r["hcl_pe_ani"], "registru": r.get("registru"), "wp": wp, "citite": len(P), "sec": int(time.time() - c.t0),
            "coada": [(-p, a) for p, _, a in sorted(c.coada)[:40]], "nc": len(c.coada), "grupe": r.get("grupe") or [], "ex": [h for h in r["hcl"] if str(h[1]) == AN], "docs": [[a] + d for a, d in DOCS.items()],
            "noi": [d[0] for d in r["pv"][:1] + r["proiecte"][:1]], "sed": [s[0] for s in r["sedinte"][:1]],
            "pag": [[t, a, re.sub(r"^https?://(www\.)?", "", a).rstrip("/") in citite] for a, t in PAG.items()][:80], "p": P[:70]}


def fel(x):
    if x["ani"].get(AN):
        return "găsite acum"
    if any(str(g[3]) == AN for g in x.get("grupe") or []):
        return "hotărârile mai multor numere, la un loc"
    if x["stare"] != "ok" and not x["ani"]:
        return "nu se poate citi: " + re.sub(r"\(.*|\d+", "", x["stare"])[:60]
    if x.get("registru"):
        return "registru pe alt site: " + (urlparse(x["registru"]).hostname or "").split(".", 1 if "regista" in x["registru"] else 0)[-1]
    if any(re.search(r"hotarar|\bhcl", n.norm(d[1] + " " + n.nume_fisier(d[0]).replace("_", " "))) and not re.search(r"proiect|anexa", n.norm(" ".join(d[:3]))) for d in x["docs"]):
        return "are documente din an cu „hotărâre”, nerecunoscute"
    if any(SEDINTA.search(n.norm(" ".join(d[:4]))) for d in x["docs"]):
        return "hotărârile unei ședințe, toate într-un document"
    if x["nc"] and any(p >= 45 for p, _ in x["coada"]):
        return "pagini despre hotărâri rămase necitite"
    if x["docs"]:
        return "are documente din an, dar nu pare hotărâri"
    return "nicio urmă din an" if not (x["wp"][1] or "").startswith(AN) else "încarcă documente în an, fără urmă de hotărâri"


def scrie(x):
    s, f = x["site"], x["fel"]
    print(f"## {x['k']} {s} [{f}] ultimul {x['ultimul']}; ani {dict(sorted(x['ani'].items())[-3:])}; citite {x['citite']} în {x.get('sec')}s, coada {x.get('nc')}; wp {x.get('wp')}; {x.get('registru') or ''}")
    for g in [g for g in x.get("grupe") or [] if str(g[3]) == AN][:4]:
        print(f"   la un loc | {g[0]} | {curat(g[1])[:110]} > {curat(unquote(g[2]))[-70:]}")
    E = x.get("ex") or []
    for h in (E[:2] + E[len(E) // 2:len(E) // 2 + 1] + E[-1:] if f == "găsite acum" else []):
        print(f"   ex | {h[0]}/{h[1]} | {h[2]} | {curat(h[3])[:110]} > {curat(unquote(h[4]))[-70:]}")
    if f == "găsite acum":
        return
    D = sorted((d for d in x["docs"] if re.search(r"hotar|hcl|sedint", n.norm(" ".join(d)))), key=lambda d: not re.search(r"hotar|hcl", n.norm(" ".join(d))))
    for d in D[:3] + D[len(D) // 2:len(D) // 2 + 1]:
        print(f"   doc | {curat(d[1])[:70]} ~ {curat(d[2])[:90]} ~ {curat(d[3])[:30]} ~ {curat(d[4])[:30]} > {curat(unquote(d[0]))[-90:]}")
    for p, a in (x.get("coada") or [])[:3]:
        print(f"   necitit {p} {scurt(unquote(a), s)}")
    for t, a, c in [p for p in x["pag"] if AN in p[0] + p[1]][:4] + [p for p in x["pag"] if re.search("hotar|hcl", n.norm(p[0] + p[1]))][:4]:
        print(f"   pag {'citită' if c else 'necitită'} | {curat(t)[:50]} > {scurt(unquote(a), s)[:100]}")


def main():
    dosar, rest = sys.argv[1], sys.argv[2:]
    k, t = map(int, (rest.pop(0) if rest and re.fullmatch(r"\d+/\d+", rest[0]) else "1/1").split("/"))
    L = [(x, "?") for x in rest] if rest and "/" in rest[0] else lista_fara_an()
    print("fără hotărâri din", AN, ":", len(L), "| ultimul an găsit:", sorted(collections.Counter(a for _, a in L).items(), reverse=True)[:12], flush=True)
    if rest and rest[0].isdigit():
        L = random.Random(28).sample(L, min(int(rest[0]), len(L)))
    os.makedirs(dosar, exist_ok=True)
    with ThreadPoolExecutor(8) as ex:
        R = [x for x in ex.map(una, L[k - 1::t]) if x]
    for x in R:
        x["fel"] = fel(x)
    with open(os.path.join(dosar, f"fara-an-{k}.json"), "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False)
    print(len(R), "citite |", collections.Counter(x["fel"] for x in R).most_common())
    for x in sorted(R, key=lambda x: x["fel"]):
        scrie(x)


if __name__ == "__main__":
    main()
