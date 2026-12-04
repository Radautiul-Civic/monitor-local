"""Starea datelor: câte avem din fiecare, cum s-au schimbat față de ieri și dacă ceva a scăzut.

Pe 27.11.2026 baza s-a pierdut și am aflat abia când harta a apărut goală. De atunci, la fiecare colectare:
- se numără ce e în bază și cât de mari sunt fișierele publicate;
- numerele se adaugă la istoric (data/stare-istoric.json, o intrare pe zi);
- dacă un număr a scăzut față de ultima zi cu peste pragul lui, apare o alertă pe pagina internă „Starea datelor”,
  iar cu --strict pasul eșuează, deci GitHub trimite e-mail („Run failed”).

  python -m monitor_colector.stare [--strict] [--accepta]

--accepta: scăderea de azi e reală și acceptată (de exemplu primăria a șters documente); devine noul reper.

Scrie data/_intern/stare.json (doar pentru zona internă).
"""
import json
import os
import sqlite3
import sys
import time

from . import config

ISTORIC = os.path.join(config.DATA_DIR, "stare-istoric.json")
IESIRE = os.path.join(config.DATA_DIR, "_intern", "stare.json")

# (cheie, etichetă, interogare, scăderea admisă)
NUMARATORI = [
    ("hcl", "Hotărâri ale consiliului", "SELECT count(*) FROM hcl", 0.02),
    ("postari", "Postări de pe site-ul primăriei", "SELECT count(*) FROM posts", 0.02),
    ("documente", "Documente", "SELECT count(*) FROM documents", 0.02),
    ("cu_text", "Documente cu text citit", "SELECT count(*) FROM documents WHERE text_path IS NOT NULL", 0.02),
    ("pv", "Procese-verbale citite", "SELECT count(*) FROM pv", 0.02),
    ("urbanism", "Acte de urbanism (certificate și autorizații)", "SELECT count(*) FROM urbanism_acte", 0.02),
    ("adrese", "Adrese cu coordonate pe hartă", "SELECT count(*) FROM geocod WHERE lat IS NOT NULL", 0.05),
    ("contracte", "Contracte din SICAP", "SELECT count(*) FROM sicap_contract", 0.05),
    ("litigii", "Dosare în instanță", "SELECT count(*) FROM litigii_dosar", 0.05),
]
# fișierele pe care se sprijină paginile: (cheie, etichetă, cale în data/)
FISIERE = [
    ("f_liste", "liste.json (hotărâri, proiecte)", "liste.json"),
    ("f_urbanism", "urbanism.json (harta)", "urbanism.json"),
    ("f_teme", "teme.json", "teme.json"),
    ("f_sedinte", "sedinte.json", "sedinte.json"),
    ("f_voturi", "voturi.json (voturi, profiluri)", os.path.join("intern-date", "voturi.json")),
    ("f_sicap", "sicap-explorer.json", "sicap-explorer.json"),
]
SCADERE_FISIER = 0.30


def numara(db_path=None, data_dir=None):
    db_path, data_dir = db_path or config.DB_PATH, data_dir or config.DATA_DIR
    r = {}
    if os.path.exists(db_path):
        db = sqlite3.connect(db_path)
        for k, _, q, _ in NUMARATORI:
            try:
                r[k] = db.execute(q).fetchone()[0]
            except sqlite3.Error:
                r[k] = None
        db.close()
    else:
        r = {k: None for k, *_ in NUMARATORI}
    for k, _, cale in FISIERE:
        p = os.path.join(data_dir, cale)
        r[k] = os.path.getsize(p) if os.path.exists(p) else None
    try:
        v = json.load(open(os.path.join(data_dir, "intern-date", "voturi.json"), encoding="utf-8"))
        r["sedinte_vot"] = len(v.get("sedinte") or [])
        r["consilieri"] = len(v.get("consilieri") or [])
    except (OSError, ValueError):
        r["sedinte_vot"] = r["consilieri"] = None
    return r


def alerte(acum, inainte):
    """Ce a scăzut peste prag față de ultima zi din istoric (sau lipsește de tot)."""
    out = []
    reguli = [(k, e, p) for k, e, _, p in NUMARATORI] + [(k, e, SCADERE_FISIER) for k, e, _ in FISIERE] + \
        [("sedinte_vot", "Ședințe cu voturi citite", 0.02), ("consilieri", "Profiluri de consilieri", 0.10)]
    for k, eticheta, prag in reguli:
        a, v = acum.get(k), (inainte or {}).get(k)
        if a is None and v:
            out.append({"cheie": k, "ce": eticheta, "acum": None, "inainte": v, "text": f"{eticheta}: lipsește (înainte: {v})"})
        elif a is not None and v and a < v * (1 - prag):
            out.append({"cheie": k, "ce": eticheta, "acum": a, "inainte": v,
                        "text": f"{eticheta}: {a}, față de {v} înainte (scădere de {round(100 * (1 - a / v))}%)"})
    if acum.get("hcl") is not None and acum["hcl"] < 1500:
        out.append({"cheie": "hcl", "ce": "Baza de date", "acum": acum["hcl"], "inainte": None,
                    "text": f"Baza are doar {acum['hcl']} hotărâri: pare incompletă"})
    return out


def ruleaza(db_path=None, data_dir=None, azi=None, istoric_path=None, iesire=None, accepta=False):
    azi = azi or time.strftime("%Y-%m-%d", time.gmtime())
    istoric_path, iesire = istoric_path or ISTORIC, iesire or IESIRE
    try:
        ist = json.load(open(istoric_path, encoding="utf-8"))
    except (OSError, ValueError):
        ist = []
    acum = numara(db_path, data_dir)
    vechi = [x for x in ist if x.get("zi") != azi]
    # reperul: cea mai bună valoare din ultimele 7 zile, ca o scădere lentă pe mai multe zile să nu treacă neobservată
    reper = {}
    fereastra = vechi[-7:]
    for i, x in enumerate(fereastra):   # o scădere acceptată (--accepta) devine noul reper: zilele dinaintea ei nu mai contează
        if x.get("acceptat"):
            fereastra = fereastra[i:]
    if accepta:
        fereastra = []
    for x in fereastra:
        for k, v in x.items():
            if k not in ("zi", "acceptat") and isinstance(v, (int, float)) and not isinstance(v, bool) and v > reper.get(k, 0):
                reper[k] = v
    al = alerte(acum, reper)
    azi_e = dict(acum, zi=azi)
    if accepta or any(x.get("zi") == azi and x.get("acceptat") for x in ist):
        azi_e["acceptat"] = True
        al = [a for a in al if a["inainte"] is None]   # rămâne doar alerta de bază incompletă
    ist = (vechi + [azi_e])[-400:]
    json.dump(ist, open(istoric_path, "w", encoding="utf-8"), ensure_ascii=False)
    out = {"calculat_la": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "acum": acum, "reper": reper, "alerte": al,
           "istoric": ist[-90:],
           "etichete": {**{k: e for k, e, *_ in NUMARATORI}, **{k: e for k, e, _ in FISIERE},
                        "sedinte_vot": "Ședințe cu voturi citite", "consilieri": "Profiluri de consilieri"}}
    os.makedirs(os.path.dirname(iesire), exist_ok=True)
    json.dump(out, open(iesire, "w", encoding="utf-8"), ensure_ascii=False)
    return out


if __name__ == "__main__":
    r = ruleaza(accepta="--accepta" in sys.argv)
    print(json.dumps(r["acum"], ensure_ascii=False))
    for a in r["alerte"]:
        print("::error::Starea datelor: " + a["text"])
    if r["alerte"] and "--strict" in sys.argv:
        sys.exit(2)
