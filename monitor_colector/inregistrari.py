"""Arhiva noastră cu sunetul ședințelor (strict intern).

Transmisiunile de pe Facebook dispar (paginile le șterg sau le fac private), iar transcrierea se face abia mai târziu.
De aceea, la fiecare oră, orice înregistrare adăugată în panou (intern/date/video.json) și încă nearhivată se descarcă
(doar sunetul) și se urcă în zona internă, la intern/inregistrari/<id>.opus (Opus mono, 24 kbps: cam 11 MB pe oră).
Transcrierea folosește întâi copia noastră, apoi linkul original.

intern/date/inregistrari.json ține evidența: {id: {data, url, octeti, secunde, sha256, la}} pentru cele arhivate și
{id: {data, url, eroare, incercari, ultima}} la „esuate”, ca panoul să arate ce link nu mai merge.

  python -m monitor_colector.inregistrari arhiveaza [--minute 40]
  python -m monitor_colector.inregistrari descarca --id <id> --dest audio.opus
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

from .video import CIORNE, VIDEO, ident

FOLDER = "intern/inregistrari"
EVIDENTA = "intern/date/inregistrari.json"
MAX_INCERCARI = 48          # o dată pe oră: două zile, apoi doar la cerere (când linkul se schimbă)
BITRATE = "24k"


def acum():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def de_arhivat(video, evidenta, ciorne=None):
    """Înregistrările fără copie, în ordinea datei (cele mai noi întâi: ele sunt cele care pot dispărea acum).
    Sursele: lista din panou și ciornele rezumatelor (ședințele transcrise înainte să existe arhiva)."""
    gata = evidenta.get("arhivate") or {}
    esuate = evidenta.get("esuate") or {}
    out, vazute = [], set()
    surse = [dict(v, id=ident(v)) for v in video or [] if v.get("data") and v.get("url")]
    for k, c in sorted((ciorne or {}).items()):
        if isinstance(c, dict) and c.get("url"):
            surse.append({"data": c.get("data_sedinta") or c.get("data") or k[:10], "url": c["url"], "id": k})
    for v in surse:
        if v["url"] in vazute:
            continue
        vazute.add(v["url"])
        i = v["id"]
        if i in gata:
            continue
        e = esuate.get(i)
        if e and e.get("url") == v["url"] and e.get("incercari", 0) >= MAX_INCERCARI:
            continue
        out.append(v)
    return sorted(out, key=lambda x: x["data"], reverse=True)


def descarca_sunet(url, dest_opus, timeout=3600):
    """yt-dlp (doar sunetul) -> Opus mono. Întoarce durata în secunde. Ridică RuntimeError cu motivul, la eșec."""
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(["yt-dlp", "--no-progress", "--no-playlist", "-f", "bestaudio/best", "-o",
                            os.path.join(tmp, "sursa.%(ext)s"), url], capture_output=True, text=True, timeout=timeout)
        surse = [f for f in os.listdir(tmp) if f.startswith("sursa.") and not f.endswith(".part")]
        if r.returncode != 0 or not surse:
            linii = [x for x in (r.stderr or r.stdout or "").splitlines() if "ERROR" in x] or (r.stderr or "").splitlines()[-1:]
            raise RuntimeError((linii[-1] if linii else "descărcare eșuată")[:300])
        src = os.path.join(tmp, surse[0])
        r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-vn", "-ac", "1",
                            "-c:a", "libopus", "-b:a", BITRATE, "-application", "voip", dest_opus],
                           capture_output=True, text=True, timeout=timeout)
        if r.returncode != 0 or not os.path.exists(dest_opus):
            raise RuntimeError("conversie eșuată: " + (r.stderr or "")[-200:])
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dest_opus],
                       capture_output=True, text=True)
    try:
        return round(float(r.stdout.strip()))
    except ValueError:
        return None


def sha256(cale):
    h = hashlib.sha256()
    with open(cale, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def arhiveaza(intern, minute=40, descarca=descarca_sunet):
    """Arhivează ce lipsește, în bugetul de timp. Evidența se scrie după fiecare înregistrare."""
    stop = time.time() + minute * 60
    video = intern.json(VIDEO, []) or []
    ev = intern.json(EVIDENTA, {}) or {}
    ev.setdefault("arhivate", {})
    ev.setdefault("esuate", {})
    stats = {"de_arhivat": 0, "arhivate": 0, "esuate": 0, "oprit_la_buget": False}
    lista = de_arhivat(video, ev, intern.json(CIORNE, {}) or {})
    stats["de_arhivat"] = len(lista)
    if lista:   # ca browserul să redea fișierele în panou (zona e deja protejată cu parolă de folderul intern/)
        intern.scrie(FOLDER + "/.htaccess", "AddType audio/ogg .opus\n")
    for v in lista:
        if time.time() > stop:
            stats["oprit_la_buget"] = True
            break
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, v["id"] + ".opus")
            try:
                sec = descarca(v["url"], dest)
                intern.urca(dest, f"{FOLDER}/{v['id']}.opus")
                ev["arhivate"][v["id"]] = {"data": v["data"], "url": v["url"], "octeti": os.path.getsize(dest),
                                           "secunde": sec, "sha256": sha256(dest), "la": acum()}
                ev["esuate"].pop(v["id"], None)
                stats["arhivate"] += 1
                print(f"arhivat {v['id']}: {sec or '?'} s, {os.path.getsize(dest) / 1e6:.1f} MB", flush=True)
            except Exception as e:   # noqa: BLE001 - una eșuată nu le oprește pe celelalte
                vechi = ev["esuate"].get(v["id"]) or {}
                n = (vechi.get("incercari", 0) if vechi.get("url") == v["url"] else 0) + 1
                ev["esuate"][v["id"]] = {"data": v["data"], "url": v["url"], "eroare": str(e)[:300], "incercari": n,
                                         "ultima": acum(), "prima": vechi.get("prima") or acum()}
                stats["esuate"] += 1
                print(f"::warning::{v['id']}: {str(e)[:200]}", flush=True)
        ev["actualizat"] = acum()
        intern.scrie(EVIDENTA, ev)
    return stats


def descarca_copie(intern, vid, dest):
    """Copia noastră, dacă există: True/False."""
    ev = intern.json(EVIDENTA, {}) or {}
    if vid not in (ev.get("arhivate") or {}):
        return False
    return intern.descarca(f"{FOLDER}/{vid}.opus", dest)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("comanda", choices=["arhiveaza", "descarca"])
    ap.add_argument("--minute", type=float, default=40)
    ap.add_argument("--id")
    ap.add_argument("--dest")
    a = ap.parse_args(argv)
    I = Conexiuni()
    if a.comanda == "arhiveaza":
        if not shutil.which("yt-dlp") or not shutil.which("ffmpeg"):
            sys.exit("lipsesc yt-dlp sau ffmpeg")
        print(json.dumps(arhiveaza(I, a.minute), ensure_ascii=False, indent=2))
        return 0
    ok = descarca_copie(I, a.id, a.dest)
    print("copia noastră: " + ("descărcată" if ok else "lipsește"))
    return 0 if ok else 1


class Conexiuni:
    """O conexiune FTP nouă la fiecare operație: descărcarea unei ședințe durează minute, iar conexiunea ar expira."""
    def _op(self, nume, *a):
        from .intern_ftp import Intern
        with Intern() as I:
            return getattr(I, nume)(*a)

    def json(self, p, implicit=None):
        return self._op("json", p, implicit)

    def scrie(self, p, d):
        return self._op("scrie", p, d)

    def urca(self, local, p):
        return self._op("urca", local, p)

    def descarca(self, p, dest):
        return self._op("descarca", p, dest)


if __name__ == "__main__":
    sys.exit(main())
