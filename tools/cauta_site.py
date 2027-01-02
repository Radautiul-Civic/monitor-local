"""Localitățile fără site oficial în surse/judete/: chiar nu au, sau nu l-am găsit? (docs/PLAN.md, grupa b)

    python tools/cauta_site.py surse <dosar>            # adresele posibile, din surse deschise -> <dosar>/candidate.json
    python tools/cauta_site.py proba <dosar> [parte/total]   # le încearcă pe rând -> jurnalul, un rând „@@{...}” pe localitate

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


PLATFORME = {"vrancea": ["{}.primarievn.ro"], "olt": ["primaria{}.judetulolt.ro", "{}.judetulolt.ro"], "constanta": ["{}.judetul-constanta.ro"], "teleorman": ["{}.teleorman.org"]}
# Argeș: „judetularges.ro/web/leresti” (Liferay); se citește doar partea comunei (national.Colectare.spatiu)
PAGINA_CJ = {jl.gazda("http://" + h) for x in jl.SITE_CJ.values() for h in x.split(",")} | {"csjbacau.ro", "github.com", "ghidulprimariilor.ro"}


def fara_site():
    """Localitățile fără site; cu CAUTA în mediu, doar cele numite, chiar dacă au o adresă (de exemplu una pierdută)."""
    out, numite = [], os.environ.get("CAUTA", "").split()
    with open(os.path.join(jl.DIR, "index.json"), encoding="utf-8") as f:
        for j in json.load(f)["judete"]:
            if not j.get("consilii"):
                with open(os.path.join(jl.DIR, j["slug"] + ".json"), encoding="utf-8") as g:
                    out += [dict(u, js=j["slug"]) for u in json.load(g)["uat"] if (j["slug"] + "/" + u["slug"] in numite if numite else not u.get("site"))]
    return out


def lipit(s):
    return jl.curat(s).replace(" ", "")


def forme(nume):
    """Numele lipit, și în scrierea veche: „Bârla” și „birla”."""
    return list(dict.fromkeys(lipit(x) for x in (nume, nume.replace("â", "î").replace("Â", "Î"))))


def se_potriveste(gazda, nume, js):
    """Adresa poartă numele localității: „primarialivada-ar.ro”, „corbeanca.ro”, „primaria-gura-raului.ro”; nu „livadacuvisini.ro”."""
    return any(_potrivit(gazda, n, js) for n in forme(nume))


def _potrivit(gazda, n, js):
    g = re.sub(r"[^a-z0-9]", "", re.sub(r"\.[a-z]+$", "", gazda.lower()))
    ab, j = jl.AUTO.get(js, ""), js.replace("-", "")
    if n not in g:
        return False
    rest = g.replace(n, "", 1)
    rest = re.sub(r"primariacomunei|primariaorasului|primaria|primarie|comunei|comuna|orasului|orasul|oras|municipiul|consiliullocal|consiliul|ecomuna|judetul|judet|online|site|web|www|" + j, "", rest, count=3)
    if rest in ("", ab, "jud" + ab, "ro", "e", "cl", "uat"):
        return True
    return len(n) >= 9 or len(n) >= 5 and len(rest) <= 4 and bool(re.search(r"primari|comuna", g))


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
    """{siruta: {gazdă: de unde}} din legăturile externe ale articolelor în română, maghiară și engleză (cele în engleză au site-ul în casetă)."""
    out = collections.defaultdict(dict)
    titluri = {"ro": {}, "hu": {}, "en": {}}
    for i in range(0, len(sirute), 150):
        q = ("SELECT ?s ?ro ?hu ?en WHERE { VALUES ?s { %s } ?u wdt:P843 ?s . OPTIONAL { ?a schema:about ?u ; schema:isPartOf <https://ro.wikipedia.org/> ; schema:name ?ro } "
             "OPTIONAL { ?b schema:about ?u ; schema:isPartOf <https://hu.wikipedia.org/> ; schema:name ?hu } OPTIONAL { ?c schema:about ?u ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?en } }") % " ".join(f'"{x}"' for x in sirute[i:i + 150])
        for k in range(3):
            try:
                r = requests.post("https://query.wikidata.org/sparql", data={"query": q, "format": "json"}, headers=H, timeout=90)
                r.raise_for_status()
                for b in r.json()["results"]["bindings"]:
                    for l in ("ro", "hu", "en"):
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


def maghiare(sirute):
    out = {}
    for i in range(0, len(sirute), 200):
        q = 'SELECT ?s ?l WHERE { VALUES ?s { %s } ?u wdt:P843 ?s ; rdfs:label ?l FILTER(lang(?l) = "hu") }' % " ".join(f'"{x}"' for x in sirute[i:i + 200])
        try:
            r = requests.post("https://query.wikidata.org/sparql", data={"query": q, "format": "json"}, headers=H, timeout=90)
            r.raise_for_status()
            for b in r.json()["results"]["bindings"]:
                n = lipit(re.sub(r"\(.*|\b(község|commune)\b", "", b["l"]["value"]))
                if len(n) > 3:
                    out[b["s"]["value"]] = n
        except (requests.RequestException, ValueError) as e:
            print("  nume maghiare:", type(e).__name__)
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
        for s in list(out):   # pagina despre comună de pe site-ul județului: de obicei dă și adresa ei
            for c in [c for c in out[s] if "/" in c and jl.gazda(c.partition("/")[0]) == jl.gazda(p0)][:2]:
                f, t, st = jl.pagina("https://" + c)
                for g in {jl.gazda(x) for x in re.findall(r"href=[\"'](https?://[^\"'#\s]+)|((?:www\.)[a-z0-9\-]+\.ro)\b", t or "", re.I) for x in x if x}:
                    n = next(k for k, v in nume.items() if v == s)
                    if n[:5] in lipit(g) and jl.gazda(p0) != g and not STRAINE.search(g):
                        out[s].setdefault(g, "pagina județului")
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
        if g and "." in g and de not in C[s].setdefault(g, []):
            C[s][g].append(de)
    D = domenii_ro()
    for u in U:
        for d in (x for x in D if any(n in re.sub(r"[^a-z0-9]", "", x) for n in forme(u["nume"]))):
            if se_potriveste(d, u["nume"], u["js"]):
                pune(u["siruta"], d, "common crawl")
    print("după Common Crawl:", sum(1 for x in C.values() if x), flush=True)
    HU = maghiare([u["siruta"] for u in U])   # „csikszentkiraly.ro”, „gyergyoremete.ro”
    print("nume maghiare:", len(HU), flush=True)
    G2 = collections.defaultdict(list)
    for d in D:
        G2[re.sub(r"^(primaria|comuna|polgarmesterihivatal)|(kozseg|varos)$", "", re.sub(r"[^a-z0-9]", "", d.rsplit(".", 1)[0]))].append(d)
    for s, n in HU.items():
        for d in G2.get(n, []):
            pune(s, d, "nume maghiar")
    O = osm()
    print("OpenStreetMap:", len(O), "cu site", flush=True)
    for nume, g in O:
        for u in U:
            if g and not STRAINE.search(g) and se_potriveste(g, u["nume"], u["js"]):
                pune(u["siruta"], g, "openstreetmap")
    for s, x in wiki([u["siruta"] for u in U]).items():
        for g, de in x.items():
            u = next(u for u in U if u["siruta"] == s)
            if lipit(u["nume"])[:6] in lipit(g) or re.search(r"primari|comuna|polgarm", g) or de == "wikipedia en" and g.endswith((".ro", ".eu")):
                pune(s, g, de)
    K = certificate(U)
    print("certificate:", sum(1 for x in K.values() if x), "localități", flush=True)
    for s, G in K.items():
        for g in G:
            pune(s, g, "certificat")
    with cf.ThreadPoolExecutor(8) as ex:
        for x in ex.map(lambda js: din_judet(js, pe_judet[js]), list(pe_judet)):
            for s, G in x.items():
                for g, de in G.items():
                    pune(s, g, de)
    for u in U:
        for n in dict.fromkeys((u["nume"], u["nume"].replace("â", "î").replace("Â", "Î"))):
            for h in jl.candidate(n, u["tip"], u["judet"]):
                pune(u["siruta"], h, "adresă obișnuită")
            for h in PLATFORME.get(u["js"], []):   # site-urile făcute de județ pentru comunele lui
                pune(u["siruta"], h.format(lipit(n)), "platforma județului")
    os.makedirs(dosar, exist_ok=True)
    with open(os.path.join(dosar, "candidate.json"), "w", encoding="utf-8") as f:
        json.dump(C, f, ensure_ascii=False)
    print("adrese de la surse:", collections.Counter(d for x in C.values() for d in x.values() for d in d).most_common())


def certificate(U):
    """Domeniile care au cerut un certificat și poartă numele localității (jurnalul public al certificatelor, crt.sh): vede și site-urile pe care nu le leagă nimeni."""
    out, gata = collections.defaultdict(set), time.time() + 25 * 60   # jurnalul răspunde greu: cât încape în 25 de minute
    for u in U:
        for n in forme(u["nume"]):
            if len(n) < 5 or time.time() > gata:
                continue
            for k in range(2):
                try:
                    r = requests.get("https://crt.sh/", params={"q": f"%{n}%.ro", "output": "json", "exclude": "expired"}, headers=H, timeout=30)
                    if r.status_code == 200:
                        for x in r.json():
                            for d in (x.get("name_value") or "").split():
                                d = re.sub(r"^(\*|www|mail|webmail|cpanel|webdisk|autodiscover|cpcalendars|cpcontacts)\.", "", d.lower())
                                if d.endswith(".ro") and se_potriveste(d, u["nume"], u["js"]):
                                    out[u["siruta"]].add(d)
                        break
                except (requests.RequestException, ValueError):
                    pass
                time.sleep(8 * (k + 1))
            time.sleep(1.5)
    return out


def exista(h):
    for x in (h, "www." + h):
        try:
            socket.getaddrinfo(x, 443, type=socket.SOCK_STREAM)
            return x
        except OSError:
            pass
    return None


def urmeaza(f, t):
    """Pagina goală care trimite altundeva: cadru, reîmprospătare, JavaScript."""
    m = re.search(r"<frame[^>]+src=[\"']?([^\"' >]+)|http-equiv=[\"']?refresh[^>]+url=[\"']?([^\"'>]+)|location(?:\.href)?\s*=\s*[\"']([^\"']+)", t, re.I)
    return urljoin(f, next(x for x in m.groups() if x)) if m else None


def incearca(u, h):
    """Ce se vede la o adresă posibilă: verdictul și dovezile lui."""
    g, _, cale = h.partition("/")
    if g in PAGINA_CJ and not cale.startswith("web/") or not exista(g):
        return None
    ultim = None
    for p in ("https://www.", "https://", "http://www.", "http://"):
        f, t, st = jl.pagina(p + g + ("/" + cale if cale else ""))
        if f and t:
            if jl.gazda(f) in PAGINA_CJ or jl.NU_SITE.search(f):
                return None
            if len(jl.text_simplu(t)) < 600 and urmeaza(f, t):
                f2, t2, _ = jl.pagina(urmeaza(f, t))
                f, t = (f2, t2) if f2 and t2 else (f, t)
            c, tot = jl.text_simplu(t), t
            r = {"adresa": f, "titlu": jl.text_simplu((re.findall(r"<title[^>]*>(.*?)</title>", t, re.S | re.I) or [""])[0])[:80], "car": len(c), "semne": sum(1 for s in jl.SEMNE if s.search(c)),
                 "nume": any(jl.curat(n) in c for n in (u["nume"], u["nume"].replace("â", "î").replace("Â", "Î")))}
            if ANTIROBOT.search(t[:20000]) and len(c) < 1500:
                return dict(r, verdict="anti-robot")
            if jl.PARCARE.search(t[:60000]) or jl.OCUPAT.search(t[:60000]):
                return dict(r, verdict="de vânzare")
            for m in list(dict.fromkeys(re.findall(r"href=[\"']([^\"'#]*(?:contact|despre|prezentare|kapcsolat)[^\"'#]*)[\"']", t, re.I)))[:2]:
                if jl.gazda(urljoin(f, m)) == jl.gazda(f):
                    tot += " " + jl.pagina(urljoin(f, m))[1]
            J = jl.judete_pomenite(tot)
            r["judete"], r["jud"] = dict(J.most_common(3)), jl.curat(u["judet"]) in jl.text_simplu(tot)
            alt = jl.alt_judet(tot, u["judet"])
            if len(c) < 600:
                r["text"] = c[:160]
            if jl.gazda(f) in (u.get("nu_site") or []):
                return dict(r, verdict="respinsă înainte")
            if alt:
                return dict(r, verdict="alt județ: " + alt)
            primarie = r["nume"] and jl.e_primaria(t, u["nume"], u["judet"], strict=False) or r["nume"] and r["semne"] >= 3
            if primarie and (jl.oficial(t) or jl.ADRESA_OFICIALA.match(g)):
                return dict(r, verdict="bun" if J[u["js"]] >= 2 else "fără dovada județului" if r["jud"] else "fără județ")
            return dict(r, verdict="puțin text" if len(c) < 600 else "nu pare primărie")
        ultim = {"adresa": p + g, "verdict": "refuz %s" % st if isinstance(st, int) else str(st)}
        if st in (403, 429):
            return ultim
    return ultim


def proba(dosar, parte):
    a, b = map(int, parte.split("/"))
    with open(os.path.join(dosar, "candidate.json"), encoding="utf-8") as f:
        C = json.load(f)
    U, O = fara_site()[a - 1::b], jl.omonime()

    def una(u):
        R, t0 = [], time.time()
        for h, de in sorted(C.get(u["siruta"], {}).items(), key=lambda x: x[1] == ["adresă obișnuită"]):
            if time.time() - t0 > 400:
                break
            r = incearca(u, h)
            if r and r["adresa"] not in [x["adresa"] for x in R]:
                R.append(dict(r, sursa=de))
                if r["verdict"] == "bun":
                    break
        return u, R
    V = collections.Counter()
    with cf.ThreadPoolExecutor(16) as ex:
        for u, R in ex.map(una, U):
            V[next((v for v in ("bun", "fără dovada județului", "fără județ", "refuz 403", "anti-robot") if v in [r["verdict"] for r in R]), "altele")] += 1
            # un rând pe localitate, de citit cu un script: rezultatele (adrese publice) rămân în jurnal
            print("@@" + json.dumps({"k": u["js"] + "/" + u["slug"], "s": u["siruta"], "omonim": jl.curat(u["nume"]) in O, "r": R}, ensure_ascii=False, separators=(",", ":")), flush=True)
    print("total:", V.most_common())


TEL = dict(x.split("=") for x in "alba=58 arad=57 arges=48 bacau=34 bihor=59 bistrita-nasaud=63 botosani=31 brasov=68 braila=39 buzau=38 caras-severin=55 calarasi=42 cluj=64 constanta=41 covasna=67 dambovita=45 dolj=51 galati=36 giurgiu=46 gorj=53 harghita=66 hunedoara=54 ialomita=43 iasi=32 maramures=62 mehedinti=52 mures=65 neamt=33 olt=49 prahova=44 satu-mare=61 salaj=60 sibiu=69 suceava=30 teleorman=47 timis=56 tulcea=40 vaslui=35 valcea=50 vrancea=37".split())


def dovezi(k, adrese):
    """Adrese găsite de om sau de o căutare: titlul, începutul textului, județele pomenite și prefixul telefonului (0266 = Harghita)."""
    j, s = k.split("/")
    with open(os.path.join(jl.DIR, j + ".json"), encoding="utf-8") as f:
        u = next(x for x in json.load(f)["uat"] if x["slug"] == s)
    for a in adrese.split(","):
        r = incearca(dict(u, js=j), a) or {"verdict": "nu există"}
        f, t, st = jl.pagina("https://" + a) if r.get("adresa") else ("", "", "")
        if not t and r.get("adresa"):
            f, t, st = jl.pagina(r["adresa"])
        for m in list(dict.fromkeys(re.findall(r"href=[\"']([^\"'#]*(?:contact|kapcsolat|elerhet|despre)[^\"'#]*)[\"']", t or "", re.I)))[:2]:
            if jl.gazda(urljoin(f, m)) == jl.gazda(f):
                t += jl.pagina(urljoin(f, m))[1] or ""
        c = jl.text_simplu(t or "")
        T = collections.Counter(re.findall(r"(?<!\d)(?:0|40 ?|0040 ?)[23](\d\d)[\s./\-]*\d{3}", re.sub(r"<[^>]+>", " ", t or "")))
        print("@@" + json.dumps({"k": k, "a": a, "verdict": r["verdict"], "adresa": r.get("adresa"), "titlu": r.get("titlu"), "judete": r.get("judete"), "tel": T.most_common(3), "tel_bun": TEL.get(j) in T, "hcl": len(re.findall(r"hotar|hataroz", c)), "text": c[:160]}, ensure_ascii=False), flush=True)


def verifica(chei):
    """Site-urile deja trecute în listă la localitățile numite: numesc județul lor? (nume care se repetă în țară)"""
    for k in chei:
        if "=" in k:   # „harghita/racu=csikrakos.ro,racu.ro”
            dovezi(*k.split("="))
            continue
        j, s = k.split("/")
        with open(os.path.join(jl.DIR, j + ".json"), encoding="utf-8") as f:
            u = next((dict(x, js=j) for x in json.load(f)["uat"] if x["slug"] == s), None)
        r = incearca(u, re.sub(r"^https?://(www\.)?", "", u["site"]).rstrip("/")) if u and u.get("site") else None
        print(k, (u or {}).get("site"), json.dumps({x: (r or {}).get(x) for x in ("verdict", "titlu", "judete", "jud", "semne")}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "verifica":
        verifica(sys.argv[2:])
    elif sys.argv[1] == "surse":
        surse(sys.argv[2])
    else:
        proba(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "1/1")
