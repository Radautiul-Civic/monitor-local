"""Fișierele din zona internă a hostingului (intern/, protejată cu parolă), citite și scrise prin FTPS.

Acolo stau, în afara repo-ului public: lista înregistrărilor video adăugate din panou (intern/date/video.json),
transcrierile (intern/transcrieri/), ciornele rezumatelor (intern/date/rezumate.json) și deciziile din panou
(intern/date/aprobari.json, scrise de intern/api.php).
"""
import ftplib
import io
import json
import os
import time


class Intern:
    def __init__(self, host=None, user=None, pwd=None, base=None):
        self.host = host or os.environ.get("FTP_HOST")
        self.user = user or os.environ.get("FTP_USER")
        self.pwd = pwd or os.environ.get("FTP_PASSWORD")
        self.base = (base if base is not None else os.environ.get("FTP_DIR", "")).strip("/")
        self.ftp = None

    def __enter__(self):
        if not (self.host and self.user and self.pwd):
            raise RuntimeError("lipsesc FTP_HOST / FTP_USER / FTP_PASSWORD")
        # hostingul mai refuză conexiuni câteva minute (10.12.2026: mai multe expirate într-o oră): reîncercăm
        # (19-20.12.2026: pauze de peste 3 minute, deci până la ~15 minute de așteptare în total)
        incercari = int(os.environ.get("MC_FTP_INCERCARI", "6"))
        for i in range(incercari):
            try:
                self.ftp = ftplib.FTP_TLS()
                self.ftp.connect(self.host, int(os.environ.get("FTP_PORT", "21")), timeout=120)
                self.ftp.login(self.user, self.pwd)
                self.ftp.prot_p()
                return self
            except (OSError, ftplib.Error) as e:
                if i == incercari - 1:
                    raise
                print(f"::warning::FTP: {e}; reîncerc în {60 * (i + 1)} s", flush=True)
                time.sleep(60 * (i + 1))

    def __exit__(self, *a):
        try:
            self.ftp.quit()
        except Exception:
            pass

    def _cale(self, p):
        return "/" + "/".join(x for x in (self.base, p.strip("/")) if x)

    def citeste(self, p):
        """Conținutul unui fișier (bytes) sau None dacă nu există. Dacă legătura cade în timpul citirii (30.12.2026: „read operation timed out”),
        se deschide alta și se citește din nou, o singură dată."""
        for i in range(2):
            buf = io.BytesIO()
            try:
                self.ftp.retrbinary("RETR " + self._cale(p), buf.write)
                return buf.getvalue()
            except ftplib.error_perm:
                return None
            except (OSError, EOFError) as e:
                if i:
                    raise
                print(f"::warning::FTP: legătura a căzut la citire ({type(e).__name__}); o deschid din nou", flush=True)
                try:
                    self.ftp.close()
                except OSError:
                    pass
                self.__enter__()

    def json(self, p, implicit=None):
        b = self.citeste(p)
        if b is None:
            return implicit
        try:
            return json.loads(b.decode("utf-8"))
        except ValueError:
            return implicit

    def _mkdirs(self, folder):
        self.ftp.cwd("/")
        for part in [x for x in folder.split("/") if x]:
            try:
                self.ftp.cwd(part)
            except ftplib.error_perm:
                self.ftp.mkd(part)
                self.ftp.cwd(part)

    def scrie(self, p, date_):
        cale = self._cale(p)
        self._mkdirs(os.path.dirname(cale))
        if isinstance(date_, (dict, list)):
            date_ = json.dumps(date_, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        elif isinstance(date_, str):
            date_ = date_.encode("utf-8")
        self.ftp.storbinary("STOR " + os.path.basename(cale), io.BytesIO(date_))

    def urca(self, local, p):
        """Un fișier mare, citit din disc (fără să încapă în memorie); întâi sub un nume temporar."""
        cale = self._cale(p)
        self._mkdirs(os.path.dirname(cale))
        # nume temporar unic: orașele urcă în paralel același index.json (două joburi cu același „.part” își strică redenumirea)
        tmp = f"{os.path.basename(cale)}.{os.getpid()}-{os.urandom(3).hex()}.part"
        with open(local, "rb") as f:
            self.ftp.storbinary("STOR " + tmp, f, blocksize=1 << 20)
        try:
            self.ftp.delete(os.path.basename(cale))
        except ftplib.error_perm:
            pass
        self.ftp.rename(tmp, os.path.basename(cale))

    def descarca(self, p, dest):
        """Fișierul în `dest`; False dacă nu există."""
        try:
            with open(dest, "wb") as f:
                self.ftp.retrbinary("RETR " + self._cale(p), f.write, blocksize=1 << 20)
            return True
        except ftplib.error_perm:
            if os.path.exists(dest):
                os.remove(dest)
            return False

    def sterge(self, p):
        """Șterge un fișier; nu se plânge dacă nu există."""
        try:
            self.ftp.delete(self._cale(p))
            return True
        except ftplib.error_perm:
            return False

    def sterge_folder(self, folder):
        """Șterge un folder gol; nu se plânge dacă nu există sau nu e gol."""
        try:
            self.ftp.rmd(self._cale(folder))
            return True
        except ftplib.error_perm:
            return False

    def lista(self, folder):
        try:
            return [os.path.basename(x) for x in self.ftp.nlst(self._cale(folder))]
        except ftplib.error_perm:
            return []
