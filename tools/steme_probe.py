"""Planșe de control cu toate stemele alese (surse/uat/steme.json), din miniaturile Commons; plus imaginile date ca argumente."""
import io
import json
import sys
import time

from PIL import Image, ImageDraw

extra, sys.argv = sys.argv[1:], sys.argv[:1]
from embleme_uat import LISTA, api, cere, loturi  # noqa: E402

with open(LISTA, encoding="utf-8") as f:
    S = json.load(f)["steme"]
M = {}
for lot in loturi(sorted({x["fisier"] for x in S.values()}), 50):
    q = api("commons.wikimedia.org", titles="|".join("File:" + f for f in lot), prop="imageinfo", iiprop="url", iiurlwidth=120)
    ina = {n["to"]: n["from"] for n in q.get("normalized", [])}
    for p in q.get("pages", []):
        if p.get("imageinfo"):
            M[ina.get(p["title"], p["title"]).split(":", 1)[1]] = p["imageinfo"][0]["thumburl"]
im_ = [("extra%d" % i, u) for i, u in enumerate(extra)] + [(k, M[x["fisier"]]) for k, x in sorted(S.items()) if x["fisier"] in M]
for n, lot in enumerate(loturi(im_, 416)):
    pl = Image.new("RGB", (26 * 74, (len(lot) + 25) // 26 * 88), "white")
    d = ImageDraw.Draw(pl)
    for i, (k, u) in enumerate(lot):
        try:
            im = Image.open(io.BytesIO(cere(u).content)).convert("RGBA")
            im.thumbnail((68, 72))
            pl.paste(im, (i % 26 * 74 + 3, i // 26 * 88 + 2), im)
        except Exception as e:  # noqa: BLE001
            print("eșec", k, str(e)[:80])
        d.text((i % 26 * 74 + 2, i // 26 * 88 + 75), k.split("/")[-1][:12], fill="black")
        time.sleep(0.15)
    pl.save(f"plansa{n}.jpg", quality=80)
