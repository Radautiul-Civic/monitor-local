"""Corecturile cerute din panoul intern („Corectează cu un prompt”), aplicate cu AI pe descrierea cartoanelor.

  python tools/corecturi.py --numara     câte corecturi așteaptă (pentru fluxul „Publicare pe rețele”)
  python tools/corecturi.py              le aplică

Analiză (surse/analize/<id>.json): descrierea se modifică, cartoanele se redesenează în site_intern/analize/<id>/,
se urcă în zona internă, iar fluxul salvează fișierele în depozit (commit). Ciornă (intern/cartoane/<id>/): descrierea
salvată pe hosting se modifică, cartoanele se redesenează și se urcă; versiunea veche rămâne ca descriere-<data>.json.
Corectura nu inventează fapte: dacă cererea aduce o cifră sau un nume nou, apare la „ce s-a schimbat”, de verificat.
"""
import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cartoane as C  # noqa: E402

CERERI, STARE = "intern/date/corecturi.json", "intern/date/corecturi-stare.json"
SISTEM = """Ești editorul cartoanelor Asociației Rădăuțiul Civic. Primești descrierea JSON a unui set de cartoane pentru Facebook și Instagram
(cartoane, plus textele postărilor în „postari”) și o cerere de corectură scrisă de cineva din echipă.

Reguli:
- Aplici doar ce cere corectura. Tot restul descrierii rămâne neschimbat, cuvânt cu cuvânt.
- Nu inventezi fapte, cifre, nume, voturi sau citate. Dacă cererea aduce o informație nouă, o folosești exact cum e scrisă
  și o spui în „schimbari”, ca să fie verificată pe documente.
- Păstrezi structura descrierii: aceleași chei; blocurile au doar tipurile: {tipuri}. Poți adăuga, scoate sau muta cartoane
  și blocuri dacă cererea o cere. În texte se poate folosi doar <b>.
- Româna corectă, cu diacritice (ș, ț). Nu folosești linia lungă de dialog: în locul ei pui „ - ”.
- Nu pui date personale: CNP, adresă de domiciliu, act de identitate.
- Dacă cererea e neclară sau ți-ar cere să inventezi, nu schimbi nimic și explici în „schimbari”.

Răspunzi doar cu un obiect JSON: {{"descriere": <descrierea completă, după corectură>, "schimbari": "<pe scurt, ce ai schimbat>", "schimbat": true sau false}}"""


def de_aplicat(cereri, stare):
    return [c for c in cereri or [] if c.get("stare") == "in_asteptare" and (stare.get(c.get("id")) or {}).get("stare") not in ("gata", "eroare", "neschimbat")]


def corecteaza(spec, text, apel=None):
    """Descrierea corectată și rezumatul schimbărilor. `apel` (sistem, conținut) -> dict se poate înlocui în teste."""
    if apel is None:
        from monitor_colector.rezumat import apel as _apel
        apel = lambda sistem, continut: _apel(sistem, continut, model=os.environ.get("MC_MODEL_CORECTURI", "claude-sonnet-5-5"), max_tokens=24000)  # noqa: E731
    r = apel(SISTEM.format(tipuri=", ".join(sorted(C.BLOCURI))),
             "Descrierea de acum:\n" + json.dumps(spec, ensure_ascii=False, indent=1) + "\n\nCererea de corectură:\n" + text)
    nou, schimbari = r.get("descriere"), (r.get("schimbari") or "").strip()
    if r.get("schimbat") is False or nou is None:
        return None, schimbari or "Nicio schimbare."
    if not isinstance(nou, dict) or not isinstance(nou.get("cartoane"), list) or not nou["cartoane"]:
        raise ValueError("răspunsul nu are o descriere validă (lipsesc cartoanele)")
    for i, k in enumerate(nou["cartoane"], 1):
        if not isinstance(k, dict) or not k.get("titlu"):
            raise ValueError(f"cartonul {i} nu are titlu")
        for b in k.get("blocuri") or []:
            if not isinstance(b, dict) or b.get("tip") not in C.BLOCURI:
                raise ValueError(f"cartonul {i}: tip de bloc necunoscut „{(b or {}).get('tip')}”")
    for cheie in ("fisier", "resurse", "data", "ciorna", "de_verificat", "foto"):   # ce nu ține de text rămâne cum era
        if cheie in spec:
            nou[cheie] = spec[cheie]
    text_nou = json.dumps(nou, ensure_ascii=False).replace("—", " - ")
    return json.loads(text_nou), schimbari


def _imagini_lipsa(spec, folder):
    """Imaginile pomenite în descriere care nu se găsesc aici (fotografiile stau în afara depozitului public)."""
    nume = set(re.findall(r"[\w\-.]+\.(?:jpe?g|png|webp)", json.dumps(spec, ensure_ascii=False), re.I))
    return sorted(n for n in nume if n != "sala-cl.jpg" and not os.path.exists(os.path.join(C.RES, n)) and not (folder and os.path.exists(os.path.join(folder, n))))


def aplica_analiza(I, c, apel=None):
    slug = c["tinta"]
    p = os.path.join(C.ANALIZE_SRC, slug + ".json")
    if not os.path.exists(p):
        raise ValueError("analiza nu există în surse/analize")
    with open(p, encoding="utf-8") as fh:
        spec = json.load(fh)
    lipsa = _imagini_lipsa(spec, os.path.join(C.ANALIZE_SRC, spec.get("resurse") or slug))
    if lipsa:
        raise ValueError("analiza folosește imagini care nu sunt aici (" + ", ".join(lipsa[:4]) + "); corectura ei se face într-o sesiune de lucru, nu din panou")
    nou, schimbari = corecteaza(spec, c["text"], apel)
    if nou is None:
        return "neschimbat", schimbari
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(nou, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    rand = C.analiza(slug)
    q = os.path.join(C.ANALIZE_OUT, "index.json")
    idx = (json.load(open(q, encoding="utf-8")).get("analize") if os.path.exists(q) else []) or []
    idx = [x for x in idx if x.get("id") != slug] + [rand]
    C.scrie_index(idx)
    if I is not None:
        for n in rand["cartoane"]:
            I.urca(os.path.join(C.ANALIZE_OUT, slug, n), f"intern/analize/{slug}/{n}")
        I.urca(q, "intern/analize/index.json")
    return "gata", schimbari


def aplica_ciorna(I, c, apel=None):
    cid, FOLDER, INDEX = c["tinta"], "intern/cartoane", "intern/date/cartoane.json"
    spec = I.json(f"{FOLDER}/{cid}/descriere.json", None)
    if not spec:
        raise ValueError("ciorna e mai veche decât corecturile (nu are descrierea salvată); se reface singură la următoarea rulare și apoi se poate corecta")
    nou, schimbari = corecteaza(spec, c["text"], apel)
    if nou is None:
        return "neschimbat", schimbari
    with tempfile.TemporaryDirectory() as out:
        nume = C.fa(nou, out)
        for i, n in enumerate(nume, 1):
            with open(os.path.join(out, n), "rb") as fh:
                I.scrie(f"{FOLDER}/{cid}/{i}.png", fh.read())
    I.scrie(f"{FOLDER}/{cid}/descriere-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json", spec)
    I.scrie(f"{FOLDER}/{cid}/descriere.json", nou)
    idx = I.json(INDEX, {}) or {}
    x = idx.get(cid) or {}
    x.update({"titlu": nou.get("titlu") or x.get("titlu"), "cartoane": [f"{i}.png" for i in range(1, len(nume) + 1)], "titluri": [k["titlu"] for k in nou["cartoane"]],
              "postari": nou.get("postari") or x.get("postari") or {}, "generat_la": datetime.now().isoformat(timespec="seconds"), "corectat": True})
    idx[cid] = x
    I.scrie(INDEX, idx)
    return "gata", schimbari


def main(argv=None):
    ap = argparse.ArgumentParser(prog="corecturi", description=__doc__.split("\n")[0])
    ap.add_argument("--numara", action="store_true")
    a = ap.parse_args(argv)
    from monitor_colector.intern_ftp import Intern
    if a.numara:
        try:
            with Intern() as I:
                n = len(de_aplicat(I.json(CERERI, []), I.json(STARE, {}) or {}))
        except Exception as e:   # noqa: BLE001 - hostingul nu răspunde: se reia la rularea următoare
            print(f"::warning::zona internă nu răspunde ({e})")
            n = 0
        print(f"corecturi: {n}")
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"corecturi={n}\n")
        return 0
    with Intern() as I:
        stare = I.json(STARE, {}) or {}
        L = de_aplicat(I.json(CERERI, []), stare)
        if L and os.environ.get("GITHUB_ACTIONS") and not os.environ.get("MC_PLAYWRIGHT_GATA"):
            import subprocess
            subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=True, stdout=subprocess.DEVNULL)
        for c in L:
            try:
                fel, schimbari = (aplica_analiza if c.get("tip") == "analiza" else aplica_ciorna)(I, c)
                stare[c["id"]] = {"stare": fel, "schimbari": schimbari[:1500], "la": datetime.now().isoformat(timespec="seconds")}
                print(f"  {c['id']} ({c['tinta']}): {fel}")
            except Exception as e:   # noqa: BLE001 - o corectură greșită nu le oprește pe celelalte; motivul apare în panou
                stare[c["id"]] = {"stare": "eroare", "mesaj": str(e)[:400], "la": datetime.now().isoformat(timespec="seconds")}
                print(f"::warning::{c['id']}: {e}")
            I.scrie(STARE, stare)
    return 0


if __name__ == "__main__":
    sys.exit(main())
