"""Pagina „Despre” a portalului național: formularul scrie la mesajele echipei doar de pe monitor.accessinfo.ro, iar legăturile din celelalte pagini duc la ea."""
import glob
import json
import os
import shutil
import subprocess

import pytest

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.skipif(not shutil.which("php"), reason="fără php")
def test_mesajul_ajunge_la_echipa(tmp_path):
    (tmp_path / "accessinfo/despre").mkdir(parents=True)
    shutil.copy(os.path.join(RAD, "site", "contact.php"), tmp_path)
    shutil.copy(os.path.join(RAD, "site_accessinfo", "despre", "mesaj.php"), tmp_path / "accessinfo/despre")
    import socket
    import time
    import urllib.error
    import urllib.request
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    p = subprocess.Popen(["php", "-S", f"127.0.0.1:{port}", "-t", str(tmp_path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def trimite(cale, origine):
        r = urllib.request.Request(f"http://127.0.0.1:{port}/{cale}", json.dumps({"mesaj": "Lipsește o hotărâre", "pagina": "AccessInfo: x"}).encode(), {"Origin": origine})
        try:
            with urllib.request.urlopen(r, timeout=5) as x:
                return x.status
        except urllib.error.HTTPError as e:
            return e.code
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), 0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        N, V = "https://monitor.accessinfo.ro", "https://monitor.radautiulcivic.ro"
        assert [trimite("accessinfo/despre/mesaj.php", x) for x in (N, V, "https://alt.ro", N + ".alt.ro")] == [200, 403, 403, 403]
        assert [trimite("contact.php", x) for x in (V, N)] == [200, 403]   # formularul Rădăuțiului rămâne cum era
        M = json.loads((tmp_path / "intern/date/mesaje.json").read_text())
        assert [m["pagina"] for m in M] == ["AccessInfo: x"] * 2 and not (tmp_path / "accessinfo/intern").exists()
    finally:
        p.terminate()


def test_legaturile():
    for f in glob.glob(os.path.join(RAD, "site_accessinfo", "**", "*.html"), recursive=True):
        if "/stadiu/" in f or "/articole/" in f:   # pagini interne, cu parolă
            continue
        with open(f, encoding="utf-8") as g:
            t = g.read()
        assert "#contact" in t and "Datele tale" in t, f
        assert '<a href="https://radautiulcivic.ro" rel="noopener">Scrie-ne' not in t, f


def test_numele_din_monitoarele_oraselor():
    """Filtrul de nume ajunge doar în monitoarele publice ale celorlalte orașe: nu la Rădăuți și nu pe intern."""
    from monitor_colector import uat_intern as U
    T = U.inrolate(True)
    for u in T:
        pub, pe_intern = U.pagina_uat(u, T, "1"), U.pagina_uat(u, T, "1", intern=True)
        assert ("titlu.js" in pub) == (not u.get("principal")), u["slug"]
        assert "titlu.js" not in pe_intern and pub.count("<script src") == (1 if u.get("principal") else 2), u["slug"]
    if shutil.which("node"):
        with open(os.path.join(RAD, "site", "assets", "app.js"), encoding="utf-8") as f:
            t = f.read()
        i = t.index("  var FARA_NUME = ")
        js = "global.window={};require(%s);var ALT=true,INTERN=false;%s;console.log(JSON.stringify(faraNume(%s)))" % (
            json.dumps(os.path.join(RAD, "site", "assets", "titlu.js")), t[i:t.index("  function get(u)", i)],
            json.dumps({"hcl": [{"nr": 1, "titlu": "Atribuirea directă a contractului de închiriere pentru doamna Popescu Ioana, din Slatina"}, {"nr": 3, "titlu": "APROBAREA VÂNZĂRII CĂTRE XULESCU POPA ION"}, {"nr": 4, "titlu": "Aprobarea vânzării terenului din strada Gării către Xulescu Popa Ion"}, {"nr": 2, "titlu": "Aprobarea bugetului local"}], "consilieri": [{"nume": "Popescu Ion"}]}))
        d = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
        T = {x["nr"]: x["titlu"] for x in d["hcl"]}
        assert T == {1: "Atribuirea directă a contractului de închiriere pentru [nume omis]", 2: "Aprobarea bugetului local", 3: "Numește o persoană. Detaliile sunt în document.",
                     4: "Aprobarea vânzării terenului din strada Gării către [nume omis]"}
        assert d["consilieri"][0]["nume"] == "Popescu Ion"
