"""Stocare SQLite. Fiecare tabel păstrează legătura cu sursa (URL, ID WordPress)."""
import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (
    wp_id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,              -- hcl, pv, cu, ac, contracte, ...
    slug TEXT, link TEXT, title TEXT,
    date TEXT, modified TEXT,          -- data publicării / modificării pe site
    categories TEXT,                   -- JSON
    content_html TEXT,
    content_hash TEXT,
    first_seen TEXT, last_seen TEXT
);
CREATE TABLE IF NOT EXISTS post_versions (   -- istoric: primăria poate modifica postările
    wp_id INTEGER, modified TEXT, content_hash TEXT, title TEXT, seen_at TEXT,
    PRIMARY KEY (wp_id, content_hash)
);
CREATE TABLE IF NOT EXISTS documents (
    url TEXT PRIMARY KEY,
    wp_id INTEGER,                     -- NULL pentru documentele din arhivă
    origin TEXT,                       -- site / arhiva
    link_text TEXT,
    sha256 TEXT, size INTEGER, last_modified TEXT, fetched_at TEXT,
    local_path TEXT,
    pages INTEGER, text_layer INTEGER, -- 1 = are text, 0 = scanat
    text_path TEXT, ocr_at TEXT
);
CREATE TABLE IF NOT EXISTS hcl (
    year INTEGER, number INTEGER,
    adoption_date TEXT, title TEXT,
    origin TEXT,                       -- site / arhiva
    wp_id INTEGER, posted TEXT,        -- data postării pe site (doar origin=site)
    pdf_url TEXT, redacted INTEGER, issues TEXT,
    PRIMARY KEY (year, number)
);
CREATE TABLE IF NOT EXISTS pv (
    wp_id INTEGER PRIMARY KEY, kind TEXT, session_type TEXT, session_date TEXT,
    hour TEXT, hcl_from INTEGER, hcl_to INTEGER, posted TEXT, title TEXT
);
CREATE TABLE IF NOT EXISTS registries (
    wp_id INTEGER PRIMARY KEY, kind TEXT, period_start TEXT, period_end TEXT,
    posted TEXT, title TEXT
);
CREATE TABLE IF NOT EXISTS urbanism_acte (
    tip TEXT, cheie TEXT, data TEXT, nr TEXT, registru_wp_id INTEGER, registru_pdf TEXT,
    format TEXT, date_json TEXT, PRIMARY KEY (tip, cheie)
);
CREATE TABLE IF NOT EXISTS urbanism_registre (
    url TEXT PRIMARY KEY, sha256 TEXT, versiune INTEGER, format TEXT, acte INTEGER, parsat_la TEXT
);
CREATE TABLE IF NOT EXISTS runs (
    started TEXT, finished TEXT, command TEXT, stats TEXT
);
"""


def now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def iso(d):
    return d.isoformat() if d else None


class Store:
    def __init__(self, path):
        d = os.path.dirname(path)
        if d:
            os.makedirs(d, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.commit()
        self.db.close()

    # ---------- postări ----------
    def upsert_post(self, source, post):
        """Salvează o postare; întoarce 'new', 'changed' sau 'same'."""
        title = post["title"]["rendered"] if isinstance(post.get("title"), dict) else post.get("title")
        content = post["content"]["rendered"] if isinstance(post.get("content"), dict) else post.get("content", "")
        h = hashlib.sha256((title + "\n" + content).encode("utf-8")).hexdigest()
        ts = now()
        row = self.db.execute("SELECT content_hash FROM posts WHERE wp_id=?", (post["id"],)).fetchone()
        if row is None:
            status = "new"
            self.db.execute(
                "INSERT INTO posts VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (post["id"], source, post.get("slug"), post.get("link"), title, post.get("date"),
                 post.get("modified"), json.dumps(post.get("categories", [])), content, h, ts, ts))
        else:
            status = "same" if row["content_hash"] == h else "changed"
            self.db.execute(
                "UPDATE posts SET slug=?, link=?, title=?, date=?, modified=?, categories=?, "
                "content_html=?, content_hash=?, last_seen=? WHERE wp_id=?",
                (post.get("slug"), post.get("link"), title, post.get("date"), post.get("modified"),
                 json.dumps(post.get("categories", [])), content, h, ts, post["id"]))
        self.db.execute("INSERT OR IGNORE INTO post_versions VALUES (?,?,?,?,?)",
                        (post["id"], post.get("modified"), h, title, ts))
        return status

    def last_modified(self, source):
        r = self.db.execute("SELECT MAX(modified) FROM posts WHERE source=?", (source,)).fetchone()
        return r[0]

    # ---------- documente ----------
    def add_document(self, url, wp_id, origin, link_text):
        self.db.execute(
            "INSERT INTO documents (url, wp_id, origin, link_text) VALUES (?,?,?,?) "
            "ON CONFLICT(url) DO UPDATE SET link_text=COALESCE(NULLIF(excluded.link_text,''), link_text)",
            (url, wp_id, origin, link_text))

    # cele noi întâi; hotărârile publicate fără dată se pun la capătul anului lor (data se ia apoi din text)
    NOI = "COALESCE(p.date, (SELECT h.year || '-12-31' FROM hcl h WHERE h.wp_id = p.wp_id), '')"

    def documents_to_fetch(self, limit=None):
        from . import config
        # întâi convocările și proiectele (ședința următoare trebuie să apară la timp), apoi în ordinea adăugării
        # dispozițiile vechi din arhivă le folosim doar după titlu (sunt mii): nu le descărcăm aici
        q = ("SELECT d.* FROM documents d LEFT JOIN posts p ON p.wp_id = d.wp_id WHERE d.fetched_at IS NULL "
             "AND COALESCE(p.source, '') != 'dispozitii_arhiva' "
             "ORDER BY " + ("(p.source IN ('cu','ac') AND p.date >= date('now','-2 years')) DESC, (p.source = 'dispozitii' AND lower(p.title) LIKE '%convoc%' AND p.date >= date('now','-60 days')) DESC, "
              "(p.source = 'pv') DESC, (p.source LIKE 'decl_%') DESC, (p.source = 'hcl') DESC, " + self.NOI + " DESC, " if config.ALT_UAT else "")
             + "(p.source IN ('dispozitii','proiecte')) DESC, (p.source = 'comunale') DESC, (p.source = 'rapoarte') DESC, d.rowid")
        # la orașele noi, întâi procesele-verbale (voturile), declarațiile și hotărârile; proiectele sunt mii și vin după
        return self.db.execute(q + (f" LIMIT {int(limit)}" if limit else "")).fetchall()

    def documents_to_ocr(self, limit=None):
        from . import config
        # Întâi procesele-verbale (din ele extragem voturile), apoi rapoartele de activitate (anul lor e adesea doar în text), apoi restul.
        q = ("SELECT d.* FROM documents d LEFT JOIN posts p ON p.wp_id = d.wp_id "
             "WHERE d.text_layer=0 AND d.ocr_at IS NULL AND d.local_path IS NOT NULL "
             "ORDER BY " + ("(p.source = 'pv') DESC, (p.source = 'hcl') DESC, " + self.NOI + " DESC, " if config.ALT_UAT else "") +
             "(p.source IN ('dispozitii','proiecte')) DESC, (p.source = 'comunale') DESC, (p.source = 'pv') DESC, (p.source = 'rapoarte') DESC, d.rowid")
        return self.db.execute(q + (f" LIMIT {int(limit)}" if limit else "")).fetchall()

    def update_document(self, url, **fields):
        cols = ", ".join(f"{k}=?" for k in fields)
        self.db.execute(f"UPDATE documents SET {cols} WHERE url=?", (*fields.values(), url))

    # ---------- entități ----------
    def upsert_hcl(self, rec):
        """Site-ul nou are prioritate față de arhivă pentru același (an, număr)."""
        if rec.get("year") is None or rec.get("number") is None:
            return
        existing = self.db.execute("SELECT origin FROM hcl WHERE year=? AND number=?",
                                   (rec["year"], rec["number"])).fetchone()
        if existing and existing["origin"] == "site" and rec["origin"] == "arhiva":
            return
        self.db.execute(
            "INSERT OR REPLACE INTO hcl VALUES (?,?,?,?,?,?,?,?,?,?)",
            (rec["year"], rec["number"], iso(rec.get("date")), rec.get("title"), rec["origin"],
             rec.get("wp_id"), rec.get("posted"), rec.get("pdf_url"),
             int(bool(rec.get("redacted"))), json.dumps(rec.get("issues", []), ensure_ascii=False)))

    def upsert_pv(self, wp_id, pv, posted, title):
        self.db.execute("INSERT OR REPLACE INTO pv VALUES (?,?,?,?,?,?,?,?,?)",
                        (wp_id, pv["kind"], pv["session_type"], iso(pv["session_date"]), pv["hour"],
                         pv["hcl_from"], pv["hcl_to"], posted, title))

    def upsert_registry(self, wp_id, kind, period, posted, title):
        self.db.execute("INSERT OR REPLACE INTO registries VALUES (?,?,?,?,?,?)",
                        (wp_id, kind, iso(period["start"]), iso(period["end"]), posted, title))

    def log_run(self, started, command, stats):
        self.db.execute("INSERT INTO runs VALUES (?,?,?,?)",
                        (started, now(), command, json.dumps(stats, ensure_ascii=False)))
        self.db.commit()
