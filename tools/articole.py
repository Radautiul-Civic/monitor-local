"""Trimite ciornele articolelor în zona internă, criptate (depozitul e public):  python tools/articole.py trimite ciorne.json
Pachetul pleacă pe o ramură temporară; cheia ajunge la flux ca parametru al pornirii, mascat în jurnal, ca la tools/posteaza.py. Nimic nu se publică: aprobarea e în panou."""
import json
import os
import secrets
import subprocess
import sys

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
from monitor_colector.articole import valideaza  # noqa: E402

REPO = "Radautiul-Civic/monitor-local"


def _git(*a, **k):
    return subprocess.run(["git", *a], cwd=RAD, check=True, capture_output=True, **k).stdout.decode().strip()


def trimite(f):
    with open(f, encoding="utf-8") as g:
        L = [valideaza(a) for a in json.load(g)]
    cheie, ramura = secrets.token_urlsafe(32), "articole/" + secrets.token_hex(6)
    p = subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-pass", "env:CHEIE_PACHET"], input=json.dumps(L, ensure_ascii=False).encode(), capture_output=True, check=True, env=dict(os.environ, CHEIE_PACHET=cheie)).stdout
    blob = _git("hash-object", "-w", "--stdin", input=p)
    arbore = _git("mktree", input=f"100644 blob {blob}\tpachet.bin\n".encode())
    _git("push", "-q", "origin", f"{_git('commit-tree', arbore, '-m', 'Pachet temporar')}:refs/heads/{ramura}")
    subprocess.run(["gh", "api", "-X", "POST", f"repos/{REPO}/actions/workflows/articole.yml/dispatches", "--input", "-"], check=True,
                   input=json.dumps({"ref": "main", "inputs": {"ce": "preia", "ramura": ramura, "cheie": cheie}}).encode(), capture_output=True)
    print(len(L), "ciorne trimise,", ramura)


if __name__ == "__main__":
    trimite(sys.argv[2])
