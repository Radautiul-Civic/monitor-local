"""Lista UAT-urilor dintr-un județ (municipii, orașe, comune) cu site-ul oficial, pentru clasamentul de transparență.

    python tools/uat_judet.py Suceava > surse/uat/judet-suceava.json

Sursa: Wikidata (unitățile cu cod SIRUTA aflate direct în județ, site-ul oficial P856). Apoi fiecare site se
deschide o dată: se păstrează adresa finală după redirecționări și starea (merge / nu răspunde). Site-urile lipsă
sau greșite se corectează de mână în fișier (câmpul "site"), iar "sursa_site" spune de unde vine adresa.
"""
import json
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

UA = "MonitorLocal-Verificator/1.0 (+https://monitor.accessinfo.ro; Asociatia Radautiul Civic)"
SPARQL = """
SELECT ?u ?uLabel ?site ?siruta ?tip WHERE {
  ?jud wdt:P31 wd:Q1776764 ; rdfs:label ?l .
  FILTER(LANG(?l) = "ro" && CONTAINS(LCASE(STR(?l)), "%s"))
  ?u wdt:P131 ?jud ; wdt:P843 ?siruta .
  OPTIONAL { ?u wdt:P856 ?site }
  OPTIONAL { ?u wdt:P31 ?tip }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "ro,en". }
}"""
TIPURI = {"Q640364": "comună", "Q16858213": "oraș", "Q15921247": "municipiu", "Q15921300": "oraș", "Q1549591": "oraș"}


def slug(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return "".join(c if c.isalnum() else "-" for c in s).strip("-").replace("--", "-")


def interogheaza(judet):
    q = SPARQL % judet.lower()
    r = urllib.request.Request("https://query.wikidata.org/sparql", data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(),
                               headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
    with urllib.request.urlopen(r, timeout=120) as f:
        return json.load(f)["results"]["bindings"]


def deschide(url):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=25)
        return r.geturl(), r.status
    except Exception as e:
        return None, str(e)[:120]


def main():
    judet = sys.argv[1] if len(sys.argv) > 1 else "Suceava"
    pe = {}
    for b in interogheaza(judet):
        id_ = b["u"]["value"].rsplit("/", 1)[-1]
        u = pe.setdefault(id_, {"nume": b["uLabel"]["value"], "siruta": b["siruta"]["value"], "wikidata": id_, "tipuri": set(), "site": None})
        if "tip" in b:
            u["tipuri"].add(b["tip"]["value"].rsplit("/", 1)[-1])
        if "site" in b and not u["site"]:
            u["site"] = b["site"]["value"]
    uat = []
    for u in sorted(pe.values(), key=lambda x: slug(x["nume"])):
        tip = next((TIPURI[t] for t in ("Q15921247", "Q16858213", "Q15921300", "Q1549591", "Q640364") if t in u["tipuri"]), "")
        nume = u["nume"].replace("Comuna ", "").replace("comuna ", "")
        rand = {"slug": slug(nume), "nume": nume, "tip": tip, "judet": judet, "siruta": u["siruta"], "wikidata": u["wikidata"],
                "site": u["site"], "sursa_site": "wikidata" if u["site"] else None}
        if u["site"]:
            final, stare = deschide(u["site"])
            rand["site_final"], rand["stare"] = final, stare
            time.sleep(0.3)
        uat.append(rand)
    print(json.dumps({"judet": judet, "sursa": "Wikidata, " + time.strftime("%Y-%m-%d"), "numar": len(uat), "uat": uat}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
