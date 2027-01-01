"""„Taxele pe anul viitor” și „Banii atrași”, probate ca un om: paginile din depozit cu datele publicate, deschise în browser fără să treacă prin site.
   python tools/proba_taxe_bani.py olt/caracal cluj/rasca ...     localitățile numite;  --dosar D: datele dintr-un dosar local;  --poze N: capturi pentru primele N localități
Compară ce scrie pagina cu datele brute (răspunsul, documentul, suma, numărul de proiecte, programele), caută texte stricate și termene trecute spuse la viitor. Jurnalul e public: titlurile care numesc o persoană nu se scriu."""
import argparse
import os
import re
import sys
from datetime import date

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [RAD, os.path.join(RAD, "tools")]
from monitor_colector.national import numeste_persoana  # noqa: E402
from proba_localitate import BAZA, STRICAT, Dosar, ruta  # noqa: E402

LUNI = "ianuarie februarie martie aprilie mai iunie iulie august septembrie octombrie noiembrie decembrie".split()
INCEPUT = {"votat": "Da, taxele", "posibil": "Probabil da", "proiect": "Am găsit proiectul", "": "Nu am găsit hotărârea"}


def termene_trecute(t, azi):
    """„poate vota până pe 31 decembrie 2026”, citit după 31 decembrie: un termen trecut, spus ca și cum ar mai fi deschis."""
    out = []
    for m in re.finditer(r"\b(?:mai poate|mai poți|pot|poate|poți|mai sunt)\b[^.]{0,120}?\bpână pe (\d{1,2}) (" + "|".join(LUNI) + r")(?: (\d{4}))?", t):
        if f"{m[3] or azi[:4]}-{LUNI.index(m[2]) + 1:02d}-{int(m[1]):02d}" < azi:
            out.append("termen trecut: " + m[0][-140:])
    return out


def suma(t):
    """„23,9 milioane de lei” → 23900000"""
    m = re.match(r"([\d.,]+|o) (?:de )?(mii|mie|milion|milioane|miliard|miliarde)", t)
    return (1 if m[1] == "o" else float(m[1].replace(".", "").replace(",", "."))) * {"mi": 1e3, "mil": 1e6, "mld": 1e9}["mld" if m[2].startswith("miliard") else "mil" if m[2].startswith("mil") else "mi"] if m else None


def vezi_taxe(pg, D, j, s, azi):
    T = D.json(f"accessinfo/judete/date/{j}/taxe.json", None) or {"loc": {}}
    x, rau = T["loc"].get(s), []
    if not x:
        return ["nu e în taxe.json"], "fără date"
    t, h = pg.inner_text("#rz"), pg.locator("#rz .mare").inner_text()
    if not h.startswith(INCEPUT[x["s"]]):
        rau.append(f"răspunsul „{h}”, în date „{x['s']}”")
    if x["s"] and not pg.locator("#rz .doc a.pr").count():
        rau.append("fără legătură la document")
    V = [y["s"] for y in T["loc"].values()]
    n = [int(a.replace(".", "")) for a in re.findall(r"\((\d+)\)", pg.inner_text("#ju-l"))] if pg.locator("#judet").is_visible() else []
    if sum(n) != sum(1 for v in V if v):
        rau.append(f"lista județului: {n}, în date {sum(1 for v in V if v)}")
    return rau, " / ".join(t.split("\n"))


def vezi_bani(pg, D, j, s, azi):
    d, rau = (D.json(f"accessinfo/judete/date/{j}/finantari.json", None) or {}).get(s), []
    if not d:
        return ["nu e în finantari.json"], "fără date"
    S = d.get("s") or {}
    t, a = sum(S.get(k) or 0 for k in ("saligny", "pnrr", "ue")), suma(pg.locator("#rz .mare").inner_text()) if pg.locator("#rz .mare").count() else 0
    if a is None or abs(a - t) > max(1000, t * .06):
        rau.append(f"suma din pagină {a}, în date {t}")
    while pg.locator("#pm").is_visible():
        pg.locator("#pm").click()
    L = pg.locator("#pl li:not(.gol)")
    if L.count() != len(d["p"]):
        rau.append(f"{L.count()} proiecte pe pagină, {len(d['p'])} în date")
    prim, V = {p[1] for p in d["p"]}, pg.locator("#pt > li")
    if sum("v-primit" in c for c in V.evaluate_all("L=>L.map(x=>x.className)")) > len(prim):
        rau.append("mai multe programe „a primit” decât în date")
    for e in pg.locator("#pt > li.v-lipsa").all_inner_texts():
        if "Nu știm dacă a cerut" not in e:
            rau.append("„nu apare pe listă” fără „nu știm dacă a cerut”")
    return rau, pg.inner_text("#rz").replace("\n", " / ") + " || " + pg.inner_text("#ps") + " || " + " / ".join(x.replace("\n", ", ") for x in L.all_inner_texts()[:4] if not numeste_persoana(x))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("localitati", nargs="+")
    a.add_argument("--dosar")
    a.add_argument("--poze", type=int, default=0)
    a = a.parse_args()
    from playwright.sync_api import sync_playwright
    from monitor_colector.intern_ftp import Intern
    azi, tot, rele, S = date.today().isoformat(), 0, 0, {"contor": 0, "cache": {}}
    with (Dosar(a.dosar) if a.dosar else Intern()) as D, sync_playwright() as p:
        b = p.chromium.launch()
        for i, k in enumerate(a.localitati):
            j, s = k.split("/")
            for ce, f in (("taxe", vezi_taxe), ("bani", vezi_bani)):
                for w in (390, 1280):
                    pg, er = b.new_page(viewport={"width": w, "height": 1000}), []
                    pg.on("pageerror", lambda e: er.append(str(e)[:200]))
                    pg.route("**/*", ruta(D, S))
                    pg.goto(f"{BAZA}{ce}/?judet={j}&loc={s}")
                    try:
                        pg.wait_for_function("document.querySelector('#rz').innerText.trim().length > 20", timeout=60000)
                        r, t = f(pg, D, j, s, azi)
                        m = pg.inner_text("main")
                        r += ["text stricat: " + m[max(0, x.start() - 40):x.end() + 40] for x in STRICAT.finditer(m)] + termene_trecute(m, azi)
                        if STRICAT.search(pg.input_value("#cer")) or "[localitatea]" in pg.input_value("#cer"):
                            r.append("modelul de cerere")
                        if pg.evaluate("document.documentElement.scrollWidth > innerWidth"):
                            r.append("mai lată decât ecranul")
                    except Exception as e:   # o localitate care nu merge nu le oprește pe celelalte
                        r, t = ["nu s-a putut proba: " + str(e)[:200]], pg.inner_text("#st")
                    if a.poze > i:
                        pg.screenshot(path=os.path.join(RAD, f"captura-{ce}{i}-{w}.png"), full_page=True)
                    tot, rele = tot + 1, rele + bool(r or er)
                    print("RĂU" if r or er else "bine", ce, k, w, "|", "; ".join(r + er), flush=True)
                    if w == 390:
                        print("     ", "[titlu care numește o persoană]" if numeste_persoana(t) else " ".join(t.split())[:1300])
                    pg.close()
        b.close()
    print(tot, "pagini,", rele, "cu probleme")
    return 1 if rele else 0


if __name__ == "__main__":
    sys.exit(main())
