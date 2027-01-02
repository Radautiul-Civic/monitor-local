"""Articolele scurte despre hotărâri, cu sumele din document: ciorna se citește, se corectează și se aprobă de Luca în zona internă
(monitor.accessinfo.ro/intern/articole/, site_accessinfo/articole/), și abia apoi apare pe pagina localității. Regulile: docs/ARTICOLE.md.

  python -m monitor_colector.articole texte --judet suceava --cate 2 --zile 120   # textul hotărârilor recente care merită explicate -> /tmp/texte
  python -m monitor_colector.articole preia pachet.bin                            # ciornele trimise criptat (tools/articole.py) -> zona internă
Depozitul și jurnalele sunt publice: textele și ciornele trec doar criptate, iar jurnalul are doar numere."""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSAR = "accessinfo/intern/articole/date"
ID = re.compile(r"^([a-z-]{2,40})/([a-z0-9-]{2,60})/(\d{1,4})-(20\d\d)$")
MAX = {"t": 110, "p": 700, "n": 4, "cifre": 6}


def alese(L, nume, azi, cate):
    """Cele mai importante hotărâri recente, alese cu aceeași regulă ca pe pagină (site/assets/ziar.js)."""
    A = os.path.join(RAD, "site", "assets", "")
    js = ("global.window={};global.document={addEventListener(){},getElementById(){return null}};for(const f of ['titlu','teme','ziar'])require(%s+f+'.js');"
          "const d=JSON.parse(require('fs').readFileSync(0));const L=d.L.map(x=>{const t=window.Titlu.curat(x[3],x[0],x[1]);return {nr:x[0],an:x[1],d:x[2],t:t&&window.Ziar.titlu(t,d.nume)||'',brut:x[3],u:x[4]}});"
          "console.log(JSON.stringify(window.Ziar.alege(L,d.azi,d.cate)))") % json.dumps(A)
    return json.loads(subprocess.run(["node", "-e", js], input=json.dumps({"L": L, "nume": nume, "azi": azi, "cate": cate}), capture_output=True, text=True, check=True).stdout)


def texte(judet, cate, zile, iesire="/tmp/texte", doar=None):
    from .intern_ftp import Intern
    from .national import lista, numeste_persoana
    from .taxe_sume import Documente, Refuz
    azi, de_la = date.today().isoformat(), (date.today() - timedelta(days=zile)).isoformat()
    os.makedirs(iesire, exist_ok=True)
    with Intern() as I:
        AVUTE = set(I.json(f"{DOSAR}/ciorne.json", {}) or {})
        F = [(u, I.json(f"accessinfo/judete/date/{judet}/loc/{u['slug']}.json", None) or {}) for u in lista(judet)["uat"] if not doar or u["slug"] in doar]
    N = {"localitati": 0, "texte": 0, "fara_text": 0, "refuz": 0}

    def una(x):
        u, r = x
        H = [h for h in r.get("hcl") or [] if h[2] and de_la <= h[2] <= azi and not numeste_persoana(h[3] or "") and f"{judet}/{u['slug']}/{h[0]}-{h[1]}" not in AVUTE]
        A = alese(H, u["nume"], azi, cate) if H else []
        C, out = Documente(), []
        for h in A:
            try:
                t, cum = C.intreg(h["u"], nr=h["nr"])
            except Refuz:
                N["refuz"] += 1
                break
            except Exception as e:   # noqa: BLE001
                t, cum = "", type(e).__name__
            if len(t) < 300:
                N["fara_text"] += 1
                continue
            out.append({"id": f"{judet}/{u['slug']}/{h['nr']}-{h['an']}", "loc": u["nume"], "tip": u["tip"], "nr": h["nr"], "an": h["an"], "data": h["d"], "scurt": h["t"], "titlu": h["brut"], "url": h["u"], "cum": cum, "text": t[:60000]})
        if out:
            N["localitati"] += 1
            N["texte"] += len(out)
            with open(os.path.join(iesire, f"{judet}__{u['slug']}.json"), "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False)
    t0 = time.time()
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(una, F))
    print(judet, N, int(time.time() - t0), "s")


def valideaza(a):
    """O ciornă întreagă și curată; ValueError cu ce lipsește. Aceleași limite ca în api.php."""
    m = ID.match(a.get("id") or "")
    if not m:
        raise ValueError("id greșit: " + str(a.get("id"))[:60])
    for k in ("loc", "data", "url", "titlu", "t", "hot", "ins", "fa", "citate"):
        if not a.get(k):
            raise ValueError(f"{a['id']}: lipsește {k}")
    if len(a["t"]) > MAX["t"] or any(len(a[k]) > MAX["n"] or any(len(p) > MAX["p"] for p in a[k]) for k in ("hot", "ins", "fa")) or len(a.get("cifre") or []) > MAX["cifre"]:
        raise ValueError(f"{a['id']}: prea lung")
    tot = " ".join([a["t"]] + a["hot"] + a["ins"] + a["fa"] + [" ".join(x) for x in a.get("cifre") or []])
    if "—" in tot or "–" in tot:
        raise ValueError(f"{a['id']}: linie lungă de pauză")
    if not re.match(r"https?://", a["url"]):
        raise ValueError(f"{a['id']}: adresa documentului")
    return a


def sume(t):
    """Numerele cu greutate dintr-un text: „1.250,5” -> „1250,5”."""
    return {re.sub(r"\.(?=\d{3}(?:\D|$))", "", x).rstrip(".,") for x in re.findall(r"\d[\d.]*(?:,\d+)?", t) if len(re.sub(r"\D", "", x)) > 1}


def fara_dovada(a, text):
    """Numerele din ciornă care nu apar în textul hotărârii (nici în citate, pentru documentele scanate): se verifică de om înainte de trimitere."""
    S = sume(text + " " + " ".join(a["citate"]) + f" {' '.join(ID.match(a['id']).groups()[2:])} {a['data'][:4]} {int(a['data'][8:])} 544 10 30")
    return sorted(sume(" ".join(a["hot"] + [" ".join(x) for x in a.get("cifre") or []])) - S)


def preia(pachet, cheie, I=None):
    from .intern_ftp import Intern
    d = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-pass", "env:CHEIE_PACHET"], input=pachet, capture_output=True, check=True, env=dict(os.environ, CHEIE_PACHET=cheie)).stdout
    N = [valideaza(a) for a in json.loads(d)]
    with (I or Intern()) as I:
        C = I.json(f"{DOSAR}/ciorne.json", {}) or {}
        D = I.json(f"{DOSAR}/decizii.json", {}) or {}
        noi = 0
        for a in N:
            if (D.get(a["id"]) or {}).get("stare") in ("aprobat", "respins"):   # hotărât deja: nu se schimbă pe ascuns
                continue
            noi += a["id"] not in C
            C[a["id"]] = a
        I.scrie(f"{DOSAR}/ciorne.json", C)
    print("ciorne primite:", len(N), "| noi:", noi, "| în zona internă:", len(C))


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("ce", choices=["texte", "preia"])
    p.add_argument("pachet", nargs="?")
    p.add_argument("--judet", default="suceava")
    p.add_argument("--cate", type=int, default=2)
    p.add_argument("--zile", type=int, default=120)
    p.add_argument("--doar", default="")
    a = p.parse_args(argv)
    if a.ce == "texte":
        texte(a.judet, a.cate, a.zile, doar=set(a.doar.split()) or None)
    else:
        with open(a.pachet, "rb") as f:
            preia(f.read(), os.environ["CHEIE_PACHET"])


if __name__ == "__main__":
    sys.exit(main())
