"""Localitățile fără site oficial în surse/judete/: chiar nu au, sau nu l-am găsit? (docs/PLAN.md, grupa b)

    python tools/cauta_site.py surse <dosar>            # adresele posibile, din surse deschise -> <dosar>/candidate.json
    python tools/cauta_site.py proba <dosar> [parte/total]   # le încearcă pe rând -> <dosar>/proba-<parte>.json

Sursele: domeniile .ro văzute de Common Crawl (graful public al domeniilor), legăturile din articolele Wikipedia în română și maghiară,
primăriile din OpenStreetMap (site-ul), legăturile din paginile consiliilor județene și ale prefecturilor, adresele obișnuite.
O adresă e acceptată doar cu aceleași reguli ca la judete_lista.py: pagina numește primăria, localitatea și județul. Un site care refuză
(403, verificare anti-robot) nu se ocolește: se scrie doar că există. Nu schimbă nicio listă; rezultatul se citește de om sau de runda de dimineață.
"""
import collections
import concurrent.futures as cf
import gzip
import json
import os
import re
import socket
import sys
import time
from urllib.parse import urljoin, urlparse

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import judete_lista as jl  # noqa: E402

H = {"User-Agent": jl.UA}
ANTIROBOT = re.compile(r"captcha|imunify|one moment|just a moment|cf-chl", re.I)
STRAINE = re.compile(r"(^|\.)(wikipedia|wikimedia|wikidata|facebook|youtube|google|archive|geonames|insse|roaep|edu|gov|bing|openstreetmap|instagram|twitter|x|jupanu|citypopulation|webcitation|nepszamlalas|kia|varga|adatbank)\.\w+$")


def fara_site():
    out = []
    with open(os.path.join(jl.DIR, "index.json"), encoding="utf-8") as f:
        for j in json.load(f)["judete"]:
            if not j.get("consilii"):
                with open(os.path.join(jl.DIR, j["slug"] + ".json"), encoding="utf-8") as g:
                    out += [dict(u, js=j["slug"]) for u in json.load(g)["uat"] if not u.get("site")]
    return out


def lipit(s):
    return jl.curat(s).replace(" ", "")


def se_potriveste(gazda, nume, js):
    """Adresa poartă numele localității: „primarialivada-ar.ro”, „corbeanca.ro”, „primaria-gura-raului.ro”; nu „livadacuvisini.ro”."""
    g, n = re.sub(r"[^a-z0-9]", "", re.sub(r"\.[a-z]+$", "", gazda.lower())), lipit(nume)
    ab, j = jl.AUTO.get(js, ""), js.replace("-", "")
    if n not in g:
        return False
    rest = g.replace(n, "", 1)
    rest = re.sub(r"primariacomunei|primariaorasului|primaria|primarie|comunei|comuna|orasului|orasul|oras|municipiul|consiliullocal|consiliul|ecomuna|judetul|judet|online|site|web|www|" + j, "", rest, count=3)
    return rest in ("", ab, "jud" + ab, "ro", "e", "cl", "uat")


def domenii_ro():
    """Toate domeniile .ro din cel mai nou graf public Common Crawl (o listă de nume, fără pagini)."""
    r = requests.get("https://index.commoncrawl.org/graphinfo.json", headers=H, timeout=60)
    L = [x["id"] for x in r.json()] if r.ok else []
    print("grafuri Common Crawl:", L[:3], flush=True)
    for g in L[:3]:
        url = f"https://data.commoncrawl.org/projects/hyperlinkgraph/{g}/domain/{g}-domain-vertices.txt.gz"
        try:
            r = requests.get(url, headers=H, stream=True, timeout=120)
            if not r.ok:
                print("  ", g, r.status_code)
                continue
            out, t0 = set(), time.time()
            for rand in gzip.GzipFile(fileobj=r.raw):
                d = rand.split(b"\t")[1]
                if d.startswith(b"ro."):
                    out.add(d[3:].decode("ascii", "ignore").strip() + ".ro")
                elif d.startswith((b"com.", b"eu.", b"org.", b"info.", b"net.")) and re.search(rb"primari[ae]|comuna|polgarmester", d):
                    a, b = d.decode("ascii", "ignore").strip().split(".", 1)
                    out.add(b + "." + a)
                elif d > b"ro/" and out:
                    break
            print("  ", g, len(out), "domenii,", round(time.time() - t0), "s", flush=True)
            return {x for x in out if x.count(".") == 1}
        except (requests.RequestException, OSError) as e:
            print("  ", g, type(e).__name__, str(e)[:80])
    return set()


def wiki(sirute):
    """{siruta: {gazdă: de unde}} din Wikidata (site-ul) și din legăturile externe ale articolelor ro și hu."""
    out = collections.defaultdict(dict)
    titluri = {"ro": {}, "hu": {}}
    for i in range(0, len(sirute), 150):
        q = ("SELECT ?s ?ro ?hu WHERE { VALUES ?s { %s } ?u wdt:P843 ?s . OPTIONAL { ?a schema:about ?u ; schema:isPartOf <https://ro.wikipedia.org/> ; schema:name ?ro } "
             "OPTIONAL { ?b schema:about ?u ; schema:isPartOf <https://hu.wikipedia.org/> ; schema:name ?hu } }") % " ".join(f'"{x}"' for x in sirute[i:i + 150])
        for k in range(3):
            try:
                r = requests.post("https://query.wikidata.org/sparql", data={"query": q, "format": "json"}, headers=H, timeout=90)
                r.raise_for_status()
                for b in r.json()["results"]["bindings"]:
                    for l in ("ro", "hu"):
                        if l in b:
                            titluri[l][b[l]["value"]] = b["s"]["value"]
                break
            except (requests.RequestException, ValueError) as e:
                print("  wikidata:", type(e).__name__)
                time.sleep(15)
    print("articole Wikipedia:", {k: len(v) for k, v in titluri.items()}, flush=True)
    for l, T in titluri.items():
        for t, s in T.items():
            try:
                j = requests.get(f"https://{l}.wikipedia.org/w/api.php", params={"action": "query", "titles": t, "prop": "extlinks", "ellimit": 200, "format": "json", "formatversion": 2}, headers=H, timeout=30).json()
                for p in j["query"]["pages"]:
                    for x in p.get("extlinks") or []:
                        g = jl.gazda(x.get("url") or x.get("*") or "")
                        if g and not STRAINE.search(g):
                            out[s].setdefault(g, "wikipedia " + l)
            except (requests.RequestException, ValueError, KeyError) as e:
                print("  ", l, t, type(e).__name__)
            time.sleep(0.1)
    return out


def osm():
    """[(nume, site)] ale primăriilor și hotarelor administrative din România, din OpenStreetMap."""
    q = """[out:json][timeout:170];area["ISO3166-1"="RO"][admin_level=2]->.r;(nwr(area.r)[amenity=townhall][~"^(website|contact:website|url)$"~"."];rel(area.r)[boundary=administrative][~"^(website|contact:website|url)$"~"."];);out tags;"""
    for baza in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
        try:
            r = requests.post(baza, data={"data": q}, headers=H, timeout=200)
            r.raise_for_status()
            L = [x["tags"] for x in r.json()["elements"]]
            return [(t.get("name") or "", jl.gazda(t.get("website") or t.get("contact:website") or t.get("url"))) for t in L]
        except (requests.RequestException, ValueError) as e:
            print("  osm:", type(e).__name__, str(e)[:80])
    return []


def din_judet(js, U):
    """Legăturile către primării din paginile consiliului județean și ale prefecturii: textul legăturii sau adresa poartă numele localității."""
    out, ab = collections.defaultdict(dict), jl.AUTO[js]
    pornire = ["https://www." + h for h in jl.SITE_CJ.get(js, "").split(",") if h] + [f"https://{ab}.prefectura.mai.gov.ro/", f"https://prefectura{js.replace('-', '')}.ro/"]
    nume = {lipit(u["nume"]): u["siruta"] for u in U}
    for p0 in pornire:
        coada, vazut, n = [p0], set(), 0
        while coada and n < 14:
            url = coada.pop(0)
            if url in vazut:
                continue
            vazut.add(url)
            f, t, st = jl.pagina(url)
            n += 1
            if not f:
                continue
            for m in re.finditer(r"<a\s[^>]*?href=[\"']([^\"'#]+)[\"'][^>]*>(.*?)</a>", t, re.S | re.I):
                u, txt = urljoin(f, m.group(1).strip()), jl.text_simplu(m.group(2))
                g = jl.gazda(u)
                if not u.startswith("http"):
                    continue
                eticheta = re.sub(r"^(primaria|comuna|orasul|oras|municipiul|consiliul local|site|www)+", "", txt.replace(" ", ""))
                eticheta = re.sub(r"^(comunei|comuna|orasului|orasul)", "", eticheta)
                if g != jl.gazda(f) and not STRAINE.search(g):
                    for k, s in nume.items():
                        if eticheta == k or se_potriveste(g, k, js):
                            out[s].setdefault(g if len(urlparse(u).path) < 2 else g + urlparse(u).path, "pagina județului")
                elif eticheta in nume and len(urlparse(u).path) > 1:   # consiliul județean găzduiește pagina comunei
                    out[nume[eticheta]].setdefault(g + urlparse(u).path, "pagina județului")
                if g == jl.gazda(f) and re.search(r"primari|localitat|comune|unitati administrativ|\buat\b|orase|asezari|link", txt) and len(coada) < 25 and not re.search(r"\.(pdf|docx?|xlsx?|jpe?g|zip)$", u, re.I):
                    coada.append(u)
        print("  ", js, p0, "pagini:", n, "| legături:", sum(len(x) for x in out.values()), flush=True)
    return out


def surse(dosar):
    U = fara_site()
    C = {u["siruta"]: {} for u in U}
    print("fără site:", len(U), flush=True)
    pe_judet = collections.defaultdict(list)
    for u in U:
        pe_judet[u["js"]].append(u)

    def pune(s, g, de):
        g = re.sub(r"^www\.", "", g.strip().lower().split(":")[0] if "/" not in g else g.strip()).rstrip("/")
        if g and "." in g:
            C[s].setdefault(g, de)
    D = domenii_ro()
    for u in U:
        for d in (x for x in D if lipit(u["nume"]) in re.sub(r"[^a-z0-9]", "", x)):
            if se_potriveste(d, u["nume"], u["js"]):
                pune(u["siruta"], d, "common crawl")
    print("după Common Crawl:", sum(1 for x in C.values() if x), flush=True)
    O = osm()
    print("OpenStreetMap:", len(O), "cu site", flush=True)
    for nume, g in O:
        for u in U:
            if g and not STRAINE.search(g) and se_potriveste(g, u["nume"], u["js"]):
                pune(u["siruta"], g, "openstreetmap")
    for s, x in wiki([u["siruta"] for u in U]).items():
        for g, de in x.items():
            u = next(u for u in U if u["siruta"] == s)
            if lipit(u["nume"])[:6] in lipit(g) or re.search(r"primari|comuna|polgarm", g):
                pune(s, g, de)
    with cf.ThreadPoolExecutor(8) as ex:
        for x in ex.map(lambda js: din_judet(js, pe_judet[js]), list(pe_judet)):
            for s, G in x.items():
                for g, de in G.items():
                    pune(s, g, de)
    for u in U:
        for h in jl.candidate(u["nume"], u["tip"], u["judet"]):
            pune(u["siruta"], h, "adresă obișnuită")
    os.makedirs(dosar, exist_ok=True)
    with open(os.path.join(dosar, "candidate.json"), "w", encoding="utf-8") as f:
        json.dump(C, f, ensure_ascii=False)
    print("adrese de la surse:", collections.Counter(d for x in C.values() for d in x.values()).most_common())


def exista(h):
    for x in (h, "www." + h):
        try:
            socket.getaddrinfo(x, 443, type=socket.SOCK_STREAM)
            return x
        except OSError:
            pass
    return None


def incearca(u, h):
    """(verdict, adresa, dovezi) pentru o adresă posibilă."""
    g, _, cale = h.partition("/")
    x = exista(g)
    if not x:
        return None
    ultim = None
    for p in ("https://www.", "https://", "http://www.", "http://"):
        f, t, st = jl.pagina(p + g + ("/" + cale if cale else ""))
        if f and t:
            c = jl.text_simplu(t)
            r = {"adresa": f, "titlu": jl.text_simplu((re.findall(r"<title[^>]*>(.*?)</title>", t, re.S | re.I) or [""])[0])[:90], "car": len(c), "semne": sum(1 for s in jl.SEMNE if s.search(c)),
                 "nume": jl.curat(u["nume"]) in c, "judete": dict(jl.judete_pomenite(t).most_common(3))}
            if ANTIROBOT.search(t[:20000]) and len(c) < 1500:
                return dict(r, verdict="anti-robot")
            if jl.PARCARE.search(t[:60000]):
                return dict(r, verdict="de vânzare")
            if jl.NU_SITE.search(f) or jl.gazda(f) in (u.get("nu_site") or []):
                return dict(r, verdict="respinsă înainte")
            alt = jl.alt_judet(t, u["judet"])
            if alt:
                return dict(r, verdict="alt județ: " + alt)
            if jl.e_primaria(t, u["nume"], u["judet"]) and (jl.oficial(t) or jl.ADRESA_OFICIALA.match(g)):
                return dict(r, verdict="bun")
            if jl.e_primaria(t, u["nume"], u["judet"], strict=False) and (jl.oficial(t) or jl.ADRESA_OFICIALA.match(g)):
                return dict(r, verdict="fără județ pe pagină")
            return dict(r, verdict="puțin text" if len(c) < 600 else "nu pare primărie")
        ultim = {"adresa": p + g, "verdict": "refuz %s" % st if isinstance(st, int) else str(st)}
        if st in (403, 429):
            return ultim
    return ultim


def proba(dosar, parte):
    a, b = map(int, parte.split("/"))
    with open(os.path.join(dosar, "candidate.json"), encoding="utf-8") as f:
        C = json.load(f)
    U = fara_site()[a - 1::b]
    ORD = {"bun": 0, "fără județ pe pagină": 1}

    def una(u):
        R, t0 = [], time.time()
        for h, de in C.get(u["siruta"], {}).items():
            if time.time() - t0 > 400:
                break
            r = incearca(u, h)
            if r:
                R.append(dict(r, sursa=de, h=h))
                if r["verdict"] == "bun":
                    break
        return u, sorted(R, key=lambda r: ORD.get(r["verdict"], 5))
    out, V = [], collections.Counter()
    with cf.ThreadPoolExecutor(16) as ex:
        for u, R in ex.map(una, U):
            out.append({"k": u["js"] + "/" + u["slug"], "siruta": u["siruta"], "nume": u["nume"], "judet": u["judet"], "incercate": len(C.get(u["siruta"], {})), "gasite": R})
            v = R[0]["verdict"] if R else "niciun domeniu"
            V[v if v in ORD or not R else "altele"] += 1
            print(out[-1]["k"], "|", " ; ".join(f"{r['verdict']} {r['adresa']} [{r['sursa']}]" for r in R[:5]) or "niciun domeniu", flush=True)
    with open(os.path.join(dosar, f"proba-{a}.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=0)
    print("total:", V.most_common())


if __name__ == "__main__":
    if sys.argv[1] == "surse":
        surse(sys.argv[2])
    else:
        proba(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "1/1")
