import json

import requests

from monitor_colector import national as n


class R:
    def __init__(self, c, d): self.status_code, self.d = c, d
    def json(self): return self.d


def test_stadiu():
    class S:
        headers = {}
        def get(self, u, timeout=0):
            return R(200, {"judete": {"alba": {"actualizat": "2026-12-20"}}}) if u.endswith("/judete/index.json") else R(200, {"actualizat": "2026-12-22"}) if u.endswith("/judete/dolj/date/judet.json") else R(404, None)
    d = n.stadiu(["alba", "dolj", "olt"], S())
    assert [d[x]["actualizat"] for x in ("alba", "dolj", "olt")] == ["2026-12-20", "2026-12-22", None]


def test_fara_raspuns_trece_mai_departe(monkeypatch, tmp_path):
    class S:
        headers = {}
        def get(self, u, timeout=0): raise requests.ConnectionError()
    assert n.stadiu(["alba"], S()) == {}
    monkeypatch.setattr(n, "stadiu", lambda t: {})
    monkeypatch.setattr(n, "stadiu_ftp", lambda: {})
    out = []
    for k in ("7", "8"):
        f = tmp_path / k
        monkeypatch.setenv("GITHUB_OUTPUT", str(f)); monkeypatch.setenv("GITHUB_RUN_NUMBER", k)
        n.alege(6)
        assert "ramase=0" in f.read_text()   # nu știm ce s-a strâns: lanțul nu pornește
        out.append(json.loads(f.read_text().splitlines()[0].split("=", 1)[1]))
    assert len(out[0]) == 6 and not set(out[0]) & set(out[1])


def test_lantul_se_opreste_cand_toate_au_date(monkeypatch, tmp_path):
    with open(n.os.path.join(n.JUDETE, "index.json"), encoding="utf-8") as f:
        L = [j["slug"] for j in json.load(f)["judete"]]
    monkeypatch.setattr(n, "stadiu", lambda t: {})
    monkeypatch.setattr(n, "stadiu_ftp", lambda: {j: {"actualizat": "2026-12-%02d" % (1 + i % 28)} for i, j in enumerate(L)})
    for tura, cate in (("1", 6), ("2", 0)):
        f = tmp_path / tura
        monkeypatch.setenv("GITHUB_OUTPUT", str(f)); monkeypatch.setenv("TURA", tura)
        n.alege(6)
        assert len(json.loads(f.read_text().splitlines()[0].split("=", 1)[1])) == cate and "ramase=0" in f.read_text()
