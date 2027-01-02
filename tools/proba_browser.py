"""Localitățile din care nu iese nimic la citirea obișnuită, citite prin browser (monitor_colector/prin_browser.py). Doar citește; scrie în jurnal numerele, nu titlurile care numesc persoane.
   python tools/proba_browser.py <parte/total> judet/localitate ..."""
import collections
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
sys.path.insert(0, os.path.join(RAD, "tools"))
from fara_hotarari import curat, lista_goale  # noqa: E402
from monitor_colector import national as n  # noqa: E402
from monitor_colector.prin_browser import PrinBrowser  # noqa: E402

n.MAX_PAGINI, n.MAX_SECUNDE = 25, 200


def lista_primita(k):
    """Un registru care își primește lista singur în pagină: câte documente pe categorii și cum arată numele lor."""
    b = PrinBrowser()
    try:
        text, L = b.primite(k, r"/api/file/client/slim/\d+$")
        X = [x for y in L if isinstance(y, list) for x in y if isinstance(x, dict)]
        X = [x for x in X if re.search("hotarari(le|lor)", n.norm(str(x.get("category"))))]   # doar hotărârile: dispozițiile numesc oameni
        print("##", k, len(text), "car.", len(L), "liste", len(X), "hotărâri", *[f"\n   {c}: " + " | ".join(re.sub(r"\d{6,}", "#", str(x.get(c)))[:40] for x in (X[0], X[len(X) // 2], X[-1])) for c in (X[0] if X else {}) if c != "name"], flush=True)
        return k, "listă" if X else "gol"
    except Exception as e:   # noqa: BLE001
        print("##", k, type(e).__name__, str(e)[:120], flush=True)
        return k, "eroare"
    finally:
        b.inchide()


def ce_scrie(b, site, v):
    """Pe paginile de hotărâri din care n-a ieșit nimic: legăturile care nu sunt în meniul primei pagini, ca să se vadă cum sunt numite documentele."""
    L = lambda t: {(a[0], " ".join(re.sub(r"<[^>]+>", " ", a[1]).split())) for a in re.findall(r'(?is)<a\b[^>]*?href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', t or "")}   # noqa: E731
    try:
        meniu = {a[0] for a in L(b.html(site))}
    except Exception:   # noqa: BLE001
        meniu = set()
    P = sorted({x for x in v if re.search(r"hot|hcl", x.lower()) and not re.search(r"proiect|dispoz", x.lower())}, key=len)[:3]
    for x in P:
        try:
            t = b.html(x if x.startswith("http") else site.split("//")[0] + "//" + ("www." if "//www." in site and not x.startswith("www.") else "") + x)   # adresele văzute sunt ținute fără „https://www.”
            N = [a for a in L(t) if a[0] not in meniu]
            txt = " ".join(re.sub(r"(?is)<(script|style|nav|header|footer)\b.*?</\1>|<[^>]+>", " ", t).split())
            print("   >>", k_scurt(x), len(t), "car.", len(N), "legături noi:", " | ".join(f"{curat(a[1])[:60]} -> {k_scurt(a[0])}" for a in N[:7]) or "-", "|| text:", curat(txt[len(txt) // 2:len(txt) // 2 + 160]), flush=True)
        except Exception as e:   # noqa: BLE001
            print("   >>", k_scurt(x), type(e).__name__, flush=True)


def k_scurt(x):
    """Coada adresei; adresele poartă uneori nume de oameni, iar jurnalul e public: din numele fișierului rămân doar cifrele, extensia și cuvintele obișnuite."""
    c = re.sub(r"^https?://[^/]+/", "", x).split("/")[-1]
    return re.sub(r"[^\W\d_]{3,}", lambda m: m.group(0) if re.match(r"(?i)hot|hcl|cons|local|nr|din|priv|pdf|odt|doc|view|php|anex|sed|ord|extra|ian|feb|mar|apr|mai|iun|iul|aug|sep|oct|noi|dec", m.group(0)) else "x", c)[-60:]


def una(k):
    if k.startswith("http"):
        return lista_primita(k)
    j, s = k.split("/")
    u = next((x for x in n.lista(j)["uat"] if x["slug"] == s), None)
    if not u or not u.get("site"):
        return k, "fără site"
    b = PrinBrowser()
    t0 = time.time()
    try:
        c = n.Colectare(u, ses=b)
        r = c.ruleaza()
        v = list(c.vazute)
        L = r["hcl"]
        print("##", k, u["site"], "|", r["stare"][:70], "| hcl", len(L), r["hcl_pe_ani"], "| pr", len(r["proiecte"]), "pv", len(r["pv"]), "| pagini", r["pagini_citite"], int(time.time() - t0), "s",
              *([f"\n      {x[0]}/{x[1]} {x[2]} {curat(x[3])[:110]} > {x[4][:80]}" for x in L[:2] + L[len(L) // 2:len(L) // 2 + 1]] if L else ["\n      " + " ".join(x.split("/", 1)[-1][:60] for x in v[:12])]), flush=True)
        if not L and os.environ.get("CE_SCRIE"):
            ce_scrie(b, u["site"], v)
        return k, "are" if L else "nimic"
    except Exception as e:   # noqa: BLE001
        print("##", k, type(e).__name__, str(e)[:120], flush=True)
        return k, "eroare"
    finally:
        b.inchide()


if __name__ == "__main__":
    a, t = map(int, sys.argv[1].split("/"))
    L = (sys.argv[2:] or lista_goale(r"ok$|pagina de start|.*unde lista"))[a - 1::t]   # citite fără hotărâri, doar cu JavaScript, liste cu cheie
    with ThreadPoolExecutor(3) as ex:
        print(collections.Counter(x[1] for x in ex.map(una, L)))
