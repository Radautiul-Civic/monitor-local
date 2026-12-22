"""Stema fiecărui județ și a Capitalei, de pe Wikimedia Commons (proprietatea P94 din Wikidata), ca PNG de 240 px pe înălțime.
Scrie site/assets/embleme/<județ>.png și site/assets/embleme/surse.json (fișierul, autorul, licența)."""
import io
import json
import os
import re
import time
import unicodedata
from urllib.parse import quote, unquote

import requests
from PIL import Image

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IES = os.path.join(RAD, "site", "assets", "embleme")
UA = {"User-Agent": "MonitorLocal/1.0 (https://monitor.accessinfo.ro; contact@radautiulcivic.ro)"}


def slug(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"^(judetul|municipiul)\s+", "", s)).strip("-")


def cere(url, **k):
    for i in range(5):
        r = requests.get(url, headers=UA, timeout=60, **k)
        if r.status_code == 200:
            return r
        time.sleep(10 * (i + 1))
    r.raise_for_status()


Q = """SELECT ?j ?jLabel ?img WHERE { { ?j wdt:P31 wd:Q1776764 } UNION { VALUES ?j { wd:Q19660 } } ?j wdt:P94 ?img . SERVICE wikibase:label { bd:serviceParam wikibase:language "ro". } }"""
with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
    J = {j["slug"] for j in json.load(f)["judete"] if not j.get("consilii")}
os.makedirs(IES, exist_ok=True)
S = {}
for b in cere("https://query.wikidata.org/sparql", params={"query": Q, "format": "json"}).json()["results"]["bindings"]:
    s = slug(b["jLabel"]["value"])
    if s not in J or s in S:
        print("sărit:", b["jLabel"]["value"], b["img"]["value"])
        continue
    fis = unquote(b["img"]["value"].rsplit("/", 1)[-1]).replace("_", " ")
    m = next(iter(cere("https://commons.wikimedia.org/w/api.php", params={"action": "query", "titles": "File:" + fis, "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 300, "format": "json"}).json()["query"]["pages"].values()))["imageinfo"][0]
    e = m.get("extmetadata") or {}
    im = Image.open(io.BytesIO(cere(m["thumburl"]).content)).convert("RGBA")
    im = im.crop(im.getbbox())
    im.thumbnail((240, 240))
    im.save(os.path.join(IES, s + ".png"))
    S[s] = {"fisier": fis, "pagina": "https://commons.wikimedia.org/wiki/File:" + quote(fis.replace(" ", "_")), "licenta": (e.get("LicenseShortName") or {}).get("value"),
            "autor": " ".join(re.sub(r"<[^>]+>", " ", (e.get("Artist") or {}).get("value") or "").split())[:120]}
    print(s, "|", fis, "|", S[s]["licenta"], "|", S[s]["autor"][:50])
    time.sleep(1)
with open(os.path.join(IES, "surse.json"), "w", encoding="utf-8") as f:
    json.dump(S, f, ensure_ascii=False, indent=1, sort_keys=True)
print(len(S), "steme; lipsesc:", ", ".join(sorted(J - S.keys())) or "niciuna")
