"""Formulările proceselor-verbale de la Câmpulung Moldovenesc (ghilimele „,,”, nume doar de familie)."""
from monitor_colector import voturi as V

PV = """Sunt prezenți 16 consilierii locali, lipsesc motivat dnii. consilieri locali: Badale Mihaela, Popescu Nicolae-Daniel și Maftean Gheorghe, astfel încât şedinţa este legal constituită.
Se trece la punctul 7 de pe ordinea de zi (Proiect de hotărâre numărul 153/12.10.2026 pentru modificarea anexei).
  Se supune la vot proiectul de hotărâre. Se votează cu 15 voturi „pentru” și 1 ,,abținere” (dna. consilier Cocuța-Piticari Cristina).
Se trece la punctul 15 de pe ordinea de zi (Proiect de hotărâre numărul 161/12.10.2026 privind acordarea unui mandat special).
  Se supune la vot proiectul de hotărâre. Se votează cu 1 voturi „pentru” (dl. Cîrmaci), 1 ,,abținere” (dl. consilier Sidor) și 12 voturi ,,împotrivă” (Alboi-Țuvec, Berențan, Boicu și Simion).
"""


def test_abtineri_si_impotriva_cu_ghilimele():
    pr, vot = V.extrage(PV)
    p7 = [v for v in vot if v["punct"] == 7][0]
    assert (p7["pentru"], p7["abtineri"], p7["nume_abtineri"]) == (15, 1, ["Cocuța-Piticari Cristina"])
    p15 = [v for v in vot if v["punct"] == 15][0]
    assert (p15["pentru"], p15["impotriva"], p15["abtineri"], p15["rezultat"]) == (1, 12, 1, "respins")
    assert p15["nume_impotriva"] == ["Alboi-Țuvec", "Berențan", "Boicu", "Simion"]


def test_nume_de_familie_completate_din_componenta():
    pr, vot = V.extrage(PV)
    V.completeaza_nume(vot, PV, ["Alboi-Țuvec Constantin", "Berenţan Corneliu-Petru", "Boicu Ovidiu Alin"])
    p15 = [v for v in vot if v["punct"] == 15][0]
    assert p15["nume_impotriva"][:3] == ["Alboi-Țuvec Constantin", "Berenţan Corneliu-Petru", "Boicu Ovidiu Alin"]
    assert p15["nume_impotriva"][3] == "Simion"   # necunoscut: rămâne cum e scris


def test_absentii_dupa_dnii():
    assert V.prezenta(PV)["absenti"] == ["Badale Mihaela", "Popescu Nicolae-Daniel", "Maftean Gheorghe"]
