"""Probă, doar citire: stemele sectoarelor (Commons, Wikipedia, imaginile din antetul site-urilor oficiale) și o planșă cu stemele urcate."""
import io
import json
import re
import sys
from urllib.parse import urljoin

from PIL import Image

sys.argv = sys.argv[:1]
from embleme_uat import LISTA, UA, S as SES, cere  # noqa: E402

with open(LISTA, encoding="utf-8") as f:
    S = json.load(f)["steme"]
ks = sorted(S)


def q(g, **p):
    return cere(f"https://{g}/w/api.php", params=dict(p, action="query", format="json", formatversion=2)).json().get("query") or {}


for t in ("Sector Bucuresti stema", "Sectorul 3 Bucuresti", "Bucharest sector coat of arms", "ROU Sector CoA", "Sector 6 Bucharest"):
    print("CAUTARE", t, [x["title"] for x in q("commons.wikimedia.org", list="search", srsearch=t, srnamespace=6, srlimit=15).get("search", [])])
for n in range(1, 7):
    for g, t in (("ro.wikipedia.org", f"Sectorul {n}"), ("ro.wikipedia.org", f"Sectorul {n} (București)"), ("en.wikipedia.org", f"Sector {n} (Bucharest)")):
        for p in q(g, titles=t, prop="images", imlimit=100, redirects=1).get("pages", []):
            print(g, p["title"], [i["title"] for i in p.get("images") or [] if re.search("coa|stem|arms|sector|logo|sigla", i["title"], re.I)])
for u in ("https://www.ps2.ro/", "https://www.primarie3.ro/", "https://ps4.ro/", "https://sector5.ro/", "https://primarie6.ro/"):
    try:
        h = SES.get(u, timeout=60, headers=UA).text
        L = list(dict.fromkeys(urljoin(u, x) for x in re.findall(r"""[\"'(]([^\"'()\s]+\.(?:png|svg|jpe?g|webp|ico))""", h)))
        print("SITE", u, [x for x in L if re.search("logo|stem|sigl|antet|header|icon", x, re.I)][:14], "| primele:", L[:4])
    except Exception as e:  # noqa: BLE001
        print("SITE", u, type(e).__name__)
v = [k for k in ks if k.startswith("suceava/")] + ks[::7]
v = v[:240]
pl = Image.new("RGB", (20 * 78, (len(v) + 19) // 20 * 88), "white")
for i, k in enumerate(v):
    r = SES.get(f"https://monitor.accessinfo.ro/assets/steme/{k}.webp", timeout=30)
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
        print("nu s-a încărcat:", k, r.status_code, r.headers.get("content-type"))
        if i < 3:
            break
        continue
    im = Image.open(io.BytesIO(r.content)).convert("RGBA")
    im.thumbnail((72, 82))
    pl.paste(im, (i % 20 * 78 + 3, i // 20 * 88 + 3), im)
pl.save("plansa.jpg", quality=80)
print("ORDINE", " ".join(v))
