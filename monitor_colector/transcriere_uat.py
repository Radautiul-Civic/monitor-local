"""Transcrierile ședințelor de consiliu din celelalte orașe (Suceava). Lista: surse/uat/inregistrari.json.

Sunetul nu se păstrează la noi; transcrierea stă doar în zona internă, cu parolă:
  accessinfo/intern/uat/<oraș>/sedinte/<id>.json, <id>.html și index.html

  python -m monitor_colector.transcriere_uat plan
  python -m monitor_colector.transcriere_uat finalizeaza --uat suceava --id ID --bucati bucati
"""
import argparse
import glob
import html
import json
import os
import sys
from datetime import datetime

from .uat_intern import INTERN_AI, RADACINA, intern_ai_protejat
from .video import ident, uneste

SURSA = os.path.join(RADACINA, "surse", "uat", "inregistrari.json")
CSS = ("body{font:17px/1.6 system-ui,sans-serif;max-width:820px;margin:0 auto;padding:24px 16px 80px;color:#1d2430;background:#f7f6f1}a{color:#1d5aa8}"
       "input{font:inherit;width:100%;box-sizing:border-box;padding:10px 12px;border:1px solid #b9c2cf;border-radius:10px;margin:12px 0}"
       "p.s{display:grid;grid-template-columns:76px 1fr;gap:10px;margin:0 0 8px}p.s b{font-weight:600;color:#5a6472;font-variant-numeric:tabular-nums}.nota{background:#fff3d6;padding:10px 14px;border-radius:10px}mark{background:#ffe08a}")


def sursa():
    with open(SURSA, encoding="utf-8") as f:
        d = json.load(f)
    return {k: v["sedinte"] for k, v in d.items() if isinstance(v, dict)}


def dosar(uat):
    return f"{INTERN_AI}/uat/{uat}/sedinte"


def plan(intern):
    for uat, L in sursa().items():
        gata = {os.path.basename(x) for x in intern.lista(dosar(uat))}
        for v in L:
            if ident(v) + ".json" not in gata:
                return dict(v, uat=uat, id=ident(v))
    return None


def ora(s):
    s = int(s)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def pasaje(segs, prag=45):
    """Segmentele scurte ale transcrierii, adunate în pasaje de cel mult ~45 de secunde."""
    out = []
    for a, b, t in segs:
        if out and b - out[-1][0] <= prag and a - out[-1][1] < 3:
            out[-1][1], out[-1][2] = b, out[-1][2] + " " + t
        else:
            out.append([a, b, t])
    return out


def invelis(titlu, corp):
    return (f'<!doctype html><html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">'
            f"<title>{html.escape(titlu)}</title><style>{CSS}</style></head><body>{corp}</body></html>")


def pagina(v, segs):
    randuri = "".join(f'<p class="s"><b>{ora(a)}</b><span>{html.escape(t)}</span></p>' for a, _b, t in pasaje(segs))
    return invelis(v["titlu"], (
        f'<p><a href="./">← Toate ședințele</a></p><h1>{html.escape(v["titlu"])}</h1><p><a href="{html.escape(v["url"])}" rel="noopener">Înregistrarea, pe pagina primăriei</a></p>'
        '<p class="nota">Transcriere automată, doar pentru uz intern: numele și cifrele pot fi greșite. Orice citat se verifică pe înregistrare, la minutul indicat.</p>'
        '<label for="q">Caută în transcriere</label><input id="q" type="search"><p id="n" aria-live="polite"></p>' + randuri +
        '<script>const f=s=>s.normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").toLowerCase(),P=[...document.querySelectorAll("p.s")],T=P.map(p=>f(p.textContent));'
        'q.oninput=()=>{const k=f(q.value.trim());let c=0;P.forEach((p,i)=>{const a=!k||T[i].includes(k);p.hidden=!a;p.style.display=a?"":"none";c+=a});n.textContent=k?c+" pasaje":""}</script>'))


def finalizeaza(intern, uat, vid, bucati):
    v = next(x for x in sursa()[uat] if ident(x) == vid)
    segs = uneste(glob.glob(os.path.join(bucati, "**", "parte*.json"), recursive=True))
    if not segs:
        print("::error::nicio bucată transcrisă; nu urc nimic")
        return 1
    if not intern_ai_protejat():   # niciodată pe o pagină fără parolă
        print("::error::zona internă nu cere parola; nu urc transcrierea")
        return 1
    d = dosar(uat)
    intern.scrie(f"{d}/{vid}.json", dict(v, id=vid, segmente=segs, durata=segs[-1][1], transcris_la=datetime.now().isoformat(timespec="seconds")))
    intern.scrie(f"{d}/{vid}.html", pagina(v, segs))
    gata = {os.path.basename(x) for x in intern.lista(d)}
    L = "".join(f'<li><a href="{ident(x)}.html">{html.escape(x["titlu"])}</a></li>' if ident(x) + ".html" in gata else f'<li>{html.escape(x["titlu"])} (în lucru)</li>'
                for x in sorted(sursa()[uat], key=lambda x: x["data"], reverse=True))
    intern.scrie(f"{d}/index.html", invelis("Transcrierile ședințelor", f'<p><a href="../../../{uat}/">← Monitorul intern</a></p><h1>Transcrierile ședințelor de consiliu</h1><ul>{L}</ul>'))
    print(f"transcriere urcată: {len(segs)} segmente, {ora(segs[-1][1])}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ce", choices=("plan", "finalizeaza"))
    for x in ("--uat", "--id", "--bucati"):
        ap.add_argument(x)
    a = ap.parse_args()
    from .intern_ftp import Intern
    with Intern() as I:
        if a.ce == "finalizeaza":
            return finalizeaza(I, a.uat, a.id, a.bucati)
        v = plan(I)
    with open(os.environ.get("GITHUB_OUTPUT", "/dev/stdout"), "a", encoding="utf-8") as f:
        f.write(f"gasit={'da' if v else 'nu'}\n")
        for k in ("id", "url", "uat") if v else ():
            f.write(f"{k}={v[k]}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
