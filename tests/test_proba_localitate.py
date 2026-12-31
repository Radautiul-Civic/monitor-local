"""„Localitatea mea” în browser, pe patru localități inventate, câte una din fiecare profil: cifre, misiuni, pașaport, afiș (tools/proba_localitate.py)."""
import json
import os
import subprocess
import sys
from datetime import date, timedelta

import pytest

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pytest.importorskip("playwright")


def _browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        return os.path.exists(p.chromium.executable_path)


pytestmark = pytest.mark.skipif(not _browser(), reason="fără Chromium")


def test_cele_patru_profiluri(tmp_path):
    azi = date.today()
    an = azi.year - 1 if azi.month < 3 else azi.year
    z = lambda n: (azi - timedelta(days=n)).isoformat()
    T = ["privind rectificarea bugetului local pe anul %d, etapa %d", "privind modernizarea drumului comunal DC %d, tronsonul %d", "privind aprobarea Festivalului toamnei, ediția %d, ziua %d"]
    vechi = max(1, (azi - date(an, 1, 1)).days // 12) if azi.year == an else 0
    hcl = lambda k: [[i, an, z((k - i) * vechi) if vechi else f"{an}-{1 + i % 12:02d}-15", T[i % 3] % (an, i + 100), f"https://x.ro/{i}.pdf"] for i in range(1, k + 1)]
    L = {"plina": {"hcl": hcl(11), "pv": [[z(20), "Proces-verbal", "https://x.ro/pv.pdf"]], "sedinte": [[(azi + timedelta(days=5)).isoformat(), "10:00", "", "https://x.ro/c"]]},
         "putina": {"hcl": [[i, an, z(20 + i) if vechi else f"{an}-06-1{i}", ("privind aprobarea %s în localitățile componente ale municipiului și în satele apropiate, " % x) + "împreună cu toate celelalte lucrări necesare " * 3, "https://x.ro/1.pdf"]
                                 for i, x in enumerate(("extinderii rețelei de canalizare", "bugetului local rectificat", "modernizării străzilor", "impozitelor locale"), 1)]}, "numere": {"hcl": [[i, an, None, f"HCL {i}", f"https://x.ro/{i}.pdf"] for i in range(1, 9)]}, "goala": {}}
    d = tmp_path / "accessinfo" / "judete" / "date" / "cluj"
    (d / "loc").mkdir(parents=True)
    for s, x in L.items():
        (d / "loc" / f"{s}.json").write_text(json.dumps({"nume": s.capitalize(), "tip": "comună", "judet": "Cluj", "consiliu_2024": [["A", 6, 55], ["B", 5, 45]], "stare": "ok", "inrolat": "", **x}), encoding="utf-8")
    (d / "judet.json").write_text(json.dumps({"uat": [{"slug": s, "nume": s, "ani": {str(an): len(x.get("hcl") or [])}} for s, x in L.items()]}), encoding="utf-8")
    (tmp_path / "accessinfo" / "judete" / "localitati.json").write_text(json.dumps([["cluj", "Cluj", [[s.capitalize(), s, "c", 1000] for s in L]]]), encoding="utf-8")
    r = subprocess.run([sys.executable, os.path.join(RAD, "tools", "proba_localitate.py"), "--dosar", str(tmp_path)] + [f"cluj/{s}" for s in L], capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert [x.split(" | ")[2].split()[0] for x in r.stdout.splitlines() if x.startswith("##")] == ["vedere", "jumatate", "numere", "nevazuta"]


def test_hotararile_la_gramada(tmp_path):
    """Localitatea cu documente din anul în curs care au mai multe hotărâri la un loc: cartonașul spune asta, nu „nicio hotărâre”."""
    azi = date.today()
    an = azi.year - 1 if azi.month < 3 else azi.year
    d = tmp_path / "accessinfo" / "judete" / "date" / "cluj"
    (d / "loc").mkdir(parents=True)
    (d / "loc" / "la-un-loc.json").write_text(json.dumps({"nume": "Laolaltă", "tip": "comună", "judet": "Cluj", "consiliu_2024": [["A", 6, 55], ["B", 5, 45]], "stare": "ok", "inrolat": "", "hcl": [],
        "grupe": [[f"{an}-01-30", f"HCL ședința 30.01.{an}", "https://x.ro/1.pdf", an], [None, f"HCL mai {an}", "https://x.ro/2.pdf", an], [None, "HCL 2020", "https://x.ro/3.pdf", 2020]]}), encoding="utf-8")
    (d / "judet.json").write_text(json.dumps({"uat": [{"slug": "la-un-loc", "nume": "Laolaltă", "ani": {}}, {"slug": "alta", "nume": "Alta", "ani": {str(an): 3}}]}), encoding="utf-8")
    (tmp_path / "accessinfo" / "judete" / "localitati.json").write_text(json.dumps([["cluj", "Cluj", [["Laolaltă", "la-un-loc", "c", 1000]]]]), encoding="utf-8")
    r = subprocess.run([sys.executable, os.path.join(RAD, "tools", "proba_localitate.py"), "--dosar", str(tmp_path), "cluj/la-un-loc"], capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert f"Hotărâri la grămadă 2 documente din {an}" in " ".join(r.stdout.split()), r.stdout
    assert "Nicio hotărâre" not in r.stdout
