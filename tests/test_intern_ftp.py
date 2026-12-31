"""Citirea prin FTP trece peste o legătură căzută, o singură dată."""
import ftplib

import pytest

from monitor_colector.intern_ftp import Intern


class Fals:
    def __init__(self, ce):
        self.ce = ce

    def retrbinary(self, _, scrie, **kw):
        x = self.ce.pop(0)
        scrie(b"ab")
        if isinstance(x, Exception):
            raise x
        scrie(x)

    def close(self):
        pass


def facut(monkeypatch, ce):
    I = Intern("h", "u", "p", "")
    I.ftp, reconectari = Fals(ce), []
    monkeypatch.setattr(Intern, "__enter__", lambda self: reconectari.append(1) or self)
    return I, reconectari


def test_reia_dupa_o_cadere(monkeypatch):
    I, r = facut(monkeypatch, [TimeoutError(), b"cd"])
    assert I.citeste("x") == b"abcd" and r == [1]


def test_doar_o_data(monkeypatch):
    I, _ = facut(monkeypatch, [TimeoutError(), TimeoutError()])
    with pytest.raises(TimeoutError):
        I.citeste("x")


def test_fisier_lipsa(monkeypatch):
    I, r = facut(monkeypatch, [ftplib.error_perm("550")])
    assert I.citeste("x") is None and not r
