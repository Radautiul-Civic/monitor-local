"""Descărcarea listelor oficiale: doar de pe site-urile permise, cu robots.txt respectat, și niciodată pornită de pe web."""
import json
import os
import shutil
import subprocess
import time

import pytest

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.skipif(not shutil.which("php"), reason="fără php")
def test_descarca(tmp_path):
    w, d = tmp_path / "www", tmp_path / "date/finantari"
    (w / "nu").mkdir(parents=True)
    d.mkdir(parents=True)
    (w / "robots.txt").write_text("User-agent: Alt\nDisallow: /\n\nUser-agent: *\nDisallow: /nu/\nAllow: /nu/da\n")
    for f in ("a.xlsx", "nu/b", "nu/da"):
        (w / f).write_text(f)
    v = os.path.join(RAD, "site_accessinfo", "verifica")
    with open(os.path.join(v, "descarca.php"), encoding="utf-8") as f:
        (tmp_path / "descarca.php").write_text(f.read().replace("'edu.ro')", "'edu.ro', '127.0.0.1')"))
    shutil.copy(os.path.join(v, "scanare_lib.php"), tmp_path)
    b, s = "http://127.0.0.1:8137", subprocess.Popen(["php", "-S", "127.0.0.1:8137", "-t", str(w)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1)
        (d / "cerute.json").write_text(json.dumps({"id": "z", "u": [b + "/a.xlsx", b + "/nu/b", b + "/nu/da", "http://127.0.0.2/x"]}))
        subprocess.run(["php", str(tmp_path / "descarca.php")], env={**os.environ, "VERIFICA_DATE": str(tmp_path / "date"), "VERIFICA_PERMITE_LOCAL": "1"}, check=True)
    finally:
        s.kill()
    F = json.loads((d / "stare.json").read_text())["f"]
    assert (d / F[b + "/a.xlsx"]["f"]).read_text() == "a.xlsx" and F[b + "/nu/da"]["stare"] == 200
    assert F[b + "/nu/b"] == {"eroare": "robots.txt nu permite"} and "eroare" in F["http://127.0.0.2/x"]
