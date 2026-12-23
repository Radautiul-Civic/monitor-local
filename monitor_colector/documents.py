"""Descărcarea documentelor, detectarea stratului de text și OCR.

OCR-ul folosește pdftoppm (poppler-utils) + tesseract cu limba română (tesseract-ocr-ron).
"""
import hashlib
import logging
import os
import re
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse, unquote

from pypdf import PdfReader

from . import config

log = logging.getLogger(__name__)

DOC_EXT = re.compile(r"\.(pdf|docx?|odt)(?=$|[?&#])", re.I)
MIN_CHARS_PER_PAGE = 80   # sub acest prag considerăm pagina scanată


def local_path_for(url, data_dir=config.DATA_DIR):
    p = urlparse(url)
    path = unquote(p.path).lstrip("/")
    if config.ALT_UAT and not DOC_EXT.search(path):   # pagini de hotărâre și registre: „…/hcl-597-2026/”, „Details?Number=336&Year=2026”, „index.php?dir=…&file=PV 1.pdf”
        ext = DOC_EXT.search(unquote(p.query))
        path = path.rstrip("/") + ("-" + hashlib.sha1(p.query.encode()).hexdigest()[:12] if p.query else "") + (ext.group(0).lower() if ext else ".html")
    if config.ALT_UAT:   # nume de fișier peste limita sistemului
        path = "/".join(x if len(x.encode()) < 200 else hashlib.sha1(x.encode()).hexdigest()[:16] + os.path.splitext(x)[1][:6] for x in path.split("/"))
    return os.path.join(data_dir, "docs", p.netloc, path)


def e_html(cale):
    try:
        with open(cale, "rb") as f:
            c = f.read(2048).lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    except OSError:
        return False
    return c.startswith((b"<!doctype html", b"<html")) or b"<html" in c


def din_pagina(cale, url):
    """O hotărâre publicată ca pagină web: (adresa documentului din ea, textul ei). Documentul se alege doar dacă numele sau
    legătura lui spune că e chiar hotărârea; altfel, textul din partea principală a paginii."""
    import html as _h
    from urllib.parse import urljoin
    with open(cale, "rb") as f:
        t = f.read().decode("utf-8", "replace")
    t = re.sub(r"(?is)<!--.*?-->|<(script|style|noscript|svg|nav|header|footer|form|aside)\b.*?</\1>", " ", t)
    for et in ("article", "main"):
        m = re.findall(rf"(?is)<{et}\b[^>]*>(.*?)</{et}>", t)
        if m and len(re.sub(r"<[^>]+>", "", max(m, key=len)).strip()) > 200:
            t = max(m, key=len)
            break
    nr = re.search(r"(?:number=|hcl[-/]|hotarar\w*[-/](?:nr[-.]*)?|/20\d\d/)(\d{1,4})(?!\d)", url, re.I)
    ales = None
    for u, x in re.findall(r"""(?is)<a\b[^>]*href=["']([^"']+)["'][^>]*>(.*?)</a>""", t):
        u = urljoin(url, _h.unescape(u).strip())
        if not DOC_EXT.search(unquote(urlparse(u).path + "?" + urlparse(u).query)):
            continue
        n = (unquote(u.split("/")[-1]) + " " + re.sub(r"<[^>]+>", " ", x)).lower()
        if re.search(r"anex|proiect|referat|raport", n):
            continue
        if re.search(r"hcl|hot[aăâ]r|\bhot\b", n) or nr and re.search(rf"(?<!\d){nr.group(1)}(?!\d)", n):
            ales = u
            break
    b = re.sub(r"(?i)<br\s*/?>|</(p|div|li|tr|h\d)>", "\n", t)
    b = _h.unescape(re.sub(r"<[^>]+>", " ", b))
    return ales, re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t\xa0]+", " ", b)).strip()


def download(session, url, data_dir=config.DATA_DIR, timeout=config.TIMEOUT):
    """Descarcă un document; întoarce dict cu sha256, size, last_modified, local_path."""
    dest = local_path_for(url, data_dir)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    h = hashlib.sha256()
    size = 0
    with session.get(url, timeout=timeout, stream=True) as r:
        r.raise_for_status()
        tmp = dest + ".part"
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(65536):
                f.write(chunk)
                h.update(chunk)
                size += len(chunk)
        lungime = r.headers.get("Content-Length")
        if lungime and lungime.isdigit() and int(lungime) != size and not r.headers.get("Content-Encoding"):
            os.remove(tmp)
            raise IOError(f"descărcare incompletă: {size} din {lungime} octeți")
        if dest.lower().endswith(".pdf") and not pdf_intreg(tmp):
            os.remove(tmp)
            raise IOError("PDF incomplet (lipsește sfârșitul fișierului)")
        os.replace(tmp, dest)
        lm = r.headers.get("Last-Modified")
    return {"sha256": h.hexdigest(), "size": size, "last_modified": lm, "local_path": dest}


class Copie:
    """Copia de siguranță a fișierelor primăriei de pe hostingul asociației (fluxul „Arhivare”, intern/arhiva-copie/).
    Din ea se descarcă întâi: e rapidă, nu încarcă site-ul primăriei și are și fișierele șterse între timp de pe site."""

    def __init__(self):
        self.f = None
        self.ok = bool(os.environ.get("FTP_HOST") and os.environ.get("FTP_USER") and os.environ.get("FTP_PASSWORD")) and os.environ.get("MC_FARA_COPIE") != "1"

    def _conecteaza(self):
        import ftplib
        f = ftplib.FTP_TLS()
        f.connect(os.environ["FTP_HOST"], int(os.environ.get("FTP_PORT", "21")), timeout=120)
        f.login(os.environ["FTP_USER"], os.environ["FTP_PASSWORD"])
        f.prot_p()
        self.f = f

    def descarca(self, url, data_dir=config.DATA_DIR):
        """Ca download(), dar din copie; None dacă fișierul nu e în copie sau e incomplet."""
        if not self.ok:
            return None
        from .pastrare import cale_copie
        net = urlparse(url).netloc.lower()
        site = "arhiva" if net.startswith("arhiva.") else "site" if net.endswith("primariaradauti.ro") else None
        if not site:
            return None
        base = os.environ.get("FTP_DIR", "").strip("/")
        cale = "/" + "/".join(x for x in (base, cale_copie(url, site)) if x)
        dest = local_path_for(url, data_dir)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        tmp = dest + ".part"
        for incercare in range(2):
            try:
                if self.f is None:
                    self._conecteaza()
                h, size = hashlib.sha256(), [0]
                with open(tmp, "wb") as fh:
                    def scrie(b):
                        fh.write(b)
                        h.update(b)
                        size[0] += len(b)
                    self.f.retrbinary("RETR " + cale, scrie)
                break
            except Exception as e:   # noqa: BLE001
                msg = str(e)
                if os.path.exists(tmp):
                    os.remove(tmp)
                if msg.startswith("550"):   # nu e în copie
                    return None
                self.f = None
                if incercare == 1:
                    log.info("copia de siguranță nu a mers pentru %s: %s", url, msg[:120])
                    return None
        if not size[0] or (dest.lower().endswith(".pdf") and not pdf_intreg(tmp)):
            os.remove(tmp)
            return None
        os.replace(tmp, dest)
        return {"sha256": h.hexdigest(), "size": size[0], "last_modified": None, "local_path": dest}


def pdf_intreg(cale):
    """Un PDF întreg începe cu %PDF și are %%EOF spre final. Unul tăiat la descărcare nu are sfârșitul."""
    try:
        with open(cale, "rb") as f:
            if not f.read(1024).lstrip().startswith(b"%PDF"):
                return False
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 4096))
            return b"%%EOF" in f.read()
    except OSError:
        return False


def repara_trunchiate(store):
    """Documentele PDF descărcate incomplet (rămase fără text și fără sfârșit de fișier): se descarcă din nou."""
    n = 0
    for r in store.db.execute("SELECT url, local_path FROM documents WHERE fetched_at IS NOT NULL AND text_path IS NULL AND ocr_at IS NULL "
                              "AND lower(url) LIKE '%.pdf'").fetchall():
        lp = r["local_path"]
        if not lp or not os.path.exists(lp) or not pdf_intreg(lp):
            store.update_document(r["url"], fetched_at=None, text_layer=None, pages=None)
            n += 1
    store.db.commit()
    return n


def text_office(path):
    """Textul unui document .docx / .odt (din XML-ul din arhivă) sau .doc (cu antiword, dacă e instalat). Gol dacă nu se poate."""
    import re
    import subprocess
    import zipfile
    ext = os.path.splitext(path.lower())[1]
    try:
        if ext in (".docx", ".odt"):
            with zipfile.ZipFile(path) as z:
                xml = z.read("word/document.xml" if ext == ".docx" else "content.xml").decode("utf-8", "replace")
            xml = re.sub(r"</w:p>|</text:p>|</text:h>|<w:br/>|<text:line-break/>", "\n", xml)
            xml = re.sub(r"<w:tab/>|<text:tab/>", "\t", xml)
            t = re.sub(r"<[^>]+>", "", xml)
            import html as _h
            return _h.unescape(t)
        if ext == ".doc":
            r = subprocess.run(["antiword", "-w", "0", path], capture_output=True, timeout=120)
            return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""
    except (OSError, KeyError, zipfile.BadZipFile, subprocess.SubprocessError):
        return ""
    return ""


def text_layer(pdf_path):
    """(pagini, are_text). Un PDF fără text extractibil trebuie trecut prin OCR."""
    try:
        reader = PdfReader(pdf_path)
        pages = len(reader.pages)
        sample = reader.pages[: min(pages, 5)]
        chars = sum(len((p.extract_text() or "").strip()) for p in sample)
        return pages, int(pages > 0 and chars / max(len(sample), 1) >= MIN_CHARS_PER_PAGE)
    except Exception as e:  # PDF corupt sau protejat
        log.warning("nu pot citi %s: %s", pdf_path, e)
        return None, None


_FORMULAR = re.compile(r"\bF10\b[\s\S]*\bF20\b")   # formularul ANAF: F10 (bilanț), F20 (cont de profit și pierdere)


def fara_cifre(text):
    """Situațiile financiare depuse pe formularul ANAF au textul (etichetele) extractibil, dar cifrele nu: un astfel de
    document trebuie citit tot prin OCR, altfel lipsesc exact sumele."""
    t = text or ""
    if len(t) < 800 or not _FORMULAR.search(t):
        return False
    sume = re.findall(r"(?<![\d.,])(?:\d{1,3}(?:\.\d{3})+|(?!(?:19|20)\d\d(?!\d))\d{4,})(?:,\d+)?(?![\d.])", t)
    return len(sume) < 10 * len(t) / 1000   # un bilanț completat are ~20 de sume la 1.000 de caractere; doar etichetele, sub 7


def marcheaza_formulare(store):
    """Documentele deja citite din stratul de text care sunt formulare fără cifre: trimise la OCR (o singură dată)."""
    n = 0
    for r in store.db.execute("SELECT url, text_path, local_path FROM documents WHERE text_layer=1 AND ocr_at IS NULL AND text_path IS NOT NULL").fetchall():
        if not (r["local_path"] or "").lower().endswith(".pdf"):
            continue
        try:
            with open(r["text_path"], encoding="utf-8") as f:
                t = f.read()
        except OSError:
            continue
        if fara_cifre(t):
            store.update_document(r["url"], text_layer=0)
            n += 1
    store.db.commit()
    return n


def extract_text(pdf_path):
    reader = PdfReader(pdf_path)
    return "\n\f".join((p.extract_text() or "") for p in reader.pages)


def ocr_available(lang=config.OCR_LANG):
    if not (shutil.which("pdftoppm") and shutil.which("tesseract")):
        return False
    out = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True)
    return lang in (out.stdout + out.stderr).split()


def ocr_pdf(pdf_path, lang=config.OCR_LANG, dpi=300, max_pagini=None):
    """OCR pagină cu pagină; întoarce textul, paginile separate prin form feed. max_pagini: doar primele (la orașele noi,
    un singur dosar de sute de pagini scanate ținea pe loc toată colectarea)."""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", str(dpi), *(["-l", str(max_pagini)] if max_pagini else []), "-png", pdf_path, os.path.join(tmp, "p")],
                       check=True, capture_output=True, timeout=1200 if max_pagini else None)
        pages = sorted(f for f in os.listdir(tmp) if f.endswith(".png"))
        # Un proces tesseract pe nucleu, fiecare cu un singur fir (OMP_THREAD_LIMIT=1):
        # mai rapid decât un singur tesseract multi-fir.
        env = dict(os.environ, OMP_THREAD_LIMIT="1")

        def one(png):
            try:
                return subprocess.run(["tesseract", os.path.join(tmp, png), "stdout", "-l", lang, "--psm", "1"],
                                      check=True, capture_output=True, text=True, errors="replace", env=env, timeout=240 if max_pagini else None).stdout
            except subprocess.TimeoutExpired:   # o planșă uriașă: pagina rămâne fără text
                return ""

        with ThreadPoolExecutor(max_workers=max(1, os.cpu_count() or 1)) as ex:
            texts = list(ex.map(one, pages))
    return "\n\f".join(texts)


def text_path_for(local_path):
    return local_path + ".txt"


def process_downloads(store, session, data_dir=config.DATA_DIR, limit=None, delay=config.REQUEST_DELAY):
    """Descarcă documentele noi și le clasifică (text / scanat). Întoarce statistici."""
    stats = {"descarcate": 0, "cu_text": 0, "scanate": 0, "erori": 0, "reluate_incomplete": repara_trunchiate(store)}
    copie = Copie()
    stats["din_copie"] = 0
    stop = time.time() + 60 * float(os.environ.get("MC_DESCARCA_MINUTE") or 1e6)   # serverele lente (doc.pmb.ro) nu țin pe loc restul pașilor
    la_rand = 0   # erori una după alta: site-ul nu răspunde; la orașele noi ne oprim, nu așteptăm sute de cereri
    for row in store.documents_to_fetch(limit):
        if time.time() > stop:
            print("::notice::descărcarea s-a oprit la limita de timp; restul, la rularea următoare")
            break
        url = row["url"]
        info = copie.descarca(url, data_dir)
        din_copie = bool(info)
        if din_copie:
            stats["din_copie"] += 1
        else:
            try:
                info = download(session, url, data_dir)
            except Exception as e:
                log.warning("eșec descărcare %s: %s", url, e)
                stats["erori"] += 1
                la_rand += 1
                if config.ALT_UAT and la_rand >= 10:
                    print(f"::warning::descărcarea documentelor s-a oprit: {la_rand} erori la rând, ultima la {url}")
                    break
                continue
        la_rand = 0
        if config.ALT_UAT and not din_copie and e_html(info["local_path"]):
            doc, t = din_pagina(info["local_path"], url)
            os.remove(info["local_path"])
            if doc:
                try:
                    time.sleep(delay)
                    info = download(session, doc, data_dir)
                except Exception as e:   # noqa: BLE001 - rămâne textul paginii
                    log.warning("eșec descărcare %s: %s", doc, e)
                    doc = None
            if not doc or e_html(info["local_path"]):
                cale = info["local_path"] + ".txt"
                if len(t) > 250:
                    with open(cale, "w", encoding="utf-8", errors="replace") as f:
                        f.write(t[:400000])
                store.update_document(url, **dict(info, fetched_at=time.strftime("%Y-%m-%dT%H:%M:%S"), text_layer=1 if len(t) > 250 else None, **({"text_path": cale} if len(t) > 250 else {})))
                store.db.commit()
                stats["descarcate"] += 1
                stats["cu_text"] += len(t) > 250
                time.sleep(delay)
                continue
        fields = dict(info, fetched_at=time.strftime("%Y-%m-%dT%H:%M:%S"))
        ext = os.path.splitext(info["local_path"].lower())[1]
        if ext in (".doc", ".docx", ".odt"):   # alte primării publică documente Word / OpenDocument
            t = text_office(info["local_path"])
            fields.update(pages=None, text_layer=1 if t.strip() else None)   # fără text: nu e PDF scanat, nu-l trimitem la OCR
            if t.strip():
                tp = text_path_for(info["local_path"])
                with open(tp, "w", encoding="utf-8", errors="replace") as f:   # unele PDF-uri dau caractere stricate
                    f.write(t)
                fields["text_path"] = tp
                stats["cu_text"] += 1
        elif info["local_path"].lower().endswith(".pdf"):
            pages, has_text = text_layer(info["local_path"])
            fields.update(pages=pages, text_layer=has_text)
            if has_text:
                tp = text_path_for(info["local_path"])
                t = extract_text(info["local_path"])
                with open(tp, "w", encoding="utf-8", errors="replace") as f:   # unele PDF-uri dau caractere stricate
                    f.write(t)
                fields["text_path"] = tp
                stats["cu_text"] += 1
                if fara_cifre(t):   # formular cu etichete, fără cifre: îl citim și prin OCR
                    fields["text_layer"] = 0
                    stats["scanate"] += 1
            elif has_text == 0:
                stats["scanate"] += 1
        store.update_document(url, **fields)
        store.db.commit()
        stats["descarcate"] += 1
        if din_copie:
            continue   # din copia noastră: nu e nevoie de pauză (nu încărcăm site-ul primăriei)
        time.sleep(delay)
    return stats


def process_ocr(store, lang=config.OCR_LANG, limit=None, minutes=None):
    """OCR pe documentele scanate. `minutes` = buget de timp: după expirare nu mai
    începe documente noi, iar ce s-a terminat rămâne salvat."""
    stats = {"ocr": 0, "pagini": 0, "erori": 0, "oprit_la_buget": False}
    deadline = time.time() + minutes * 60 if minutes else None
    stats["formulare"] = marcheaza_formulare(store)
    if not ocr_available(lang):
        raise RuntimeError(f"Lipsește pdftoppm, tesseract sau limba „{lang}” (apt install tesseract-ocr-{lang})")
    for row in store.documents_to_ocr(limit):
        if deadline and time.time() > deadline:
            stats["oprit_la_buget"] = True
            break
        try:
            text = ocr_pdf(row["local_path"], lang, max_pagini=40 if config.ALT_UAT else None)
        except Exception as e:
            log.warning("eșec OCR %s: %s", row["url"], e)
            stats["erori"] += 1
            continue
        tp = text_path_for(row["local_path"])
        with open(tp, "w", encoding="utf-8", errors="replace") as f:   # unele PDF-uri dau caractere stricate
            f.write(text)
        store.update_document(row["url"], text_path=tp, ocr_at=time.strftime("%Y-%m-%dT%H:%M:%S"))
        store.db.commit()
        stats["ocr"] += 1
        stats["pagini"] += text.count("\f") + 1
        log.info("OCR %s (%d/%s)", row["url"], stats["ocr"], limit or "-")
    return stats


def usureaza(store, plafon_mb=float(os.environ.get("MC_PLAFON_MB") or 150)):
    """La orașele noi: fișierele al căror text e deja extras se șterg de pe disc (rămân textul și adresa originală), iar
    din cele care așteaptă OCR se păstrează cel mult plafon_mb; restul se descarcă din nou când le vine rândul.
    Altfel cache-ul GitHub (10 GB pentru tot depozitul) se umple și orașele își pierd datele între rulări."""
    from .urbanism import neprelucrate
    asteapta_urbanism = neprelucrate(store)
    sterse = amanate = 0
    ramas = 0.0
    for r in store.db.execute("SELECT url, local_path, text_layer, ocr_at, text_path FROM documents WHERE local_path IS NOT NULL ORDER BY rowid DESC").fetchall():
        lp = r["local_path"]
        if not lp or not os.path.isfile(lp):
            continue
        mb = os.path.getsize(lp) / 1048576
        gata = bool(r["text_path"] and r["text_layer"] != 0) or bool(r["ocr_at"]) or r["text_layer"] is None
        if r["text_layer"] is None and not r["text_path"] and not r["ocr_at"] and lp.lower().endswith(".pdf") and pdf_intreg(lp):
            store.update_document(r["url"], ocr_at=time.strftime("%Y-%m-%dT%H:%M:%S"))   # PDF întreg, dar protejat sau de necitit: nu-l mai luăm de la capăt
        if r["url"] in asteapta_urbanism or (not gata and ramas + mb <= plafon_mb):
            ramas += mb
            continue
        os.remove(lp)
        sterse += 1
        if not gata:
            store.update_document(r["url"], fetched_at=None, text_layer=None, pages=None)
            amanate += 1
    store.db.commit()
    return {"sterse": sterse, "din_care_se_descarca_iar": amanate, "pastrate_mb": round(ramas, 1)}
