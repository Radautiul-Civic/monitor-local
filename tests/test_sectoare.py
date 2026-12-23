"""Capitala și sectoarele: datele ședințelor din portalul PMB, obiectul hotărârilor din text, spațiul ocupat, lista publică."""
import os

from monitor_colector import alte_orase, documents, pmb, uat_intern
from monitor_colector.store import Store


def test_zilele_din_portalul_sedintelor():
    h = ('<table><tr><td><a href="/wwwt/institutii/CGMB/sedinte/ordinea_de_zi/587">Ședința C.G.M.B. Consiliului General al Municipiului București : Joi, 20 August 2026, ora 10:00</a></td></tr>'
         '<tr><td><a href="/wwwt/institutii/CGMB/sedinte/ordinea_de_zi/586">Ședința C.G.M.B. : Miercuri, 29 Iulie 2026, ora 9:30</a></td></tr></table>')
    assert pmb.zilele_portal(h) == {587: ("2026-08-20", "10:00"), 586: ("2026-07-29", "09:30")}


def test_obiectul_din_text():
    t = ("MUNICIPIUL BUCUREȘTI\nCONSILIUL LOCAL SECTOR 3\n\nHOTĂRÂREA NR. 506\nDin data de 16.12.2026\n\nprivind aprobarea rectificării bugetului local al Sectorului 3\n pe anul 2026\n\n"
         "Consiliul Local al Sectorului 3 al Municipiului București,\nales în condițiile stabilite")
    assert alte_orase.obiect_din_text(t) == "privind aprobarea rectificării bugetului local al Sectorului 3 pe anul 2026"
    assert alte_orase.obiect_din_text("Anexa nr. 1 la hotărârea nr. 5. Lista lucrărilor") is None


def test_usureaza_pastreaza_ce_asteapta_ocr(tmp_path):
    st = Store(str(tmp_path / "m.sqlite"))
    F = {}
    for i, (nume, k) in enumerate({"citit": dict(text_layer=1, text_path="x.txt"), "scanat": dict(text_layer=0), "ocr": dict(text_layer=0, ocr_at="2026-12-23"),
                                   "formular": dict(text_layer=0, text_path="y.txt")}.items()):
        f = tmp_path / (nume + ".pdf")
        f.write_bytes(b"%PDF-1.4\n%%EOF")
        F[nume] = str(f)
        st.add_document("https://x/" + nume, i, "site", nume)
        st.update_document("https://x/" + nume, local_path=str(f), fetched_at="2026-12-23", **k)
    documents.usureaza(st)
    assert {n for n, f in F.items() if os.path.exists(f)} == {"scanat", "formular"}
    documents.usureaza(st, plafon_mb=0)
    assert not any(os.path.exists(f) for f in F.values())
    assert {r["url"].rsplit("/", 1)[1] for r in st.documents_to_fetch()} == {"scanat", "formular"}


def test_orasele_in_verificare_nu_sunt_publice():
    toate, publice = {u["slug"]: u for u in uat_intern.inrolate()}, {u["slug"] for u in uat_intern.inrolate(True)}
    assert "radauti" in publice
    assert all(u["vizibil"] in ("public", "intern") for u in toate.values())
    assert not {s for s, u in toate.items() if u["vizibil"] == "intern"} & publice


def test_registrul_cu_numar_si_data_in_aceeasi_celula():
    from monitor_colector import urbanism as u
    T = [[["Nr.\nCrt.", "NR. A.C. DATA", "ADRESA LUCRĂRII", "DENUMIREA LUCRĂRII", "NR. CADASTRAL"],
          ["1", "123-M/05.11.2026", "Strada Mare 12", "CONSTRUIRE LOCUINȚĂ", "212345"]],
         [["2", "124 - M / 06.11.2026", "Calea Rahovei 7", "DESFIINȚARE", ""]]]
    a = u._parse_simplu(T)
    assert [(x["nr"], x["data"], x["adresa"]) for x in a] == [("123-M", "2026-11-05", "Strada Mare 12"), ("124-M", "2026-11-06", "Calea Rahovei 7")]
    assert u._map_header(["Nr. crt.", "Nr. CU", "Data CU", "Solicitant", "Adresa"])["nr"] == 1
    assert u._map_header(["Nr. crt.", "Data", "Solicitant"])["nr"] == 0
