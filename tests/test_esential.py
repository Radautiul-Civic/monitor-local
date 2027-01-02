"""Citatele din hotărâri: cuvânt cu cuvânt, fără nume, fără numere nesigure."""
from monitor_colector import esential as E

SALCEA = """Consiliul local, în temeiul art. 139 alin. (1) din O.U.G. nr. 57/2019, adoptă prezenta
HOTĂRÂRE:
Art. 1 Se aprobă taxele distincte pentru gestionarea deșeurilor, pentru anul 2027, după cum urmează :
- taxa distinctă pentru gestionarea deșeurilor reziduale: 18,63 lei/persoană/lună fără TVA;
Art. 2 (1) Se aprobă cuantumul taxei de salubrizare pentru anul 2027 în valoare |
de 32 lei cu TVA/persoană/lună, pentru separarea corectă a deșeurilor municipale.
(2) Se aprobă cuantumul taxei de salubrizare pentru anul 2027 în valoare de 64 |
lei cu TVA/persoană/lună, pentru separarea incorectă a deşeurilor municipale.
Art. 3 Primarul va duce la îndeplinire prevederile prezentei hotărâri, cu 100 lei.
PREŞEDINTE DE ŞEDINŢĂ, POPESCU ION 500 lei
"""


def test_citatele_spun_cat_se_plateste():
    e = E.esential(SALCEA, "Hotărârea nr. 169 privind taxa specială de salubrizare pentru anul 2027")
    assert e["c"] == 3 and len(e["q"]) == 2
    assert "32 lei" in e["q"][0] and "64 lei" in e["q"][1]
    assert not any("duce la" in q or "POPESCU" in q for q in e["q"])


def test_fara_persoane_si_fara_numere_stricate():
    p = "HOTĂRĂȘTE:\nArt. 1 Se acordă domnului Popescu Ion un ajutor de urgență în cuantum de 2.000 lei pentru cheltuieli.\n"
    assert E.esential(p) is None
    assert E.esential("HOTĂRĂȘTE:\nArt. 1 Se aprobă valoarea totală a proiectului în cuantum de 2.403.943.09 lei cu TVA inclus.\n") is None


def test_numerele_din_scanari_se_confirma():
    assert E.confirmat("în valoare de 32 lei din 1.250,50 lei", "suma 1.250,50 si 32 lei")
    assert not E.confirmat("în valoare de 32 lei", "în valoare de 82 lei")


def test_hotararea_fara_articole_nu_da_nimic():
    assert E.esential("Anunț privind taxa de 30 lei. Detalii la primărie, art. 5 din lege.") is None
