"""Controlul notelor de transparență ale unor județe, după ce s-a schimbat felul în care se dau (pe datele publicate, accessinfo/clasament/).
   python tools/control_note.py bacau olt                          notele schimbate cu peste 15 puncte, cu cauza; localitățile fără notă; dovezi de deschis
   python tools/control_note.py suceava --inainte 2027-01-01       nota dinainte = ultima de dinaintea acestei zile
   python tools/control_note.py bacau --dovezi 30 --doar buget,pv  doar dovezile acestor obligații
Rapoartele vechi vin din rulările păstrate de GitHub (cinci zile), când mai sunt; altfel rămâne doar cifra din istoric. Nu schimbă nimic.
Jurnalul e public: o dovadă al cărei titlu sau a cărei adresă pare să numească o persoană nu se scrie."""
import argparse
import collections
import io
import json
import os
import random
import re
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
VALOARE = {"gasit": 1, "vechi": .5, "partial": .5, "negasit": 0}


def scor(r, fara=()):
    """Nota raportului dacă obligațiile din `fara` nu s-ar fi găsit."""
    p = o = 0
    for i in r.get("indicatori") or []:
        if i.get("informativ") or not i.get("pondere"):
            continue
        p += i["pondere"]
        o += 0 if i["id"] in fara else i["pondere"] * VALOARE.get(i["stare"], 0)
    return round(100 * o / p) if p else 0


def schimbari(v, n):
    """Ce obligații și-au schimbat starea între două rapoarte: „buget: negasit > gasit (+3)”."""
    a = {i["id"]: i for i in v.get("indicatori") or []}
    out = []
    for i in n.get("indicatori") or []:
        x = a.get(i["id"])
        if x and x["stare"] != i["stare"] and i.get("pondere") and not i.get("informativ"):
            out.append((i["pondere"] * (VALOARE.get(i["stare"], 0) - VALOARE.get(x["stare"], 0)), f"{i['id']} {x['stare']}>{i['stare']}"))
    return [t for _, t in sorted(out, key=lambda z: -abs(z[0]))]


def api(cale):
    q = urllib.request.Request(f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{cale}", headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"]})
    return q


class FaraAntet(urllib.request.HTTPRedirectHandler):   # arhiva stă pe alt server, care refuză antetul nostru de autorizare
    def redirect_request(self, *a, **k):
        q = super().redirect_request(*a, **k)
        if q is not None:
            q.remove_header("Authorization")
        return q


def rapoarte_vechi(judete, inainte):
    """{județ: {localitate: raport}} din ultima rulare păstrată de dinainte de ziua cerută."""
    R, rulari = {j: {} for j in judete}, collections.defaultdict(dict)
    if not os.environ.get("GH_TOKEN"):
        return R
    for p in range(1, 40):
        L = json.load(urllib.request.urlopen(api(f"actions/artifacts?per_page=100&page={p}"), timeout=60))["artifacts"]
        for a in L:
            j, sep, _ = a["name"].partition("--")
            if sep and j in R and not a["expired"] and a["created_at"] < inainte:
                rulari[j].setdefault(a["workflow_run"]["id"], []).append(a)
        if len(L) < 100:
            break
    desc = urllib.request.build_opener(FaraAntet)
    for j, x in rulari.items():
        for a in x[max(x)]:
            z = zipfile.ZipFile(io.BytesIO(desc.open(api(f"actions/artifacts/{a['id']}/zip"), timeout=120).read()))
            for n in z.namelist():
                s = os.path.basename(n)
                if s.endswith(".json") and not s.endswith((".eroare.json", ".loc.json", "-linkuri.json")):
                    try:
                        r = json.loads(z.read(n))
                    except ValueError:
                        continue
                    if isinstance(r, dict) and r.get("indicatori"):
                        R[j][s[:-5]] = r
    return R


def fara_nume(L):
    """Pentru fiecare text, True dacă pare să numească o persoană (aceeași regulă ca pe site, plus cea din colector)."""
    from monitor_colector.national import numeste_persoana
    js = "global.window={};require(%s);const L=JSON.parse(require('fs').readFileSync(0));console.log(JSON.stringify(L.map(x=>!!window.Titlu.nume(x))))" % json.dumps(os.path.join(RAD, "site", "assets", "titlu.js"))
    N = json.loads(subprocess.run(["node", "-e", js], input=json.dumps(L), capture_output=True, text=True, check=True).stdout)
    return [bool(a or numeste_persoana(t)) for a, t in zip(N, L)]


def main():
    from monitor_colector.intern_ftp import Intern
    a = argparse.ArgumentParser()
    a.add_argument("judete", nargs="+")
    a.add_argument("--inainte", default="2027-01-01T04:00:00Z")
    a.add_argument("--prag", type=int, default=15)
    a.add_argument("--dovezi", type=int, default=40)
    a.add_argument("--doar", default="")
    a = a.parse_args()
    V, D, pe_id = rapoarte_vechi(a.judete, a.inainte), [], collections.Counter()
    doar = set(x for x in a.doar.split(",") if x)
    for j in a.judete:
        with open(os.path.join(RAD, "surse", "judete", j + ".json"), encoding="utf-8") as f:
            LISTA = {u["slug"]: u for u in json.load(f)["uat"]}
        with Intern() as I:
            C = I.json(f"accessinfo/clasament/{j}.json", {}) or {}
            H = I.json(f"accessinfo/clasament/{j}-istoric.json", {}) or {}
            R = {x["slug"]: I.json(f"accessinfo/clasament/{j}/{x['slug']}.json", None) or {} for x in C.get("uat") or [] if "scor" in x}
        cu, fara, T = [x for x in C.get("uat") or [] if "scor" in x], [x for x in C.get("uat") or [] if "scor" not in x], []
        for x in cu:
            s, r, h = x["slug"], R[x["slug"]], [y for y in H.get(x["slug"]) or [] if (y.get("data") or "") < a.inainte[:10]]
            noi = (r.get("adanc") or {}).get("gasite") or []
            T.append((x, r, V[j].get(s), h[-1] if h else None, noi))
            for i in r.get("indicatori") or []:
                if i["id"] in noi and i["stare"] != "negasit" and (not doar or i["id"] in doar):
                    pe_id[i["id"]] += 1
                    D += [(j, s, i["id"], i["stare"], d.get("text") or "", d.get("url") or "") for d in (i.get("dovezi") or [])[:1]]
        dif = [x["scor"] - h["scor"] for x, _, _, h, _ in T if h and not x.get("anterior")]
        print(f"\n== {j} | din {C.get('data')} | cu notă {len(cu)} (din care {sum(bool(x.get('anterior')) for x in cu)} păstrate de data trecută), fără notă {len(fara)}"
              f" | comparabile {len(dif)}: în medie {sum(dif) / max(1, len(dif)):+.1f}, peste prag în sus {sum(d > a.prag for d in dif)}, în jos {sum(d < -a.prag for d in dif)} | rapoarte vechi {len(V[j])}")
        for x, r, v, h, noi in sorted(T, key=lambda t: (t[0]["scor"] - t[3]["scor"]) if t[3] else 0):
            if not h or abs(x["scor"] - h["scor"]) <= a.prag or x.get("anterior"):
                continue
            g = lambda u: re.sub(r"^https?://(www\.)?", "", u or "").split("/")[0].lower()   # noqa: E731
            print(f" {x['scor'] - h['scor']:+d} | {x['slug']} | {h['scor']} ({h.get('data')}) > {x['scor']} ({x.get('data')}), fără a doua treaptă {scor(r, noi)} | pagini {(v or {}).get('pagini', '?')} > {r.get('pagini')}"
                  + (f" | ALT SITE: {g(v.get('url'))} > {g(r.get('url'))}" if v and g(v.get("url")) != g(r.get("url")) else "") + f" | {r.get('url')}"
                  + (f"\n      {'; '.join(schimbari(v, r)[:16])}" if v else ""))
        for x in fara:
            h = [y for y in H.get(x["slug"]) or [] if (y.get("data") or "") < a.inainte[:10]]
            print(f" fără | {x['slug']} | {LISTA.get(x['slug'], {}).get('site')} | {str(x.get('eroare'))[:90]}" + (f" | avea {h[-1]['scor']}" if h else ""))
    print("\n== ce a găsit în plus a doua treaptă, pe obligații:", ", ".join(f"{k} {n}" for k, n in pe_id.most_common()))
    random.shuffle(D)
    D = D[:a.dovezi]
    ASC = fara_nume([d[4] for d in D])
    ADR = fara_nume([re.sub(r"[-_/.%+]+", " ", urllib.parse.unquote(d[5])) for d in D])
    for d, x, y in zip(D, ASC, ADR):
        print(" dovadă |", " | ".join(d[:4]), "|", "[nume ascuns]" if x or y else f"{d[4][:110]} | {d[5][:230]}")


if __name__ == "__main__":
    main()
