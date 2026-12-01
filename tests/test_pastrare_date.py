import os
import sys

from monitor_colector import documents
from monitor_colector.collect import _pseudo_post
from monitor_colector.store import Store

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools"))
import publica  # noqa: E402


def test_pdf_intreg(tmp_path):
    bun, taiat = tmp_path / "a.pdf", tmp_path / "b.pdf"
    bun.write_bytes(b"%PDF-1.4\n" + b"x" * 10000 + b"\n%%EOF\n")
    taiat.write_bytes(b"%PDF-1.4\n" + b"x" * 10000)
    assert documents.pdf_intreg(str(bun)) and not documents.pdf_intreg(str(taiat))


def test_repara_trunchiate(tmp_path):
    st = Store(str(tmp_path / "m.sqlite"))
    taiat = tmp_path / "b.pdf"
    taiat.write_bytes(b"%PDF-1.4\n" + b"x" * 100)
    _pseudo_post(st, -1, "pv", "https://x/", "PV")
    st.add_document("https://x/b.pdf", -1, "site", "b")
    st.db.execute("UPDATE documents SET fetched_at='2026-11-28', local_path=? WHERE url='https://x/b.pdf'", (str(taiat),))
    st.db.commit()
    assert documents.repara_trunchiate(st) == 1
    assert [r["url"] for r in st.documents_to_fetch()] == ["https://x/b.pdf"]


class _Ftp:
    def __init__(self, marime):
        self.marime = marime

    def voidcmd(self, c):
        pass

    def size(self, n):
        return self.marime


def test_prea_mic(tmp_path):
    f = tmp_path / "urbanism.json"
    f.write_text('{"cu":[],"ac":[]}')
    assert publica.prea_mic(_Ftp(3_000_000), str(f), "date", "urbanism.json")
    assert publica.prea_mic(_Ftp(3_000_000), str(f), "intern/date", "urbanism.json")
    assert not publica.prea_mic(_Ftp(30), str(f), "date", "urbanism.json")          # fișier vechi mic: se înlocuiește
    assert not publica.prea_mic(_Ftp(3_000_000), str(f), "assets", "urbanism.json")  # doar fișierele de date
    os.environ["PUBLICARE_FARA_PROTECTIE"] = "1"
    try:
        assert not publica.prea_mic(_Ftp(3_000_000), str(f), "date", "urbanism.json")
    finally:
        del os.environ["PUBLICARE_FARA_PROTECTIE"]
