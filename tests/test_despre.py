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
        with open(f, encoding="utf-8") as g:
            t = g.read()
        assert "#contact" in t and "Datele tale" in t, f
        assert '<a href="https://radautiulcivic.ro" rel="noopener">Scrie-ne' not in t, f
