"""Fragmente din textele publice colectate (procese-verbale, hotărâri), pentru dezvoltare. Vezi sonda-date.yml."""
import json
import os
import re
import sqlite3
import sys

# fără bază (ex. „pagina”, sau cache-ul orașului lipsește): o bază goală în memorie
c = sqlite3.connect("data/monitor.sqlite" if os.path.exists("data/monitor.sqlite") else ":memory:")
fel, _, arg = sys.argv[1].partition(" ")


# jurnalele fluxurilor sunt vizibile: CNP-urile, seriile de buletin și adresele personale se ascund la afișare
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector.ascunde import ascunde  # noqa: E402


def _ctx():
    import ssl
    return ssl.create_default_context(cafile=os.environ.get("REQUESTS_CA_BUNDLE") or None)


def texte(tabel, data_col):
    for d, tp in c.execute(f"SELECT t.{data_col}, d.text_path FROM documents d JOIN {tabel} t ON t.wp_id=d.wp_id "
                           f"WHERE d.text_path IS NOT NULL ORDER BY t.{data_col}"):
        if tp and os.path.exists(tp):
            with open(tp, encoding="utf-8", errors="replace") as f:
                yield d, tp, f.read()


if fel == "pv-text":
    zi, _, lung = arg.partition(" ")
    for d, tp, t in texte("pv", "session_date"):
        if d == zi:
            print("=====", tp, len(t))
            print(ascunde(t[: int(lung or 30000)]))
elif fel in ("pv-grep", "hcl-grep"):
    rx, n = re.compile(arg, re.I), 0
    src = texte("pv", "session_date") if fel == "pv-grep" else texte("hcl", "adoption_date")
    for d, tp, t in src:
        for m in rx.finditer(t):
            print(d, "|", ascunde(re.sub(r"\s+", " ", t[max(0, m.start() - 100): m.end() + 200])))
            n += 1
            if n >= 400:
                raise SystemExit
elif fel == "vorbitori":   # câte intervenții și inițiative găsește extragerea, pe ani, și câteva exemple
    from collections import Counter
    sys.path.insert(0, ".")
    from monitor_colector import voturi as V
    pe_an, init_an, ex = Counter(), Counter(), []
    for d, tp, t in texte("pv", "session_date"):
        v, i = V.vorbitori(t), V.initiatori(t)
        pe_an[d[:4]] += sum(v.values())
        init_an[d[:4]] += len(i)
        if d[:4] == (arg or "2023"):
            ex.append((d, v, i))
    print("interventii pe ani:", dict(sorted(pe_an.items())))
    print("proiecte cu initiatori consilieri pe ani:", dict(sorted(init_an.items())))
    for d, v, i in ex[:40]:
        print(d, v, i)
elif fel == "doc-text":   # textul documentelor publice care conțin expresia (ex. numărul unui proiect), primele N caractere din fiecare
    rx, _, lung = arg.partition(" ")
    rx = re.compile(rx, re.I)
    n = 0
    for url, tp in c.execute("SELECT url, text_path FROM documents WHERE text_path IS NOT NULL ORDER BY rowid DESC"):
        if not tp or not os.path.exists(tp):
            continue
        with open(tp, encoding="utf-8", errors="replace") as f:
            t = f.read()
        if rx.search(t) or rx.search(url):
            print("=====", url, len(t))
            print(ascunde(t[: int(lung or 20000)]))
            n += 1
            if n >= 6:
                break
elif fel == "pdf-campuri":   # câmpurile de formular dintr-un PDF (ex. bilanțurile depuse pe formularul ANAF)
    from pypdf import PdfReader
    rx = re.compile(arg, re.I)
    for url, lp in c.execute("SELECT url, local_path FROM documents WHERE local_path IS NOT NULL"):
        if not rx.search(url) or not lp or not os.path.exists(lp):
            continue
        r = PdfReader(lp)
        f = r.get_fields() or {}
        print("=====", url, "câmpuri:", len(f), "| xfa:", bool(r.xfa))
        n = 0
        for k, v in f.items():
            val = v.get("/V")
            if val not in (None, "", "/Off"):
                print(k, "=", ascunde(str(val))[:120], "|", str(v.get("/TU") or "")[:80])
                n += 1
                if n >= 400:
                    break
        break
elif fel == "spus-stare":   # registrul intern „Cine ce a spus”: doar totaluri și numele nepotrivite (jurnalul e public, analiza nu)
    import json
    d = json.load(open("data/_intern/interventii-index.json", encoding="utf-8"))
    P = d["persoane"]
    print("generat:", d["generat_la"], "| pe ani:", d["ani"], "| persoane:", len(P))
    print("legate de un consilier:", sum(1 for p in P if p["id"]), "| pe roluri:", {r: sum(1 for p in P if p["rol"] == r) for r in sorted({p["rol"] for p in P})})
    print("ponderea intervențiilor legate de un consilier sau de o funcție:", round(100 * sum(p["n"] for p in P if p["id"] or p["rol"] != "altul") / max(1, sum(p["n"] for p in P))), "%")
    print("nume nepotrivite cu un consilier (în ordine alfabetică):")
    print("; ".join(sorted(p["nume"] for p in P if not p["id"] and p["rol"] == "altul")))
    print("consilieri din fișe:", "; ".join(sorted(c["nume"] for c in json.load(open("data/intern-date/voturi.json", encoding="utf-8")).get("consilieri", []))))
elif fel == "pat-stare":   # terenuri și clădiri: totaluri pe ani și lista hotărârilor de licitație (date publice, din teme.json)
    import json
    from collections import Counter
    P = json.load(open("data/teme.json", encoding="utf-8")).get("patrimoniu") or []
    print("total:", len(P), "| pe ani:", dict(sorted(Counter(str(x["an"]) for x in P).items())))
    print("fel:", dict(Counter(x["fel"] for x in P)), "| mod:", dict(Counter(x.get("mod") for x in P)), "| beneficiar:", dict(Counter(x.get("benef_tip") for x in P)))
    print("cu valoare:", sum(1 for x in P if x.get("valoare")), "| stare:", dict(Counter(x.get("stare") for x in P)))
    print("--- licitații (vânzare, concesionare, închiriere), fără modificări și respingeri:")
    for x in sorted(P, key=lambda x: (x["an"], x["nr"])):
        if x.get("mod") == "licitatie" and x["fel"] in ("vanzare", "concesionare", "inchiriere") and not x.get("stare"):
            print(f"{x['nr']}/{x['an']} | {x.get('data') or ''} | {x['fel']} | {x.get('valoare') or ''} {x.get('moneda') or ''}{x.get('val_unitate') or ''} | {x['titlu'][:230]}")
elif fel == "pv-lista":   # data ședinței -> fișierul procesului-verbal (pentru citări)
    for d, url in c.execute("SELECT t.session_date, d.url FROM documents d JOIN pv t ON t.wp_id=d.wp_id ORDER BY t.session_date"):
        print(d, "|", url.rsplit("/", 1)[-1])
elif fel == "doc-grep":   # toate documentele (hotărâri, proiecte, procese-verbale, anexe): expresia, cu contextul ei și documentul
    rx, n = re.compile(arg, re.I), 0
    for url, tp, src, d in c.execute("SELECT d.url, d.text_path, p.source, p.date FROM documents d LEFT JOIN posts p ON p.wp_id=d.wp_id "
                                     "WHERE d.text_path IS NOT NULL ORDER BY p.date"):
        if not tp or not os.path.exists(tp):
            continue
        with open(tp, encoding="utf-8", errors="replace") as f:
            t = f.read()
        for m in rx.finditer(t):
            print((d or "")[:10], "|", src, "|", url.rsplit("/", 1)[-1][:70], "|", ascunde(re.sub(r"\s+", " ", t[max(0, m.start() - 250): m.end() + 350])))
            n += 1
            if n >= 120:
                raise SystemExit
elif fel in ("sc-lista", "sc-grep", "sc-text"):   # documentele Servicii Comunale (serviciicomunale.ro)
    rows = c.execute("SELECT p.date, p.title, p.link, p.categories, p.content_html, d.url, d.link_text, d.text_path, d.text_layer, d.ocr_at, d.pages "
                     "FROM posts p LEFT JOIN documents d ON d.wp_id=p.wp_id WHERE p.source='comunale' ORDER BY p.date").fetchall()
    if fel == "sc-lista":
        print("articole:", len({r[2] for r in rows}), "| documente:", sum(1 for r in rows if r[5]), "| cu text:", sum(1 for r in rows if r[7]))
        for r in rows:
            stare = ("text" if r[8] else ("OCR" if r[9] else "scanat, fără OCR încă")) if r[7] or r[9] else ("nedescărcat" if r[5] else "-")
            print((r[0] or "")[:10], "|", r[3], "|", r[1][:90], "|", (r[5] or "").rsplit("/", 1)[-1][:80], "|", r[10] or "", "pag |", stare)
    else:
        rx, _, lung = arg.partition(" ") if fel == "sc-text" else (arg, "", "")
        rx, n, vazute = re.compile(rx, re.I), 0, set()
        docs_vazute = set()
        for r in rows:
            if r[5]:   # același fișier legat din două locuri (articol și biblioteca de fișiere): o singură dată
                k = re.sub(r"^https?://(www\.)?", "", r[5]).lower()
                if k in docs_vazute:
                    continue
                docs_vazute.add(k)
            t = ""
            if r[7] and os.path.exists(r[7]):
                with open(r[7], encoding="utf-8", errors="replace") as f:
                    t = f.read()
            if r[2] not in vazute:   # și textul articolului (anunțurile fără document)
                vazute.add(r[2])
                t = re.sub(r"<[^>]+>", " ", r[4] or "") + "\n" + t
            if fel == "sc-text":
                if rx.search(t) or rx.search(r[1] or "") or rx.search(r[5] or ""):
                    print("=====", (r[0] or "")[:10], "|", r[1], "|", r[5] or r[2], len(t))
                    print(ascunde(t[: int(lung or 20000)]))
                    n += 1
                    if n >= 8:
                        break
                continue
            for m in rx.finditer(t):
                print((r[0] or "")[:10], "|", (r[5] or r[2]).rsplit("/", 1)[-1][:70], "|", ascunde(re.sub(r"\s+", " ", t[max(0, m.start() - 250): m.end() + 350])))
                n += 1
                if n >= 150:
                    raise SystemExit
elif fel == "termo":   # seria prețurilor la termoficare (date publice, data/termoficare.json)
    import json
    d = json.load(open("data/termoficare.json", encoding="utf-8"))
    for p in d.get("preturi") or []:
        print(p.get("de_la"), p.get("pana_la"), "| pop", p.get("populatie_cu_tva"), "| sub", p.get("subventie_cu_tva"), "| tot", p.get("total_cu_tva"), "| tva", p.get("tva"), "| hcl", (p.get("hcl") or {}).get("nr"), "/", (p.get("hcl") or {}).get("an"))
    for h in d.get("hotarari") or []:
        if h.get("pierderi_lei"):
            print("PIERDERI", h["an"], h["nr"], h["pierderi_lei"], h.get("pe_scurt", "")[:120])
elif fel == "stare":   # verificare după colectare: ce chei au fișierele publice și câte rapoarte au rămas fără an
    import json
    t = json.load(open("data/teme.json", encoding="utf-8"))
    print("teme.json", t.get("generat_la"), sorted(t))
    print("salubrizare:", json.dumps(t.get("salubrizare"), ensure_ascii=False)[:400])
    print("servicii:", sorted(t.get("servicii") or {}))
    tf = json.load(open("data/termoficare.json", encoding="utf-8"))
    print("termoficare.json", sorted(tf), "| pierderi:", json.dumps(tf.get("pierderi"), ensure_ascii=False)[:200])
    L = (t.get("rapoarte") or {}).get("lista") or []
    for f in sorted({x.get("fel") for x in L}, key=str):
        g = [x for x in L if x.get("fel") == f]
        print("rapoarte", f, len(g), "fără an:", sum(1 for x in g if not x.get("an")))
    for x in [x for x in L if x.get("fel") == "consilieri" and not x.get("an")][:12]:
        print("  fără an:", (x.get("titlu") or "")[:110])
elif fel == "rapoarte":   # titlurile rapoartelor publice (pagina „Rapoarte” a primăriei) și felul dat de monitor
    import json
    d = json.load(open("data/teme.json", encoding="utf-8")).get("rapoarte") or {}
    for x in d.get("lista") or []:
        print(x.get("fel"), "|", x.get("an"), "|", (x.get("titlu") or "")[:150], "|", (x.get("pagina") or "")[-80:])
elif fel == "rapoarte-text":   # rapoartele fără an în titlu: are text? ce scrie la început?
    rows = c.execute("SELECT d.url, d.link_text, d.text_path, d.pages FROM documents d JOIN posts p ON p.wp_id=d.wp_id WHERE p.source='rapoarte'").fetchall()
    fara, cu_text = 0, 0
    for url, lt, tp, pg in rows:
        if re.search(r"\b20[0-3]\d\b", lt or ""):
            continue
        fara += 1
        t = open(tp, encoding="utf-8", errors="replace").read() if tp and os.path.exists(tp) else ""
        cu_text += bool(t.strip())
        print("#####", (lt or "")[:90], "|", url.rsplit("/", 1)[-1][:60], "| pagini", pg, "| text", len(t))
        print("   ", re.sub(r"\s+", " ", t[:500]))
    print("fara an in titlu:", fara, "cu text:", cu_text, "din", len(rows))
elif fel == "componenta":   # consilierii de pe pagina primăriei: partid, poză
    import json
    for x in json.load(open("data/componenta.json", encoding="utf-8")).get("consilieri") or []:
        print(x.get("nume"), "|", x.get("id"), "|", x.get("partid"), "|", "foto" if x.get("foto") else "FARA FOTO", "|", "iesit" if x.get("iesit") else "")
elif fel == "salub":   # salubrizarea: fragmentele din hotărârile de taxe și textul hotărârilor despre tarife
    import json as _j
    try:
        T = _j.load(open("data/teme.json", encoding="utf-8")).get("taxe") or {}
        for an in sorted(T):
            print("TEME", an, (T[an].get("indicatori") or {}).get("salubrizare_pf_lei_persoana_luna"), ((T[an].get("ai") or {}).get("indicatori") or {}).get("salubrizare_pf"))
    except Exception as e:   # noqa: BLE001
        print("teme.json:", e)
    for an, nr, d, titlu, tp in c.execute("SELECT h.year, h.number, h.adoption_date, h.title, d.text_path FROM hcl h JOIN documents d ON d.url=h.pdf_url "
                                          "WHERE d.text_path IS NOT NULL ORDER BY h.adoption_date"):
        tl = (titlu or "").lower()
        if not tp or not os.path.exists(tp):
            continue
        t = open(tp, encoding="utf-8", errors="replace").read()
        if re.search(r"impozit|taxe(lor)? local", tl):
            for m in re.finditer(r"salubriz", t, re.I):
                print("TAXE", an, nr, d, "|", re.sub(r"\s+", " ", t[max(0, m.start() - 250): m.end() + 450]))
        elif re.search(r"salubriz|deseur|deșeur|colectare", tl) and re.search(r"tarif|tax|cantit|pret|preț|act\w* adi", tl):
            print("=====", an, nr, d, titlu)
            print(re.sub(r"[ \t]+", " ", t[: int(arg or 6000)]))
elif fel == "hcl-titlu":   # textul hotărârilor al căror titlu se potrivește (regex), primele N caractere din fiecare
    rx, _, lung = arg.partition(" ")
    rx = re.compile(rx, re.I)
    for an, nr, d, titlu, tp in c.execute("SELECT h.year, h.number, h.adoption_date, h.title, d.text_path FROM hcl h JOIN documents d ON d.url=h.pdf_url "
                                          "WHERE d.text_path IS NOT NULL ORDER BY h.year, h.number"):
        if titlu and rx.search(titlu) and tp and os.path.exists(tp):
            t = open(tp, encoding="utf-8", errors="replace").read()
            print("=====", an, nr, d, re.sub(r"\s+", " ", titlu)[:250], len(t))
            print(re.sub(r"[ \t]+", " ", t[: int(lung or 8000)]))
elif fel == "diag":   # diagnostic: numere pe ani (hotărâri, postări, procese-verbale, intervenții) și adresele fără coordonate, pe străzi
    import json
    print("== hcl pe ani (origine):")
    for r in c.execute("SELECT year, origin, count(*) FROM hcl GROUP BY year, origin ORDER BY year"):
        print("  ", r)
    print("== postări hcl pe anul publicării:")
    for r in c.execute("SELECT substr(date,1,4), count(*) FROM posts WHERE source='hcl' GROUP BY 1 ORDER BY 1"):
        print("  ", r)
    print("== postări hcl cu 2022 în titlu:", c.execute("SELECT count(*) FROM posts WHERE source='hcl' AND title LIKE '%2022%'").fetchone())
    for r in c.execute("SELECT date, title, link FROM posts WHERE source='hcl' AND (title LIKE '%2022%' OR date LIKE '2022%') ORDER BY date LIMIT 12"):
        print("  ", r[0], "|", (r[1] or "")[:110], "|", r[2])
    print("== surse de postări:")
    for r in c.execute("SELECT source, count(*), min(date), max(date) FROM posts GROUP BY source ORDER BY 2 DESC"):
        print("  ", r)
    print("== pv pe ani:")
    for r in c.execute("SELECT substr(session_date,1,4), count(*) FROM pv GROUP BY 1 ORDER BY 1"):
        print("  ", r)
    print("== pv 2016: documente și text")
    for r in c.execute("SELECT p.session_date, d.url, d.text_path IS NOT NULL, d.pages, d.text_layer, d.ocr_at IS NOT NULL FROM pv p LEFT JOIN documents d ON d.wp_id=p.wp_id "
                       "WHERE p.session_date LIKE '2016%' ORDER BY 1"):
        tp = c.execute("SELECT text_path FROM documents WHERE url=?", (r[1],)).fetchone() if r[1] else None
        n = os.path.getsize(tp[0]) if tp and tp[0] and os.path.exists(tp[0]) else None
        print("  ", r[0], "| text:", r[2], "| pagini:", r[3], "| strat text:", r[4], "| ocr:", r[5], "| octeți text:", n, "|", (r[1] or "")[-60:])
    d = "data/_intern"
    if os.path.isdir(d):
        print("== intervenții pe ani (fișierele interne): octeți, intrări")
        for n in sorted(os.listdir(d)):
            if n.startswith("interventii-") and n.endswith(".json"):
                try:
                    x = json.load(open(os.path.join(d, n), encoding="utf-8"))
                    k = len(x) if isinstance(x, list) else {a: (len(b) if hasattr(b, "__len__") else b) for a, b in x.items()}
                except ValueError:
                    k = "nevalid"
                print("  ", n, os.path.getsize(os.path.join(d, n)), str(k)[:200])
    print("== adrese fără coordonate, pe străzi (fără numere):")
    from collections import Counter
    cnt = Counter()
    for (k,) in c.execute("SELECT cheie FROM geocod WHERE lat IS NULL"):
        cnt[re.sub(r"[\d/]+[a-zA-Z]?\b", "", k).strip(" ,|-")] += 1
    print("   total:", sum(cnt.values()), "| străzi distincte:", len(cnt))
    for k, n in cnt.most_common(80):
        print("  ", n, "|", k)
elif fel == "arhiva-pagini":   # paginile arhivei (API-ul WordPress public) care conțin expresia; cu „/cale/”, linkurile PDF din pagina aceea
    import json
    import urllib.parse
    import urllib.request
    BAZA = os.environ.get("MC_ARCHIVE_URL", "https://arhiva.primariaradauti.ro")

    def ia(u):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "monitor-local (Asociatia Radautiul Civic)"}), timeout=60) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except Exception as e:   # noqa: BLE001
            return getattr(e, "code", 0), str(e)
    if arg.startswith("/"):
        st, h = ia(BAZA + arg)
        L = re.findall(r'href="([^"]+\.pdf)"[^>]*>(.*?)</a>', h, flags=re.I | re.S)
        print("HTTP", st, "| PDF-uri:", len(L))
        for u, t in L[:12] + L[-4:]:
            print("  ", re.sub(r"<[^>]+>|\s+", " ", t)[:90], "|", u[-90:])
        print("  linkuri spre pagini cu „202”:", sorted(set(re.findall(r'href="([^"]*202\d[^"]*/)"', h)))[:30])
    else:
        for tip in ("pages", "posts"):
            st, t = ia(BAZA + "/wp-json/wp/v2/" + tip + "?" + urllib.parse.urlencode({"search": arg, "per_page": 100, "_fields": "id,slug,link,title,parent"}))
            print("==", tip, "HTTP", st)
            if st == 200:
                for x in json.loads(t):
                    print("  ", x.get("id"), "| părinte", x.get("parent"), "|", x.get("link"), "|", (x.get("title") or {}).get("rendered", "")[:90])
    print("== documente din bază cu hcl și 2022 în adresă:")
    for r in c.execute("SELECT url FROM documents WHERE lower(url) LIKE '%2022%' AND (lower(url) LIKE '%hcl%' OR lower(url) LIKE '%hot%') LIMIT 15"):
        print("  ", r[0])
elif fel == "retea":   # starea unor servicii externe: litigii (portalquery.just.ro), buget (transparenta.eu)
    import time
    import urllib.request
    from datetime import date, timedelta

    def cere(url, data=None, hdr=None, t=60):
        t0 = time.time()
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, data=data, headers=hdr or {"User-Agent": "Mozilla/5.0"}), timeout=t)
            corp = r.read(600)
            return f"{r.status} în {time.time() - t0:.1f}s | {r.headers.get('Content-Type')} | {corp[:300]!r}"
        except Exception as e:  # noqa: BLE001
            extra = ""
            if hasattr(e, "read"):
                try:
                    extra = " | " + repr(e.read(300))
                except Exception:  # noqa: BLE001
                    pass
            return f"EROARE după {time.time() - t0:.1f}s: {e!r}{extra}"

    for u in (arg.split() if arg else []) or [
            "https://portalquery.just.ro/query.asmx", "http://portalquery.just.ro/query.asmx?WSDL",
            "https://portal.just.ro/", "https://api.transparenta.eu/graphql", "https://transparenta.eu/",
            "https://api.transparenta.eu/"]:
        print("==", u, "->", cere(u))
    from monitor_colector import litigii
    cl = litigii.Client() if hasattr(litigii, "Client") else None
    print("== căutare de probă (MUNICIPIUL RADAUTI, ultimele 30 de zile):")
    try:
        cls = [v for v in vars(litigii).values() if isinstance(v, type) and hasattr(v, "cautare")][0]
        t0 = time.time()
        lst = cls().cautare(nume_parte="MUNICIPIUL RADAUTI", d0=date.today() - timedelta(days=30), d1=date.today())
        print(f"   {len(lst)} dosare în {time.time() - t0:.1f}s")
    except Exception as e:  # noqa: BLE001
        print("   EROARE:", repr(e)[:400])
elif fel == "transp":   # unde trimite acum transparenta.eu interogările (adresele API din scripturile paginii)
    import urllib.request
    UA = {"User-Agent": "Mozilla/5.0"}

    def get(u):
        return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("utf-8", "replace")

    def post(u, corp):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, data=corp.encode(), headers=dict(UA, **{"Content-Type": "application/json"})), timeout=60)
            return f"{r.status} {r.read(400)!r}"
        except Exception as e:  # noqa: BLE001
            return f"EROARE {e!r} {e.read(300) if hasattr(e, 'read') else ''!r}"

    h = get("https://transparenta.eu/")
    js = sorted(set(re.findall(r'(?:src|href)="(/assets/[^"]+\.js)"', h)))
    print("== scripturi:", len(js))
    vazute = set()
    for s in js[:40]:
        try:
            t = get("https://transparenta.eu" + s)
        except Exception as e:  # noqa: BLE001
            print("  ", s, e); continue
        for m in re.findall(r'https?://[a-z0-9.\-]*transparenta[a-z0-9.\-]*[^"\'`\s)]*', t) + re.findall(r'["\'`](/(?:api|graphql)[^"\'`]{0,60})["\'`]', t):
            if m not in vazute:
                vazute.add(m); print("  ", s[-30:], "|", m[:150])
    for u in ["https://api.transparenta.eu/graphql", "https://api.transparenta.eu/api/graphql", "https://transparenta.eu/graphql",
              "https://transparenta.eu/api/graphql", "https://api.transparenta.eu/v1/graphql"] + [x for x in vazute if "graphql" in x and x.startswith("http")]:
        print("== POST", u, "->", post(u, '{"query":"{ __typename }"}'))
elif fel == "buget-proba":   # interogările modulului de buget, pe adresa nouă transparenta.eu
    from datetime import date
    from monitor_colector import buget as B
    cl = B.Client()
    print("== URL:", B.URL)
    for nume, f in (("entitate", lambda: cl.q(B.Q_ENTITATE, {"cui": B.CUI_MUNICIPIU})),
                    ("serie", lambda: cl.q(B.Q_SERIE, {"cui": B.CUI_MUNICIPIU, "rt": "EXECUTION_AGG_PRINCIPAL", "a0": 2016, "a1": date.today().year})),
                    ("serie-detaliat", lambda: cl.q(B.Q_SERIE, {"cui": B.CUI_MUNICIPIU, "rt": "EXECUTION_DETAILED", "a0": 2016, "a1": date.today().year})),
                    ("randuri-2025", lambda: [(c, x) for c, x in B.randuri(cl, B.CUI_MUNICIPIU, 2025, "EXECUTION_AGG_PRINCIPAL")][:3] + [len(B.randuri(cl, B.CUI_MUNICIPIU, 2025, "EXECUTION_AGG_PRINCIPAL"))]),
                    ("randuri-2025-detaliat", lambda: len(B.randuri(cl, B.CUI_MUNICIPIU, 2025, "EXECUTION_DETAILED"))),
                    ("entitati", lambda: B.entitati(c, cl))):
        try:
            print("==", nume, "OK:", json.dumps(f(), ensure_ascii=False, default=str)[:900])
        except Exception as e:  # noqa: BLE001
            print("==", nume, "EROARE:", repr(e)[:600])
elif fel == "entitati-cauta":   # CUI-urile unor UAT-uri în transparenta.eu (pentru surse/uat/uat.json); termenii despărțiți prin „|”
    from monitor_colector import buget as B
    cl = B.Client()
    for t in [x.strip() for x in arg.split("|") if x.strip()]:
        try:
            hits = ((cl.q(B.Q_CAUTA.replace("isUat: false", "isUat: true"), {"q": t}).get("searchEntities") or {}).get("hits") or [])
            hits += ((cl.q(B.Q_CAUTA, {"q": t}).get("searchEntities") or {}).get("hits") or [])
            print("==", t, len(hits), "rezultate")
            for h in hits[:12]:
                print("   ", h.get("title"), "|", h.get("cuis"))
        except Exception as e:  # noqa: BLE001
            print("==", t, "EROARE:", repr(e)[:300])
elif fel == "gql-tipuri":   # câmpurile unor tipuri din schema nouă transparenta.eu (introspecție)
    import requests
    U = "https://api.transparenta.eu/api/v1/graphql"
    q = """query($n:String!){ __type(name:$n){ name kind
      fields { name args { name type { name kind ofType { name kind ofType { name kind } } } } type { name kind ofType { name kind ofType { name kind } } } }
      inputFields { name type { name kind ofType { name kind ofType { name kind } } } }
      enumValues { name } } }"""

    def tip(t):
        if not t: return "?"
        if t.get("name"): return t["name"]
        return ("[" if t["kind"] == "LIST" else "") + tip(t.get("ofType")) + ("!" if t["kind"] == "NON_NULL" else "") + ("]" if t["kind"] == "LIST" else "")
    for n in arg.split():
        r = requests.post(U, json={"query": q, "variables": {"n": n}}, timeout=60).json()
        t = (r.get("data") or {}).get("__type")
        if not t:
            print("==", n, "->", json.dumps(r)[:300]); continue
        print("==", n, t["kind"])
        for f in t.get("fields") or []:
            a = ", ".join(f"{x['name']}: {tip(x['type'])}" for x in f.get("args") or [])
            print(f"   {f['name']}({a}): {tip(f['type'])}" if a else f"   {f['name']}: {tip(f['type'])}")
        for f in t.get("inputFields") or []:
            print(f"   {f['name']}: {tip(f['type'])}")
        if t.get("enumValues"):
            print("   enum:", " ".join(e["name"] for e in t["enumValues"]))
elif fel == "convocare":   # ordinea de zi a unei ședințe (din data/sedinte.json): puncte, proiecte, linkuri
    p = os.path.join("data", "sedinte.json")
    sed = json.load(open(p, encoding="utf-8"))
    print("== generat_la", sed.get("generat_la"))
    for c in (sed.get("urmatoare") or []) + (sed.get("recente") or []):
        if arg and c.get("data") != arg.strip():
            print("   (alte ședințe)", c.get("data"), c.get("tip"), len(c.get("ordinea_de_zi") or []), "puncte")
            continue
        print("==", c.get("data"), c.get("ora"), c.get("tip"), c.get("pagina"))
        for k in ("dispozitie", "pdf", "nr_dispozitie"):
            if c.get(k):
                print("   ", k, c[k])
        for x in c.get("ordinea_de_zi") or []:
            ex = {k: v for k, v in x.items() if k not in ("nr", "text")}
            print(f"-- {x.get('nr')}. {x.get('text')}")
            if ex:
                print("     ", json.dumps(ex, ensure_ascii=False)[:600])
elif fel == "src-text":   # ultimele N documente cu text ale unei surse (ex. „src-text pv 2 20000”), pentru orașele fără tabelul pv
    sursa, n, lung = (arg.split() + ["3", "15000"])[:3]
    for d, ti, url, tp in c.execute("SELECT p.date, p.title, d.url, d.text_path FROM documents d JOIN posts p ON p.wp_id=d.wp_id "
                                     "WHERE p.source=? AND d.text_path IS NOT NULL ORDER BY p.date DESC LIMIT ?", (sursa, int(n))):
        if tp and os.path.exists(tp):
            with open(tp, encoding="utf-8", errors="replace") as f:
                t = f.read()
            print("=====", (d or "")[:10], "|", ti, "|", url, "|", len(t), "caractere")
            print(ascunde(t[: int(lung)]))
elif fel == "src-coada":   # finalul ultimelor N documente cu text ale unei surse (numărul și data hotărârii stau des la semnături)
    sursa, n, lung = (arg.split() + ["3", "800"])[:3]
    for d, ti, url, tp in c.execute("SELECT p.date, p.title, d.url, d.text_path FROM documents d JOIN posts p ON p.wp_id=d.wp_id "
                                     "WHERE p.source=? AND d.text_path IS NOT NULL ORDER BY random() LIMIT ?", (sursa, int(n))):
        if tp and os.path.exists(tp):
            with open(tp, encoding="utf-8", errors="replace") as f:
                t = f.read()
            print("=====", (d or "")[:10], "|", ti, "|", url, "|", len(t), "caractere")
            print(ascunde(t[-int(lung):]))
elif fel == "voturi-stat":   # ce s-a extras din procesele-verbale (data/intern-date/voturi.json): totaluri și câteva voturi cu nume
    V = json.load(open("data/intern-date/voturi.json", encoding="utf-8"))
    S = V.get("sedinte") or []
    vot = [v for s_ in S for v in s_.get("voturi") or []]
    cu_nume = [v for v in vot if v.get("nume_impotriva") or v.get("nume_abtineri")]
    print("ședințe", len(S), "| voturi", len(vot), "| cu abțineri/împotrivă", sum(1 for v in vot if v.get("abtineri") or v.get("impotriva")),
          "| cu nume", len(cu_nume), "| consilieri", len(V.get("consilieri") or []))
    print("ani:", sorted({(s_.get("data") or "")[:4] for s_ in S}))
    for v in cu_nume[: int(arg or 8)]:
        print(" -", v.get("data") or "", "p.", v.get("punct"), v.get("pentru"), "/", v.get("impotriva"), "/", v.get("abtineri"),
              "| împotrivă:", ", ".join(v.get("nume_impotriva") or []), "| abțineri:", ", ".join(v.get("nume_abtineri") or []))
    print("consilieri:", "; ".join(f"{c.get('nume')} ({c.get('voturi', c.get('n', ''))})" for c in (V.get("consilieri") or [])[:40]))
elif fel == "pdf-text":   # textul unui PDF public (stratul de text, fără OCR): „pdf-text <url> [caractere]”
    import io
    import urllib.request
    from pypdf import PdfReader
    u, _, lung = arg.partition(" ")
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (monitor-local; Asociatia Radautiul Civic)"}), timeout=90) as r:
        b = r.read()
    if b[:2] == b"PK":   # .docx: textul din word/document.xml, paragraf cu paragraf
        import zipfile
        x = zipfile.ZipFile(io.BytesIO(b)).read("word/document.xml").decode("utf-8", "replace")
        t = "\n".join(re.sub(r"<[^>]+>", "", p) for p in re.findall(r"<w:p[ >].*?</w:p>", x, re.S))
    else:
        t = "\n".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(b)).pages)
    print("PDF", len(b), "octeți |", len(t), "caractere de text")
    print(ascunde(t[: int(lung or 15000)]))
elif fel == "html":   # HTML-ul brut al unei pagini publice, de la prima potrivire a expresiei: „html <url> <regex> [caractere]”
    import urllib.request
    u, rx, lung = (arg.split(" ", 2) + ["", "6000"])[:3]
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (monitor-local; Asociatia Radautiul Civic)"}), timeout=60, context=_ctx()) as r:
        h = r.read().decode("utf-8", "replace")
    m = re.search(rx, h, re.I) if rx else None
    i = m.start() if m else 0
    print("HTTP", r.status, "| potrivire la", i, "din", len(h))
    print(ascunde(h[i: i + int(lung or 6000)]))
elif fel == "pagina":   # o pagină publică a primăriei: titlul, textul și linkurile (filtrate cu o expresie, opțional): „pagina <url> [regex]”
    import html as _h
    import urllib.request
    u, _, filtru = arg.partition(" ")
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (monitor-local; Asociatia Radautiul Civic)"}), timeout=60, context=_ctx()) as r:
            st, h = r.status, r.read().decode("utf-8", "replace")
    except Exception as e:   # noqa: BLE001
        st, h = getattr(e, "code", 0), str(e)
    print("HTTP", st, "|", len(h), "octeți |", re.sub(r"\s+", " ", (re.search(r"<title[^>]*>(.*?)</title>", h, re.S | re.I) or [None, ""])[1])[:120])
    corp = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", h, flags=re.S | re.I)
    print(ascunde(re.sub(r"\s+", " ", _h.unescape(re.sub(r"<[^>]+>", " ", corp)))[:6000]))
    rx = re.compile(filtru or ".", re.I)
    L = [(x, re.sub(r"<[^>]+>|\s+", " ", t).strip()) for x, t in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', h, re.S | re.I)]
    L = [(x, t) for x, t in L if rx.search(x + " " + t)]
    print("== linkuri:", len(L))
    for x, t in L[:150]:
        print("  ", t[:90], "|", x)
elif fel == "post":   # o postare din baza colectorului după wp_id (sau ultimele N postări ale unei surse: post sursa:dispozitii 10)
    import sqlite3
    db = sqlite3.connect(os.path.join("data", "monitor.sqlite"))
    db.row_factory = sqlite3.Row
    a = arg.split()
    if a and a[0].startswith("sursa:"):
        q = db.execute("SELECT wp_id, source, date, modified, title FROM posts WHERE source=? ORDER BY date DESC LIMIT ?", (a[0][6:], int(a[1]) if len(a) > 1 else 10))
    else:
        q = db.execute("SELECT wp_id, source, date, modified, title FROM posts WHERE wp_id=?", (int(a[0]),))
    for r in q:
        print("==", dict(r))
    print("== ultima postare colectată:", dict(db.execute("SELECT max(date) d, max(modified) m FROM posts").fetchone()))
elif fel == "calitate":   # un oraș nou, înainte de „vizibil: public”: ce are, cât de bune sunt titlurile și dacă rămân texte ale Rădăuțiului
    from collections import Counter

    from monitor_colector.ascunde import ascunde as _a
    print("surse:", dict(c.execute("SELECT source, COUNT(*) FROM posts GROUP BY source").fetchall()))
    H = c.execute("SELECT year, number, adoption_date, title FROM hcl").fetchall()
    ob = re.compile(r"\b(privi|pentru|aprob|modific|referito|acord|respin|constat|desemn|valid|stabil|rectific|ales|insusi|însuși)", re.I)
    an = Counter(h[0] for h in H)
    print("hotărâri pe ani (total, cu obiect în titlu, cu dată, numărul maxim):", {a: (n, sum(1 for h in H if h[0] == a and ob.search(h[3] or "")), sum(1 for h in H if h[0] == a and h[2]), max(h[1] or 0 for h in H if h[0] == a)) for a, n in sorted(an.items(), key=lambda x: x[0] or 0)})
    print("documente (total, cu text, erori fără fișier):", c.execute("SELECT COUNT(*), SUM(text_path IS NOT NULL), SUM(fetched_at IS NULL) FROM documents").fetchone())
    for s in [r[0] for r in c.execute("SELECT DISTINCT source FROM posts")]:
        for t, d in c.execute("SELECT title, date FROM posts WHERE source=? AND date <= date('now','+60 days') ORDER BY date DESC LIMIT 3", (s,)):
            print(f"   {s} | {d} | {_a(t or '')[:170]}")
    for f in sorted(os.listdir("data")):
        if f.endswith(".json"):
            with open(os.path.join("data", f), encoding="utf-8", errors="replace") as fh:
                t = fh.read()
            n = [m.start() for m in re.finditer(r"r[aă]d[aă]u[tțţ]i", t, re.I)]
            print(f"   {f}: {len(t) // 1024} KB" + (f"; RĂDĂUȚI de {len(n)} ori: {_a(t[max(0, n[0] - 60):n[0] + 60])!r}" if n else ""))
    if os.path.exists("data/sedinte.json"):
        with open("data/sedinte.json", encoding="utf-8") as fh:
            S = json.load(fh)
        C = S.get("consultare") or []
        print("consultare:", len(C), "proiecte în listă,", sum(1 for p in C if p["deschis"]), "deschise; generat la", S.get("generat_la"))
        for p in [p for p in C if p["deschis"]][:8]:
            print("   deschis |", p["postat"], "| până la", p["termen"], "|", p["termen_din"], "|", _a(p["titlu"])[:150])
    if os.path.exists("data/voturi.json"):
        with open("data/voturi.json", encoding="utf-8") as fh:
            print("voturi:", fh.read()[:300])
