"""„Ce poți influența acum”, probată ca un om: pagina din depozit cu datele publicate, deschisă în browser fără să treacă prin site.
   python tools/proba_participa.py                    toate localitățile cu ceva deschis sau „par deja votate”, plus zece fără nimic deschis
   python tools/proba_participa.py alba/sebes ...     localitățile numite
   --dosar D: datele dintr-un dosar local; --poze N: capturi pentru primele N pagini
Compară ce scrie pagina cu datele brute, scrie o propunere la fiecare localitate și caută texte stricate."""
import argparse
import json
import os
import random
import sys
from datetime import date, timedelta

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [RAD, os.path.join(RAD, "tools")]
from proba_localitate import BAZA, STRICAT, Dosar, ruta  # noqa: E402


def deschis(x, azi):
    return not x[6] and (x[0] >= azi if x[0] else (date.fromisoformat(x[4]) + timedelta(days=x[5])).isoformat() >= azi)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("localitati", nargs="*")
    a.add_argument("--dosar")
    a.add_argument("--poze", type=int, default=0)
    a = a.parse_args()
    from playwright.sync_api import sync_playwright
    from monitor_colector.intern_ftp import Intern
    azi, rau = date.today().isoformat(), 0
    with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
        J = [j["slug"] for j in json.load(f)["judete"] if j["slug"] != "consilii-judetene"]
    with (Dosar(a.dosar) if a.dosar else Intern()) as D, sync_playwright() as p:
        P = {j: (D.json(f"accessinfo/judete/date/{j}/propuneri.json", None) or {}).get("loc") or {} for j in J}
        T = D.json("accessinfo/judete/propuneri.json", None) or {"r": []}
        cu = [f"{j}/{s}" for j in J for s, V in P[j].items() if any(deschis(x, azi) or x[6] for x in V)]
        fara = [f"{j}/{s}" for j in J for s in P[j] if f"{j}/{s}" not in cu]
        L = a.localitati or cu + random.sample(fara, min(10, len(fara)))
        tara = sum(deschis(x, azi) for j in J for V in P[j].values() for x in V)
        b = p.chromium.launch()
        for i, k in enumerate([""] + L):
            for nume, w in (("tel", 390), ("mare", 1280)):
                pg, er = b.new_page(viewport={"width": w, "height": 1000}), []
                pg.on("pageerror", lambda e: er.append(str(e)[:200]))
                pg.route("**/*", ruta(D, {"contor": 0, "cache": {}}))
                j, s = (k.split("/") + [""])[:2]
                pg.goto(BAZA + "participa/" + (f"?judet={j}&loc={s}" if k else ""))
                pg.wait_for_function("document.getElementById('to-s').textContent.indexOf('Se încarcă') < 0" + (" && !document.getElementById('rz').hidden" if k else ""), timeout=90000)
                V = P.get(j, {}).get(s) or []
                n, e = (sum(deschis(x, azi) for x in V) if k else tara), []
                gasite = pg.locator("#rz .pr-c" if k else "#to-l .pr-c").count()
                if gasite != (n if k else min(n, 20)):
                    e.append(f"{gasite} carduri, {n} în date")
                if k and pg.locator("#rz .mare").inner_text().startswith("Da") != bool(n):
                    e.append("răspunsul nu e cel din date")
                if k and any(x[6] for x in V) != ("Par deja votate" in pg.inner_text("#rz")):
                    e.append("„Par deja votate” lipsește sau e în plus")
                if a.poze > i:
                    pg.screenshot(path=os.path.join(RAD, f"captura-participa{i}-{nume}.png"), full_page=bool(k) and w < 500)
                if n:
                    pg.locator("#rz button[data-i]" if k else "#to-l button[data-i]").first.click()
                    m = pg.input_value("#prop")
                    if "Legea nr. 52/2003" not in m or "[localitatea]" in m or STRICAT.search(m):
                        e.append("modelul de propunere: " + m[:200])
                if STRICAT.search(pg.inner_text("main")):
                    e.append("text stricat: " + STRICAT.search(pg.inner_text("main")).group(0))
                if pg.evaluate("document.documentElement.scrollWidth > innerWidth"):
                    e.append("mai lată decât ecranul")
                rau += bool(e or er)
                print("RĂU" if e or er else "bine", k or "toată țara", w, "|", n, "deschise |", "; ".join(e + er), flush=True)
                if k and w < 500 and (n or any(x[6] for x in V)):
                    print("     ", " / ".join(pg.inner_text("#rz").split("\n"))[:900])
                pg.close()
        b.close()
        if len(T["r"]) and sum(1 for x in T["r"] if x[0] and x[0] >= azi) > tara:
            rau += 1
            print("RĂU lista țării are mai multe decât județele")
    print(len(L) + 1, "pagini,", rau, "cu probleme")
    sys.exit(1 if rau else 0)


if __name__ == "__main__":
    main()
