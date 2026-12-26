"""Banii nerambursabili atrași de primării: listele oficiale de proiecte (PNRR, Anghel Saligny, PNDL, AFM, fonduri europene), legate de localități.
Regulile secțiunii: docs/FINANTARI.md."""
import hashlib
import json
import os
import sys
import time

from .intern_ftp import Intern

DOSAR = "verificator-date/finantari"


def adu(adrese, minute=45):
    """{adresa: (stare, tip, bytes) sau (0, motiv, None)}. Le descarcă serverul nostru din România (site_accessinfo/verifica/descarca.php, la 5 minute)."""
    adrese = list(dict.fromkeys(adrese))
    nr = hashlib.sha1(json.dumps([adrese, time.time()]).encode()).hexdigest()[:12]
    with Intern() as I:
        for f in I.lista(DOSAR):
            if f.endswith(".bin"):
                I.sterge(f"{DOSAR}/{f}")
        I.scrie(f"{DOSAR}/cerute.json", {"id": nr, "u": adrese})
    out, t0 = {}, time.time()
    while len(out) < len(adrese) and time.time() - t0 < minute * 60:
        time.sleep(60)
        with Intern() as I:
            S = I.json(f"{DOSAR}/stare.json", None) or {}
            if S.get("id") != nr:
                continue
            for u, r in S["f"].items():
                if u in out:
                    continue
                if r.get("eroare"):
                    out[u] = (0, r["eroare"], None)
                    continue
                out[u] = (r["stare"], r.get("tip") or "", I.citeste(f"{DOSAR}/{r['f']}"))
                I.sterge(f"{DOSAR}/{r['f']}")
    with Intern() as I:
        I.sterge(f"{DOSAR}/cerute.json")
    for u in adrese:
        out.setdefault(u, (0, "serverul nu a apucat să o descarce", None))
    return out
