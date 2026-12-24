"""O postare obișnuită pe Facebook și Instagram, trimisă din discuția cu Claude (de pe calculator sau de pe telefon).

Intră în aceeași coadă ca postările din panoul intern și apare acolo, la „Publicare”, unde poate fi și anulată.

Depozitul e public, iar o postare nu trebuie să se vadă înainte de vreme. De aceea pachetul (textele și fotografiile)
pleacă criptat, pe o ramură temporară, cu o cheie făcută pe loc; cheia ajunge la flux ca parametru al pornirii, care nu
apare pe pagina publică a rulării. Fluxul „Postare din chat” îl decriptează, îl pune în zona internă și șterge ramura.

  # din sesiunea Claude (cere acces de scriere la depozit), DOAR după ce omul a văzut textul și fotografiile și a spus „da”:
  python tools/posteaza.py trimite --facebook fb.txt --instagram ig.txt --poze 1.jpg 2.jpg --formate fb_postare,ig_carusel
  python tools/posteaza.py trimite --facebook fb.txt --link https://... --formate fb_postare --cand 2026-12-22T19:00
  python tools/posteaza.py trimite ... --proba      # tot drumul, fără să publice și fără să intre în coadă
  python tools/posteaza.py anuleaza <id>            # o postare programată din chat, care n-a plecat încă

  # în flux:
  python tools/posteaza.py preia

Ora e ora României. Formate: fb_postare, ig_carusel (și o singură fotografie), ig_story, fb_story, reel.
Fără fotografii se poate publica doar pe Facebook, ca postare. Story: prima fotografie sau cele din --story 1,3.
"""
import argparse
import ftplib
import io
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from monitor_colector import social as S   # noqa: E402

REPO = "Radautiul-Civic/monitor-local"
FLUX = "posteaza-chat.yml"
MAX_FACEBOOK, MAX_INSTAGRAM, MAX_POZE = 6000, 2200, 10
ID = re.compile(r"^chat-\d{8}-\d{6}-[0-9a-f]{6}$")


def valideaza(c):
    """Cererea verificată și curățată; ValueError cu un mesaj pe înțeles. Se cheamă și la trimitere, și în flux."""
    if not ID.match(str(c.get("id", ""))):
        raise ValueError("id invalid")
    n = [str(x) for x in c.get("cartoane") or []]
    if len(n) > MAX_POZE or len(set(n)) != len(n) or not all(re.match(r"^([1-9]|10)\.jpg$", x) for x in n):
        raise ValueError("cel mult 10 fotografii, numerotate 1.jpg ... 10.jpg")
    form = [k for k in S.NUME if k in (c.get("formate") or [])]
    if not form or len(form) != len(set(c["formate"])):
        raise ValueError("formate: " + ", ".join(S.NUME))
    if not n and form != ["fb_postare"]:
        raise ValueError("fără fotografii se poate publica doar o postare pe Facebook")
    t = c.get("texte") or {}
    fb, ig, re_ = (str(t.get(k) or "").strip() for k in ("facebook", "instagram", "reel"))
    if "fb_postare" in form and not fb:
        raise ValueError("lipsește textul pentru Facebook")
    if "ig_carusel" in form and not ig:
        raise ValueError("lipsește textul pentru Instagram")
    if len(fb) > MAX_FACEBOOK or len(ig) > MAX_INSTAGRAM or len(re_) > MAX_INSTAGRAM:
        raise ValueError(f"text prea lung: Facebook {len(fb)} din {MAX_FACEBOOK}, Instagram {len(ig)} din {MAX_INSTAGRAM}")
    com = str(t.get("comentariu") or "").strip()
    if len(com) > 1000 or (com and "fb_postare" not in form):
        raise ValueError("primul comentariu: cel mult 1000 de caractere și doar împreună cu o postare pe Facebook")
    link = str(c.get("link") or "").strip()
    if link and not re.match(r"^https?://[^\s]{4,1000}$", link):
        raise ValueError("linkul trebuie să înceapă cu https://")
    if link and n:
        raise ValueError("linkul separat merge doar la postările fără fotografii; altfel pune-l în text")
    story = [x for x in c.get("story") or [] if x in n]
    if ("ig_story" in form or "fb_story" in form) and not story:
        story = n[:1]
    cand = str(c.get("cand") or "")
    if cand:
        datetime.strptime(cand, "%Y-%m-%dT%H:%M")
    return {"id": c["id"], "tip": "libera", "analiza": "", "titlu": (fb or ig or re_ or "Story").split("\n")[0][:80],
            "sursa": f"postari/{c['id']}/", "cartoane": n, "story": story, "formate": form,
            "texte": {"facebook": fb, "instagram": ig, "reel": re_, **({"comentariu": com} if com else {})}, "link": link,
            "secunde": max(2, min(8, int(c.get("secunde") or 4))), "cand": cand, "stare": "in_asteptare",
            "creat_la": S.acum(), "de": "din chat", "verificat": True}


def _openssl(date_, cheie, *arg):
    r = subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", *arg, "-pass", "env:POSTARE_CHEIE"],
                       input=date_, capture_output=True, env={**os.environ, "POSTARE_CHEIE": cheie})
    if r.returncode:
        raise RuntimeError("pachetul nu s-a putut cripta sau decripta")
    return r.stdout


def impacheteaza(cerere, poze, cheie):
    """Zip criptat: cerere.json și fotografiile, micșorate și fără metadate."""
    buf = io.BytesIO()
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(buf, "w") as z:
        z.writestr("cerere.json", json.dumps(cerere, ensure_ascii=False))
        for n, p in zip(cerere["cartoane"], poze):
            z.write(S.foto_fb(p, os.path.join(tmp, n)), n)
    return _openssl(buf.getvalue(), cheie, "-salt")


def despacheteaza(date_, cheie, dest):
    """(cererea verificată, {nume: fișier}); din arhivă se iau doar numele așteptate."""
    b = _openssl(date_, cheie, "-d")
    if not zipfile.is_zipfile(io.BytesIO(b)):   # cu o cheie greșită, decriptarea „reușește” uneori (1 din 256), dar iese altceva
        raise RuntimeError("pachetul nu s-a putut decripta")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        c = valideaza(json.loads(z.read("cerere.json").decode("utf-8")))
        f = {}
        for n in c["cartoane"]:
            f[n] = os.path.join(dest, n)
            with open(f[n], "wb") as g:
                g.write(z.read(n))
    return c, f


def _git(*a, **k):
    return subprocess.run(["git", "-C", ROOT, *a], check=True, capture_output=True, **k).stdout.decode().strip()


def _porneste(**intrari):
    arg = []
    for k, v in intrari.items():
        arg += ["-f", f"{k}={v}"]
    subprocess.run(["gh", "workflow", "run", FLUX, "-R", REPO, "--ref", "main", *arg], check=True)


def trimite(a):
    citeste = lambda p: open(p, encoding="utf-8").read() if p else ""   # noqa: E731
    fb = citeste(a.facebook)
    c = {"id": f"chat-{datetime.now(S.RO):%Y%m%d-%H%M%S}-{secrets.token_hex(3)}", "formate": [x.strip() for x in a.formate.split(",") if x.strip()],
         "cartoane": [f"{i + 1}.jpg" for i in range(len(a.poze))], "story": [f"{x.strip()}.jpg" for x in a.story.split(",") if x.strip()],
         "texte": {"facebook": fb, "instagram": citeste(a.instagram) or ("" if len(fb) > MAX_INSTAGRAM else fb), "reel": citeste(a.reel),
                   "comentariu": a.comentariu},
         "link": a.link, "cand": a.cand, "secunde": a.secunde}
    c = valideaza(c)
    if c["cand"] and c["cand"] <= f"{datetime.now(S.RO):%Y-%m-%dT%H:%M}":
        raise ValueError("ora programată a trecut deja (se folosește ora României)")
    cheie = secrets.token_urlsafe(32)
    pachet = impacheteaza(c, a.poze, cheie)
    # un commit fără legătură cu istoricul, doar cu pachetul; nu atinge fișierele din folderul de lucru
    blob = _git("hash-object", "-w", "--stdin", input=pachet)
    arbore = _git("mktree", input=f"100644 blob {blob}\tpachet.bin\n".encode())
    commit = _git("commit-tree", arbore, "-m", "Pachet temporar")
    _git("push", "-q", "origin", f"{commit}:refs/heads/postare/{c['id']}")
    _porneste(id=c["id"], cheie=cheie, proba=str(bool(a.proba)).lower())
    print(c["id"])
    return 0


def _pornire():
    """Parametrii pornirii, din fișierul evenimentului (nu din linia de comandă, care se vede în jurnalul public)."""
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        i = json.load(f).get("inputs") or {}
    if i.get("cheie"):
        print(f"::add-mask::{i['cheie']}", flush=True)
    return i


def preia(I=None, pachet="pachet.bin"):
    """Din flux: pachetul decriptat ajunge în zona internă și cererea în coadă. Întoarce „acum”, „programat”, „proba” sau „anulat”."""
    from monitor_colector.intern_ftp import Intern
    i = _pornire()
    if not ID.match(i.get("id", "")):
        raise ValueError("id invalid")
    with (I or Intern()) as I, tempfile.TemporaryDirectory() as tmp:
        L = I.json(S.CERERI_CHAT, []) or []
        if i.get("anuleaza") == "true":
            x = [y for y in L if y["id"] == i["id"] and y["stare"] == "in_asteptare"]
            if not x or ((I.json(S.STARE, {}) or {}).get(i["id"]) or {}).get("stare"):
                raise ValueError("postarea nu mai poate fi anulată (a plecat deja sau nu există)")
            x[0].update(stare="anulat", anulat_la=S.acum(), anulat_de="din chat")
            I.scrie(S.CERERI_CHAT, L)
            S.curata(I, x[0])
            return "anulat"
        with open(pachet, "rb") as f:
            c, poze = despacheteaza(f.read(), i.get("cheie", ""), tmp)
        if c["id"] != i["id"]:
            raise ValueError("pachetul e al altei postări")
        if any(y["id"] == c["id"] for y in L):   # fluxul reluat de mână: nu se publică de două ori
            return "programat"
        for n, p in poze.items():
            I.urca(p, "intern/" + c["sursa"] + n)
        if i.get("proba") == "true":
            try:
                with tempfile.TemporaryDirectory() as t2:
                    rez = S.publica_cerere(I, None, c, t2, proba=True)
                for k, v in rez.items():
                    print(f"  probă, {S.NUME[k]}: {len(v['fisiere'])} fișiere pregătite")
            finally:
                S.curata(I, c)
            return "proba"
        I.scrie(S.CERERI_CHAT, (L + [c])[-300:])
        return "programat" if c["cand"] else "acum"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="ce", required=True)
    t = sp.add_parser("trimite")
    for k in ("facebook", "instagram", "reel"):
        t.add_argument("--" + k, default="", help="fișier cu textul")
    t.add_argument("--poze", nargs="*", default=[])
    t.add_argument("--formate", default="fb_postare")
    t.add_argument("--story", default="")
    t.add_argument("--link", default="")
    t.add_argument("--comentariu", default="", help="primul comentariu la postarea de pe Facebook (de obicei, linkul spre site)")
    t.add_argument("--cand", default="", help="AAAA-LL-ZZTHH:MM, ora României; gol: acum")
    t.add_argument("--secunde", type=int, default=4)
    t.add_argument("--proba", action="store_true")
    sp.add_parser("anuleaza").add_argument("id")
    sp.add_parser("preia")
    a = ap.parse_args(argv)
    try:
        if a.ce == "trimite":
            return trimite(a)
        if a.ce == "anuleaza":
            if not ID.match(a.id):
                raise ValueError("id invalid (doar postările trimise din chat; celelalte se anulează din panou)")
            _porneste(id=a.id, anuleaza="true")
            return 0
        rez = preia()
    except ftplib.all_errors as e:   # fluxul reia pe alt server (vezi posteaza-chat.yml)
        print(f"::warning::zona internă nu răspunde ({e})")
        rez = "retea"
    except ValueError as e:
        print(f"::error::{e}" if a.ce == "preia" else f"Eroare: {e}", file=sys.stdout if a.ce == "preia" else sys.stderr)
        return 1
    print(f"postare: {rez}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"rezultat={rez}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
