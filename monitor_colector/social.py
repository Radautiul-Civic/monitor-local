"""Publicarea pe Facebook și Instagram a analizelor (cartoanele și textele), la cererea echipei din panoul intern.

Panoul intern („Publicare”) scrie cererile în intern/date/publicari.json: analiza, cartoanele alese, formatele
(postare pe Facebook, carusel pe Instagram, story pe Instagram și pe Facebook, reel), textele și ora. Fluxul GitHub
„Publicare pe rețele” rulează la 10 minute, ia cererile ajunse la oră și le publică prin API-ul Meta (Graph API).
Rezultatul se scrie separat, în intern/date/publicari-stare.json, ca panoul și fluxul să nu scrie în același fișier.

Instagram nu primește fișiere, ci adrese publice: imaginile și videoclipul se urcă pentru câteva minute într-un folder
public cu nume aleatoriu (media-social/<token>/) și se șterg după publicare.

Pe lângă analize, se publică și postări obișnuite (tip „libera”): un text, cu sau fără fotografii, cu sau fără link. Vin din
panou („Postare nouă”, în același publicari.json) sau din discuția cu Claude (tools/posteaza.py, în publicari-chat.json, fișier
separat ca panoul și fluxul să nu scrie în același loc). Fotografiile stau în intern/postari/<id>/ și se șterg după publicare.

Datele de acces stau doar în secretele depozitului GitHub (niciodată pe hosting sau în cod):
  META_PAGE_ID      id-ul paginii de Facebook a asociației
  META_PAGE_TOKEN   tokenul paginii (de durată lungă), cu pages_manage_posts, pages_read_engagement,
                    instagram_basic, instagram_content_publish
  META_IG_USER_ID   id-ul contului de Instagram profesional legat de pagină
Fără ele, cererile rămân în așteptare, cu mesajul „lipsesc datele de acces Meta”.

  python -m monitor_colector.social             # publică ce e de publicat
  python -m monitor_colector.social --proba     # pregătește imaginile și videoclipul, fără să publice nimic
"""
import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import requests

CERERI = "intern/date/publicari.json"
CERERI_CHAT = "intern/date/publicari-chat.json"
STARE = "intern/date/publicari-stare.json"
MEDIA = "media-social"
SITE = os.environ.get("MC_SITE_URL", "https://monitor.radautiulcivic.ro").rstrip("/")
API = "https://graph.facebook.com/" + os.environ.get("META_API_VERSION", "v23.0")
RO = ZoneInfo("Europe/Bucharest")
FUNDAL = (246, 243, 236)   # fundalul cartoanelor (tools/cartoane.py)
NUME = {"fb_postare": "Facebook, postare", "ig_carusel": "Instagram, carusel", "ig_story": "Instagram, story",
        "fb_story": "Facebook, story", "reel": "Reel (Instagram și Facebook)"}


def toate_cererile(I):
    """Cererile din panou și cele venite din discuția cu Claude."""
    return (I.json(CERERI, []) or []) + (I.json(CERERI_CHAT, []) or [])


def acum():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def de_publicat(cereri, stare, cand=None):
    """Cererile în așteptare ajunse la oră (ora din panou e ora României), fără cele gata sau anulate."""
    cand = cand or datetime.now(RO)
    out = []
    for c in cereri or []:
        if c.get("stare") != "in_asteptare":
            continue
        s = (stare or {}).get(c.get("id")) or {}
        # fara_acces: cererea a așteptat datele Meta; nu pleacă singură când apar, se retrimite din panou (poate fi veche)
        if s.get("stare") in ("publicat", "partial", "eroare", "in_lucru", "fara_acces"):
            continue
        if c.get("cand"):
            try:
                t = datetime.strptime(c["cand"], "%Y-%m-%dT%H:%M").replace(tzinfo=RO)
            except ValueError:
                continue
            if t > cand:
                continue
        out.append(c)
    return out


# ---------- imaginile pentru story și reel (9:16) ----------
def vertical(src, dest):
    """Cartonul pătrat (1080 × 1080) pe un fundal 1080 × 1920 în aceeași culoare."""
    from PIL import Image
    im = Image.open(src).convert("RGB")
    if im.size != (1080, 1080):
        im = im.resize((1080, 1080))
    v = Image.new("RGB", (1080, 1920), FUNDAL)
    v.paste(im, (0, 420))
    v.save(dest, "JPEG", quality=92)
    return dest


def jpeg(src, dest):
    from PIL import Image
    Image.open(src).convert("RGB").save(dest, "JPEG", quality=92)
    return dest


def reel(cadre, dest, secunde=4):
    """Videoclip 1080 × 1920, H.264, 30 fps, câte `secunde` pe carton, cu trecere prin estompare; pistă audio tăcută
    (unele aplicații refuză videoclipurile fără sunet). Fără muzică: drepturile de autor."""
    n = len(cadre)
    intrari = []
    for c in cadre:
        intrari += ["-loop", "1", "-t", str(secunde), "-i", c]
    fil = []
    for i in range(n):
        fil.append(f"[{i}:v]scale=1080:1920,setsar=1,format=yuv420p,fps=30,"
                   f"fade=t=in:st=0:d=0.4,fade=t=out:st={secunde - 0.4}:d=0.4[v{i}]")
    fil.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *intrari,
           "-f", "lavfi", "-t", str(n * secunde), "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
           "-filter_complex", ";".join(fil), "-map", "[v]", "-map", f"{n}:a",
           "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", dest]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise RuntimeError("reel: " + (r.stderr or "")[-300:])
    return dest


# ---------- fotografiile obișnuite (orice proporție, nu doar cartoane pătrate) ----------
def _foto(src):
    from PIL import Image, ImageOps
    return ImageOps.exif_transpose(Image.open(src)).convert("RGB")   # telefonul ține rotirea în EXIF


def foto_fb(src, dest, latura=2048):
    """Fotografia întreagă, cel mult 2048 px pe latura mare, fără metadate (locul fotografiei nu se publică)."""
    im = _foto(src)
    im.thumbnail((latura, latura))
    im.save(dest, "JPEG", quality=90)
    return dest


def raport_ig(src):
    """Proporția pentru Instagram: a primei fotografii, adusă între 4:5 și 1,91:1 (în afara lor, API-ul refuză imaginea)."""
    im = _foto(src)
    return min(1.91, max(0.8, im.width / im.height))


def foto_cadru(src, dest, w, h):
    """Fotografia întreagă în cadrul w × h; marginile rămase se umplu cu aceeași fotografie, estompată."""
    from PIL import Image, ImageFilter, ImageOps
    im = _foto(src)
    f = ImageOps.contain(im, (w, h))
    if abs(f.width - w) <= 2 and abs(f.height - h) <= 2:
        f = im.resize((w, h))
    fundal = ImageOps.fit(im, (max(1, w // 8), max(1, h // 8))).filter(ImageFilter.GaussianBlur(6)).resize((w, h), Image.BICUBIC)
    fundal.paste(f, ((w - f.width) // 2, (h - f.height) // 2))
    fundal.save(dest, "JPEG", quality=90)
    return dest


# ---------- Graph API ----------
class Meta:
    def __init__(self, page_id, token, ig_id, s=None):
        self.page, self.token, self.ig = page_id, token, ig_id
        self.s = s or requests.Session()

    def _r(self, metoda, cale, **date_):
        # tokenul în antet, nu în adresă: o eroare de rețea afișează adresa în jurnalul (public) al fluxului
        f = self.s.get if metoda == "GET" else self.s.post
        r = f(API + "/" + cale.lstrip("/"), **({"params": date_} if metoda == "GET" else {"data": date_}),
              headers={"Authorization": f"Bearer {self.token}"}, timeout=120)
        try:
            j = r.json()
        except ValueError:
            j = {}
        if r.status_code >= 400 or "error" in j:
            e = j.get("error") or {}
            raise RuntimeError(f"Meta {r.status_code}: {e.get('message') or r.text[:200]}")
        return j

    def ca_pagina(self):
        """Dacă secretul e tokenul utilizatorului (administrator al paginii), îl schimbă pe al paginii:
        postările pe Facebook cer tokenul paginii. Din tokenul unui utilizator care nu expiră, nici al paginii nu expiră."""
        try:
            t = self._r("GET", self.page, fields="access_token").get("access_token")
        except RuntimeError:
            t = None
        if t:
            self.token = t
        return self

    def asteapta(self, container, minute=10):
        """Containerul Instagram trebuie să fie FINISHED înainte de publicare (videoclipurile durează)."""
        stop = time.time() + minute * 60
        while time.time() < stop:
            st = self._r("GET", container, fields="status_code,status").get("status_code")
            if st == "FINISHED":
                return
            if st in ("ERROR", "EXPIRED"):
                raise RuntimeError(f"Instagram: containerul {container} are starea {st}")
            time.sleep(10)
        raise RuntimeError("Instagram: procesarea nu s-a terminat la timp")

    def ig_publica(self, container):
        self.asteapta(container)
        mid = self._r("POST", f"{self.ig}/media_publish", creation_id=container)["id"]
        try:
            link = self._r("GET", mid, fields="permalink").get("permalink")
        except RuntimeError:
            link = None
        return {"id": mid, "link": link}

    def fb_postare(self, urls, text, link=""):
        if not urls:   # doar text, eventual cu un link (Facebook îi face singur previzualizarea)
            pid = self._r("POST", f"{self.page}/feed", message=text, **({"link": link} if link else {}))["id"]
            return {"id": pid, "link": f"https://www.facebook.com/{pid}"}
        ids = [self._r("POST", f"{self.page}/photos", url=u, published="false")["id"] for u in urls]
        d = {"message": text}
        for i, x in enumerate(ids):
            d[f"attached_media[{i}]"] = json.dumps({"media_fbid": x})
        pid = self._r("POST", f"{self.page}/feed", **d)["id"]
        return {"id": pid, "link": f"https://www.facebook.com/{pid}"}

    def fb_comentariu(self, postare, text):
        """Primul comentariu al paginii la propria postare (de obicei, linkul către articolul de pe site)."""
        return self._r("POST", f"{postare}/comments", message=text)["id"]

    def ig_carusel(self, urls, text):
        if len(urls) == 1:
            c = self._r("POST", f"{self.ig}/media", image_url=urls[0], caption=text)["id"]
        else:
            copii = [self._r("POST", f"{self.ig}/media", image_url=u, is_carousel_item="true")["id"] for u in urls]
            for x in copii:
                self.asteapta(x, 3)
            c = self._r("POST", f"{self.ig}/media", media_type="CAROUSEL", children=",".join(copii), caption=text)["id"]
        return self.ig_publica(c)

    def ig_story(self, url):
        c = self._r("POST", f"{self.ig}/media", image_url=url, media_type="STORIES")["id"]
        return self.ig_publica(c)

    def fb_story(self, url):
        foto = self._r("POST", f"{self.page}/photos", url=url, published="false")["id"]
        r = self._r("POST", f"{self.page}/photo_stories", photo_id=foto)
        return {"id": r.get("post_id") or foto, "link": None}

    def ig_reel(self, url, text):
        c = self._r("POST", f"{self.ig}/media", media_type="REELS", video_url=url, caption=text, share_to_feed="true")["id"]
        return self.ig_publica(c)

    def fb_reel(self, url, text):
        vid = self._r("POST", f"{self.page}/video_reels", upload_phase="start")["video_id"]
        r = self.s.post(f"https://rupload.facebook.com/video-upload/{API.rsplit('/', 1)[1]}/{vid}",
                        headers={"Authorization": f"OAuth {self.token}", "file_url": url}, timeout=300)
        if r.status_code >= 400:
            raise RuntimeError(f"Facebook reel, încărcare: {r.status_code} {r.text[:200]}")
        self._r("POST", f"{self.page}/video_reels", upload_phase="finish", video_id=vid, video_state="PUBLISHED", description=text)
        return {"id": vid, "link": f"https://www.facebook.com/reel/{vid}"}


# ---------- o cerere ----------
def pregateste(I, c, tmp):
    """Descarcă cartoanele din zona internă și face variantele: jpeg pătrat, vertical pentru story, reel."""
    f = {"patrat": {}, "vertical": {}, "ig": {}}
    if c.get("tip") == "libera":
        raport = None
        for n in c["cartoane"]:
            src = os.path.join(tmp, n)
            if not I.descarca("intern/" + c["sursa"] + n, src):
                raise RuntimeError(f"lipsește fotografia {n} din zona internă")
            raport = raport or raport_ig(src)   # caruselul se decupează după prima fotografie: toate primesc proporția ei
            f["patrat"][n] = foto_fb(src, os.path.join(tmp, "p-" + n))
            f["ig"][n] = foto_cadru(src, os.path.join(tmp, "i-" + n), 1080, round(1080 / raport))
            f["vertical"][n] = foto_cadru(src, os.path.join(tmp, "v-" + n), 1080, 1920)
        if "reel" in c["formate"]:
            f["reel"] = reel([f["vertical"][n] for n in c["cartoane"]], os.path.join(tmp, "reel.mp4"), c.get("secunde") or 4)
        return f
    for n in c["cartoane"]:
        src = os.path.join(tmp, n)
        if not I.descarca("intern/" + c["sursa"] + n, src):
            raise RuntimeError(f"lipsește cartonul {c['sursa']}{n} din zona internă")
        f["patrat"][n] = jpeg(src, os.path.join(tmp, "p-" + n.replace(".png", ".jpg")))
        f["vertical"][n] = vertical(src, os.path.join(tmp, "v-" + n.replace(".png", ".jpg")))
    if "reel" in c["formate"]:
        f["reel"] = reel([f["vertical"][n] for n in c["cartoane"]], os.path.join(tmp, "reel.mp4"), c.get("secunde") or 4)
    return f


def publica_cerere(I, M, c, tmp, proba=False):
    """Întoarce {format: {"ok": True, "id", "link"} | {"ok": False, "eroare"}}."""
    f = pregateste(I, c, tmp)
    token = secrets.token_urlsafe(18)
    folder = f"{MEDIA}/{token}"
    urcate = []

    def url(local):
        nume = os.path.basename(local)
        I.urca(local, f"{folder}/{nume}")
        urcate.append(f"{folder}/{nume}")
        return f"{SITE}/{folder}/{nume}"

    rez = {}
    if proba:   # fără nimic public: doar fișierele pregătite, cu dimensiunile lor
        return {k: {"ok": True, "proba": True, "fisiere": {n: os.path.getsize(p) for n, p in
                (f["patrat"].items() if k in ("fb_postare", "ig_carusel") else f["vertical"].items() if "story" in k else [("reel.mp4", f["reel"])])}}
                for k in c["formate"]}
    try:
        U = {"patrat": [url(f["patrat"][n]) for n in c["cartoane"]] if not f["ig"] or "fb_postare" in c["formate"] else []}
        U["ig"] = [url(f["ig"][n]) for n in c["cartoane"]] if f["ig"] and "ig_carusel" in c["formate"] else U["patrat"]
        if c.get("story"):
            U["story"] = [url(f["vertical"][n]) for n in c["story"]]
        if f.get("reel"):
            U["reel"] = url(f["reel"])
        texte = c.get("texte") or {}
        pasi = {
            "fb_postare": lambda: M.fb_postare(U["patrat"], texte.get("facebook", ""), c.get("link") or ""),
            "ig_carusel": lambda: M.ig_carusel(U["ig"], texte.get("instagram", "")),
            "ig_story": lambda: [M.ig_story(u) for u in U.get("story", [])],
            "fb_story": lambda: [M.fb_story(u) for u in U.get("story", [])],
            "reel": lambda: {"instagram": M.ig_reel(U["reel"], texte.get("reel") or texte.get("instagram", "")),
                             "facebook": M.fb_reel(U["reel"], texte.get("reel") or texte.get("instagram", ""))},
        }
        for k in c["formate"]:
            try:
                rez[k] = {"ok": True, "rezultat": pasi[k]()}
                print(f"  {NUME[k]}: publicat " + " ".join(linkuri(rez[k])), flush=True)
                if k == "fb_postare" and texte.get("comentariu"):
                    try:   # postarea a ieșit deja: un comentariu picat nu o face „eșuată”, ca să nu se publice de două ori
                        rez[k]["comentariu"] = M.fb_comentariu(rez[k]["rezultat"]["id"], texte["comentariu"])
                        print("  primul comentariu: publicat", flush=True)
                    except Exception as e:   # noqa: BLE001
                        rez[k]["comentariu_eroare"] = str(e)[:300]
                        print(f"::warning::primul comentariu nu s-a publicat: {str(e)[:300]}", flush=True)
            except Exception as e:   # noqa: BLE001 - un format picat nu le oprește pe celelalte
                rez[k] = {"ok": False, "eroare": str(e)[:400]}
                print(f"::warning::{NUME[k]}: {str(e)[:300]}", flush=True)
        return rez
    finally:   # Meta descarcă fișierele la creare; după publicare, folderul public se golește
        for p in urcate:
            I.sterge(p)
        if urcate:
            I.sterge_folder(folder)


def linkuri(r):
    """Adresele publice ale celor publicate, din rezultatul unui format."""
    x = r.get("rezultat")
    L = x if isinstance(x, list) else [x.get("instagram"), x.get("facebook")] if isinstance(x, dict) and "instagram" in x else [x]
    return [y["link"] for y in L if isinstance(y, dict) and y.get("link")]


def curata(I, c):
    """Fotografiile unei postări obișnuite, publicată integral, nu mai sunt necesare."""
    if c.get("tip") != "libera" or not str(c.get("sursa", "")).startswith("postari/"):
        return
    for n in c["cartoane"]:
        I.sterge("intern/" + c["sursa"] + n)
    if c["cartoane"]:
        I.sterge_folder("intern/" + c["sursa"].rstrip("/"))


def ruleaza(proba=False):
    from .intern_ftp import Intern
    cfg = {k: os.environ.get(k) for k in ("META_PAGE_ID", "META_PAGE_TOKEN", "META_IG_USER_ID")}
    with Intern() as I:
        cereri = toate_cererile(I)
        stare = I.json(STARE, {}) or {}
        lista = de_publicat(cereri, stare)
        print(f"cereri de publicat acum: {len(lista)}")
        if not lista:
            return 0
        if not proba and not all(cfg.values()):
            for c in lista:
                stare[c["id"]] = {"stare": "fara_acces", "mesaj": "lipsesc datele de acces Meta (secretele META_* din depozitul GitHub)", "la": acum()}
            I.scrie(STARE, stare)
            print("::warning::lipsesc datele de acces Meta: cererile rămân în așteptare")
            return 0
        M = Meta(cfg["META_PAGE_ID"], cfg["META_PAGE_TOKEN"], cfg["META_IG_USER_ID"]).ca_pagina()
        for c in lista:
            print(f"{c['id']}: {'postare' if c.get('tip') == 'libera' else c.get('titlu')} -> {', '.join(NUME.get(k, k) for k in c['formate'])}", flush=True)
            if not proba:
                stare[c["id"]] = {"stare": "in_lucru", "la": acum()}
                I.scrie(STARE, stare)
            with tempfile.TemporaryDirectory() as tmp:
                try:
                    rez = publica_cerere(I, M, c, tmp, proba)
                    ok = [r["ok"] for r in rez.values()]
                    st = "publicat" if all(ok) else "partial" if any(ok) else "eroare"
                    stare[c["id"]] = {"stare": "proba" if proba else st, "formate": rez, "la": acum()}
                    if not proba and st == "publicat":
                        curata(I, c)
                except Exception as e:   # noqa: BLE001
                    stare[c["id"]] = {"stare": "eroare", "mesaj": str(e)[:400], "la": acum()}
                    print(f"::warning::{c['id']}: {e}", flush=True)
            if not proba:
                I.scrie(STARE, stare)
    return 0


def verifica():
    """Doar citește: pagina, contul de Instagram și cât mai e valabil tokenul. Nu publică nimic, nu afișează tokenul."""
    cfg = {k: (os.environ.get(k) or "").strip() for k in ("META_PAGE_ID", "META_PAGE_TOKEN", "META_IG_USER_ID")}
    lipsa = [k for k, v in cfg.items() if not v]
    if lipsa:
        print("::error::lipsesc secretele: " + ", ".join(lipsa))
        return 1
    M, ok = Meta(cfg["META_PAGE_ID"], cfg["META_PAGE_TOKEN"], cfg["META_IG_USER_ID"]).ca_pagina(), True
    for eticheta, fn in (
            ("pagina de Facebook", lambda: M._r("GET", cfg["META_PAGE_ID"], fields="name")["name"]),
            ("contul de Instagram", lambda: "@" + M._r("GET", cfg["META_IG_USER_ID"], fields="username")["username"]),
            ("tokenul", lambda: (lambda d: f"{d.get('type')}, expiră: " + (datetime.fromtimestamp(d['expires_at'], RO).strftime('%d.%m.%Y') if d.get("expires_at") else "niciodată")
                                 + "; drepturi: " + ", ".join(sorted(d.get("scopes") or [])))(
                M._r("GET", "debug_token", input_token=M.token).get("data") or {}))):
        try:
            print(f"{eticheta}: {fn()}")
        except Exception as e:   # noqa: BLE001
            ok = False
            print(f"::error::{eticheta}: {e}")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--proba", action="store_true", help="pregătește fișierele, fără publicare")
    ap.add_argument("--numara", action="store_true", help="doar spune dacă e ceva de publicat (pentru flux)")
    ap.add_argument("--verifica", action="store_true", help="verifică datele de acces Meta, fără publicare")
    a = ap.parse_args(argv)
    if a.verifica:
        return verifica()
    if a.numara:
        from .intern_ftp import Intern
        try:
            with Intern() as I:
                n = len(de_publicat(toate_cererile(I), I.json(STARE, {}) or {}))
        except Exception as e:   # noqa: BLE001 - hostingul nu răspunde: se reia la rularea următoare, fără e-mail de eroare
            print(f"::warning::zona internă nu răspunde ({e})")
            n = 0
        print(f"de publicat: {n}")
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"de_publicat={n}\n")
        return 0
    if not shutil.which("ffmpeg"):
        print("::warning::lipsește ffmpeg: reel-urile nu se pot face")
    return ruleaza(a.proba)


if __name__ == "__main__":
    sys.exit(main())
