"""Cererile din panoul intern: corecturile cu un prompt (tools/corecturi.py) și cartoanele cerute (tools/cartoane.py cereri).

Rulează în fluxul „Cereri din panou”, pornit din panou imediat după cerere. După ce le aplică pe cele găsite, mai
caută cereri noi încă `--asteapta` secunde (la 15 s), ca o a doua corectură la rând să nu mai aștepte pornirea fluxului.
Corecturile analizelor se salvează și în depozit (surse/analize, site_intern/analize).
"""
import argparse
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _numar(cmd, cheie):
    r = subprocess.run([sys.executable] + cmd, cwd=ROOT, capture_output=True, text=True, env={**os.environ, "GITHUB_OUTPUT": ""})
    m = re.search(cheie + r":\s*(\d+)", r.stdout)
    return int(m.group(1)) if m else 0


def _salveaza():
    if not subprocess.run(["git", "status", "--porcelain", "surse/analize", "site_intern/analize"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
        return
    g = lambda *a: subprocess.run(["git", *a], cwd=ROOT, check=False)
    g("config", "user.name", "Monitor local")
    g("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    g("add", "surse/analize", "site_intern/analize")
    g("commit", "-q", "-m", "Analize: corectură cerută din panoul intern")
    for _ in range(3):
        if g("pull", "-q", "--rebase").returncode == 0 and g("push", "-q").returncode == 0:
            return
        time.sleep(5)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--asteapta", type=int, default=0, help="secunde în care mai caută cereri noi după ultima aplicată")
    a = ap.parse_args(argv)
    gata = time.time() + a.asteapta
    while True:
        k = _numar(["tools/cartoane.py", "cereri", "--numara"], "cartoane cerute")
        c = _numar(["tools/corecturi.py", "--numara"], "corecturi")
        if k:
            subprocess.run([sys.executable, "tools/cartoane.py", "cereri"], cwd=ROOT)
        if c:
            subprocess.run([sys.executable, "tools/corecturi.py"], cwd=ROOT)
            _salveaza()
        if k or c:
            gata = max(gata, time.time() + min(a.asteapta, 180))
        elif time.time() >= gata:
            return 0
        else:
            time.sleep(15)


if __name__ == "__main__":
    sys.exit(main())
