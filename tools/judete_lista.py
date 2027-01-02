"""Listele de localități ale tuturor județelor, cu site-ul oficial al fiecărei primării și rezultatul alegerilor din 2024.

    python tools/judete_lista.py --baza <dosarul alegeri-locale-2024>            # surse/judete/<județ>.json, din datele AEP
    python tools/judete_lista.py --site-uri ilfov [--iesire dosar]               # caută site-urile oficiale (Wikidata + verificare)

Lista (nume, tip, SIRUTA, primarul ales și mandatele pe partide) vine din procesele-verbale ale Autorității Electorale
Permanente, în forma curățată din github.com/dorinspoaller/alegeri-locale-2024 (CC BY 4.0). Site-ul: Wikidata (P856),
apoi adresele obișnuite (primaria<nume>.ro, comuna<nume>.ro ...), acceptate doar dacă pagina de start pomenește
primăria, numele localității și județul. Județul Suceava are lista verificată de mână (surse/uat/judet-suceava.json).
"""
import argparse
import csv
import concurrent.futures as cf
import html
import json
import os
import re
import sys
import time
import unicodedata

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(RAD, "surse", "judete")
UA = "MonitorLocal-Verificator/1.0 (+https://monitor.accessinfo.ro; Asociatia Radautiul Civic)"


def slug(s):
    s = unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


CONSILII = "consilii-judetene"
# consiliile județene și primăria Capitalei: adresele știute, verificate de site_uri()
SITE_CJ = dict(x.split("=") for x in """alba=cjalba.ro arad=cjarad.ro arges=cjarges.ro bacau=csjbacau.ro,cjbacau.ro bihor=cjbihor.ro bistrita-nasaud=portalbn.ro
botosani=cjbotosani.ro brasov=judbrasov.ro,cjbrasov.ro braila=cjbraila.ro,portal-braila.ro bucuresti=pmb.ro buzau=cjbuzau.ro caras-severin=cjcs.ro cluj=cjcluj.ro constanta=cjc.ro
covasna=kvmt.ro,cjcovasna.ro calarasi=calarasi.ro,cjcalarasi.ro dolj=cjdolj.ro dambovita=cjd.ro galati=cjgalati.ro giurgiu=cjgiurgiu.ro gorj=cjgorj.ro harghita=judetulharghita.ro,cjharghita.ro
hunedoara=cjhunedoara.ro ialomita=cjialomita.ro,cicnet.ro iasi=icc.ro,cjiasi.ro ilfov=cjilfov.ro maramures=cjmaramures.ro mehedinti=cjmehedinti.ro mures=cjmures.ro neamt=cjneamt.ro olt=cjolt.ro
prahova=cjph.ro satu-mare=cjsm.ro sibiu=cjsibiu.ro suceava=cjsuceava.ro salaj=cjsj.ro teleorman=cjteleorman.ro timis=cjtimis.ro tulcea=cjtulcea.ro vaslui=cjvs.ro vrancea=cjvrancea.ro valcea=cjvalcea.ro""".split())
# site-uri care răspund doar cererilor din România: se citesc prin serverul nostru (monitor_colector/national.py, PrinServer);
# „pagini” = paginile cu hotărâri pe care le știm
CITIRE_CJ = {"suceava": {"prin_server": 1, "pagini": ["https://cjsuceava.ro/hotararile-autoritatii-deliberative/hotarari-adoptate"]
                         + [f"https://cjsuceava.ro/hotarari-adoptate-in-{a}" for a in range(2026, 2011, -1)]},
             "iasi": {"prin_server": 1},
             "constanta": {"pagini": ["https://www.cjc.ro/sectiune.php?s=286", "https://www.cjc.ro/sectiune.php?s=131", "https://www.cjc.ro/sectiune.php?s=16", "https://www.cjc.ro/sectiune.php?s=229", "https://www.cjc.ro/sectiune.php?s=164", "https://www.cjc.ro/sectiune.php?s=144", "https://www.cjc.ro/sectiune.php?s=84", "https://www.cjc.ro/sectiune.php?s=91"]},
             "covasna": {"pagini": ["https://www.cjcv.ro/ro/hotararile-consiliului-judetean-covasna-monitorul-oficial-local.html", "https://www.cjcv.ro/ro/hotarari-anul-2026-hotararile-consiliului-judetean-covasna-monitorul-oficial.html", "https://www.cjcv.ro/ro/hotarari-anul-2025-hotararile-consiliului-judetean-covasna-monitorul-oficial.html", "https://www.cjcv.ro/ro/hotarari-anul-2024-hotararile-consiliului-judetean-covasna-monitorul-oficial.html", "https://www.cjcv.ro/ro/hotarari-anul-2023-hotararile-consiliului-judetean-covasna-monitorul-oficial.html", "https://www.cjcv.ro/ro/hotarari-anul-2022-hotararile-consiliului-judetean-covasna-monitorul-oficial.html", "https://www.cjcv.ro/ro/hotarari-anul-2021-hotararile-consiliului-judetean-covasna-monitorul-oficial.html", "https://www.cjcv.ro/ro/hotarari-anul-2020-hotararile-consiliului-judetean-covasna-monitorul-oficial.html"]},
             "sibiu": {"pagini": ["https://www.cjsibiu.ro/hotararile-consiliului-judetean/"]}}
# alegeri parțiale după 9 iunie 2024 (7 decembrie 2025)
ALESI_NOI = {"bucuresti": ("Ciucu Ciprian", "PNL", "7 decembrie 2025"), "buzau": ("Ciolacu Marcel", "PSD", "7 decembrie 2025")}


def consilii(d, nume_judete):
    """surse/judete/consilii-judetene.json: cele 41 de consilii județene și Primăria Capitalei, ca un județ aparte (clasament propriu)."""
    voturi, alesi = {}, {}
    with open(os.path.join(d, "consilii_judetene_pe_uat.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            v = voturi.setdefault(r["judet"], {})
            v[r["partid_scurt"]] = v.get(r["partid_scurt"], 0) + int(r["voturi"] or 0)
    with open(os.path.join(d, "presedinti_cj_alesi.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            alesi[r["judet"]] = (r["ales"], r["partid_scurt"], "9 iunie 2024")
    cale, vechi = os.path.join(DIR, CONSILII + ".json"), {}
    if os.path.exists(cale):
        with open(cale, encoding="utf-8") as f:
            vechi = {u["siruta"]: u for u in json.load(f)["uat"]}
    L = []
    for j in nume_judete:
        s, tot = slug(j), sum(voturi[j].values())
        a = ALESI_NOI.get(s) or alesi[j]
        u = {"slug": s, "nume": "Primăria Municipiului București" if s == "bucuresti" else "Consiliul Județean " + j, "tip": "primăria capitalei" if s == "bucuresti" else "consiliu județean",
             "judet": j, "siruta": "cj-" + s, "site": None, "primar_2024": a[0], "partid_primar": a[1], "ales_la": a[2],
             "voturi_2024": [[p, round(100 * n / tot, 1)] for p, n in sorted(voturi[j].items(), key=lambda x: -x[1]) if n / tot >= 0.03]}
        for k in ("site", "sursa_site"):
            if vechi.get(u["siruta"], {}).get(k):
                u[k] = vechi[u["siruta"]][k]
        u.update(CITIRE_CJ.get(s, {}))
        L.append(u)
    scrie(cale, "Consilii județene", L)
    return len(L)


def curat(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower()).split())


def baza(dosar):
    d = os.path.join(dosar, "date")
    cl = {}
    with open(os.path.join(d, "consilii_locale.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if int(r["mandate"] or 0):
                cl.setdefault(r["siruta"], []).append([r["partid_scurt"], int(r["mandate"]), float(r["procent"] or 0)])
    J = {}
    with open(os.path.join(d, "uat_sumar.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            J.setdefault(r["judet"], []).append({
                "slug": slug(r["uat"]), "nume": r["uat"], "tip": r["tip"], "judet": r["judet"], "siruta": r["siruta"], "site": None,
                "alegatori": int(r["inscrisi"] or 0), "primar_2024": r["primar_ales"] or None, "partid_primar": r["partid_primar"] or None,
                "consiliu_2024": sorted(cl.get(r["siruta"], []), key=lambda x: (-x[1], -x[2]))})
    os.makedirs(DIR, exist_ok=True)
    with open(os.path.join(RAD, "surse", "uat", "judet-suceava.json"), encoding="utf-8") as f:
        sv = {u["siruta"]: u for u in json.load(f)["uat"]}
    index = []
    for j, L in sorted(J.items()):
        cale = os.path.join(DIR, slug(j) + ".json")
        vechi = {}
        if os.path.exists(cale):
            with open(cale, encoding="utf-8") as f:
                vechi = {u["siruta"]: u for u in json.load(f)["uat"]}
        dubluri = {}
        for u in L:
            dubluri.setdefault(u["slug"], []).append(u)
        for s, us in dubluri.items():   # același nume de două ori în județ (oraș și comună): sufix cu tipul
            if len(us) > 1:
                for u in us:
                    u["slug"] = f"{s}-{slug(u['tip'])}"
        if len({u["slug"] for u in L}) != len(L):
            raise SystemExit(f"slug-uri dublate în {j}")
        for u in L:
            v = dict(vechi.get(u["siruta"]) or {}, **{k: x for k, x in (sv.get(u["siruta"]) or {}).items() if x})
            for k in ("slug", "site", "sursa_site", "wikidata", "inrolat", "nu_site", "alias", "registre", "browser"):
                if v and v.get(k):
                    u[k] = v[k]
        L.sort(key=lambda u: slug(u["nume"]))
        scrie(cale, j, L)
        index.append({"slug": slug(j), "nume": j, "numar": len(L)})
    index.append({"slug": CONSILII, "nume": "Consiliile județene", "numar": consilii(d, sorted(J)), "consilii": True})
    with open(os.path.join(DIR, "index.json"), "w", encoding="utf-8") as f:
        json.dump({"judete": index}, f, ensure_ascii=False, indent=1)
    print(len(index), "județe,", sum(x["numar"] for x in index), "localități")


def scrie(cale, judet, L):
    with open(cale, "w", encoding="utf-8") as f:
        f.write('{"judet": ' + json.dumps(judet, ensure_ascii=False) + ', "slug": "' + slug(judet) + '", "sursa": '
                + json.dumps("lista, primarul și mandatele: Autoritatea Electorală Permanentă, 9 iunie 2024 (github.com/dorinspoaller/alegeri-locale-2024, CC BY 4.0); site-ul: Wikidata și verificare automată", ensure_ascii=False)
                + ', "uat": [\n' + ",\n".join(json.dumps(u, ensure_ascii=False, separators=(",", ":")) for u in L) + "\n]}\n")


def wikidata(sirute):
    import requests
    q = "SELECT ?u ?s ?site WHERE { VALUES ?s { %s } ?u wdt:P843 ?s ; wdt:P856 ?site }" % " ".join(f'"{x}"' for x in sirute)
    for i in range(4):
        try:
            r = requests.post("https://query.wikidata.org/sparql", data={"query": q, "format": "json"}, headers={"User-Agent": UA}, timeout=90)
            r.raise_for_status()
            out = {}
            for b in r.json()["results"]["bindings"]:
                out.setdefault(b["s"]["value"], []).append((b["site"]["value"], b["u"]["value"].rsplit("/", 1)[-1]))
            return out
        except (requests.RequestException, ValueError) as e:
            print(f"::notice::Wikidata: {e}", file=sys.stderr)
            time.sleep(20 * (i + 1))
    return {}


def pagina(url):
    import requests
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=(8, 20))
        if r.status_code >= 400:
            return None, "", r.status_code
        r.encoding = "utf-8" if not r.encoding or r.encoding.lower() == "iso-8859-1" else r.encoding
        return r.url, r.text[:2000000], r.status_code
    except requests.RequestException as e:
        return None, "", type(e).__name__


PARCARE = re.compile(r"domain (is )?for sale|domeniu(l)?( este| e)? (de v[aâ]nzare|parcat)|parkingcrew|sedoparking|nameshift|afternic|hugedomains|//(www\.)?dan\.com|this domain|buy this domain", re.I)
# domenii de primării expirate, cumpărate de altcineva și umplute cu reclame la jocuri de noroc (29.12.2026: primarianucsoara.ro)
OCUPAT = re.compile(r"<title[^>]*>[^<]*(?:casino|cazino|\bslots?\b|pariuri|betting|poker|jackpot|viagra)", re.I)


def e_primaria(t, nume, judet, strict=True):
    """Pagina pomenește primăria și numele; pentru adresele ghicite, și județul (multe comune din țară au același nume)."""
    if PARCARE.search(t[:60000]) or OCUPAT.search(t[:60000]):
        return False
    c = text_simplu(t)
    n = curat(nume)
    if n not in c or not re.search(r"\bprimari|\bconsiliul? local|\bcomuna\b", c):
        return False
    return not strict or curat(judet) in c


# Site-ul unei primării are cel puțin câteva din astea; un portal de turism sau de promovare cu numele localității, nu
# (22.12.2026: Târgu Jiu, Piatra-Neamț, Costești, Băile Herculane și Doicești primiseră asemenea pagini, și note pe măsură).
SEMNE = [re.compile(x) for x in (r"\bhotarar|\bhcl\b|hatarozat", r"declarati\w* (?:de )?(?:avere|interese)|vagyonnyilatkozat", r"\b544\b|interes public|kozerdeku", r"monitor\w* oficial|hivatalos kozlony",
                                 r"consili\w* local|helyi tanacs", r"stare civila|anyakonyv", r"registratur|program\w* (?:cu|de lucru cu) publicul|audient", r"transparent\w* decizional", r"urbanism|urbanisztika", r"achiziti\w* publice|kozbeszerz",
                                 r"\bbuget|koltsegvetes", r"dispoziti\w* primar", r"taxe (?:si|locale)|impozit", r"viceprimar|alpolgarmester", r"formulare|cereri tip")]


# prefixul telefonului fix al fiecărui județ (02xx / 03xx): „0245” e Dâmbovița
PREFIX = {int(x.split("=")[1]): x.split("=")[0] for x in """alba=58 arges=48 arad=57 bacau=34 bihor=59 bistrita-nasaud=63 botosani=31 brasov=68 braila=39 buzau=38 caras-severin=55 calarasi=42 cluj=64 constanta=41
covasna=67 dambovita=45 dolj=51 galati=36 giurgiu=46 gorj=53 harghita=66 hunedoara=54 ialomita=43 iasi=32 maramures=62 mehedinti=52 mures=65 neamt=33 olt=49 prahova=44 satu-mare=61 salaj=60 sibiu=69 suceava=30
teleorman=47 timis=56 tulcea=40 vaslui=35 vrancea=37 valcea=50""".split()}
R_JUD = re.compile(r"\b(?:judetul(?:ui)?|jud|judetean|judeteana) (" + "|".join(sorted((x.replace("-", " ") for x in list(PREFIX.values()) + ["ilfov"]), key=len, reverse=True)) + r")\b")


def judete_pomenite(t):
    """{județ: greutate}: „județul X”, „Consiliul Județean X” și prefixul telefoanelor de pe pagină."""
    import collections
    C = collections.Counter(m.group(1).replace(" ", "-") for m in R_JUD.finditer(text_simplu(t)))
    simplu = re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", t, flags=re.S | re.I)
    # numerele diferite, o dată fiecare: 0245 123 456, 0245/123456, 0245.123.456
    for x in {m.group(1) + re.sub(r"\D", "", m.group(2)) for m in re.finditer(r"(?<!\d)0[23](\d\d)[\s./\-]{0,3}(\d[\d\s.\-]{4,8}\d)(?!\d)", simplu)}:
        if int(x[:2]) in PREFIX and len(x) == 8:
            C[PREFIX[int(x[:2])]] += 2
    return C


def alt_judet(t, judet):
    """Județul căruia îi aparține limpede pagina, dacă nu e cel așteptat (27.12.2026: „Valea Lungă” din Alba primise site-ul celei din Dâmbovița)."""
    C, eu = judete_pomenite(t), slug(judet)
    if not C:
        return None
    j, n = C.most_common(1)[0]
    return j if j != eu and n >= 3 and n >= 3 * C[eu] else None


def omonime():
    """Numele purtate de mai multe localități din țară."""
    import collections
    C = collections.Counter()
    with open(os.path.join(DIR, "index.json"), encoding="utf-8") as f:
        for j in json.load(f)["judete"]:
            if not j.get("consilii"):
                with open(os.path.join(DIR, j["slug"] + ".json"), encoding="utf-8") as g:
                    C.update(curat(u["nume"]) for u in json.load(g)["uat"])
    return {k for k, v in C.items() if v > 1}


def gazde_comune():
    """{gazdă: județele ei} pentru site-urile trecute la localități din județe diferite: cel mult una le are pe drept."""
    G = {}
    with open(os.path.join(DIR, "index.json"), encoding="utf-8") as f:
        for j in json.load(f)["judete"]:
            if not j.get("consilii"):
                with open(os.path.join(DIR, j["slug"] + ".json"), encoding="utf-8") as g:
                    for u in json.load(g)["uat"]:
                        if u.get("site") and "/domain-" not in u["site"]:   # saad.ro: câte un dosar pentru fiecare primărie
                            G.setdefault(gazda(u["site"]), set()).add(j["slug"])
    return {k: v for k, v in G.items() if len(v) > 1}


def verifica_judetul(u, judet, rivali=()):
    """La localitățile cu nume repetat: site-ul e chiar al celei din județul nostru? Se uită la prima pagină și la cea de contact.
    Un site al alteia se scoate și se ține minte în „nu_site”, ca să nu fie găsit din nou."""
    if not u.get("site") or u["siruta"].startswith("cj-"):
        return u
    if NU_SITE.search(u["site"]):
        print(f"  catalog, nu site de primărie: {u['nume']} ({judet}) avea {u['site']}")
        return dict(u, site=None, scos=gazda(u["site"]), nu_site=sorted(set(u.get("nu_site") or []) | {gazda(u["site"])}))
    f, t, st = pagina(u["site"])
    if not f:
        return u
    m = re.search(r"href=[\"']([^\"'#]*contact[^\"'#]*)[\"']", t, re.I)
    if m:
        from urllib.parse import urljoin
        t += " " + pagina(urljoin(f, m.group(1)))[1]
    alt, C = alt_judet(t, judet), judete_pomenite(t)
    if not alt and rivali:   # același site la două localități: rămâne la cea al cărei județ e pomenit mai des
        r = max(rivali, key=lambda x: C[x])
        alt = r if r != slug(judet) and C[r] > C[slug(judet)] else None
    if not alt or re.search(r"[\w]-?%s\.ro$|%s" % (AUTO.get(slug(judet), "-"), slug(judet).replace("-", "")), gazda(u["site"])):   # „primariavisina-db.ro” spune singură județul
        return u
    print(f"  site-ul altei localități: {u['nume']} ({judet}) avea {u['site']}, care e din {alt}; {dict(judete_pomenite(t).most_common(3))}")
    return dict(u, site=None, scos=gazda(u["site"]), nu_site=sorted(set(u.get("nu_site") or []) | {gazda(u["site"])}))


def text_simplu(t):
    return curat(html.unescape(re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", t, flags=re.S | re.I)))


def oficial(t):
    c = text_simplu(t)
    return sum(1 for r in SEMNE if r.search(c)) >= 3


AUTO = dict(zip("alba arad arges bacau bihor bistrita-nasaud botosani brasov braila buzau caras-severin calarasi cluj constanta covasna dambovita dolj galati giurgiu gorj harghita hunedoara ialomita iasi ilfov maramures mehedinti mures neamt olt prahova satu-mare salaj sibiu suceava teleorman timis tulcea vaslui valcea vrancea".split(),
                "ab ar ag bc bh bn bt bv br bz cs cl cj ct cv db dj gl gr gj hr hd il is if mm mh ms nt ot ph sm sj sb sv tr tm tl vs vl vn".split()))


def candidate(nume, tip, judet=""):
    n = curat(nume)
    leg, lin = n.replace(" ", ""), n.replace(" ", "-")
    P = [f"primaria{leg}.ro", f"primaria-{lin}.ro", f"primaria-{leg}.ro"]
    P += [f"comuna{leg}.ro", f"comuna-{lin}.ro", f"comuna-{leg}.ro", f"primariacomunei{leg}.ro"] if tip == "comună" else [f"{leg}.ro", f"orasul{leg}.ro", f"primarie{leg}.ro"]
    if tip in ("municipiu", "sector"):   # „orasulX.ro” la un municipiu e de obicei un portal
        P = [x for x in P if not x.startswith("oras")] + [f"municipiul{leg}.ro"]
    P += [f"{leg}.ro", f"{lin}.ro", f"primarie-{lin}.ro"]
    a = AUTO.get(slug(judet))
    if a:   # numele care se repetă în țară poartă des indicativul sau numele județului
        j = slug(judet).replace("-", "")
        P += [f"primaria{leg}{a}.ro", f"primaria{leg}-{a}.ro", f"primaria-{lin}-{a}.ro", f"comuna{leg}{a}.ro", f"comuna{leg}-{a}.ro", f"comuna-{lin}-{a}.ro", f"{leg}{a}.ro", f"{lin}-{a}.ro", f"primaria{leg}{j}.ro", f"comuna{leg}{j}.ro", f"primaria{leg}-{j}.ro", f"comuna{leg}-{j}.ro"]
    return list(dict.fromkeys(P))


def adrese():
    try:
        with open(os.path.join(DIR, "adrese-de-verificat.json"), encoding="utf-8") as f:
            return json.load(f)
    except OSError:
        return {}


ADRESE = adrese()


def consiliu(u):
    """Site-ul consiliului județean: adresele știute, acceptate dacă pagina numește consiliul (sau dacă refuză citirea automată)."""
    ce = r"consiliul(ui)? general|primaria (municipiului|capitalei)|pmb" if u["slug"] == "bucuresti" else r"consiliul(ui)? judetean|judetul(ui)? " + re.escape(curat(u["judet"]))
    for h in SITE_CJ[u["slug"]].split(","):
        for p in ("https://www.", "https://", "http://www."):
            f, t, st = pagina(p + h)
            c = curat(re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", t, flags=re.S | re.I))
            if f and not PARCARE.search(t[:60000]) and (re.search(ce, c) or re.search(r"captcha|imunify|one moment|just a moment", t[:20000], re.I)):
                return dict(u, site=f, sursa_site="adresă știută, verificată")
            if st == 403:
                return dict(u, site=p + h + "/", sursa_site="adresă știută; pagina refuză citirea automată")
    return dict(u, sursa_site="nu am găsit un site oficial (căutare automată)")


def gazda(u):
    return re.sub(r"^https?://(www\.)?", "", u or "").split("/")[0].lower()


ADRESA_OFICIALA = re.compile(r"^(primari[ae]|comuna|municipiul|oras(ul)?)[\w-]*\.", re.I)
NU_SITE = re.compile(r"primariaonline\.ro|e-primarii\.ro|ghidulprimariilor|sitex\.ro|accounts\.google|facebook\.com|cjc\.ro/Info", re.I)   # cataloage și pagini de vânzare


def cu_hotarari(j):
    """Localitățile de pe al căror site am strâns deja hotărâri: site-ul e bun, oricum ar arăta pagina de start."""
    import requests
    try:
        r = requests.get(f"https://monitor.accessinfo.ro/judete/{j}/date/judet.json", headers={"User-Agent": UA}, timeout=40)
        return {x["slug"] for x in r.json()["uat"] if (x.get("hcl") or 0) >= 5}
    except (requests.RequestException, ValueError, KeyError) as e:
        print(f"::warning::{j}: nu am putut citi ce s-a strâns ({type(e).__name__}); nu scot nimic")
        return None


def reverifica(u, bune=()):
    """Site-ul găsit automat, încă o dată: dacă pagina se poate citi și nu are nimic din ce are site-ul unei primării, îl scoatem."""
    if not u.get("site") or u["siruta"].startswith("cj-") or not re.match(r"wikidata|adresă obișnuită", u.get("sursa_site") or ""):
        return u
    if not NU_SITE.search(u["site"]) and (u["slug"] in bune or ADRESA_OFICIALA.match(gazda(u["site"]))):
        return u
    f, t, st = pagina(u["site"])
    if not f or oficial(t) or re.search(r"captcha|imunify|one moment|just a moment", t[:20000], re.I):
        return u
    if len(text_simplu(t)) < 1500:   # pagină goală fără JavaScript: nu putem judeca; colectorul o tratează separat
        return u
    print("  scos:", u["nume"], u["site"], "|", text_simplu(t)[:110])
    return dict(u, site=None, scos=gazda(u["site"]))


def unul(u, judet, W):
    nu = {u.pop("scos", None)} | set(u.get("nu_site") or [])
    if u["siruta"].startswith("cj-"):
        return consiliu(u)
    E = ADRESE.get(u["siruta"], {})
    sigur, incert = E.get("sigur"), E.get("de_confirmat")
    W = {} if sigur else W   # la câteva comune, Wikidata dă un catalog comun mai multor primării
    for site, q in W.get(u["siruta"], []):
        f, t, st = pagina(site)
        if not f and site.startswith("http:"):
            f, t, st = pagina("https:" + site[5:])
        if f and gazda(f) not in nu and not NU_SITE.search(f) and not alt_judet(t, judet) and e_primaria(t, u["nume"], judet, strict=False) and (oficial(t) or ADRESA_OFICIALA.match(gazda(f))):
            return dict(u, site=f, sursa_site="wikidata", wikidata=q)
    # adresele știute, puse de mână: le verificăm; cele care cer o verificare anti-robot rămân (există, dar nu le putem citi acum).
    # „sigur”: confirmată de o probă sau de pagina județului; rămâne și dacă azi nu răspunde. „de_confirmat”: doar dacă pagina o arată limpede.
    for h in E.get("adrese", []):
        for p in ("https://", "https://www.", "http://"):
            f, t, st = pagina(p + h)
            if f and (PARCARE.search(t[:60000]) or OCUPAT.search(t[:60000]) or alt_judet(t, judet) or NU_SITE.search(f)):
                break
            if f and (e_primaria(t, u["nume"], judet, strict=bool(incert)) or not incert and re.search(r"captcha|imunify|one moment|just a moment", t[:20000], re.I)):
                return dict(u, site=f, sursa_site="adresă știută, verificată")
            if st == 403 and not incert:
                return dict(u, site=p + h + "/", sursa_site="adresă știută; pagina refuză citirea automată")
        else:
            if sigur:
                return dict(u, site="https://" + h + "/", sursa_site="adresă știută; acum nu a putut fi citită")
    for h in candidate(u["nume"], u["tip"], judet):
        for p in ("https://www.", "https://", "http://www."):
            f, t, st = pagina(p + h)
            if f and gazda(f) not in nu and not NU_SITE.search(f) and not alt_judet(t, judet) and e_primaria(t, u["nume"], judet) and (oficial(t) or ADRESA_OFICIALA.match(h)):
                return dict(u, site=f, sursa_site="adresă obișnuită, verificată automat")
            if st == 404 or (f and t):
                break
    # site-ul din Wikidata care răspunde, dar nu se confirmă din text (pagini doar JavaScript)
    for site, q in W.get(u["siruta"], []):
        f, t, st = pagina(site)
        if f and gazda(f) not in nu and not NU_SITE.search(f) and len(text_simplu(t)) < 1500 and not PARCARE.search(t[:60000]) and re.search(r"primari|comuna|oras|" + re.escape(curat(u["nume"]).replace(" ", "")), curat(f).replace(" ", "")):
            return dict(u, site=f, sursa_site="wikidata, neconfirmat din text", wikidata=q)
    return dict(u, sursa_site="nu am găsit un site oficial (căutare automată)")


def site_uri(j, iesire, din_nou=False, omon=False):
    cale = os.path.join(DIR, j + ".json")
    with open(cale, encoding="utf-8") as f:
        D = json.load(f)
    L = D["uat"]
    if din_nou:
        with cf.ThreadPoolExecutor(12) as ex:
            bune = cu_hotarari(j)
            L = list(ex.map(lambda u: reverifica(u, bune), L)) if bune is not None else L
    if omon:
        O, G = omonime(), gazde_comune()
        with cf.ThreadPoolExecutor(12) as ex:
            L = list(ex.map(lambda u: verifica_judetul(u, D["judet"], G.get(gazda(u.get("site")), ())) if curat(u["nume"]) in O or gazda(u.get("site")) in G else u, L))
    de_cautat = [u for u in L if not u.get("site") and (not omon or u.get("scos"))]   # la verificarea numelor repetate se caută doar în locul celor scoase
    W = wikidata([u["siruta"] for u in de_cautat]) if de_cautat and j != CONSILII else {}
    with cf.ThreadPoolExecutor(12) as ex:
        nou = {u["siruta"]: u for u in ex.map(lambda u: unul(u, D["judet"], W), de_cautat)}
    L = [nou.get(u["siruta"], u) for u in L]
    for u in L:
        if u.get("nu_site"):
            print("  acum:", u["nume"], u.get("site") or "fără site găsit")
    # aceeași gazdă la două localități: o adresă greșită; o păstrăm doar pe cea al cărei nume apare în adresă
    gazde = {}
    for u in L:
        if u.get("site"):
            gazde.setdefault(re.sub(r"^https?://(www\.)?", "", u["site"]).split("/")[0], []).append(u)
    for h, us in gazde.items():
        if len(us) > 1:
            for u in us:
                if curat(u["nume"]).replace(" ", "") not in curat(h).replace(" ", ""):
                    u["site"], u["sursa_site"] = None, "adresă comună cu altă localitate, neacceptată"
    os.makedirs(iesire or DIR, exist_ok=True)
    scrie(os.path.join(iesire or DIR, j + ".json"), D["judet"], L)
    print(f"{D['judet']}: {sum(1 for u in L if u.get('site'))} din {len(L)} cu site")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--baza")
    ap.add_argument("--site-uri", dest="site")
    ap.add_argument("--iesire")
    ap.add_argument("--reverifica", action="store_true", help="verifică din nou și site-urile găsite automat")
    ap.add_argument("--omonime", action="store_true", help="la numele care se repetă în țară: site-ul e din județul nostru?")
    a = ap.parse_args()
    if a.baza:
        baza(a.baza)
    if a.site:
        site_uri(a.site, a.iesire, a.reverifica, a.omonime)
