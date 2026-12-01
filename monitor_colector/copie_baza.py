"""Copia de siguranță a bazei, în afara cache-ului GitHub Actions.

Cache-ul GitHub (unde stau baza SQLite și documentele între rulări) poate fi șters oricând de GitHub
(așa s-a întâmplat pe 27.11.2026, iar colectarea a pornit de la zero). De aceea, la sfârșitul fiecărei
rulări reușite, baza și textele extrase (fără PDF-uri, care sunt în copia de pe hosting) se urcă prin FTPS
în zona internă, la intern/baza/ (protejată cu parolă și închisă și pentru cei care o au, cu .htaccess).

  python -m monitor_colector.copie_baza salveaza     # după o rulare reușită
  python -m monitor_colector.copie_baza restaureaza  # la început, dacă baza locală lipsește sau e subțire

Reguli, ca o copie bună să nu fie înlocuită cu una subțire:
- nu se salvează o bază cu mai puțin de PRAG hotărâri;
- nu se salvează o bază care are cu peste 10% mai puține hotărâri sau documente decât copia existentă;
- se restaurează doar dacă copia are mai multe hotărâri decât baza locală.
"""
import ftplib
import json
import os
import sqlite3
import sys
import tarfile
import tempfile
import time

from . import config

PRAG = 1500
FOLDER = "intern/baza"
ARHIVA = "baza.tar.gz"
META = "baza.json"
FARA = {".pdf", ".part", ".wav", ".mp3", ".mp4", ".m4a", ".webm", ".ogg", ".jpg", ".jpeg", ".png", ".gif",
        ".webp", ".tif", ".tiff", ".docx", ".doc", ".xls", ".xlsx", ".odt", ".ods", ".zip", ".gz", ".rar",
        ".7z", ".sqlite", ".sqlite-journal", ".sqlite-wal", ".sqlite-shm"}
FARA_FOLDERE = {"raw", "texte", "static"}   # răspunsuri brute și fișiere regenerate la fiecare rulare
MAX_FISIER = 100 * 1024 * 1024
HTACCESS = (b"<IfModule mod_authz_core.c>\nRequire all denied\n</IfModule>\n"
            b"<IfModule !mod_authz_core.c>\nDeny from all\n</IfModule>\n")


def numara(db_path):
    """{'hcl': n, 'documente': n, 'cu_text': n}; zero dacă baza lipsește sau e stricată."""
    r = {"hcl": 0, "documente": 0, "cu_text": 0}
    if not os.path.exists(db_path):
        return r
    try:
        db = sqlite3.connect(db_path)
        for k, q in (("hcl", "SELECT count(*) FROM hcl"), ("documente", "SELECT count(*) FROM documents"),
                     ("cu_text", "SELECT count(*) FROM documents WHERE text_path IS NOT NULL")):
            try:
                r[k] = db.execute(q).fetchone()[0]
            except sqlite3.Error:
                pass
        db.close()
    except sqlite3.Error:
        pass
    return r


def poate_salva(local, vechi, prag=PRAG):
    """(da/nu, motiv). `vechi` = numerele copiei existente sau None."""
    if local["hcl"] < prag:
        return False, f"baza are doar {local['hcl']} hotărâri (sub {prag})"
    if vechi:
        for k in ("hcl", "documente", "cu_text"):
            if vechi.get(k) and local.get(k, 0) < 0.9 * vechi[k]:
                return False, f"{k}: {local.get(k, 0)} față de {vechi[k]} în copia existentă"
    return True, "ok"


def de_inclus(data_dir):
    """Fișierele (cale, nume în arhivă) care intră în copie, în afară de bază."""
    for dirpath, dirnames, files in os.walk(data_dir):
        rel = os.path.relpath(dirpath, data_dir)
        if rel.split(os.sep)[0] in FARA_FOLDERE:
            dirnames[:] = []
            continue
        for n in files:
            if os.path.splitext(n)[1].lower() in FARA or n.endswith(".part"):
                continue
            p = os.path.join(dirpath, n)
            try:
                if os.path.getsize(p) > MAX_FISIER:
                    continue
            except OSError:
                continue
            yield p, os.path.normpath(os.path.join(rel, n))


def fa_arhiva(data_dir, db_path, dest):
    """Arhiva .tar.gz: un instantaneu consecvent al bazei (API-ul de backup SQLite) și textele."""
    with tempfile.TemporaryDirectory() as tmp:
        snap = os.path.join(tmp, "monitor.sqlite")
        src = sqlite3.connect(db_path)
        dst = sqlite3.connect(snap)
        src.backup(dst)
        dst.close()
        src.close()
        n = 0
        with tarfile.open(dest, "w:gz", compresslevel=6) as tar:
            tar.add(snap, arcname=os.path.relpath(db_path, data_dir))
            for p, nume in de_inclus(data_dir):
                tar.add(p, arcname=nume)
                n += 1
    return n


def extrage(arhiva, data_dir):
    with tarfile.open(arhiva, "r:gz") as tar:
        try:
            tar.extractall(data_dir, filter="data")
        except TypeError:   # Python fără filtre de extragere
            for m in tar.getmembers():
                if m.name.startswith(("/", "..")) or ".." in m.name.split("/") or not (m.isfile() or m.isdir()):
                    continue
                tar.extract(m, data_dir)


class Ftp:
    def __init__(self):
        self.host = os.environ.get("FTP_HOST")
        self.user = os.environ.get("FTP_USER")
        self.pwd = os.environ.get("FTP_PASSWORD")
        base = os.environ.get("FTP_DIR", "").strip("/")
        self.dir = "/" + "/".join(x for x in (base, FOLDER) if x)
        self.ftp = None

    def __enter__(self):
        if not (self.host and self.user and self.pwd):
            raise RuntimeError("lipsesc FTP_HOST / FTP_USER / FTP_PASSWORD")
        self.ftp = ftplib.FTP_TLS()
        self.ftp.connect(self.host, int(os.environ.get("FTP_PORT", "21")), timeout=300)
        self.ftp.login(self.user, self.pwd)
        self.ftp.prot_p()
        return self

    def __exit__(self, *a):
        try:
            self.ftp.quit()
        except Exception:
            pass

    def folder(self):
        cale = ""
        for parte in self.dir.strip("/").split("/"):
            cale += "/" + parte
            try:
                self.ftp.mkd(cale)
            except ftplib.error_perm:
                pass
        self.ftp.cwd(self.dir)

    def citeste(self, nume, dest=None):
        """bytes (sau scrie în `dest`); None dacă fișierul nu există."""
        try:
            self.ftp.cwd(self.dir)
        except ftplib.error_perm:
            return None
        buf = []
        f = open(dest, "wb") if dest else None
        try:
            self.ftp.retrbinary("RETR " + nume, f.write if f else buf.append, blocksize=1 << 20)
        except ftplib.error_perm:
            return None
        finally:
            if f:
                f.close()
        return dest if dest else b"".join(buf)

    def scrie(self, nume, sursa):
        """Urcă sub un nume temporar și redenumește, ca o copie întreruptă să nu strice copia bună."""
        tmp = nume + ".nou"
        if isinstance(sursa, (bytes, bytearray)):
            import io
            self.ftp.storbinary("STOR " + tmp, io.BytesIO(sursa), blocksize=1 << 20)
        else:
            with open(sursa, "rb") as f:
                self.ftp.storbinary("STOR " + tmp, f, blocksize=1 << 20)
        try:
            self.ftp.delete(nume)
        except ftplib.error_perm:
            pass
        self.ftp.rename(tmp, nume)


def salveaza(data_dir=config.DATA_DIR, db_path=config.DB_PATH):
    local = numara(db_path)
    with Ftp() as c:
        m = c.citeste(META)
        vechi = json.loads(m) if m else None
        ok, motiv = poate_salva(local, vechi)
        if not ok:
            print(f"::warning::Copia bazei NU a fost actualizată: {motiv}")
            return {"salvat": False, "motiv": motiv, **local}
        with tempfile.TemporaryDirectory() as tmp:
            arh = os.path.join(tmp, ARHIVA)
            n = fa_arhiva(data_dir, db_path, arh)
            size = os.path.getsize(arh)
            c.folder()
            c.scrie(".htaccess", HTACCESS)
            c.scrie(ARHIVA, arh)
        meta = dict(local, fisiere=n, octeti=size, la=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        c.scrie(META, json.dumps(meta).encode())
    print(f"copia bazei actualizată: {local['hcl']} hotărâri, {local['documente']} documente, "
          f"{n} fișiere, {size / 1e6:.0f} MB")
    return {"salvat": True, **meta}


def restaureaza(data_dir=config.DATA_DIR, db_path=config.DB_PATH):
    local = numara(db_path)
    if local["hcl"] >= PRAG:
        print(f"baza locală e completă ({local['hcl']} hotărâri): nu se restaurează nimic")
        return {"restaurat": False, **local}
    with Ftp() as c:
        m = c.citeste(META)
        if not m:
            print("::warning::Nu există încă o copie a bazei pe hosting")
            return {"restaurat": False, **local}
        meta = json.loads(m)
        if meta.get("hcl", 0) <= local["hcl"]:
            print(f"copia de pe hosting ({meta.get('hcl')} hotărâri) nu e mai bună decât baza locală")
            return {"restaurat": False, **local}
        os.makedirs(data_dir, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=data_dir) as tmp:
            arh = os.path.join(tmp, ARHIVA)
            if not c.citeste(ARHIVA, arh):
                print("::warning::Arhiva bazei lipsește de pe hosting")
                return {"restaurat": False, **local}
            for suf in ("", "-wal", "-shm", "-journal"):
                if os.path.exists(db_path + suf):
                    os.remove(db_path + suf)
            extrage(arh, data_dir)
    dupa = numara(db_path)
    print(f"::notice::Baza restaurată din copia de pe hosting din {meta.get('la')}: "
          f"{dupa['hcl']} hotărâri, {dupa['documente']} documente")
    return {"restaurat": True, **dupa}


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "salveaza":
        salveaza()
    elif cmd == "restaureaza":
        restaureaza()
    else:
        sys.exit("folosire: python -m monitor_colector.copie_baza salveaza|restaureaza")
