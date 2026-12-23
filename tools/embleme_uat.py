"""Stema fiecărei localități (municipiu, oraș, comună, sector), de pe Wikimedia Commons.

    python tools/embleme_uat.py [--fara-urcare]

Fișierul: proprietatea P94 din Wikidata, legată prin codul SIRUTA; dacă lipsește, stema din articolul localității de pe
Wikipedia în română, doar dacă numele fișierului spune și „stemă/CoA”, și numele localității. Stemele istorice (interbelice,
comuniste) nu se iau. Imaginile (WebP, cel mult 160 px) merg direct pe hosting, în accessinfo/assets/steme/<județ>/<localitate>.webp,
iar în depozit rămâne doar lista surse/uat/steme.json (fișierul, autorul, licența); pe județe, lista ajunge în assets/steme/<județ>.json.
"""
import glob
import io
import json
import os
import re
import sys
import time
import unicodedata
from urllib.parse import quote, unquote

import requests
from PIL import Image

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
LISTA = os.path.join(RAD, "surse", "uat", "steme.json")
UA = {"User-Agent": "MonitorLocal/1.0 (https://monitor.accessinfo.ro; contact@radautiulcivic.ro)"}
# verificate pe planșă la 23.12.2026: fișierul legat de localitate nu e stema ei (hartă, sigiliu, fotografie)
NU_E_STEMA = {"arad/plescuta", "valcea/tetoiu", "galati/liesti", "vrancea/marasesti"}
S = requests.Session()
S.headers.update(UA)
VECHI = re.compile(r"interbelic|interwar|comunis|communis|\brsr\b|\brpr\b|socialis|istoric|histor|19[2-8]\d|austr|hungar|habsburg|\bold\b|veche|kingdom|regat", re.I)
STEMA = re.compile(r"\bcoa\b|stem[aă]|coat[ _]of[ _]arms|wappen|blason|escut", re.I)
Q = "SELECT ?s ?u ?img ?art WHERE { ?u wdt:P843 ?s . OPTIONAL { ?u wdt:P94 ?img } OPTIONAL { ?art schema:about ?u ; schema:isPartOf <https://ro.wikipedia.org/> } }"


def norm(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower()).split())


def cere(url, **k):
    r = None
    for i in range(6):
        try:
            r = S.get(url, timeout=120, **k)
            if r.status_code == 200:
                return r
            if r.status_code == 404:
                break
        except requests.RequestException as e:
            print("reîncerc:", type(e).__name__)
        time.sleep(8 * (i + 1))
    raise RuntimeError(f"{url[:90]}: {r.status_code if r is not None else 'fără răspuns'}")


def loturi(L, n):
    L = list(L)
    return [L[i:i + n] for i in range(0, len(L), n)]


def api(gazda, **p):
    return cere(f"https://{gazda}/w/api.php", params=dict(p, action="query", format="json", formatversion=2)).json()["query"]


def alege(imagini):
    L = [i for i in dict.fromkeys(imagini) if not VECHI.search(i)]
    return sorted(L, key=lambda i: (not i.lower().endswith(".svg"), len(i)))[0] if L else None


def din_wikipedia(lipsa):
    """{siruta: fișier} din articolele de pe ro.wikipedia.org, pentru localitățile fără P94."""
    out, titluri = {}, {x["art"]: k for k, x in lipsa.items() if x.get("art")}
    for lot in loturi(titluri, 40):
        cont = {}
        while True:
            q = cere("https://ro.wikipedia.org/w/api.php", params=dict({"action": "query", "format": "json", "formatversion": 2, "prop": "images", "imlimit": "max", "titles": "|".join(lot)}, **cont)).json()
            for p in q.get("query", {}).get("pages", []):
                k = titluri.get(p["title"])
                for im in p.get("images") or []:
                    f = im["title"].split(":", 1)[1]
                    if k and STEMA.search(f) and norm(lipsa[k]["nume"]) in norm(f):
                        out.setdefault(k, []).append(f)
            if "continue" not in q:
                break
            cont = q["continue"]
        time.sleep(0.5)
    return {k: alege(v) for k, v in out.items() if alege(v)}


def fara_marcaje(fis, judet):
    """Numele localității rămas din numele fișierului: „ROU SV Vicovu de Sus CoA.png” -> „vicovu de sus”."""
    t = re.sub(r"\.\w{3,4}$", "", fis)
    t = re.sub(r"\b(actual|current|new|propus[aă]?|v?\d+)\b|[()]", " ", t, flags=re.I)
    t = re.sub(r"^\W*(ROU?|Romania)\b[\s_]*([A-Z]{1,2}\b)?", " ", t)
    t = norm(re.sub(r"_", " ", t))
    t = re.sub(r"\b(coa\d*|coats? of arms|arms|stema|stemei|comunei|comuna|orasului|orasul|orasul|oras|municipiului|municipiul|judetul(ui)?|county|romania|din|of|svg|jud)\b", " ", t)
    return " ".join(w for w in t.split() if w not in norm(judet).split() or len(t.split()) == 1)


def din_categorii(U, are):
    """{siruta: fișier} din categoriile „Coats of arms of cities and communes of X County”, doar la potrivire exactă de nume în județ."""
    with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
        J = {j["slug"]: j["nume"] for j in json.load(f)["judete"]}
    out, nepotrivite = {}, 0
    for j, nume in J.items():
        F, lipsa = [], {}
        for k, u in U.items():
            if u["j"] == j and k not in are:
                lipsa.setdefault(norm(u["nume"]), []).append(k)
        for pre in ("Coats", "SVG coats"):
            cont = {}
            while lipsa:
                q = cere("https://commons.wikimedia.org/w/api.php", params=dict({"action": "query", "format": "json", "formatversion": 2, "list": "categorymembers", "cmtype": "file", "cmlimit": 500,
                         "cmtitle": f"Category:{pre} of arms of cities and communes of {nume} County"}, **cont)).json()
                F += [x["title"].split(":", 1)[1] for x in (q.get("query") or {}).get("categorymembers", [])]
                if "continue" not in q:
                    break
                cont = q["continue"]
        pot = {}
        for f in F:
            if VECHI.search(f):
                continue
            ks = lipsa.get(fara_marcaje(f, nume)) or []
            if len(ks) == 1:   # două localități cu același nume în județ: nu ghicim
                pot.setdefault(ks[0], []).append(f)
            else:
                nepotrivite += 1
        out.update({k: alege(v) for k, v in pot.items() if alege(v)})
        if F:
            print(f"  {nume}: {len(F)} fișiere, {len(pot)} steme noi, {len(lipsa) - len(pot)} localități rămase")
        time.sleep(0.3)
    print("fișiere fără localitate nouă (deja luate, istorice sau cu alt nume):", nepotrivite)
    return out


def main():
    urca = "--fara-urcare" not in sys.argv
    U = {}
    for f in glob.glob(os.path.join(RAD, "surse", "judete", "*.json")):
        j = os.path.basename(f)[:-5]
        if j in ("index", "consilii-judetene"):
            continue
        with open(f, encoding="utf-8") as fh:
            for u in json.load(fh).get("uat") or []:
                U[u["siruta"]] = {"j": j, "slug": u["slug"], "nume": u["nume"], "tip": u["tip"], "img": [], "art": None}
    for b in cere("https://query.wikidata.org/sparql", params={"query": Q, "format": "json"}).json()["results"]["bindings"]:
        u = U.get(b["s"]["value"].strip())
        if not u:
            continue
        if "img" in b:
            u["img"].append(unquote(b["img"]["value"].rsplit("/", 1)[-1]).replace("_", " "))
        if "art" in b:
            u["art"] = unquote(b["art"]["value"].rsplit("/wiki/", 1)[-1]).replace("_", " ")
    ales = {k: (alege(u["img"]), "wikidata") for k, u in U.items() if alege(u["img"])}
    print("din Wikidata:", len(ales), "din", len(U))
    W = din_wikipedia({k: u for k, u in U.items() if k not in ales})
    ales.update({k: (f, "ro.wikipedia") for k, f in W.items()})
    print("din Wikipedia:", len(W))
    K = din_categorii(U, ales)
    ales.update({k: (f, "categoria de pe Commons") for k, f in K.items()})
    print("din categoriile Commons:", len(K))
    folosit = {}
    for k, (f, _s) in ales.items():
        folosit.setdefault(f, []).append(k)
    for f, ks in folosit.items():   # aceeași stemă la mai multe localități: e a altcuiva (a județului, a orașului vecin)
        if len(ks) > 1:
            print("aceeași imagine la mai multe, sărită:", f, [U[k]["nume"] for k in ks][:5])
            for k in ks:
                ales.pop(k)
    M = {}
    for lot in loturi(sorted({f for f, _ in ales.values()}), 50):
        q = api("commons.wikimedia.org", titles="|".join("File:" + f for f in lot), prop="imageinfo", iiprop="url|extmetadata", iiurlwidth=250)
        inapoi = {n["to"]: n["from"] for n in q.get("normalized", [])}
        for p in q.get("pages", []):
            if p.get("imageinfo"):
                M[inapoi.get(p["title"], p["title"]).split(":", 1)[1]] = p["imageinfo"][0]
        time.sleep(0.5)
    vechi = {}
    if os.path.exists(LISTA):
        with open(LISTA, encoding="utf-8") as fh:
            vechi = json.load(fh)["steme"]
    out, gata, esec = {}, {}, 0
    for k, (f, sursa) in sorted(ales.items(), key=lambda x: (U[x[0]]["j"], U[x[0]]["slug"])):
        u, m = U[k], M.get(f)
        if f"{u['j']}/{u['slug']}" in NU_E_STEMA:
            continue
        if not m:   # fișier doar pe Wikipedia (fără licență liberă) sau șters
            continue
        e = m.get("extmetadata") or {}
        cheie = f"{u['j']}/{u['slug']}"
        x = {"fisier": f, "licenta": (e.get("LicenseShortName") or {}).get("value"), "sursa": sursa,
             "autor": " ".join(re.sub(r"<[^>]+>", " ", (e.get("Artist") or {}).get("value") or "").split())[:100]}
        if vechi.get(cheie, {}).get("fisier") == f:   # urcată deja
            out[cheie] = x
            continue
        try:
            im = Image.open(io.BytesIO(cere(m.get("thumburl") or m["url"]).content)).convert("RGBA")
            im = im.crop(im.getbbox())
            im.thumbnail((160, 160))
            b = io.BytesIO()
            im.save(b, "WEBP", quality=82, method=6)
            gata[cheie], out[cheie] = b.getvalue(), x
        except Exception as ex:   # noqa: BLE001
            esec += 1
            print("eșec:", cheie, f, str(ex)[:80])
        time.sleep(0.25)
    print(len(out), "steme;", len(gata), "noi,", round(sum(map(len, gata.values())) / 1048576, 1), "MB; eșecuri:", esec)
    tip = {}
    for u in U.values():
        t = tip.setdefault(u["tip"], [0, 0])
        t[1] += 1
        t[0] += f"{u['j']}/{u['slug']}" in out
    print("pe tipuri (au stemă, total):", tip)
    print("municipii și sectoare fără stemă:", sorted(u["nume"] for u in U.values() if u["tip"] in ("municipiu", "sector") and f"{u['j']}/{u['slug']}" not in out))
    if gata:   # planșă de control
        ks = [k for k in sorted(gata) if k.startswith(("bucuresti/", "suceava/"))] + sorted(gata)[::max(1, len(gata) // 60)]
        pl = Image.new("RGB", (12 * 110, (min(len(ks), 180) + 11) // 12 * 125), "white")
        for i, k in enumerate(ks[:180]):
            im = Image.open(io.BytesIO(gata[k])).convert("RGBA")
            im.thumbnail((100, 110))
            pl.paste(im, (i % 12 * 110 + 5, i // 12 * 125 + 5), im)
        pl.save("plansa.png")
        print("ordinea pe planșă:", " ".join(ks[:180]))
    if urca:
        from monitor_colector.intern_ftp import Intern
        with Intern() as I:
            for k, b in gata.items():
                I.scrie(f"accessinfo/assets/steme/{k}.webp", b)
            pe = {}
            for k, x in out.items():
                j, s = k.split("/")
                pe.setdefault(j, {})[s] = [x["fisier"], x["autor"], x["licenta"]]
            for j, x in pe.items():
                I.scrie(f"accessinfo/assets/steme/{j}.json", x)
    with open(LISTA, "w", encoding="utf-8") as fh:
        json.dump({"_despre": "Stemele localităților, de pe Wikimedia Commons (tools/embleme_uat.py). Imaginile sunt doar pe hosting: accessinfo/assets/steme/<județ>/<localitate>.webp.",
                   "steme": dict(sorted(out.items()))}, fh, ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
