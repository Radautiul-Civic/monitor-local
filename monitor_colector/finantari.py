"""Banii nerambursabili atrași de primării: listele oficiale de proiecte (PNRR, Anghel Saligny, PNDL, AFM, fonduri europene), legate de localități.
Regulile secțiunii: docs/FINANTARI.md."""
import hashlib
import json
import os
import sys
import time

from .intern_ftp import Intern

DOSAR = "verificator-date/finantari"


def adu(adrese, minute=45):
    """{adresa: (stare, tip, bytes) sau (0, motiv, None)}. Le descarcă serverul nostru din România (site_accessinfo/verifica/descarca.php, la 5 minute)."""
    adrese = list(dict.fromkeys(adrese))
    nr = hashlib.sha1(json.dumps([adrese, time.time()]).encode()).hexdigest()[:12]
    with Intern() as I:
        for f in I.lista(DOSAR):
            if f.endswith(".bin"):
                I.sterge(f"{DOSAR}/{f}")
        I.scrie(f"{DOSAR}/cerute.json", {"id": nr, "u": adrese})
    out, t0 = {}, time.time()
    while len(out) < len(adrese) and time.time() - t0 < minute * 60:
        time.sleep(60)
        with Intern() as I:
            S = I.json(f"{DOSAR}/stare.json", None) or {}
            if S.get("id") != nr:
                continue
            for u, r in S["f"].items():
                if u in out:
                    continue
                if r.get("eroare"):
                    out[u] = (0, r["eroare"], None)
                    continue
                out[u] = (r["stare"], r.get("tip") or "", I.citeste(f"{DOSAR}/{r['f']}"))
                I.sterge(f"{DOSAR}/{r['f']}")
    with Intern() as I:
        I.sterge(f"{DOSAR}/cerute.json")
    for u in adrese:
        out.setdefault(u, (0, "serverul nu a apucat să o descarce", None))
    return out


# ---------- sursele ----------
DG = "https://data.gov.ro/dataset/"
SALIGNY = DG + "b87105b2-ed8a-4102-9ff9-735989ab29ed/resource/489bb564-29a1-4462-afce-370b8d843019/download/stadiu-implementare-pni-anghel-saligny-30-iunie-2026.xlsx"
PNDL = DG + "5c3fc14b-7ad8-487d-9da4-b2b4036627cf/resource/7326635c-7eb9-402b-b6cd-9f1bfbb4cceb/download/stadiu-implementare-pndl-30-iunie-2026.xlsx"
PNRR = "https://mfe.gov.ro/pnrr-dashboard/generator/data/"
HARTA = "https://mfe.gov.ro/map2021/"
AFM = "https://www.afm.ro/"
AFM_PAGINI = {   # program: (pagini cu liste; „aprobate” sau „respinse” se vede din adresă)
    "iluminat": ["iluminat_public_cereri_aprobate.php", "iluminat_public_cereri_respinse.php", "iluminat_public_contestatii_aprobate.php"],
    "apa": ["canalizare_cereri_aprobate.php", "canalizare_cereri_respinse.php", "canalizare_contestatii_aprobate.php"],
    "statii": ["statii_reincarcare_cereri_aprobate.php", "statii_reincarcare_cereri_respinse.php", "statii_putere_normala_cereri_aprobate.php", "statii_putere_normala_cereri_respinse.php",
               "infrastructura_alimentare_rezultate_analiza_cereri_aprobate.php", "infrastructura_alimentare_rezultate_analiza_cereri_respinse.php"],
    "cladiri": ["eficienta_energetica_cladiri_publice_cereri_aprobate.php", "eficienta_energetica_cladiri_publice_cereri_respinse.php"],
    "microbuze": ["microbuze_cereri_aprobate.php", "microbuze_cereri_respinse.php"],
    "piste": ["piste_biciclete_cereri_aprobate.php", "piste_biciclete_cereri_respinse.php", "piste_biciclete_contestatii_aprobate.php"],
}
R_UAT = r"^\W*(u\.?\s?a\.?\s?t\.?\b|unitatea administrativ|comun[ae]i?\b|ora[sș]\w*\b|munici?piu\w*\b|jude[tț]ul\b|consiliul jude[tț]ean|prim[aă]ria\b|sector\w*\s*[1-6]\b)"


def _html_legaturi(b, baza):
    import html
    import re
    from urllib.parse import urljoin
    h = b.decode("utf-8", "replace")
    return [(re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip(), urljoin(baza, html.unescape(a)).replace(" ", "%20")) for a, x in re.findall(r"<a[^>]+href=[\"']([^\"'#]+)[\"'][^>]*>(.*?)</a>", h, re.S | re.I)]


def tabele_pdf(b):
    """Rândurile tabelelor dintr-un PDF; fără tabel, rândurile de text."""
    import io

    import pdfplumber
    R = []
    with pdfplumber.open(io.BytesIO(b)) as P:
        for p in P.pages:
            T = p.extract_tables()
            if T:
                R += [[" ".join((c or "").split()) for c in r] for t in T for r in t]
            else:
                R += [[x] for x in (p.extract_text() or "").splitlines()]
            p.flush_cache()
    return R


def foaie(b, cap):
    """Rândurile unei foi Excel ca dicționare; capul de tabel e rândul care conține `cap`."""
    import io

    import openpyxl
    for f in openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True).worksheets:
        C = None
        out = []
        for r in f.iter_rows(values_only=True):
            if C is None:
                v = [" ".join(str(c or "").split()) for c in r]
                if cap in v and len([x for x in v if x]) > 5:
                    C = v
                continue
            if any(c is not None for c in r):
                out.append({k: (x.isoformat() if hasattr(x, "isoformat") else x) for k, x in zip(C, r) if k and x is not None})
        if C:
            return out
    return []


def brut(dosar):
    """Toate listele, aduse și curățate: doar primării, consilii județene și sectoare; firmele și persoanele fizice nu se păstrează."""
    import gzip
    import re
    os.makedirs(dosar, exist_ok=True)

    def pune(nume, d):
        with gzip.open(os.path.join(dosar, nume + ".json.gz"), "wt", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
        print(nume, len(d), "rânduri", flush=True)
    D = adu([SALIGNY, PNDL, PNRR + "contains.json", HARTA] + [AFM + p for L in AFM_PAGINI.values() for p in L])
    for u, (s, t, b) in D.items():
        if s != 200:
            print("::warning::nu s-a putut aduce", u, s, t)
    if D[SALIGNY][2]:
        pune("saligny", foaie(D[SALIGNY][2], "ID_nr"))
    if D[PNDL][2]:
        pune("pndl", foaie(D[PNDL][2], "SIRUTA"))
    F = [x["file"] for x in json.loads(D[PNRR + "contains.json"][2] or b'{"files":[]}')["files"]]
    alese = [PNRR + max(x for x in F if x.endswith(k)) for k in ("-progres_tehnic_proiecte.json.gz", "-masuri.json.gz") if any(x.endswith(k) for x in F)]
    harti = sorted(re.findall(rb"value/(\d{8})-funds\.json", D[HARTA][2] or b""), key=lambda x: x[4:] + x[2:4] + x[:2])
    if harti:
        alese.append(HARTA + "value/" + harti[-1].decode() + "-funds.json")
    pagini, liste = [], []
    for prog, L in AFM_PAGINI.items():
        for p in L:
            for x, a in _html_legaturi(D[AFM + p][2] or b"", AFM + p):
                if re.search(r"(aprob|respin|admis)\w*[-_]?20\d\d(_20\d\d)?\.php$", a):
                    pagini.append((prog, p, a))
                elif a.lower().endswith(".pdf") and "gdpr" not in a and "intrebari" not in a:
                    liste.append((prog, p, x, a))
    E = adu(alese + [a for _, _, a in pagini])
    for prog, p, pg in pagini:
        for x, a in _html_legaturi(E[pg][2] or b"", pg):
            if a.lower().endswith(".pdf") and "gdpr" not in a and "intrebari" not in a:
                liste.append((prog, p, x, a))
    for a in alese:
        s, t, b = E[a]
        if s != 200:
            print("::warning::nu s-a putut aduce", a, s, t)
            continue
        d = json.loads(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b)
        if "progres" in a:
            pune("pnrr", [dict(x, sursa=a) for x in d if x.get("tip_beneficiar") == "UAT" or re.match(R_UAT, x.get("denumire_beneficiar") or "", re.I)])
        elif "masuri" in a:
            pune("masuri", d)
        else:
            C = {}
            for j in d:
                for k in (j, j.get("extras") or {}):
                    for r in k.get("rows") or []:
                        if re.match(R_UAT, r.get("LIDER") or "", re.I) or "administrativ" in (r.get("TIP_ORGANIZAIE") or "").lower():
                            C[r.get("COD_SMIS")] = dict(r, sursa=a)
            pune("coeziune", list(C.values()))
    A = {a: (prog, p, x) for prog, p, x, a in liste}
    P = adu(list(A), 60)
    out = []
    for a, (prog, p, x) in A.items():
        s, t, b = P[a]
        if not b or b[:4] != b"%PDF":
            print("::warning::listă AFM necitită", a, s, t)
            continue
        out.append({"program": prog, "pagina": p, "titlu": x, "url": a, "randuri": tabele_pdf(b)})
    pune("afm", out)


if __name__ == "__main__":
    if sys.argv[1:2] == ["brut"]:
        brut(sys.argv[2] if len(sys.argv) > 2 else "finantari-brut")
