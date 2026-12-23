"""Probă, doar citire: categoriile de pe Commons în care stau stemele localităților și fișierele pentru sectoarele Capitalei; plus o planșă cu stemele alese."""
import io
import json
import sys

from PIL import Image

sys.argv = sys.argv[:1]
from embleme_uat import LISTA, api, cere  # noqa: E402

with open(LISTA, encoding="utf-8") as f:
    S = json.load(f)["steme"]
ks = sorted(S)
C = {}
for p in api("commons.wikimedia.org", titles="|".join("File:" + S[k]["fisier"] for k in ks[::max(1, len(ks) // 48)][:48]), prop="categories", cllimit="max")["pages"]:
    for c in p.get("categories") or []:
        C[c["title"]] = C.get(c["title"], 0) + 1
print("CATEGORII:", [x for x in sorted(C.items(), key=lambda x: -x[1]) if "rms" in x[0]][:40])
for cat in ("Category:Coats of arms of Romania", "Category:Coats of arms of Bucharest", "Category:Coats of arms of municipalities of Romania", "Category:Coats of arms of communes of Romania", "Category:Coats of arms of places in Romania"):
    q = api("commons.wikimedia.org", list="categorymembers", cmtitle=cat, cmlimit=200)["categorymembers"]
    print("==", cat, len(q), [x["title"] for x in q][:70])
for q in ("Sector 1 Bucuresti stema", "Sectorul 3 București CoA", "Bucharest sector coat of arms", "ROU Sector CoA"):
    print("CAUTARE", q, [x["title"] for x in api("commons.wikimedia.org", list="search", srsearch=q, srnamespace=6, srlimit=15)["search"]])
for n in range(1, 7):
    for g, t in (("ro.wikipedia.org", f"Sectorul {n} (București)"), ("en.wikipedia.org", f"Sector {n} (Bucharest)")):
        for p in api(g, titles=t, prop="images", imlimit=60, redirects=1)["pages"]:
            print(g, p["title"], [i["title"] for i in p.get("images") or [] if any(w in i["title"].lower() for w in ("coa", "stem", "arms", "sector", "logo", "sigla"))])
v = [k for k in ks if k.startswith("suceava/")] + ks[::9]
v = v[:192]
pl = Image.new("RGB", (16 * 90, (len(v) + 15) // 16 * 100), "white")
for i, k in enumerate(v):
    try:
        im = Image.open(io.BytesIO(cere(f"https://monitor.accessinfo.ro/assets/steme/{k}.webp").content)).convert("RGBA")
        im.thumbnail((84, 94))
        pl.paste(im, (i % 16 * 90 + 3, i // 16 * 100 + 3), im)
    except Exception as e:  # noqa: BLE001
        print("nu s-a încărcat:", k, str(e)[:60])
        if i > 5 and i < 9:
            break
pl.save("plansa.jpg", quality=80)
print("ORDINE", " ".join(v))
