import hashlib
import json
import sqlite3
import os
import shutil
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from monitor_colector import collect, config, documents, indicators, parse  # noqa: E402
config.DATA_DIR = tempfile.mkdtemp()   # testele nu scriu în data/ (rapoartele reale)
from monitor_colector.store import Store  # noqa: E402
from monitor_colector.wp import WPClient  # noqa: E402
import fakes  # noqa: E402


class TestParse(unittest.TestCase):
    def test_hcl_ref_variants(self):
        cases = {
            "HCL nr. 160 din 22.09.2026": (160, date(2026, 9, 22)),
            "HCL-nr.-160-din-22.09.2026.pdf": (160, date(2026, 9, 22)),
            "hcl-nr.-1-din-05.01.2023.pdf": (1, date(2023, 1, 5)),
            "hcl-201-din-16.08.2023.pdf": (201, date(2023, 8, 16)),
            "HCL-nr.-53-din-27.02.2023.pdf": (53, date(2023, 2, 27)),
            "hcl-nr-254-din-31.10.2023.pdf": (254, date(2023, 10, 31)),
            "Hotărâre nr. 222 din 08.09.2023 e privind aprobarea": (222, date(2023, 9, 8)),
            "Hotarare nr. 15 de modificare a HCL nr. 268/27.11.2023": (15, None),
        }
        for text, (n, d) in cases.items():
            ref = parse.parse_hcl_ref(text)
            self.assertEqual((ref["number"], ref["date"]), (n, d), text)

    def test_hcl_ref_typo_in_filename(self):
        ref = parse.parse_hcl_ref("hcl-208-din-30.0802023.pdf")
        self.assertEqual((ref["number"], ref["year"]), (208, 2023))

    def test_extract_documents_wp_block(self):
        url = fakes.UP + "/2026/08/HCL-nr.-145-din-06.08.2026.pdf"
        docs = parse.extract_documents(fakes.file_block(url, "HCL nr. 145 din 06.08.2026"), fakes.BASE)
        self.assertEqual(docs, [{"url": url, "text": "HCL nr. 145 din 06.08.2026"}])

    def test_extract_documents_ignores_non_documents(self):
        html = '<a href="https://drive.google.com/drive/folders/x">link</a><a href="/wp-content/uploads/a.xlsx">Registru</a>'
        docs = parse.extract_documents(html, fakes.BASE)
        self.assertEqual(docs, [{"url": fakes.BASE + "/wp-content/uploads/a.xlsx", "text": "Registru"}])

    def test_hcl_post(self):
        docs = [{"url": fakes.UP + "/2026/10/HCL-nr.-160-din-22.09.2026.pdf", "text": "HCL nr. 160 din 22.09.2026"}]
        h = parse.parse_hcl_post("Hotărâre privind rectificarea bugetului", "hcl-160-2026", docs)
        self.assertEqual((h["number"], h["date"], h["year"], h["issues"]), (160, date(2026, 9, 22), 2026, []))

    def test_hcl_post_number_mismatch(self):
        docs = [{"url": fakes.UP + "/x/HCL-nr.-160-din-22.09.2026.pdf", "text": "HCL nr. 160 din 22.09.2026"}]
        h = parse.parse_hcl_post("t", "hcl-159-2026", docs)
        self.assertTrue(any(i.startswith("numere_diferite") for i in h["issues"]))

    def test_pv(self):
        p = parse.parse_pv("Proces verbal ședință ordinară din 20.08.2026")
        self.assertEqual((p["kind"], p["session_type"], p["session_date"]), ("pv_sedinta", "ordinara", date(2026, 8, 20)))
        p = parse.parse_pv("Proces verbal afișare HCL 157 &#8211; 160 ședință ordinară din 20.08.2026")
        self.assertEqual((p["kind"], p["hcl_from"], p["hcl_to"]), ("pv_afisare", 157, 160))
        p = parse.parse_pv("Proces verbal ședință extraordinară din data de 03.04.2026 ora 13:30")
        self.assertEqual((p["session_type"], p["session_date"], p["hour"]), ("extraordinara", date(2026, 4, 3), "13:30"))
        p = parse.parse_pv("Şedinţa extraordinara, convocata de indata din 16.01.2025")
        self.assertEqual(p["session_type"], "extraordinara_de_indata")

    def test_registry_period(self):
        r = parse.parse_registry_period("Certificate de urbanism emise în perioada 05.01.2026 &#8211; 30.06.2026")
        self.assertEqual((r["start"], r["end"]), (date(2026, 1, 5), date(2026, 6, 30)))
        r = parse.parse_registry_period("Certificate de urbanism emise în 2025")
        self.assertEqual(r["end"], date(2025, 12, 31))

    def test_dispozitie(self):
        cases = {
            "Dispozitia nr. 660 din 21.09.2026 privind aprobarea virarilor": (660, date(2026, 9, 21)),
            "Dispoziție nr. 625/03.09.2026 privind aprobarea virărilor": (625, date(2026, 9, 3)),
            "Dispoziție 555 / 03.08.2026 privind actualizarea delimitărilor": (555, date(2026, 8, 3)),
            "Dispozitia de convocare nr. 337/20.05.2026 privind convocarea": (337, date(2026, 5, 20)),
        }
        for t, (n, d) in cases.items():
            r = parse.parse_dispozitie(t)
            self.assertEqual((r["number"], r["date"]), (n, d), t)

    def test_archive_list(self):
        items = parse.parse_archive_list(fakes.ARCHIVE_2023, "https://arhiva.primariaradauti.ro", 2023)
        by_nr = {i["number"]: i for i in items}
        self.assertEqual(sorted(by_nr), [1, 15, 22, 208, 254, 288])
        self.assertIn("fisier_alt_numar:301", by_nr[288]["issues"])     # eroarea reală din arhiva 2023
        self.assertTrue(by_nr[22]["redacted"])
        self.assertEqual(by_nr[15]["issues"], [])                        # nu confundă cu HCL 268
        self.assertEqual(by_nr[208]["date"], date(2023, 8, 30))

    def test_archive_2014_numar_la_inceput(self):
        items = parse.parse_archive_list(fakes.ARCHIVE_2014, "https://arhiva.primariaradauti.ro", 2014)
        self.assertEqual(sorted(i["number"] for i in items), [203, 204])
        self.assertTrue(all(i["issues"] == [] for i in items))

    def test_archive_2016_fisier_scanat_nu_e_problema(self):
        items = parse.parse_archive_list(fakes.ARCHIVE_2016, "https://arhiva.primariaradauti.ro", 2016)
        by_nr = {i["number"]: i for i in items}
        self.assertEqual(sorted(by_nr), [1, 8])        # nu ia HCL 111 din text
        self.assertEqual(by_nr[1]["issues"], [])        # SKM_*.pdf nu e o eroare de publicare

    def test_archive_2024_numar_din_fisier_si_anexe(self):
        items = parse.parse_archive_list(fakes.ARCHIVE_2024, "https://arhiva.primariaradauti.ro", 2024)
        by_nr = {i["number"]: i for i in items}
        self.assertEqual(sorted(by_nr), [1, 3, 8])      # nu ia HCL 123 din titlu
        self.assertEqual(by_nr[1]["date"], date(2024, 1, 25))
        self.assertEqual(len(by_nr[3]["extra_urls"]), 1)  # anexa nu înlocuiește linkul principal
        self.assertTrue(by_nr[8]["redacted"])


class TestPipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.store = Store(os.path.join(self.tmp, "t.sqlite"))
        self.session = fakes.FakeSession()
        self.client = WPClient(base_url=fakes.BASE, session=self.session, delay=0)

    def tearDown(self):
        self.store.close()
        shutil.rmtree(self.tmp)

    def test_full_then_incremental(self):
        stats = collect.collect_api(self.store, self.client, sources=["hcl", "pv", "cu", "ac", "contracte"])
        self.assertEqual(stats["hcl"]["new"], 3)
        self.assertEqual(stats["pv"]["new"], 3)
        # paginarea a mers pe 2 pagini pentru HCL (per_page=2 în serverul simulat)
        pages = [c[1].get("page") for c in self.session.calls if c[1].get("categories") == 17]
        self.assertEqual(pages, [1, 2])
        db = self.store.db
        self.assertEqual(db.execute("SELECT COUNT(*) FROM hcl").fetchone()[0], 3)
        r = db.execute("SELECT adoption_date, posted FROM hcl WHERE number=160").fetchone()
        self.assertEqual((r[0], r[1]), ("2026-09-22", "2026-10-01"))
        # linkul Google Drive din HCL 156 nu e tratat ca document
        self.assertEqual(db.execute("SELECT COUNT(*) FROM documents WHERE url LIKE '%drive.google%'").fetchone()[0], 0)

        # a doua rulare: incrementală, nimic nou; o postare modificată e detectată
        original = dict(fakes.POSTS[17][0])
        fakes.POSTS[17][0]["modified"] = "2026-10-09T10:00:00"
        fakes.POSTS[17][0]["title"] = {"rendered": "Hotărâre (titlu corectat)"}
        try:
            stats2 = collect.collect_api(self.store, self.client, sources=["hcl"])
            self.assertEqual(stats2["hcl"]["changed"], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM post_versions WHERE wp_id=9001").fetchone()[0], 2)
            last_call = [c for c in self.session.calls if c[1].get("categories") == 17][-1]
            self.assertTrue(last_call[1]["modified_after"].startswith("2026-10-01"))
        finally:
            fakes.POSTS[17][0].update(original)

    def test_missing_category_is_reported(self):
        self.session.cats = [c for c in fakes.CATEGORIES if c["slug"] != "pv-sedinte-cl"]
        stats = collect.collect_api(self.store, self.client, sources=["pv"])
        self.assertEqual(stats["pv"], "categorie_lipsa")

    def test_archive_and_priority(self):
        collect.collect_api(self.store, self.client, sources=["hcl"])
        arch = WPClient(base_url="https://arhiva.primariaradauti.ro", delay=0,
                        session=fakes.FakeSession(html_pages={"/a2023/": fakes.ARCHIVE_2023}))
        from monitor_colector import config
        old = config.ARCHIVE_HCL_PAGES
        config.ARCHIVE_HCL_PAGES = {2023: "/a2023/"}
        try:
            stats = collect.collect_archive(self.store, arch)
        finally:
            config.ARCHIVE_HCL_PAGES = old
        self.assertEqual(stats[2023]["hcl"], 6)
        self.assertEqual(stats[2023]["probleme"], 1)   # HCL 288 -> fișierul HCL 301

    def test_indicators(self):
        collect.collect_api(self.store, self.client, sources=["hcl", "pv", "cu", "ac", "contracte"])
        ind = indicators.compute(self.store, today=date(2026, 10, 10))
        self.assertEqual(ind["hcl_intarziere_publicare"]["2026"]["max_zile"], 20)   # HCL 156: 26.08 -> 15.09
        self.assertEqual(ind["hcl_cele_mai_intarziate"][0], {"an": 2026, "nr": 156, "zile": 20})
        self.assertEqual(ind["registre_urbanism"]["cu"]["zile_neacoperite"], 102)
        self.assertEqual(ind["contracte_site"]["zile_de_la_ultima"], 285)
        self.assertEqual(ind["pv_intarziere_publicare"]["max_zile"], 40)            # 20.08 -> 29.09
        self.assertEqual(ind["hcl_numere_lipsa"]["2026"]["lipsa_total"], 157)       # doar 3 HCL în setul de test
        self.assertFalse(ind["hcl_numere_lipsa"]["2026"]["acoperire_completa"])
        self.assertTrue(ind["hcl_intarziere_publicare"]["2026"]["fiabil"])
        self.assertIn("de_ocr", ind["documente"])
        self.assertIn("medie_zile", ind["hcl_intarziere_publicare"]["2026"])
        self.assertIn("2026", ind["hcl_pe_ani"])
        self.assertTrue(ind["stadiu"])
        md = indicators.to_markdown(ind)
        self.assertIn("HCL - întârzierea publicării", md)
        self.assertIn("acoperire incompletă", md)
        self.assertNotIn("—", md)

    def test_download_and_text_detection(self):
        collect.collect_api(self.store, self.client, sources=["hcl"])
        url = fakes.UP + "/2026/10/HCL-nr.-160-din-22.09.2026.pdf"
        self.session.files[url] = make_text_pdf(os.path.join(self.tmp, "src.pdf"))
        for row in self.store.documents_to_fetch():
            if row["url"] != url:
                self.store.update_document(row["url"], fetched_at="sarit")
        stats = documents.process_downloads(self.store, self.session, data_dir=self.tmp, delay=0)
        self.assertEqual(stats["descarcate"], 1)
        r = self.store.db.execute("SELECT text_layer, sha256, local_path FROM documents WHERE url=?", (url,)).fetchone()
        self.assertEqual(r["text_layer"], 1)
        self.assertEqual(len(r["sha256"]), 64)
        self.assertTrue(os.path.exists(r["local_path"] + ".txt"))


def make_text_pdf(path):
    """PDF cu strat de text (generat cu pypdf, fără dependențe în plus)."""
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
    w = PdfWriter()
    page = w.add_blank_page(595, 842)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
    lines = " ".join(f"(Consiliul Local al Municipiului Radauti adopta prezenta hotarare art {i}) Tj T*" for i in range(6))
    s = DecodedStreamObject()
    s.set_data(f"BT /F1 11 Tf 14 TL 50 800 Td {lines} ET".encode())
    page[NameObject("/Contents")] = w._add_object(s)
    with open(path, "wb") as f:
        w.write(f)
    with open(path, "rb") as f:
        return f.read()


def make_scanned_pdf(path, text):
    """PDF „scanat”: doar o imagine, fără strat de text, ca PV-urile primăriei."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("L", (1700, 600), 255)
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 56)
    except OSError:
        font = ImageFont.load_default(size=56)
    for i, line in enumerate(text.split("\n")):
        d.text((80, 80 + i * 110), line, fill=0, font=font)
    img.save(path, "PDF", resolution=200)


@unittest.skipUnless(documents.ocr_available("eng"), "lipsește tesseract/pdftoppm")
class TestOCR(unittest.TestCase):
    def test_scanned_pdf_detected_and_ocred(self):
        tmp = tempfile.mkdtemp()
        try:
            pdf = os.path.join(tmp, "pv.pdf")
            make_scanned_pdf(pdf, "PROCES VERBAL\nVOTURI PENTRU 17\nIMPOTRIVA 2 ABTINERI 0")
            pages, has_text = documents.text_layer(pdf)
            self.assertEqual((pages, has_text), (1, 0))
            text = documents.ocr_pdf(pdf, lang="eng")
            self.assertIn("PROCES VERBAL", text.upper())
            self.assertIn("17", text)
        finally:
            shutil.rmtree(tmp)




class TestIndicatoriFiltre(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.store = Store(os.path.join(self.tmp, "t.db"))

    def tearDown(self):
        self.store.close()

    def test_retrodated_year_and_technical_issues_not_public(self):
        db = self.store.db
        for n in range(1, 11):   # 2025: 8 din 10 postate în ziua adoptării -> nefiabil
            posted = "2025-03-01" if n <= 8 else "2025-03-11"
            issues = '["nume_fisier_neparsabil"]' if n == 1 else ('["fisier_alt_numar:301"]' if n == 2 else "[]")
            db.execute("INSERT INTO hcl (year, number, adoption_date, origin, posted, issues, redacted) "
                       "VALUES (2025, ?, '2025-03-01', 'site', ?, ?, 0)", (n, posted, issues))
        db.commit()
        ind = indicators.compute(self.store, today=date(2026, 10, 10))
        self.assertFalse(ind["hcl_intarziere_publicare"]["2025"]["fiabil"])
        self.assertTrue(ind["hcl_numere_lipsa"]["2025"]["acoperire_completa"])
        self.assertEqual([p["nr"] for p in ind["hcl_probleme"]], [2])
        self.assertEqual(ind["hcl_probleme"][0]["verificare"], "neverificat")
        self.assertEqual(ind["hcl_diagnostic_nume_fisier"], 1)
        self.assertIn("NEFIABIL", indicators.to_markdown(ind))


class TestListeSiWord(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.store = Store(os.path.join(self.tmp, "t.db"))
        self.client = WPClient(delay=0, session=fakes.FakeSession())

    def tearDown(self):
        self.store.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_liste_have_links(self):
        from monitor_colector import liste
        collect.collect_api(self.store, self.client, sources=["hcl", "pv", "cu", "ac"])
        L = liste.export(self.store)
        self.assertTrue(L["hcl"] and L["pv"] and L["registre"])
        h = L["hcl"][0]
        self.assertEqual((h["an"], h["nr"]), (2026, 160))
        self.assertTrue(h["pdf"].endswith(".pdf"))
        self.assertTrue(h["pagina"].startswith("https://"))
        self.assertNotIn("text", json.dumps(L).lower().replace("text_", ""))

    def test_word_document(self):
        from docx import Document
        from monitor_colector import word
        txt = os.path.join(self.tmp, "a.txt")
        with open(txt, "w", encoding="utf-8") as f:
            f.write("HOTĂRÂRE\nprivind aproba-\nrea bugetului\n\nArt. 1 Se aprobă.\f Pagina doi")
        self.store.add_document("https://x.ro/HCL-1.pdf", None, "arhiva", "HCL 1")
        self.store.update_document("https://x.ro/HCL-1.pdf", text_path=txt, text_layer=0,
                                   fetched_at="2026-10-11", local_path=txt)
        self.store.db.execute("INSERT INTO hcl (year, number, origin, pdf_url, issues, redacted) "
                              "VALUES (2015, 1, 'arhiva', 'https://x.ro/HCL-1.pdf', '[]', 0)")
        self.store.db.commit()
        st = word.export_all(self.store, data_dir=self.tmp)
        self.assertEqual(st["word"], 1)
        dest = os.path.join(self.tmp, "texte", "hcl", "HCL 1 din 2015.docx")
        body = "\n".join(p.text for p in Document(dest).paragraphs)
        self.assertIn("privind aprobarea bugetului", body)
        self.assertIn("OCR", body)
        self.assertNotIn("—", body)
        self.assertEqual(word.export_all(self.store, data_dir=self.tmp)["existente"], 1)
        self.assertEqual(word.safe_name('a_b: c/d?'), "a b c d")


class TestArhiva2013(unittest.TestCase):
    def test_number_only_filename(self):
        html = ('<a href="/wp-content/uploads/2013/97.pdf">Hotarare de modificare si completare HCL nr.83 din '
                '05.07.2012 privind constituirea unui nucleu</a>'
                '<a href="/wp-content/uploads/2013/96.pdf">Hotarare privind aprobarea documentatiei</a>'
                '<a href="/wp-content/uploads/2013/anexa.pdf">Anexa fara numar</a>')
        items = parse.parse_archive_list(html, "https://arhiva.primariaradauti.ro", 2013)
        self.assertEqual(sorted(i["number"] for i in items), [96, 97])
        self.assertTrue(all(i["year"] == 2013 for i in items))


class TestUrbanism(unittest.TestCase):
    def test_tabel_nou(self):
        from monitor_colector import urbanism as u
        antet = ["Nr.\nCU", "Data CU", "Solicitant", "Adresa imobil", "Numar\nCadastral", "Carte\nFunciara",
                 "Scopul solicitarii CU", "CU poate fi / nu poate fi utilizat"]
        r1 = ["1", "05.01.2026", "POPESCU\nION", "jud. SUCEAVA, mun.\nRĂDĂUŢI, str.\nSTEFAN CEL MARE, nr. 17",
              "CF: 30471-C1-\nU42\n1730/XVII", "CF: 30471-C1-\nU42\n1730/XVII",
              "D e b r a n s a r e d e l a s i s t e m", "Debransare de la sistem"]
        r2 = ["106", "16.03.2026", "CENTRUL DE PROCEDURI PENTRU SOLICITANTI", "str. PUTNEI, nr. 1", "CF: 1", "CF: 1",
              "Schimbare destinație Nu poate fi folosit întrucât e casă", "idem"]
        r3 = ["7", "05.01.2026", "SC BEST STYLE SRL", "str. CALEA BUCOVINEI, nr. 3", "", "", "Construire spatiu comercial, bransamente", ""]
        acte = u._parse_nou([[antet, r1, r2], [r3]])
        self.assertEqual(len(acte), 3)
        a1, a2, a3 = acte
        self.assertEqual(a1["scop"], "Debransare de la sistem")
        self.assertEqual(a1["cf_cadastral"], "30471-C1-U42, 1730/XVII")
        self.assertEqual(u.strada(a1["adresa"]), "Stefan cel Mare")
        self.assertEqual(a2["solicitant"], "CENTRUL DE PROCEDURI PENTRU SOLICITANTI")   # nu e luat drept antet
        self.assertTrue(a2["utilizabil"].startswith("Nu poate fi folosit"))
        self.assertEqual(u.categorie(a3["scop"]), "Comercial și servicii")
        self.assertTrue(u.persoana_juridica(a3["solicitant"]))
        self.assertFalse(u.persoana_juridica("POPESCU ION"))

    def test_valori_si_strazi(self):
        from monitor_colector import urbanism as u
        self.assertEqual(u.valoare("368.959,14"), 368959.14)
        self.assertEqual(u.valoare("1286299,69 lei fara TVA"), 1286299.69)
        self.assertEqual(u.valoare("3740"), 3740.0)
        self.assertEqual(u.strada_centralizator("SUCEAVA, municipiul RĂDĂUŢI,RĂDĂUŢICA LARASI, Nr. 7", {}), "Calarasi")
        self.assertEqual(u.strada_centralizator("RĂDĂUŢI,RĂDĂUŢIAN DRONIC MOTRESCU, Nr. 3",
                                                {"andronicmotrescu": "Andronic Motrescu"}), "Andronic Motrescu")


class TestArhivaListe(unittest.TestCase):
    PV_HTML = ("<h3>Anul 2025</h3>"
               '<a href="/wp-content/uploads/2025/11/pv-sedinta-extraordinara-din-10.10.2025.pdf">Şedinţa extraordinară din data de 10.10.2025</a>'
               '<a href="/wp-content/uploads/2025/11/pv-sedinta-ordinara-din-25.09.2025.pdf">Şedinţa ordinară din data de 25.09.2025</a>'
               "<h3>Anul 2017</h3>"
               '<a href="/u/2017/a.pdf">Sedinta extraordinara de indata din data de 03.03.2017</a>'
               '<a href="/u/2018/b.pdf">Proces-Verbal de publicare on-line 25.01.2018</a>'
               "<h3>Anul 2015</h3>"
               '<a href="/u/2015/SKM_1.pdf">Proces verbal de sedinta din data de 17.12.2015</a>'
               '<a href="/u/2015/SKM_2.pdf">Proces verbal de sedinta din data de 17.12.2015</a>'
               '<a href="/anunturi/x/">Anunț</a>')
    AC_HTML = ('<a href="/u/2020/12/documente-necesare.pdf">Documente necesare pentru emiterea Certificatului</a>'
               '<a href="/u/2025/10/AC-1.pdf">Autorizatii de construire / desfiintare din perioada 18.08.2025 – 10.10.2025</a>'
               '<a href="/u/2012/06/certi-2.pdf">Autorizatii de Construire/Desfiintare in perioada 01.01.2015 -31.03.2015</a>')

    def test_pv_si_registre(self):
        from monitor_colector import config, liste
        tmp = tempfile.mkdtemp()
        store = Store(os.path.join(tmp, "t.db"))
        pages = {config.ARCHIVE_PV_PAGE: self.PV_HTML, config.ARCHIVE_REGISTRE["ac"]: self.AC_HTML,
                 config.ARCHIVE_REGISTRE["cu"]: ""}
        arch = WPClient(base_url="https://arhiva.primariaradauti.ro", delay=0,
                        session=fakes.FakeSession(html_pages=pages))
        st = collect.collect_archive_lists(store, arch)
        self.assertEqual(st["pv"]["pv"], 6)
        self.assertEqual(st["ac"], 2)
        tip = {r["session_date"]: (r["kind"], r["session_type"]) for r in store.db.execute("SELECT * FROM pv")}
        self.assertEqual(tip["2017-03-03"], ("pv_sedinta", "extraordinara_de_indata"))
        self.assertEqual(tip["2018-01-25"][0], "pv_afisare")
        ind = indicators.compute(store, today=date(2026, 10, 12))
        self.assertEqual(ind["sedinte_pe_tip"]["2015"], {"necunoscut": 1})   # 2 fișiere, o ședință
        L = liste.export(store)
        s15 = [x for x in L["pv"] if x["data"] == "2015-12-17"]
        self.assertEqual(len(s15), 1)
        self.assertEqual(len(s15[0]["alte_pdf"]), 1)
        self.assertTrue(s15[0]["pagina"].endswith(config.ARCHIVE_PV_PAGE))
        per = {r["title"][:20]: r["period_start"] for r in store.db.execute("SELECT * FROM registries")}
        self.assertIn("2015-01-01", per.values())
        store.close()
        shutil.rmtree(tmp)


class TestPastrare(unittest.TestCase):
    class Resp:
        def __init__(self, status=200, data=None, text="", body=b"", headers=None):
            self.status_code, self._d, self.text, self._b = status, data, text, body
            self.headers = headers or {}
            self.ok = status < 400

        def json(self):
            return self._d

        def raise_for_status(self):
            if self.status_code >= 400:
                raise RuntimeError(self.status_code)

        def iter_content(self, n):
            yield self._b

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class Sesiune:
        def __init__(self, media):
            self.media, self.calls = media, []

        def get(self, url, params=None, timeout=None, stream=False, allow_redirects=True):
            R = TestPastrare.Resp
            self.calls.append(url)
            if url.endswith("/wp-json/wp/v2/media"):
                return R(data=self.media if params["page"] == 1 else [], headers={"X-WP-TotalPages": "1"})
            if url.endswith("/wp-json/wp/v2/posts"):
                return R(data=[{"id": 1, "link": "https://a.ro/p/1/", "date": "2020-01-01",
                                "title": {"rendered": "P"}, "content": {"rendered":
                                '<a href="https://a.ro/wp-content/uploads/2019/x.pdf">x</a>'}}] if params["page"] == 1 else [],
                         headers={"X-WP-TotalPages": "1"})
            if "/wp-json/" in url:
                return R(status=404)
            if url.endswith("wp-sitemap.xml"):
                return R(text="<loc>https://a.ro/wp-sitemap-posts-page-1.xml</loc>")
            if url.endswith("page-1.xml"):
                return R(text="<loc>https://a.ro/despre/</loc>")
            return R(body=b"%PDF-1.4 continut")

    class FTPFals:
        def __init__(self):
            self.urcate = {}

        def urca(self, local, remote):
            with open(local, "rb") as f:
                self.urcate[remote] = f.read()

        def inchide(self):
            pass

    def test_inventar_copie_disparitie(self):
        from monitor_colector import pastrare as P
        tmp = tempfile.mkdtemp()
        old = P.DIR
        P.DIR = tmp
        try:
            c = sqlite3.connect(os.path.join(tmp, "p.db"))
            c.row_factory = sqlite3.Row
            c.executescript(P.SCHEMA)
            media = [{"id": 5, "date": "2019-05-01", "mime_type": "application/pdf", "filesize": 10,
                      "source_url": "https://a.ro/wp-content/uploads/2019/hcl 5.pdf", "title": {"rendered": "HCL 5"}}]
            s = self.Sesiune(media)
            st = P.inventar(c, s=s, ritm=P.Ritm(0), sites={"arhiva": "https://a.ro"})
            self.assertEqual(st["arhiva"]["media"], 1)
            self.assertEqual(st["arhiva"]["linkuri"], 1)        # fișier legat din postare, în afara bibliotecii
            self.assertEqual(st["arhiva"]["continut"]["posts"], 1)
            urls = {r["url"]: r["sursa"] for r in c.execute("SELECT url, sursa FROM fisiere")}
            self.assertEqual(urls["https://a.ro/despre/"], "pagina")
            ftp = self.FTPFals()
            cs = P.copiaza(c, s=s, ritm=P.Ritm(0), ftp=ftp)
            self.assertEqual(cs["copiate"], len(urls))
            self.assertIn("intern/arhiva-copie/arhiva/wp-content/uploads/2019/hcl 5.pdf", ftp.urcate)
            self.assertIn("intern/arhiva-copie/arhiva/despre/index.html", ftp.urcate)
            h = c.execute("SELECT sha256 FROM fisiere WHERE media_id=5").fetchone()[0]
            self.assertEqual(h, hashlib.sha256(b"%PDF-1.4 continut").hexdigest())
            # a doua zi fișierul lipsește din bibliotecă -> marcat dispărut (copia rămâne)
            st2 = P.inventar(c, s=self.Sesiune(media + [dict(media[0], id=6, source_url="https://a.ro/wp-content/uploads/y.pdf")]),
                             ritm=P.Ritm(0), sites={"arhiva": "https://a.ro"})
            st3 = P.inventar(c, s=self.Sesiune([dict(media[0], id=6, source_url="https://a.ro/wp-content/uploads/y.pdf")]),
                             ritm=P.Ritm(0), sites={"arhiva": "https://a.ro"})
            self.assertEqual(st3["arhiva"]["disparute_acum"], "nu se evaluează (inventar incomplet)")
            stare = P.manifest(c)
            self.assertEqual(stare["site_uri"]["arhiva"]["copiate"], len(urls))
            with open(os.path.join(tmp, "manifest.csv"), encoding="utf-8") as f:
                self.assertIn("sha256", f.readline())
            c.close()
        finally:
            P.DIR = old
            shutil.rmtree(tmp)

    def test_copie_paralela_documente_intai(self):
        from monitor_colector import pastrare as P
        tmp = tempfile.mkdtemp()
        old = (P.DIR, P.FTP, P.intern_protejat)
        P.DIR = tmp
        urcate = {}

        class F:
            def urca(self, local, remote):
                with open(local, "rb") as fh:
                    urcate[remote] = fh.read()

            def inchide(self):
                pass
        P.FTP, P.intern_protejat = F, (lambda: True)
        try:
            c = sqlite3.connect(os.path.join(tmp, "p.db"), check_same_thread=False)
            c.row_factory = sqlite3.Row
            c.executescript(P.SCHEMA)
            for i, (u, src) in enumerate([("https://a.ro/despre/", "pagina"), ("https://a.ro/wp-content/uploads/poza.jpg", "media"),
                                          ("https://a.ro/wp-content/uploads/hcl.PDF", "media")] +
                                         [(f"https://a.ro/wp-content/uploads/d{k}.pdf", "media") for k in range(6)]):
                c.execute("INSERT INTO fisiere (url, site, sursa, data_upload) VALUES (?, 'arhiva', ?, ?)", (u, src, f"2020-01-0{i % 9 + 1}"))
            st = P.copiaza(c, s=self.Sesiune([]), ritm=P.Ritm(0), limita=1)
            self.assertEqual(list(urcate), ["intern/arhiva-copie/arhiva/wp-content/uploads/hcl.PDF"])   # documentele întâi
            st = P.copiaza(c, s=self.Sesiune([]), ritm=P.Ritm(0), paralel=3)
            self.assertEqual((st["copiate"], st["erori"], st["paralel"]), (8, 0, 3))
            self.assertEqual(len(urcate), 9)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM fisiere WHERE copiat_la IS NULL").fetchone()[0], 0)
            c.execute("INSERT INTO rulari VALUES ('x', 'copiaza', ?)", (json.dumps(st),))
            stare = P.manifest(c)
            self.assertEqual((stare["documente"]["total"], stare["ultima_copiere"]["copiate"]), (7, 8))
            c.close()
        finally:
            P.DIR, P.FTP, P.intern_protejat = old
            shutil.rmtree(tmp)


class TestWayback(unittest.TestCase):
    def test_existent_si_trimis(self):
        from monitor_colector import pastrare as P
        R = TestPastrare.Resp

        class S:
            def __init__(self):
                self.salvate = []

            def get(self, url, params=None, timeout=None, allow_redirects=True):
                if "wayback/available" in url:
                    snap = {"closest": {"available": True, "url": "https://web.archive.org/web/2019/x"}} if params["url"].endswith("vechi.pdf") else {}
                    return R(data={"archived_snapshots": snap})
                self.salvate.append(url)
                return R(status=302)

            def post(self, *a, **k):
                raise AssertionError("fără cont nu se folosește POST")

        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        c.executescript(P.SCHEMA)
        for u in ("https://a.ro/vechi.pdf", "https://a.ro/nou.pdf"):
            c.execute("INSERT INTO fisiere (url, site, sursa) VALUES (?, 'arhiva', 'media')", (u,))
        old = P.Ritm.__init__
        P.Ritm.__init__ = lambda self, delay=0: (setattr(self, "delay", 0), setattr(self, "t", 0.0))[0]
        try:
            s = S()
            st = P.wayback(c, s=s)
        finally:
            P.Ritm.__init__ = old
        self.assertEqual((st["deja_in_arhiva"], st["trimise"]), (1, 1))
        self.assertEqual(s.salvate, ["https://web.archive.org/save/https://a.ro/nou.pdf"])
        self.assertEqual(c.execute("SELECT COUNT(*) FROM fisiere WHERE wayback_url IS NULL").fetchone()[0], 0)


class TestSicap(unittest.TestCase):
    class Cl:
        """SICAP simulat: 3 autorități, achiziții directe cu plafon pe intervale lungi."""
        def __init__(self):
            self.cereri = 0
            self.posts = []

        def get(self, path, params):
            self.cereri += 1
            if params["pageIndex"] > 0:
                return {"items": [], "total": 3}
            if params["filter"] in ("SERVICII COMUNALE", "2563140"):
                return {"total": 2, "items": [
                    {"id": 14, "text": "2563140 - SERVICII COMUNALE SA"},
                    {"id": 15, "text": "9999999 - SERVICII COMUNALE SA ALTUNDEVA"}]}
            return {"total": 3, "items": [
                {"id": 11, "text": "4244148 - MUNICIPIUL RADAUTI"},
                {"id": 12, "text": "4244199 - CASA DE CULTURA RADAUTI"},
                {"id": 13, "text": "3377777 - COMUNA RADAUTI-PRUT"}]}

        def post(self, path, body):
            self.cereri += 1
            self.posts.append((path, body))
            if "DirectAcquisition" not in path:
                return {"total": 0, "items": []}
            d0, d1 = body["finalizationDateStart"][:10], body["finalizationDateEnd"][:10]
            if body["contractingAuthorityId"] != 11 or d0[:4] != "2023":
                return {"total": 0, "items": []}
            if (date.fromisoformat(d1) - date.fromisoformat(d0)).days > 200:   # prea lung: plafon
                return {"total": 2000, "searchTooLong": True, "items": [{}] * 5}
            if d0 > "2023-03-01" or d1 < "2023-03-01":
                return {"total": 0, "items": []}
            mk = lambda i, v: {"directAcquisitionId": i, "directAcquisitionName": f"Servicii {i}",
                               "cpvCode": "79952000-2 - Servicii de organizare de evenimente",
                               "finalizationDate": "2023-03-01T10:00:00+02:00", "publicationDate": "2023-03-01T09:00:00+02:00",
                               "supplier": "RO 123456 EVENIMENTE SRL", "contractingAuthority": "4244148 MUNICIPIUL RADAUTI",
                               "closingValue": v, "estimatedValueRon": v, "sysDirectAcquisitionState": {"text": "Oferta acceptata"}}
            items = [mk(1, 200000.0), mk(2, 150000.0)]
            return {"total": 2, "items": items[body["pageIndex"] * 100:]}

    def test_colectare_ferestre_si_semnale(self):
        from monitor_colector import sicap
        tmp = tempfile.mkdtemp()
        store = Store(os.path.join(tmp, "t.db"))
        cl = self.Cl()
        st = sicap.colecteaza(store, cl=cl, tot=True, azi=date(2024, 6, 30))
        self.assertEqual(st["autoritati"]["incluse"], 2)           # Rădăuți-Prut exclusă
        self.assertEqual(st["da"], 2)
        self.assertNotIn("trunchiate", st)                         # perioada s-a împărțit sub plafon
        rez, ex = sicap.export(store)
        p = [a for a in rez["autoritati"] if a["cui"] == "4244148"][0]
        self.assertEqual((p["da"], p["da_val"]), (2, 350000.0))
        self.assertEqual(len(ex["da"]), 2)
        r = ex["da"][0]
        self.assertEqual(ex["inst"][r[1]][2], "4244148")
        self.assertEqual(ex["furn"][r[3]], ["123456", "EVENIMENTE SRL"])
        self.assertEqual(ex["cpv"][r[4]], "79952000-2 - Servicii de organizare de evenimente")
        self.assertIsNone(r[6])                                   # fără curs BNR și fără rezervă: fără euro
        self.assertIn("Instituții incluse", sicap.raport_de_verificat(ex))
        da = [dict(zip(("id", "furnizor_cui", "furnizor", "cpv", "data_finalizare", "valoare"), x))
              for x in store.db.execute("SELECT id, furnizor_cui, furnizor, cpv, data_finalizare, valoare FROM sicap_da")]
        s = sicap.semnale_divizare(da)
        self.assertEqual((len(s), s[0]["nr"], s[0]["prag"]), (1, 2, 270120))
        self.assertEqual(sicap.prag_achizitie_directa("2021-05-01", "79952000-2"), 135060)
        self.assertEqual(sicap.cui_si_nume("RO 6865630 DELTA PLUS TRADING S.R.L."), ("6865630", "DELTA PLUS TRADING S.R.L."))
        self.assertEqual(sicap.prag_achizitie_directa("2023-05-01", "45233140-2"), 900400)
        store.close()
        shutil.rmtree(tmp)

    def test_cui_extra_si_istoric_pentru_institutie_noua(self):
        from monitor_colector import sicap
        tmp = tempfile.mkdtemp()
        store = Store(os.path.join(tmp, "t.db"))
        cl = self.Cl()
        sicap.colecteaza(store, cl=cl, tot=True, azi=date(2024, 6, 30))
        # zilnic, după ce se adaugă Servicii Comunale (CUI fără „Rădăuți” în nume)
        cl.posts = []
        st = sicap.colecteaza(store, cl=cl, azi=date(2024, 6, 30), cui_extra=("2563140",),
                              termeni_extra=("SERVICII COMUNALE",))
        self.assertEqual(st["autoritati"]["incluse"], 3)          # doar CUI-ul cerut, nu omonimul
        self.assertEqual(st["istoric_nou"], 1)
        ani_noua = {b["finalizationDateStart"][:4] for pth, b in cl.posts
                    if "DirectAcquisition" in pth and b["contractingAuthorityId"] == 14}
        ani_veche = {b["finalizationDateStart"][:4] for pth, b in cl.posts
                     if "DirectAcquisition" in pth and b["contractingAuthorityId"] == 11}
        self.assertIn("2018", ani_noua)                             # instituția nouă: tot istoricul
        self.assertEqual(ani_veche, {"2024"})                       # celelalte: doar ultimele 90 de zile
        st = sicap.colecteaza(store, cl=cl, azi=date(2024, 7, 1), cui_extra=("2563140",),
                              termeni_extra=("SERVICII COMUNALE",))
        self.assertEqual(st["istoric_nou"], 0)
        store.close()
        shutil.rmtree(tmp)

    def test_niveluri_valoare(self):
        from monitor_colector import sicap
        self.assertEqual(sicap.nivel_valoare(250000, "2024-01-10", "79952000-2"), 0)
        self.assertEqual(sicap.nivel_valoare(320000, "2024-01-10", "79952000-2"), 0)    # sub prag cu TVA
        self.assertEqual(sicap.nivel_valoare(400000, "2024-01-10", "79952000-2"), 1)
        self.assertEqual(sicap.nivel_valoare(127000000, "2024-01-10", "71320000-7"), 2)
        self.assertEqual(sicap.nivel_valoare(5000000, "2024-01-10", "45233140-2"), 1)


class TestCurs(unittest.TestCase):
    XML = (b'<?xml version="1.0" encoding="utf-8"?><DataSet xmlns="http://www.bnr.ro/xsd"><Body>'
           b'<Cube date="2024-01-03"><Rate currency="EUR">4.9725</Rate><Rate currency="HUF" multiplier="100">1.3000</Rate></Cube>'
           b'<Cube date="2024-01-05"><Rate currency="EUR">4.9700</Rate></Cube></Body></DataSet>')

    def test_bce(self):
        from monitor_colector import curs
        t = "KEY,FREQ,CURRENCY,TIME_PERIOD,OBS_VALUE\nEXR.D.RON.EUR.SP00.A,D,RON,2024-01-03,4.9721\nEXR.D.RON.EUR.SP00.A,D,RON,2024-01-04,\n"
        self.assertEqual(curs.parse_bce(t), [("2024-01-03", 4.9721)])

    def test_parse_si_rata(self):
        from monitor_colector import curs
        z = curs.parse(self.XML)
        self.assertEqual(z, [("2024-01-03", 4.9725), ("2024-01-05", 4.97)])
        self.assertEqual(curs.parse(self.XML, "HUF"), [("2024-01-03", 0.013)])
        tmp = tempfile.mkdtemp()
        store = Store(os.path.join(tmp, "t.db"))
        curs.init(store.db)
        store.db.executemany("INSERT INTO curs_bnr (data, eur) VALUES (?,?)", z)
        c = curs.Curs(store.db, {"2019": 4.75})
        self.assertEqual(c.rata("2024-01-04"), 4.9725)             # zi fără curs: ultimul curs dinainte
        self.assertEqual(c.rata("2024-01-07"), 4.97)
        self.assertEqual(c.eur(4970, "2024-01-06T10:00:00"), 1000.0)
        self.assertEqual(c.rata("2019-05-01"), 4.75)               # rezerva pe an
        self.assertIsNone(c.rata("2018-05-01"))
        self.assertEqual(c.medii_anuale(), {"2019": 4.75, "2024": 4.9712})
        store.close()
        shutil.rmtree(tmp)


class TestVerificari(unittest.TestCase):
    def test_false_positive_hidden_confirmed_kept(self):
        tmp = tempfile.mkdtemp()
        store = Store(os.path.join(tmp, "t.db"))
        for y, n, iss in ((2014, 188, '["fisier_alt_numar:1881"]'), (2023, 288, '["fisier_alt_numar:301"]')):
            store.db.execute("INSERT INTO hcl (year, number, origin, pdf_url, issues, redacted) VALUES (?,?,?,?,?,0)",
                             (y, n, "arhiva", f"https://x.ro/{n}.pdf", iss))
        store.db.commit()
        pr = indicators.compute(store, today=date(2026, 10, 11))["hcl_probleme"]
        self.assertEqual([(p["an"], p["nr"], p["verificare"]) for p in pr], [(2023, 288, "confirmat")])
        store.close()
        shutil.rmtree(tmp)


class TestStadiu(unittest.TestCase):
    def test_years_and_states(self):
        from monitor_colector import stadiu
        ind = {"hcl_pe_ani": {"2020": {"gasite": 150, "ultimul_nr": 267, "acoperire_pct": 56},
                              "2021": {"gasite": 200, "ultimul_nr": 290, "acoperire_pct": 69},
                              "2023": {"gasite": 321, "ultimul_nr": 322, "acoperire_pct": 100}},
               "registre_urbanism": {"cu": {"ultima_perioada_pana_la": "2026-06-30", "zile_neacoperite": 103}},
               "contracte_site": {"ultima_postare": "2025-12-29", "zile_de_la_ultima": 286}}
        st = stadiu.compute(ind)
        el = {x["element"]: x for x in st}
        self.assertEqual(el["Hotărâri 2022"]["stare"], "lipsa")
        self.assertEqual(el["Hotărâri 2020-2021"]["stare"], "partial")
        self.assertIn("30 iunie 2026", el["Certificate de urbanism"]["detaliu"])
        self.assertEqual(el["Autorizații de construire"]["stare"], "lipsa")
        self.assertEqual(stadiu._interval([2013, 2014, 2015, 2018]), "2013-2015, 2018")
        self.assertTrue(all("—" not in x["detaliu"] for x in st))


class TestTitluri(unittest.TestCase):
    def test_double_encoded_entities(self):
        self.assertEqual(parse.clean_title("emise &amp;#8211; 30.11.2025"), "emise \u2013 30.11.2025")
        self.assertEqual(parse.clean_title("A &amp;amp; B"), "A & B")
        self.assertEqual(parse.clean_title("  simplu   titlu "), "simplu titlu")


class TestRecuperare(unittest.TestCase):
    @unittest.skipUnless(documents.ocr_available("eng"), "lipsește tesseract/pdftoppm")
    def test_queue_lots_and_import(self):
        from monitor_colector import recuperare
        tmp = tempfile.mkdtemp()
        try:
            store = Store(os.path.join(tmp, "t.db"))
            for i in range(3):
                pdf = os.path.join(tmp, f"d{i}.pdf")
                make_scanned_pdf(pdf, f"HOTARARE NUMARUL {i + 1}")
                url = f"https://x.ro/d{i}.pdf"
                store.add_document(url, None, "arhiva", f"d{i}")
                store.update_document(url, local_path=pdf, text_layer=0, pages=1, fetched_at="2026-10-11")
            store.db.commit()
            q = recuperare.build_queue(store, data_dir=tmp, per_lot=2)
            self.assertEqual((q["documente"], q["loturi"]), (3, 2))
            outs = []
            for lot in range(2):
                out = os.path.join(tmp, f"lot{lot}")
                st = recuperare.ocr_lot(lot, 2, out, data_dir=tmp, lang="eng")
                self.assertEqual(st["erori"], 0)
                outs.append(out)
            self.assertEqual(recuperare.importa(store, outs)["importate"], 3)
            self.assertEqual(store.documents_to_ocr(), [])
            row = store.db.execute("SELECT text_path FROM documents WHERE url='https://x.ro/d2.pdf'").fetchone()
            with open(row["text_path"], encoding="utf-8") as f:
                self.assertIn("3", f.read())
            store.close()
        finally:
            shutil.rmtree(tmp)

    def test_budget_stops_before_starting(self):
        from monitor_colector import recuperare
        tmp = tempfile.mkdtemp()
        try:
            with open(os.path.join(tmp, recuperare.QUEUE), "w") as f:
                json.dump({"documente": [{"url": "u", "local_path": "/nu", "pages": 1}], "loturi": 1}, f)
            st = recuperare.ocr_lot(0, 1, os.path.join(tmp, "o"), data_dir=tmp, minutes=-1)
            self.assertTrue(st["oprit_la_buget"])
            self.assertEqual(st["ocr"], 0)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()


class TestSicapCastigatori(unittest.TestCase):
    JS = ('t.prototype.GetCANoticeContracts=function(n){return this.POST(this.apiPub+"/GetCANoticeContracts/",n)};'
          'function t(t,i){n.call(this,t,i);this.api="api/C_CA_CANotice";this.apiPub="api-pub/C_PUBLIC_CANotice"}')

    class Cl:
        def __init__(self, js):
            self.js, self.cereri, self.posts = js, 0, []

        def text(self, path):
            if path.endswith(".min.js"):
                raise RuntimeError("404")
            return self.js

        def post(self, path, body):
            self.posts.append((path, body))
            if path != "/api-pub/C_PUBLIC_CANotice/GetCANoticeContracts/":
                raise RuntimeError("404")
            if body["caNoticeId"] == 501:
                return {"total": 2, "items": [
                    {"caNoticeContractId": 9001, "contractNo": "12/2024", "contractDate": "2024-03-05T00:00:00",
                     "contractTitle": "Lot 1 asfaltare", "contractValue": 1000000.0,
                     "winner": {"name": "DRUMURI SRL", "fiscalNumber": "RO 111"}},
                    {"caNoticeContractId": 9002, "contractNo": "13/2024", "contractDate": "2024-03-06T00:00:00",
                     "contractTitle": "Lot 2 trotuare", "contractValue": 500000.0,
                     "winnerTitle": "TROTUAR SA", "winnerFiscalNumber": "222"}]}
            return {"total": 0, "items": []}

    def _store(self):
        from monitor_colector import sicap
        tmp = tempfile.mkdtemp()
        store = Store(os.path.join(tmp, "t.db"))
        sicap.init(store.db)
        db = store.db
        db.execute("INSERT INTO sicap_ca (id,text,cui,inclus,gasit_la) VALUES (11,'4244148 - MUNICIPIUL RADAUTI','4244148',1,'2024-01-01')")
        for i, v in ((501, 1500000.0), (502, 80000.0)):
            db.execute("INSERT INTO sicap_can VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (i, 11, f"CAN{i}", "Lucrari", "Licitatie deschisa",
                       "Lucrari", "45233140-2 - Lucrari de drumuri (Rev.2)", v, v, v, "2024-03-01", "{}"))
        db.execute("INSERT INTO sicap_da VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (1, 11, "DA1", "Proiectare", "71320000-7 - Proiectare",
                   "2024-05-14", "2024-05-14", "PESEROAD", "36943241", 127000000.0, 127000000.0, "Conditii refuzate", "{}"))
        db.execute("INSERT INTO sicap_da VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (2, 11, "DA2", "Birotica", "30192000-1 - Birotica",
                   "2024-05-15", "2024-05-15", "BIRO SRL", "555", 5000.0, 5000.0, "Oferta acceptata", "{}"))
        db.commit()
        return store, tmp

    def test_cale_din_modul_si_contracte(self):
        from monitor_colector import sicap
        self.assertEqual(sicap.cai_din_modul(self.JS), [("POST", "/api-pub/C_PUBLIC_CANotice/GetCANoticeContracts/")])
        store, tmp = self._store()
        cl = self.Cl(self.JS)
        proba = []
        st = sicap.castigatori(store, cl=cl, proba=proba)
        self.assertEqual((st["verificate"], st["contracte"], st["erori"]), (2, 2, 0))
        self.assertTrue(proba)
        c = {r["id"]: dict(r) for r in store.db.execute("SELECT * FROM sicap_contract")}
        self.assertEqual((c["9001"]["castigator"], c["9001"]["castigator_cui"], c["9001"]["valoare"]), ("DRUMURI SRL", "111", 1000000.0))
        self.assertEqual((c["9002"]["castigator"], c["9002"]["castigator_cui"]), ("TROTUAR SA", "222"))
        # a doua rulare nu mai cere anunțurile verificate
        self.assertEqual(sicap.castigatori(store, cl=cl)["de_verificat"], 0)
        rez, ex = sicap.export(store)
        can = [r for r in ex["can"] if r[0] == 501]
        self.assertEqual(len(can), 2)                               # un rând pe contract
        self.assertEqual({ex["furn"][r[10]][0] for r in can}, {"111", "222"})
        self.assertEqual([r[10] for r in ex["can"] if r[0] == 502], [-1])   # fără contracte: rândul anunțului
        # achizițiile directe neîncheiate nu intră în totaluri, dar rămân în date, marcate
        p = rez["autoritati"][0]
        self.assertEqual((p["da"], p["da_val"], p["da_nerealizate"]), (1, 5000.0, 1))
        d1 = [r for r in ex["da"] if r[0] == 1][0]
        self.assertEqual((ex["stari"][d1[10]], d1[11]), ("Conditii refuzate", 0))
        self.assertIn("neîncheiate", sicap.raport_de_verificat(ex))
        store.close()
        shutil.rmtree(tmp)

    def test_acord_cadru_nu_intra_in_totaluri(self):
        from monitor_colector import sicap
        store, tmp = self._store()
        mk = lambda i, t, v, tip: {"caNoticeContractId": i, "contractTitle": t, "contractValue": v, "contractType": tip,
                                   "contractDate": "2024-04-01T00:00:00", "winnerCaption": "MEDICAL SRL",
                                   "winner": {"name": "MEDICAL SRL", "fiscalNumber": "RO 333"}}
        sicap.salveaza_contracte(store.db, 501, [mk(1, "Acord cadru", 1000000.0, 2), mk(2, "Contract subsecvent", 50000.0, 3),
                                                 mk(3, "Contract subsecvent", 70000.0, 3)])
        store.db.commit()
        rez, ex = sicap.export(store)
        self.assertEqual(rez["autoritati"][0]["can_val"], 120000.0 + 80000.0)   # subsecventele + anunțul fără contracte
        self.assertEqual(sorted(r[12] for r in ex["can"] if r[0] == 501), [2, 3, 3])
        self.assertIn("Acorduri-cadru", sicap.raport_de_verificat(ex))
        store.db.execute("INSERT INTO sicap_ca (id,text,cui,inclus,gasit_la) VALUES (99,'4244814 - ARHIEPISCOPIA SUCEVEI ŞI RĂDĂUŢILOR','4244814',1,'2024-01-01')")
        store.db.commit()
        sicap.init(store.db)
        self.assertEqual(store.db.execute("SELECT inclus FROM sicap_ca WHERE id=99").fetchone()[0], 0)
        store.close()
        shutil.rmtree(tmp)

    def test_realizata(self):
        from monitor_colector import sicap
        self.assertTrue(sicap.realizata("Oferta acceptata"))
        self.assertTrue(sicap.realizata(None))
        for s in ("Conditii refuzate", "Condiții refuzate", "Oferta respinsa", "Oferta refuzata", "Anulata", "Expirata",
                  "Oferta neacceptata in termen", "Conditii neacceptate la termen"):
            self.assertFalse(sicap.realizata(s), s)


class TestLitigii(unittest.TestCase):
    RASPUNS = '''<?xml version="1.0" encoding="utf-8"?><soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
<soap:Body><CautareDosareResponse xmlns="portalquery.just.ro"><CautareDosareResult>
<Dosar><parti><DosarParte><nume>MUNICIPIUL RĂDĂUŢI PRIN PRIMAR</nume><calitateParte>Pârât</calitateParte></DosarParte>
<DosarParte><nume>POPESCU ION</nume><calitateParte>Reclamant</calitateParte></DosarParte></parti>
<sedinte><DosarSedinta><complet>C1</complet><data>2024-03-01T00:00:00</data><ora>09:00</ora><solutie>Amână cauza</solutie>
<solutieSumar /></DosarSedinta><DosarSedinta><complet>C1</complet><data>2024-05-10T00:00:00</data><ora>09:00</ora>
<solutie>Admite</solutie><solutieSumar>Admite acţiunea formulată de reclamantul Popescu Ion.</solutieSumar>
<dataPronuntare>2024-05-20T00:00:00</dataPronuntare><documentSedinta>Hotarâre</documentSedinta><numarDocument>412/2024</numarDocument>
<dataDocument>2024-05-20T00:00:00</dataDocument></DosarSedinta></sedinte>
<caiAtac><DosarCaleAtac><dataDeclarare>2024-05-28T00:00:00</dataDeclarare><parteDeclaratoare>MUNICIPIUL RĂDĂUŢI PRIN PRIMAR</parteDeclaratoare><tipCaleAtac>Apel</tipCaleAtac></DosarCaleAtac></caiAtac>
<numar>1234/285/2024</numar><numarVechi /><data>2024-01-15T00:00:00</data><institutie>TribunalulSUCEAVA</institutie>
<departament>Contencios</departament><categorieCaz>Contencios_administrativ_si_fiscal</categorieCaz>
<stadiuProcesual>Fond</stadiuProcesual><obiect>anulare act administrativ</obiect><dataModificare>2024-05-20T00:00:00</dataModificare>
<categorieCazNume>Contencios administrativ şi fiscal</categorieCazNume><stadiuProcesualNume>Fond</stadiuProcesualNume></Dosar>
<Dosar><parti><DosarParte><nume>IONESCU MARIA</nume><calitateParte>Reclamant</calitateParte></DosarParte>
<DosarParte><nume>COMUNA RĂDĂUŢI-PRUT</nume><calitateParte>Pârât</calitateParte></DosarParte></parti><sedinte />
<numar>55/285/2024</numar><data>2024-02-01T00:00:00</data><institutie>JudecatoriaRADAUTI</institutie><obiect>x</obiect></Dosar>
</CautareDosareResult></CautareDosareResponse></soap:Body></soap:Envelope>'''.encode("utf-8")

    def test_parse_entitati_si_anonimizare(self):
        from monitor_colector import litigii as LT
        d = LT.parse(self.RASPUNS)
        self.assertEqual(len(d), 2)
        self.assertEqual(d[0]["numar"], "1234/285/2024")
        self.assertEqual(len(d[0]["sedinte"]), 2)
        self.assertEqual(LT.entitate("MUNICIPIUL RĂDĂUŢI PRIN PRIMAR"), "Municipiul")
        self.assertEqual(LT.entitate("Primarul Municipiului Rădăuți"), "Primarul")
        self.assertEqual(LT.entitate("CONSILIUL LOCAL AL MUNICIPIULUI RĂDĂUŢI"), "Consiliul Local")
        self.assertEqual(LT.entitate("POLIŢIA LOCALĂ RĂDĂUŢI"), "Poliția Locală")
        self.assertIsNone(LT.entitate("COMUNA RĂDĂUŢI-PRUT"))
        self.assertIsNone(LT.entitate("POPESCU ION"))
        self.assertEqual(LT.nume_public("POPESCU ION"), "persoană fizică")
        self.assertEqual(LT.nume_public("DRUMURI S.R.L."), "DRUMURI S.R.L.")
        self.assertEqual(LT.instanta("TribunalulSUCEAVA"), "Tribunalul Suceava")
        self.assertEqual(LT.instanta("JudecatoriaRADAUTI"), "Judecătoria Rădăuți")
        self.assertEqual(LT.instanta("CurteadeApelSUCEAVA"), "Curtea de Apel Suceava")

    def test_autoritati_si_intervenienti(self):
        from monitor_colector import litigii as LT
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE sicap_ca (id INTEGER PRIMARY KEY, text TEXT, cui TEXT, inclus INTEGER, gasit_la TEXT)")
        db.executemany("INSERT INTO sicap_ca VALUES (?,?,?,1,'x')", [(1, "Municipiul Radauti", "4244148"),
            (2, 'GRADINITA CU PROGRAM PRELUNGIT "PRICHINDELUL" RADAUTI', "18252370"), (3, "Scoala 1 Gheorghe Popadiuc Radauti", "18252396")])
        LT.incarca_institutii(db)
        A = LT.autoritate
        self.assertEqual(A("PRIMARUL MUNICIPIULUI RĂDĂUŢI"), ("Municipiul Rădăuți", "Primarul"))
        self.assertEqual(A("SPITALUL MUNICIPAL RĂDĂUŢI")[0], "Spitalul Municipal Rădăuți")
        self.assertEqual(A("SC SERVICII COMUNALE SA", "TribunalulSUCEAVA")[0], "Servicii Comunale S.A.")
        self.assertIsNone(A("SC SERVICII COMUNALE SA", "TribunalulBRAILA"))            # alt oraș
        self.assertEqual(A("COLEGIUL NAŢIONAL EUDOXIU HURMUZACHI", "JudecatoriaRADAUTI")[0], "Colegiul Național „Eudoxiu Hurmuzachi”")
        self.assertEqual(A("GRĂDINIŢA PRICHINDELUL RĂDĂUŢI")[0], 'GRADINITA CU PROGRAM PRELUNGIT "PRICHINDELUL" RADAUTI')
        self.assertEqual(A("ŞCOALA GIMNAZIALĂ NR. 1 GHEORGHE POPADIUC RĂDĂUŢI")[0], "Scoala 1 Gheorghe Popadiuc Radauti")
        for nu in ("PARCHETUL DE PE LÂNGĂ JUDECĂTORIA RĂDĂUŢI", "POLIŢIA MUNICIPIULUI RĂDĂUŢI", "SC AVACONSULTING SRL RĂDĂUŢI",
                   "COMUNA RĂDĂUŢI-PRUT", "ASOCIAŢIA RĂDĂUŢIUL CIVIC"):
            self.assertIsNone(A(nu), nu)
        r, p_, alte = LT.parti_pe_parte({"parti": [{"nume": "PREFECTUL JUDEŢULUI SUCEAVA", "calitate": "Reclamant"},
                                                   {"nume": "PRIMARUL MUNICIPIULUI RĂDĂUŢI", "calitate": "Pârât"},
                                                   {"nume": "ASOCIAŢIA RĂDĂUŢIUL CIVIC", "calitate": "Intervenient în nume propriu"}]})
        self.assertEqual((r, p_, alte), (["PREFECTUL JUDEŢULUI SUCEAVA"], ["PRIMARUL MUNICIPIULUI RĂDĂUŢI"],
                                         ["ASOCIAŢIA RĂDĂUŢIUL CIVIC (intervenient în nume propriu)"]))
        del LT.INSTITUTII_SICAP[:]

    def test_colectare_cu_rezerva_si_export(self):
        from monitor_colector import litigii as LT
        resp = self.RASPUNS

        class Cl:
            def __init__(self):
                self.cereri, self.apeluri = 0, []

            def cautare(self, nume_parte=None, numar=None, institutie=None, d0=None, d1=None):
                self.cereri += 1
                self.apeluri.append((nume_parte, numar, institutie))
                if institutie is None and nume_parte:
                    raise ValueError("institutie is required")
                if numar:
                    return LT.parse(resp)[:1]
                return LT.parse(resp) if (institutie == "TribunalulSUCEAVA" and d0.year == 2024) else []

        tmp = tempfile.mkdtemp()
        store = Store(os.path.join(tmp, "t.db"))
        cl = Cl()
        st = LT.colecteaza(store, cl=cl, azi=date(2024, 6, 1), termeni=("RADAUTI",))
        self.assertIn("fara_instanta", st)
        self.assertEqual(st["pastrate"], 1)                        # Rădăuți-Prut nu e municipiul
        ex = LT.export(store, public=True, azi=date(2024, 6, 1))
        d = ex["dosare"][0]
        self.assertEqual((d["numar"], d["rol"], d["stare"], d["solutie"]), ("1234/285/2024", "a fost chemată în judecată", "fără termen viitor", "Admite"))
        self.assertIsNone(d["sumar"])                               # rezumatul poate numi persoane: doar intern
        nume = [p["nume"] for p in d["etape"][0]["parti"]]
        self.assertIn("persoană fizică", nume)
        self.assertNotIn("POPESCU ION", json.dumps(ex, ensure_ascii=False))
        self.assertEqual((d["reclamanti"], d["parati"]), (["persoană fizică"], ["MUNICIPIUL RĂDĂUŢI PRIN PRIMAR"]))
        self.assertEqual([(n["fel"], n["data"]) for n in ex["noutati"]], [("soluție", "2024-05-20"), ("dosar nou", "2024-01-15")])
        self.assertEqual((ex["noutati"][0]["rezultat"], ex["noutati"][0]["sumar"]), ("pierdut", None))
        self.assertEqual(ex["noutati"][0]["hotarare"], {"tip": "Hotărâre", "nr": "412/2024", "data": "2024-05-20"})
        self.assertEqual(d["etape"][0]["hotarare"]["nr"], "412/2024")
        self.assertEqual(d["etape"][0]["cai_atac"], [{"tip": "Apel", "data": "2024-05-28", "parte": "MUNICIPIUL RĂDĂUŢI PRIN PRIMAR"}])
        intern = LT.export(store, public=False, azi=date(2024, 6, 1))
        self.assertIn("POPESCU ION", json.dumps(intern, ensure_ascii=False))
        self.assertIn("Admite acţiunea", intern["noutati"][0]["sumar"])
        self.assertNotIn("_solutii", json.dumps(intern))
        ind = LT.indicatori(ex)
        self.assertEqual((ind["total"], ind["roluri"]["a fost chemată în judecată"]), (1, 1))
        # înainte de termen: dosarul e în curs
        self.assertEqual(LT.stare(LT.parse(resp)[0], date(2024, 4, 1))["stare"], "în curs")
        store.close()
        shutil.rmtree(tmp)

    def test_dosare_asociate_si_cai_de_atac(self):
        from monitor_colector import litigii as LT
        tmp = tempfile.mkdtemp()
        store = Store(os.path.join(tmp, "t.db"))
        LT.init(store.db)
        parti = [{"nume": "SPITALUL MUNICIPAL RĂDĂUŢI", "calitateParte": "Parte civilă"}, {"nume": "POP ION", "calitateParte": "Inculpat"}]
        baza = {"parti": parti, "institutie": "JudecatoriaRADAUTI", "stadiuProcesualNume": "Fond", "obiect": "lovire"}
        sed = lambda d, sol, tip: [{"data": d + "T00:00:00", "solutie": sol, "solutieSumar": sol + " ...", "dataPronuntare": d + "T00:00:00",
                                    "documentSedinta": tip, "numarDocument": "1/2026"}]
        for nr, extra in (("4586/285/2026", {"data": "2026-03-01T00:00:00", "sedinte": sed("2026-06-10", "Condamnă", "Hotarare")}),
                          ("4586/285/2026/a1", {"data": "2026-03-05T00:00:00", "obiect": "măsuri preventive",
                                                "sedinte": sed("2026-03-10", "Admite", "_IncheiereFinalaDezinvestire")}),
                          ("900/86/2026", {"data": "2026-07-01T00:00:00", "institutie": "TribunalulSUCEAVA", "stadiuProcesualNume": "Apel",
                                           "numarVechi": "4586/285/2026", "sedinte": [{"data": "2026-11-20T00:00:00", "solutie": ""}]})):
            d = dict(baza, numar=nr, **extra)
            LT._salveaza(store.db, d, date(2026, 10, 1))
        store.db.commit()
        ex = LT.export(store, public=False, azi=date(2026, 10, 1))
        self.assertEqual(len(ex["dosare"]), 1)
        d = ex["dosare"][0]
        self.assertEqual((d["numar"], d["numere"], d["faza"]), ("4586/285/2026", ["4586/285/2026", "4586/285/2026/a1", "900/86/2026"], "Apel - în curs"))
        self.assertEqual([e["asociat"] for e in d["etape"]], [None, None, "a1"])
        self.assertEqual(d["etape"][2]["hotarare"]["tip"], "Încheiere finală (dezinvestire)")
        self.assertEqual(LT.numar_baza("435/86/2021*/a2"), "435/86/2021")
        store.close()


class TestVoturi(unittest.TestCase):
    PV = """PROCES-VERBAL al ședinței ordinare din 25 septembrie 2026
Sunt prezenți 17 consilieri din totalul de 19 consilieri în funcție.
Punctul 1 al ordinii de zi: Proiectul de hotărâre privind rectificarea bugetului local al Municipiului Rădăuți pe anul 2026.
Domnul președinte supune la vot proiectul de hotărâre, care este adoptat cu 15 voturi „pentru”, 2 voturi „împotrivă” (dl. Popescu Ion, dna Ionescu Maria) și o abținere (dl. Vasilescu Petru).
Punctul 2: Proiectul de hotărâre privind aprobarea concesionării unui teren situat pe strada Putnei.
Se supune la vot. Proiectul este aprobat în unanimitate.
Punctul 3: Proiectul de hotărâre privind modificarea organigramei aparatului de specialitate.
Votul: pentru - 9, împotrivă - 8, abțineri - 0. Proiectul nu a fost adoptat, nu întrunește numărul necesar de voturi.
Punctul 4: proiect de hotărâre pentru aprobarea taxelor speciale.
Cu 16 voturi pentru și 1 consilier nu votează (dl Georgescu Dan), proiectul se aprobă.
"""

    def test_extrage(self):
        from monitor_colector import voturi as V
        pr, v = V.extrage(self.PV)
        self.assertEqual(pr, 17)
        self.assertEqual([(x["punct"], x["pentru"], x["impotriva"], x["abtineri"], x["nu_voteaza"], x["rezultat"]) for x in v],
                         [(1, 15, 2, 1, 0, "adoptat"), (2, 17, 0, 0, 0, "adoptat"), (3, 9, 8, 0, 0, "respins"), (4, 16, 0, 0, 1, "adoptat")])
        self.assertTrue(v[1]["unanimitate"])
        self.assertEqual(v[0]["nume_impotriva"], ["Popescu Ion", "Ionescu Maria"])
        self.assertEqual(v[0]["nume_abtineri"], ["Vasilescu Petru"])
        h = V.leaga_hcl(v, [(2026, 161, "privind rectificarea bugetului local al Municipiului Rădăuți pe anul 2026"),
                            (2026, 162, "privind aprobarea concesionării unui teren situat pe strada Putnei")])
        self.assertEqual((h[0]["hcl"]["nr"], h[1]["hcl"]["nr"]), (161, 162))
        self.assertNotIn("hcl", h[2])


class TestGeocod(unittest.TestCase):
    def test_numar_si_geocodare(self):
        from monitor_colector import geocod as G, urbanism
        self.assertEqual(G.numar("jud. SUCEAVA, mun. RĂDĂUŢI, str. STEFAN CEL MARE, nr. 130 B, cp. 725400"), "130B")
        self.assertIsNone(G.numar("RĂDĂUŢI, MIHAI VITEAZU, Nr.FN, Cod"))
        self.assertFalse(G.in_radauti("jud. SUCEAVA, com. FRĂTĂUŢII NOI, str. PRINCIPALA"))

        class Cl:
            cereri = 0

            def cauta(self, strada, nr=None):
                self.cereri += 1
                if strada == "Putnei" and nr == "10":
                    return (47.85, 25.91)
                return (47.84, 25.92) if nr is None and strada == "Horea" else None

        tmp = tempfile.mkdtemp()
        store = Store(os.path.join(tmp, "t.db"))
        urbanism.init(store.db) if hasattr(urbanism, "init") else None
        for i, (st, adr) in enumerate((("Putnei", "mun. RĂDĂUŢI, str. PUTNEI, nr. 10"), ("Horea", "mun. RĂDĂUŢI, str. HOREA, nr. 5"),
                                       ("Bogdan Voda", "com. FRĂTĂUŢII NOI, str. BOGDAN VODA"))):
            store.db.execute("INSERT INTO urbanism_acte VALUES (?,?,?,?,?,?,?,?)", ("ac", f"k{i}", "2026-01-0%d" % (i + 1), str(i), None,
                             "x.pdf", "nou", json.dumps({"nr": str(i), "data": "2026-01-01", "strada": st, "adresa": adr})))
        store.db.commit()
        cl = Cl()
        st = G.geocodeaza(store, cl=cl)
        self.assertEqual((st["gasite"], st["pe_strada"]), (1, 1))
        n = cl.cereri
        G.geocodeaza(store, cl=cl)
        self.assertEqual(cl.cereri, n)                              # nimic nu se caută de două ori
        ex = urbanism.export(store)
        poz = {a["strada"]: (a.get("lat"), a.get("precizie")) for a in ex["ac"]}
        self.assertEqual(poz["Putnei"], (47.85, "adresă"))
        self.assertEqual(poz["Horea"], (47.84, "stradă"))
        self.assertEqual(poz["Bogdan Voda"], (None, None))          # în afara Rădăuțiului
        store.close()
        shutil.rmtree(tmp)


class TestBuget(unittest.TestCase):
    class Cl:
        cereri = 0

        def q(self, query, v):
            self.cereri += 1
            if "budgetEntityRanking" in query:
                return {"budgetEntityRanking": [{"entityCui": "4244113", "entityName": "COLEGIUL TEHNIC", "reportType": "EXECUTION_DETAILED"}]}
            if "entity(cui" in query:
                if v["cui"] == "4244148":
                    return {"entity": {"cui": "4244148", "organization": {"name": "MUNICIPIUL RADAUTI", "kind": "uat"},
                                       "territory": {"population": 24292}, "budget": {"reportType": "EXECUTION_AGG_PRINCIPAL"}}}
                return {"entity": {"cui": v["cui"], "organization": {"name": "COLEGIUL TEHNIC RADAUTI"}, "territory": {"population": 24292}}}
            if "searchEntities" in query:
                return {"searchEntities": {"hits": [{"title": "COMUNA RADAUTI-PRUT", "cuis": ["3503651"]},
                                                    {"title": "SCOALA X RADAUTI", "cuis": ["999"]}]}}
            if "budgetTimeseries" in query:
                if v["cui"] == "999":
                    return {"ven": [], "chel": []}
                return {"ven": [{"year": 2024, "amount": "100.0"}, {"year": 2025, "amount": "120.0"}],
                        "chel": [{"year": 2024, "amount": "90.0"}, {"year": 2025, "amount": "130.0"}]}
            if "budgetExecutionLineItems" in query:
                n = lambda fc, fn, ec, fel, s: {"node": {"expenseType": fel, "functionalCode": fc, "functionalName": fn,
                                                         "economicCode": ec, "economicName": "x", "ytdAmount": s}}
                if v["filter"]["accountCategory"]["eq"] == "EXPENSE":
                    e = [n("65.02.03", "Invatamant prescolar", "10.01.01", "functionare", "50.0"),
                         n("84.02.03.03", "Strazi", "71.01.01", "dezvoltare", "40.0")]
                    if v.get("after"):
                        e = [n("55.02.01", "Datorie publica interna locala", "30.02.01", "functionare", "3.0"),
                             n("55.02.01", "Datorie publica interna locala", "81.01.05", "functionare", "9.0")]
                    return {"budgetExecutionLineItems": {"edges": e, "pageInfo": {"hasNextPage": not v.get("after"), "endCursor": "c1"}}}
                return {"budgetExecutionLineItems": {"edges": [n("11.02.02", "Sume defalcate din TVA", "", None, "70.0"),
                                                               n("41.06.01", "Trageri din imprumuturi interne", "", None, "25.0"),
                                                               n("40.08.00", "Incasari din rambursarea imprumuturilor acordate", "", None, "1.0")],
                                                     "pageInfo": {"hasNextPage": False}}}
            return {}

    def test_colectare_si_export(self):
        from monitor_colector import buget as B
        tmp = tempfile.mkdtemp()
        store = Store(os.path.join(tmp, "t.db"))
        st = B.colecteaza(store, cl=self.Cl(), azi=date(2025, 10, 1))
        self.assertEqual((st["entitati"], st["cu_date"]), (3, 2))       # Rădăuți-Prut exclus; școala fără date
        ex = B.export(store)
        m = ex["entitati"][0]
        self.assertEqual((m["cui"], m["ani"]["2025"]["cheltuieli"], m["populatie"]), ("4244148", 130.0, 24292))
        d = ex["detalii"]["4244148"]["2025"]
        self.assertEqual(d["ch"]["Învățământ"], 50.0)
        self.assertEqual(d["ch"]["Datoria publică (dobânzi și rate)"], 12.0)
        self.assertEqual(d["vn"]["Sume defalcate din TVA"], 70.0)
        self.assertEqual(ex["datorie"]["pe_ani"]["2025"], {"trageri": 25.0, "rambursari": 9.0, "dobanzi": 3.0})
        self.assertEqual(d["surse"], {"Sume defalcate din TVA": 70.0, "Împrumuturi": 25.0,
                                      "Excedent din anii trecuți și alte operațiuni financiare": 1.0})
        self.assertEqual(d["dezv"], {"Transporturi (străzi, drumuri, transport public)": 40.0})
        self.assertEqual(d["fel"]["Investiții (dezvoltare)"], 40.0)
        self.assertEqual(d["economic"]["Cheltuieli de personal"], 50.0)
        self.assertNotIn("4244113", ex["detalii"])                       # doar municipiul are rânduri detaliate
        store.close()
        shutil.rmtree(tmp)


class TestVoturiRadauti(unittest.TestCase):
    # fragment din procesul-verbal al ședinței extraordinare din 10.10.2025 (document public, text OCR)
    PV = """Secretarul general al municipiului, face prezenţa consilierilor şi constată că din cei 19 consilieri locali în funcţie sunt prezenți la şedinţă 15 consilieri locali din care 14 consilieri prezenți în sala de şedinţe.
Absentează nemotivat la şedinţă 4 consilieri locali, respectiv: domnul Lorin Iosif, domnul Mutrescu Dan, doamna Ihnatiuc Maria şi domnul Marcu George-Dan.
Întrucât nu sunt discuţii, se supune la vot ordinea de zi. Din totalul de 15 consilieri prezenţi, 15 au participat la vot, 15 au votat pentru, 0 împotrivă, 0 abţineri, ordinea de zi fiind aprobată.
Dl Jecalo intervine şi precizează că nu participă la discuţii și la vot la proiectul de la punctul 1.
Se trece la punctul 1 de pe ordinea de zi si anume proiectul de hotărâre nr. 99579/09.10.2025 privind rectificarea bugetului de venituri şi cheltuieli al Municipiului Rădăuți pentru anul 2025.
Întrucât nu mai sunt discuţii, preşedintele de şedinţă supune la vot proiectul de hotărâre în forma inițiată, Din totalul de 15 consilieri prezenți, 13 au participat la vot (nu au participat domnul Jecalo și domnul Țarevici), 13 au votat pentru, 0 împotrivă, O abţineri, proiectul de hotărâre fiind aprobat.
Se trece la punctul 2 de pe ordinea de zi si anume proiectul de hotărâre nr. 99576/09.10.2025 privind exploatarea cantităţii de 26,86 mc volum brut masă lemnoasă, în regie proprie.
Din totalul de 15 consilieri prezenţi, 15 au participat la vot, 12 au votat pentru, 2 împotrivă, 1 *
abţineri, proiectul de hotărâre fiind aprobat.
"""

    def test_formula_radauti(self):
        from monitor_colector import voturi as V
        p = V.prezenta(self.PV)
        self.assertEqual((p["in_functie"], p["prezenti"]), (19, 15))
        self.assertEqual(p["absenti"], ["Lorin Iosif", "Mutrescu Dan", "Ihnatiuc Maria", "Marcu George-Dan"])
        self.assertEqual(p["nu_participa"], {1: ["Jecalo"]})
        pr, v = V.extrage(self.PV)
        self.assertEqual((pr, len(v)), (15, 2))                       # votul pe ordinea de zi nu se numără
        a, b = v
        self.assertEqual((a["punct"], a["participanti"], a["pentru"], a["impotriva"], a["abtineri"], a["nu_voteaza"]), (1, 13, 13, 0, 0, 2))
        self.assertEqual(a["nume_nu_voteaza"], ["Jecalo", "Țarevici"])
        self.assertTrue(a["unanimitate"] and a["consistent"])
        self.assertIn("rectificarea bugetului", a["titlu"])
        self.assertEqual((b["punct"], b["pentru"], b["impotriva"], b["abtineri"], b["rezultat"], b["unanimitate"], b["consistent"]),
                         (2, 12, 2, 1, "adoptat", False, True))

    def test_ocr_absenti_si_legare(self):
        from monitor_colector import voturi as V
        t = ("din cei 18 consilieri locali în funcţie sunt prezenţi la şedinţă 15 consilieri locali.\n"
             "Lipsesc nemotivat de la şedinţă consilierii locali Airinei Cristina, Ihnatiuc Maria şi Lorin Iosif.\n"
             "Din totalul de 15 consilieri prezenţi, î5 au participat la vot, 15 au votat pentru, O împotrivă, 0 abţineri, "
             "suplimentarea ordinii de zi fiind aprobată.\n"
             "Se trece la punctul 1l de pe ordinea de zi si anume proiectul de hotărâre nr. 9/2026 privind statul de funcţii al Spitalului.\n"
             "Din totalul de 15 consilieri prezenți, 1& au participat la vot, 15 au votat pentru, O împotrivă, O abţineri, proiectul de hotărâre fiind aprobat\n"
             "Se trece la punctul 12 de pe ordinea de zi si anume proiectul de hotărâre nr. 10/2026 privind modernizarea străzii Ștefan cel Mare.\n"
             "Din totalul de 15 consilieri prezenţi, 15 au participat la vot, 15 au votat pentru, O împotrivă, O abţineri, proiectul de hotărâre fiind aprobat\n")
        p = V.prezenta(t)
        self.assertEqual((p["in_functie"], p["prezenti"]), (18, 15))
        self.assertEqual(p["absenti"], ["Airinei Cristina", "Ihnatiuc Maria", "Lorin Iosif"])
        _, v = V.extrage(t)
        self.assertEqual([(x["punct"], x["participanti"], x["consistent"]) for x in v], [(11, 18, False), (12, 15, True)])
        V.leaga_hcl(v, [(2026, 152, "HCL nr. 152", "HOTĂRÂRE privind modernizarea străzii Ștefan cel Mare"),
                        (2026, 151, "HCL nr. 151", "")])
        self.assertEqual((v[1]["hcl"]["nr"], v[0]["hcl"]["nr"], v[0]["hcl"]["potrivire"]), (152, 151, "ordine"))
        # un amendament (fără punct) între voturi nu strică legarea în ordine
        w = [{"punct": 1, "titlu": None, "rezultat": "adoptat"}, {"punct": None, "titlu": None, "rezultat": "adoptat"},
             {"punct": 2, "titlu": None, "rezultat": "adoptat"}]
        V.leaga_hcl(w, [(2026, 10, "", ""), (2026, 11, "", "")])
        self.assertEqual([x.get("hcl", {}).get("nr") for x in w], [10, None, 11])


class TestConsilieri(unittest.TestCase):
    def test_profiluri_si_voturi_deduse(self):
        from monitor_colector import voturi as V
        vot = lambda part, pen, imp=0, abt=0, ni=(), na=(): {"participanti": part, "pentru": pen, "impotriva": imp, "abtineri": abt, "nu_voteaza": 0,
                                                            "nume_impotriva": list(ni), "nume_abtineri": list(na), "nume_nu_voteaza": [], "consistent": True}
        S = [{"data": "2024-10-01", "in_functie": 5, "prezenti": 4, "absenti": ["Mutrescu Dan"], "online": ["Ihnatiuc Maria", "Cigoli Augustin"],
              "presedinte": None, "voturi": [vot(4, 3, abt=1, na=["Cigoli Augustin"])]},
             {"data": "2024-08-01", "in_functie": 5, "prezenti": 4, "absenti": ["Lorin Iosif"], "online": [], "presedinte": "Pop Ana",
              "voturi": [vot(4, 3, imp=1, ni=["Mutrescu"]), vot(4, 4)]}]
        C = {c["nume"]: c for c in V.consilieri(S, mandate={"2024-2028": "2024-07-01"}, min_mentiuni=1)[0]}
        self.assertEqual(sorted(C), ["Cigoli Augustin", "Ihnatiuc Maria", "Lorin Iosif", "Mutrescu Dan", "Pop Ana"])
        self.assertEqual(C["Pop Ana"]["cod"], {"2024-08-01": "pPP", "2024-10-01": "pP"})
        self.assertEqual(C["Lorin Iosif"]["cod"], {"2024-08-01": "XXX", "2024-10-01": "pP"})
        self.assertEqual(C["Mutrescu Dan"]["cod"], {"2024-08-01": "pIP", "2024-10-01": "XX"})
        self.assertEqual(C["Cigoli Augustin"]["cod"]["2024-10-01"], "pA")
        self.assertEqual((C["Mutrescu Dan"]["stat"]["absent"], C["Mutrescu Dan"]["stat"]["I"], C["Pop Ana"]["mandate"]), (1, 1, ["2024-2028"]))
        # dacă nu știm toți absenții, votul „pentru” nu se deduce
        S[1]["absenti"] = []
        C = {c["nume"]: c for c in V.consilieri(S, mandate={"2024-2028": "2024-07-01"}, min_mentiuni=1)[0]}
        self.assertEqual(C["Pop Ana"]["cod"]["2024-08-01"], "???")
        self.assertEqual(V.extra_sedinta("Preşedinte de şedinţă este domnul consilier local Ciobotariu Dumitru, conform")["presedinte"], "Ciobotariu Dumitru")
        # validările și încetările de mandat din titlurile hotărârilor
        db = sqlite3.connect(":memory:")
        db.row_factory = sqlite3.Row
        db.execute("CREATE TABLE hcl (year INTEGER, number INTEGER, adoption_date TEXT, title TEXT, wp_id INTEGER, pdf_url TEXT)")
        db.execute("CREATE TABLE documents (url TEXT, wp_id INTEGER, text_path TEXT)")
        db.executemany("INSERT INTO hcl VALUES (?,?,?,?,NULL,NULL)", [
            (2024, 140, "2024-07-04", "privind organizarea comisiilor de specialitate ale Consiliului Local al Municipiului Rădăuți"),
            (2025, 60, "2025-03-27", "privind constatarea încetării de drept a mandatului de consilier local al domnului Andronachi Traian"),
            (2025, 61, "2025-03-27", "privind validarea mandatului de consilier local al domnului Hrițcan Constantin-Cristinel")])
        ev = V.evenimente_mandat(db)
        self.assertEqual([(e["nume"], e["nr"]) for e in ev["incetari"]], [("Andronachi Traian", 60)])
        self.assertEqual([(e["nume"], e["nr"]) for e in ev["validari"]], [("Hrițcan Constantin-Cristinel", 61)])
        self.assertEqual(V.legislaturi([], ev, {"2024-2028": "2024-10-01"})[-1][:2], ("2024-2028", "2024-07-04"))
        # modificarea unei hotărâri vechi despre comisii și alegerea unui viceprimar nu încep un consiliu nou
        db.executemany("INSERT INTO hcl VALUES (?,?,?,?,NULL,NULL)", [
            (2024, 139, "2024-06-25", "Hotărâre pentru modificarea H.C.L. nr. 221/28.10.2020 privind constituirea comisiilor de specialitate"),
            (2024, 149, "2024-06-27", "Hotărâre privind alegerea viceprimarului municipiului Rădăuţi.")])
        ev = V.evenimente_mandat(db)
        self.assertEqual([e["nr"] for e in ev["organizare"]], [140, 149])
        self.assertEqual([x[1] for x in V.legislaturi([], ev, {}) if x[1] >= "2024"], ["2024-07-04"])
        u = V.unifica_nume({"galan romeo": 3, "galan gheorghe romeo": 9, "carcalete petru": 40, "carcalete peru": 1, "dan marcu george": 5, "dan mutrescu": 7})
        self.assertEqual((u["galan romeo"], u["carcalete peru"], u["dan mutrescu"]), ("galan gheorghe romeo", "carcalete petru", "dan mutrescu"))


class TestCautareText(unittest.TestCase):
    def test_index(self):
        from monitor_colector import cautare_text as CT
        tmp = tempfile.mkdtemp()
        store = Store(os.path.join(tmp, "t.db"))
        db = store.db
        texte = {"a.pdf": "HOTĂRÂRE privind rectificarea bugetului local. Consiliul Local al Municipiului Rădăuți. Strada Putnei nr. 12, CNP 1850101123456.",
                 "b.pdf": "Proces-verbal. Consiliul Local. Se discută iluminatul public pe strada Putnei.",
                 "c.pdf": "Consiliul Local. Proiect privind concesionarea terenului."}
        for i, (u, t) in enumerate(texte.items()):
            tp = os.path.join(tmp, f"{i}.txt")
            open(tp, "w", encoding="utf-8").write(t)
            db.execute("INSERT INTO documents (url, wp_id, origin, text_path, text_layer) VALUES (?,?,?,?,0)", (u, 10 + i, "site", tp))
        db.execute("INSERT INTO hcl (year, number, adoption_date, title, origin, wp_id, pdf_url) VALUES (2025, 7, '2025-02-20', 'privind rectificarea bugetului', 'site', 10, 'a.pdf')")
        db.execute("INSERT INTO pv (wp_id, kind, session_type, session_date, title) VALUES (11, 'pv_sedinta', 'ordinara', '2025-03-27', 'PV ședința din 27.03.2025')")
        db.commit()
        st = CT.construieste(store, tmp, prag_comun=0.9, minim=1)
        self.assertEqual(st["documente"], 3)
        meta = json.load(open(os.path.join(tmp, "cautare", "docs.json"), encoding="utf-8"))
        self.assertEqual([d[1] for d in meta["docs"]], ["hcl", "pv", "altele"])
        self.assertEqual(meta["docs"][0][6], "#consiliu/hcl/2025/7")
        self.assertIn("consiliul", meta["comune"])               # în toate documentele: nu se indexează
        pu = json.load(open(os.path.join(tmp, "cautare", "idx", "pu.json")))
        self.assertEqual(pu["putnei"], [0, 1])                    # pozițiile 0 și 1, scrise ca diferențe
        self.assertNotIn("1850101123456", json.dumps(meta))
        self.assertFalse(os.path.exists(os.path.join(tmp, "cautare", "idx", "18.json")))   # numerele lungi nu se indexează
        self.assertEqual(len(os.listdir(os.path.join(tmp, "cautare", "txt"))), 3)
        store.close()


class TestBugetAprobat(unittest.TestCase):
    TEXT = """ An pentru care se depune bugetul                    2       0   2    6
02. Bugetul local: 0000000000 0000 - A. Integral de la buget, Sectiune Functionare (lei)            Sterge
Venituri:                                                90.000.000                0                    0      0      0      0      0
04                                                      33.000.000                 0                    0      0      0      0      0
370300                           -5.000.000   0   0   0   0            0             0 X
Cheltuieli:                      80.000.000   0   0   0   0    81.000.000    81.000.000
51                               11.000.000   0   0   0   0   11.000.000    11.000.000
5101                             11.000.000   0   0   0   0   11.000.000    11.000.000
65                               69.000.000   0   0   0   0   69.000.000    69.000.000
02. Bugetul local: 0000000000 0000 - A. Integral de la buget, Sectiune Dezvoltare (lei)            Sterge
Venituri:                                   20.000.000                         0      0      0      0      0      0
37                                          5.000.000                          0      0      0      0      0      0
40                                          3.000.000                          0      0      0      0      0      0
42                                          8.000.000                          0      0      0      0      0      0
4288               ASPNRRAAFN               2.000.000                          0      0      0      0      0      0
4549           FSE+CF21 27        1.293.900   0   0   0   0   0   0
45                                4.000.000   0   0   0   0           0             0
Cheltuieli:                      19.000.000   0   0   0   0   19.000.000   19.000.000
84                               19.000.000   0   0   0   0   19.000.000   19.000.000
02. Bugetul local: 0000000000 0000 - C. Credite interne, Sectiune Dezvoltare (lei)            Sterge
Venituri:                                      5.000.000                       0      0      0      0      0      0
41                 AOpFin                   5.000.000                          0      0      0      0      0      0
Cheltuieli:                                    5.000.000                       0      0      0      0      0      0
84                                          5.000.000                          0      0      0      0      0      0
"""

    def test_citire(self):
        from monitor_colector import buget_aprobat as BA
        b = BA.citeste(text=self.TEXT)
        self.assertEqual(b["an"], 2026)
        self.assertEqual([(s["sursa"], s["sectiune"], s["cheltuieli"]) for s in b["sectiuni"]],
                         [("A", "functionare", 80000000), ("A", "dezvoltare", 19000000), ("C", "dezvoltare", 5000000)])
        self.assertEqual(b["sectiuni"][0]["ch"], {"51": 11000000, "65": 69000000})
        self.assertEqual(b["sectiuni"][1]["vn"]["4549"], 1293900)          # numele scurt cu cifre nu încurcă suma
        f = BA.finantare_dezvoltare(b["sectiuni"])
        self.assertEqual((f["Împrumuturi"], f["PNRR"], f["Programe naționale (PNDL, Anghel Saligny etc.)"], f["Excedentul din anii trecuți"],
                          f["Bani mutați din secțiunea de funcționare"], f["Fonduri europene"]), (5000000, 2000000, 6000000, 3000000, 5000000, 4000000))


class TestPublicare(unittest.TestCase):
    def test_zona_publica_tot_fara_litigii(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
        import publica
        tmp = tempfile.mkdtemp()
        d = os.path.join(tmp, "data")
        os.makedirs(os.path.join(d, "intern-date"))
        json.dump({"calculat_la": "x", "hcl_pe_ani": {}, "litigii": {"total": 3}, "registre_urbanism": {}, "stadiu": [], "hcl_numere_lipsa": {},
                   "hcl_probleme": [{"verificare": "confirmat"}, {"verificare": "neverificat"}]}, open(os.path.join(d, "indicatori.json"), "w"))
        json.dump({"generat_la": "x", "hcl": [1], "pv": [2], "contracte": [3]}, open(os.path.join(d, "liste.json"), "w"))
        for n in ("sicap-explorer.json", "buget.json", "sicap.json"):
            open(os.path.join(d, n), "w").write("{}")
        json.dump({"ac": [{"nr": "1", "lat": 47.8, "lon": 25.9, "precizie": "adresă"}], "cu": []}, open(os.path.join(d, "urbanism.json"), "w"))
        open(os.path.join(d, "intern-date", "litigii.json"), "w").write("{}")
        open(os.path.join(d, "intern-date", "voturi.json"), "w").write("{}")
        open(os.path.join(d, "intern-date", "declaratii.json"), "w").write("{}")
        json.dump({"consilieri": [{"id": "a", "nume": "A", "avere": [{"url": "u"}], "interese": [{"url": "v"}]}]}, open(os.path.join(d, "componenta.json"), "w"))
        open(os.path.join(d, "voturi-proba.txt"), "w").write("x")
        old = publica.ROOT
        publica.ROOT = tmp
        try:
            pub, intern = publica.public_date(), publica.intern_date()
        finally:
            publica.ROOT = old
        self.assertEqual(sorted(pub), ["buget.json", "componenta.json", "indicatori.json", "liste.json", "sicap-explorer.json", "sicap.json",
                                       "urbanism.json", "voturi.json"])
        # declarațiile (analiza și linkurile) rămân doar în zona internă
        self.assertEqual(json.load(open(pub["componenta.json"])), {"consilieri": [{"id": "a", "nume": "A"}]})
        self.assertIn("declaratii.json", intern)
        self.assertIn("avere", json.load(open(intern["componenta.json"]))["consilieri"][0])
        self.assertEqual(json.load(open(pub["urbanism.json"]))["ac"][0]["lat"], 47.8)   # harta e și publică
        ind = json.load(open(pub["indicatori.json"]))
        self.assertNotIn("litigii", ind)
        self.assertNotIn("stadiu", ind)
        self.assertNotIn("hcl_numere_lipsa", ind)
        self.assertIn("registre_urbanism", ind)
        self.assertEqual(len(ind["hcl_probleme"]), 1)
        self.assertEqual(sorted(json.load(open(pub["liste.json"]))), ["contracte", "generat_la", "hcl", "pv"])
        self.assertTrue({"urbanism.json", "buget.json", "litigii.json", "rapoarte.zip"} <= set(intern))
        self.assertIn("litigii.json", publica.SCOASE_DIN_PUBLIC)
        self.assertNotIn("buget.json", publica.SCOASE_DIN_PUBLIC)
        self.assertNotIn("urbanism.json", publica.SCOASE_DIN_PUBLIC)
        shutil.rmtree(tmp)


class TestConcursuri(unittest.TestCase):
    """Titluri reale de pe site și din arhivă (noiembrie 2026)."""

    def test_clasificare(self):
        from monitor_colector import concursuri as K
        c = K.clasifica("Rezultatul probei interviu la concursul organizat în datele de 21 și 25 octombrie 2024 pentru ocuparea pe durată "
                        "nedeterminată, a unei funcţii contractuale de execuție vacante de paznic în cadrul Adăpostului")
        self.assertEqual((c["etapa"], c["procedura"], c["functii"], c["durata"], c["categorie"], c["posturi"]),
                         ("interviu", "recrutare", ["paznic"], "nedeterminată", "personal contractual", 1))
        self.assertEqual(c["date_titlu"], ["2024-10-21", "2024-10-25"])
        self.assertEqual(c["institutie"], "Adăpostul de câini")
        c = K.clasifica("Anunț 20307 din 18.12.2025 privind rezultatele finale ale concursului organizat pentru ocuparea funcțiilor "
                        "contractuale vacante pe durata nedeterminată de kinetoterapeut debutant și logoped debutant")
        self.assertEqual((c["etapa"], c["functii"], c["nr_anunt"]), ("final", ["kinetoterapeut", "logoped"], "20307"))
        c = K.clasifica("Anunt nr. 21534 din 23.12.2021 privind rezultatul final la proba interviu la concursul organizat in data de 23 decembrie 2021")
        self.assertEqual(c["etapa"], "interviu")
        self.assertEqual(K.clasifica("Anunt nr. 21536 din 23.12.2021 privind raportul final cuprinzand rezultatele finale la concursul")["etapa"], "final")
        c = K.clasifica("Rezultatul probei interviu a examenului de promovare în gradul profesional imediat următor, de inspector de "
                        "specialitate II, din cadrul Clubului Sportiv Municipal Bucovina Rădăuți")
        self.assertEqual((c["etapa"], c["procedura"], c["institutie"], c["functii"]),
                         ("interviu", "promovare", "Clubul Sportiv Municipal Bucovina", ["inspector de specialitate"]))
        self.assertEqual(K.clasifica("Anunț – Barem Varianta 2 – lucrare scrisă la concursul de recrutare")["etapa"], "barem")
        self.assertEqual(K.clasifica("Rezultatul soluționării contestației la proba scrisă din data de 21 octombrie 2024")["etapa"], "contestatie")
        self.assertEqual(K.clasifica("Rezultatul verificării eligibilității candidaților înscriși la examenul de promovare")["etapa"], "selectie")
        c = K.clasifica("Anunt nr. 14963 din 04.10.2024 privind organizarea unui concurs de proiecte de management, în vederea ocupării "
                        "funcției contractuale de conducere de manager la Casa de Cultură Rădăuți")
        self.assertEqual((c["etapa"], c["procedura"], c["institutie"], c["nivel"]), ("anunt", "management", "Casa de Cultură", "conducere"))
        c = K.clasifica("Anunț privind ocuparea prin transfer la cerere, a unei funcții publice vacante, de consilier juridic, clasa I")
        self.assertEqual((c["procedura"], c["functii"], c["categorie"]), ("transfer", ["consilier juridic"], "funcție publică"))
        c = K.clasifica("Anunt nr. 615 din 15.01.2025 privind organizarea unui concurs de recrutare pentru ocuparea functiei publice "
                        "vacante de referent clasa a III-a grad profesional superior la Compartimentul Evidenta persoanelor")
        self.assertEqual((c["etapa"], c["institutie"], c["structura"]), ("anunt", K.PRIMARIA, "Compartimentul Evidenta persoanelor"))
        self.assertEqual(K.clasifica("... pentru ocuparea a doua functii contractuale de muncitor")["posturi"], 2)

    def test_numarare_rezultate(self):
        from monitor_colector import concursuri as K
        t = ("Nr. crt. Cod candidat Punctaj Rezultat (admis/respins)\n1 R-01 85,33 ADMIS\n2 R-02 60,00 RESPINS\n3 R-03 - absent\n"
             "Candidații declarați admiși la proba scrisă vor susține interviul.")
        self.assertEqual(K.numara_rezultate(t), {"admis": 1, "respins": 1, "absent": 1})
        self.assertEqual(K.numara_rezultate("Nume Rezultat promovat/nepromovat\nPopescu Ion PROMOVAT"), {"admis": 1, "respins": 0, "absent": 0})

    def _store(self):
        from monitor_colector.store import Store
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        return Store(os.path.join(tmp, "t.db")), tmp

    def test_grupare_si_export(self):
        from monitor_colector import concursuri as K
        store, tmp = self._store()

        def post(i, src, zi, titlu, text=None, ext=".pdf"):
            store.upsert_post(src, {"id": i, "title": {"rendered": titlu}, "content": {"rendered": ""}, "date": zi + "T10:00:00",
                                    "modified": zi + "T10:00:00", "link": f"https://x/{i}"})
            url = f"https://x/{i}{ext}"
            store.add_document(url, i, "site", "Descarcă")
            if text is not None:
                p = os.path.join(tmp, f"{i}.txt")
                open(p, "w", encoding="utf-8").write(text)
                store.update_document(url, text_path=p)
        fn = "a unei funcţii contractuale de execuție vacante de paznic în cadrul Adăpostului"
        post(1, "angajari_arhiva", "2024-09-30", "Anunț nr. 14400 din 25 septembrie 2024 privind organizarea unui concurs pentru ocuparea pe durată nedeterminată, " + fn)
        post(2, "angajari_arhiva", "2024-10-15", "Rezultatul selecţiei dosarelor de înscriere la concursul organizat în datele de 21 și 25 octombrie 2024 pentru ocuparea pe durată nedeterminată, " + fn,
             "1 A.B. ADMIS\n2 C.D. ADMIS\n3 E.F. RESPINS")
        post(3, "angajari_arhiva", "2024-10-25", "Rezultatul probei interviu la concursul organizat în datele de 21 și 25 octombrie 2024 pentru ocuparea pe durată nedeterminată, " + fn)
        post(4, "angajari_arhiva", "2024-10-28", "REZULTATELE FINALE ale concursului organizat în datele de 21 și 25 octombrie 2024 pentru ocuparea pe durată nedeterminată, " + fn,
             "Rezultat final (admis/respins)\n1 A.B. 80 ADMIS\n2 C.D. 55 RESPINS")
        # aceeași postare și pe site-ul nou: nu se dublează
        post(5, "angajari", "2024-10-28", "REZULTATELE FINALE ale concursului organizat în datele de 21 și 25 octombrie 2024 pentru ocuparea pe durată nedeterminată, " + fn)
        # alt concurs, altă instituție, în aceeași perioadă
        post(6, "angajari", "2024-10-20", "Rezultatul selecției dosarelor de înscriere la examenul de promovare în gradul profesional imediat următor, de inspector de specialitate II, din cadrul Clubului Sportiv Municipal Bucovina")
        post(7, "angajari", "2024-11-03", "Rezultatele finale ale examenului de promovare în gradul profesional imediat următor, de inspector de specialitate II, din cadrul Clubului Sportiv Municipal Bucovina")
        store.upsert_hcl({"year": 2026, "number": 64, "adoption_date": "2026-04-28", "title": "privind aprobarea organigramei și a statului de funcții ale aparatului de specialitate al primarului municipiului Rădăuți",
                          "origin": "site", "wp_id": 50, "pdf_url": "https://x/hcl64.pdf", "posted": "2026-05-02"})
        store.add_document("https://x/hcl64.pdf", 50, "site", "HCL 64")
        p = os.path.join(tmp, "hcl64.txt")
        open(p, "w", encoding="utf-8").write("ANEXA 1 ... Funcții de demnitate publică: 2\nTotal funcții publice: 98\nTotal funcții contractuale 41\nTOTAL POSTURI: 141")
        store.update_document("https://x/hcl64.pdf", text_path=p)
        store.db.commit()
        ex, P, O = K.export(store, azi=date(2026, 11, 22))
        self.assertEqual(len(P), 6)
        C = {c["institutie"]: c for c in ex["concursuri"]}
        self.assertEqual(len(ex["concursuri"]), 2)
        a = C["Adăpostul de câini"]
        self.assertEqual([e["etapa"] for e in a["etape"]], ["anunt", "selectie", "interviu", "final"])
        self.assertEqual((a["candidati"], a["admisi"], a["respinsi"], a["stare"], a["durata_zile"]), (3, 1, 1, "ocupat", 28))
        self.assertEqual(a["etape"][-1]["link"], "https://x/5")   # linkul de pe site-ul nou, nu din arhivă
        b = C["Clubul Sportiv Municipal Bucovina"]
        self.assertEqual((b["procedura"], b["stare"]), ("promovare", "rezultat în document scanat"))
        self.assertEqual(ex["statistici"]["ocupate_prin_concurs"], 1)
        self.assertEqual(ex["organigrama"][0]["cifre"], {"total": 141, "demnitate": 2, "publice": 98, "contractuale": 41})
        self.assertEqual(ex["organigrama"][0]["institutii"], ["Primăria (aparatul de specialitate)"])
        self.assertIn("Adăpostul de câini", K.raport(P, ex["concursuri"], O))

    def test_colectare_arhiva(self):
        from monitor_colector import collect, concursuri as K
        store, tmp = self._store()

        class Fals:
            base = "https://arhiva.primariaradauti.ro"
            def category_ids(self, slugs):
                return {"anunturi-angajare": 3}
            def posts(self, cid, modified_after=None):
                yield {"id": 9861, "title": {"rendered": "Anunț concurs paznic"}, "date": "2024-09-30T10:00:00", "modified": "2024-09-30T10:00:00",
                       "content": {"rendered": '<a href="/wp-content/uploads/anunt.pdf">Anunț</a>'}, "link": "https://arhiva.primariaradauti.ro/anunt/"}
        st = collect.collect_archive_api(store, client=Fals())
        self.assertEqual(st["angajari_arhiva"], {"new": 1, "changed": 0, "same": 0})
        r = store.db.execute("SELECT wp_id, source FROM posts").fetchone()
        self.assertEqual((r[0], r[1]), (K.ID_ARHIVA + 9861, "angajari_arhiva"))   # nu se suprapune cu postarea 9861 de pe site
        d = store.db.execute("SELECT url, wp_id, origin FROM documents").fetchone()
        self.assertEqual(tuple(d), ("https://arhiva.primariaradauti.ro/wp-content/uploads/anunt.pdf", K.ID_ARHIVA + 9861, "arhiva"))


class TestPublicareReluata(unittest.TestCase):
    def test_reconectare_manifest_si_limita_de_timp(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
        import publica
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        for p, t in (("site/index.html", "<html></html>"), ("site/assets/app.js", "x"), ("site/assets/app.css", "y"),
                     ("site_intern/index.html", "<html></html>"), ("data/cautare/docs.json", "{}"), ("data/cautare/idx/ab.json", "{}"),
                     ("data/cautare/txt/1.txt", "unu"), ("data/cautare/txt/2.txt", "doi"), ("data/indicatori.json", "{}")):
            os.makedirs(os.path.dirname(os.path.join(tmp, p)), exist_ok=True)
            open(os.path.join(tmp, p), "w").write(t)
        urcate, conexiuni = [], []

        class FTP:
            def __init__(self):
                conexiuni.append(self)
            def cwd(self, p): pass
            def mkd(self, p): pass
            def delete(self, p): raise ftplib.error_perm("550")
            def storbinary(self, cmd, f):
                if cmd.endswith("1.txt") and len(conexiuni) == 1:
                    raise TimeoutError("timed out")   # prima conexiune cade la mijlocul urcării
                urcate.append(cmd[5:])
            def close(self): pass
            def quit(self): pass
        import ftplib
        vechi = (publica.ROOT, publica._conectare, publica.intern_protejat, publica.MANIFEST_CAUTARE, publica.MANIFEST)
        publica.ROOT = tmp
        publica.MANIFEST_CAUTARE = os.path.join(tmp, "data", "m-cautare.json")
        publica.MANIFEST = os.path.join(tmp, "data", "m-texte.json")
        publica._conectare = lambda *a: FTP()
        publica.intern_protejat = lambda: False
        os.environ.update(FTP_HOST="h", FTP_USER="u", FTP_PASSWORD="p")
        import time as _t
        dorm = _t.sleep
        _t.sleep = lambda s: None
        try:
            self.assertEqual(publica.main(), 0)
            c = [x for x in urcate if x in ("ab.json", "docs.json", "1.txt", "2.txt")]
            self.assertEqual(c, ["ab.json", "docs.json", "1.txt", "2.txt"])   # indexul înaintea listei, textele la urmă
            self.assertEqual(len(conexiuni), 2)
            self.assertEqual(sorted(json.load(open(publica.MANIFEST_CAUTARE))), ["docs.json", "idx/ab.json", "txt/1.txt", "txt/2.txt"])
            # a doua rulare: nimic nou de urcat din căutare
            urcate.clear()
            publica.main()
            self.assertFalse([x for x in urcate if x.endswith(".txt")])
            # limita de timp: cu 0 minute nu se urcă nimic din căutare, iar manifestul rămâne
            open(os.path.join(tmp, "data/cautare/txt/3.txt"), "w").write("trei")
            os.environ["PUBLICARE_MINUTE_CAUTARE"] = "0"
            urcate.clear()
            publica.main()
            self.assertNotIn("3.txt", urcate)
            self.assertNotIn("txt/3.txt", json.load(open(publica.MANIFEST_CAUTARE)))
        finally:
            _t.sleep = dorm
            os.environ.pop("PUBLICARE_MINUTE_CAUTARE", None)
            publica.ROOT, publica._conectare, publica.intern_protejat, publica.MANIFEST_CAUTARE, publica.MANIFEST = vechi


class TestCetateni(unittest.TestCase):
    def test_convocare(self):
        from monitor_colector import cetateni as C
        self.assertEqual(C.parse_convocare("Dispoziția nr. 794/13.11.2026 privind convocarea Consiliului Local al Municipiului Rădăuți în ședință extraordinară, în data de 18.11.2026 ora 09:00"),
                         {"data": "2026-11-18", "ora": "09:00", "tip": "extraordinara", "nr_dispozitie": "794"})
        c = C.parse_convocare("Dispoziția nr. 765/28.10.2026 privind convocarea Consiliului Local al Municipiului Rădăuți în ședință extraordinară, convocată de îndată, în data de 30.10.2026")
        self.assertEqual((c["data"], c["tip"], c["ora"]), ("2026-10-30", "extraordinara_de_indata", None))
        c = C.parse_convocare("Dispoziția nr. 497/17.07.2026 privind convocarea Consiliului Local al Municipiului Rădăuți în ședința ordinară din data de 23.07.2026")
        self.assertEqual((c["data"], c["tip"], c["nr_dispozitie"]), ("2026-07-23", "ordinara", "497"))
        self.assertEqual(C.parse_convocare("Dispoziția nr. 600/2026 privind numirea comisiei de recepție")["data"] if C.parse_convocare("Dispoziția nr. 600/2026 privind numirea comisiei de recepție") else None, None)

    def test_ordinea_de_zi(self):
        from monitor_colector import cetateni as C
        t = ("Art. 1. Se convoacă Consiliul Local ...\nANEXA\nPROIECTUL ORDINII DE ZI\n"
             "1. Proiect de hotărâre privind stabilirea impozitelor și taxelor locale pentru anul 2027.\n   Inițiator: Primar\n"
             "2. Proiect de hotărâre privind modificarea suprafeței de teren\nidentificată ca domeniu privat.\n Inițiator: Primar\n"
             "3. Diverse.\nPRIMAR,\n")
        o = C.ordinea_de_zi(t)
        self.assertEqual([p["nr"] for p in o], [1, 2, 3])
        self.assertEqual(o[1]["text"], "Proiect de hotărâre privind modificarea suprafeței de teren identificată ca domeniu privat.")
        self.assertEqual(C.ordinea_de_zi("fără nimic"), [])

    def test_proiect_si_termen(self):
        from monitor_colector import cetateni as C
        p = C.parse_proiect("Anunț din 20.11.2026 – Proiect de hotărâre înregistrat cu nr. 99582/20.11.2026 privind stabilirea impozitelor și taxelor locale pentru anul 2027")
        self.assertEqual((p["nr"], p["obiect"]), ("99582", "Privind stabilirea impozitelor și taxelor locale pentru anul 2027"))
        self.assertEqual(C.termen_propuneri("Propunerile se pot depune până la data de 02.12.2026, la registratură.", "2026-11-20"), ("2026-12-02", "din anunț"))
        self.assertEqual(C.termen_propuneri("", "2026-11-20"), ("2026-11-30", "10 zile de la publicare"))
        self.assertEqual(C.termen_propuneri("în termen de 15 zile de la afișare", "2026-11-20")[0], "2026-12-05")
        self.assertEqual(C.email_propuneri("Propunerile se transmit la adresa Secretariat@PrimariaRadauti.ro sau la registratură."), ("secretariat@primariaradauti.ro", "din anunț"))
        self.assertEqual(C.email_propuneri("fără adresă; postat de admin@primariaradauti.ro")[1], "adresa generală a primăriei")

    def test_export_si_rss(self):
        from monitor_colector import cetateni as C
        from monitor_colector.store import Store
        import xml.etree.ElementTree as ET
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        st = Store(os.path.join(tmp, "t.db"))

        def post(i, src, zi, titlu, text=None):
            st.upsert_post(src, {"id": i, "title": {"rendered": titlu}, "content": {"rendered": ""}, "date": zi + "T10:00:00", "modified": zi + "T10:00:00", "link": f"https://x/{i}/"})
            st.add_document(f"https://x/{i}.pdf", i, "site", "doc")
            if text:
                p = os.path.join(tmp, f"{i}.txt")
                with open(p, "w", encoding="utf-8") as f:
                    f.write(text)
                st.update_document(f"https://x/{i}.pdf", text_path=p)
        post(1, "proiecte", "2026-11-20", "Anunț din 20.11.2026 – Proiect de hotărâre înregistrat cu nr. 99582/20.11.2026 privind stabilirea impozitelor și taxelor locale pentru anul 2027")
        post(2, "dispozitii", "2026-11-21", "Dispoziția nr. 800/21.11.2026 privind convocarea Consiliului Local al Municipiului Rădăuți în ședință ordinară, în data de 27.11.2026 ora 10:00",
             "ORDINEA DE ZI\n1. Proiect de hotărâre nr. 99582/20.11.2026 privind stabilirea impozitelor și taxelor locale pentru anul 2027\nInițiator: Primar\n2. Diverse\n")
        post(3, "dispozitii", "2026-11-10", "Dispoziția nr. 780/10.11.2026 privind delegarea atribuțiilor")
        post(4, "contracte", "2026-11-15", "Contract nr. 123 & lucrări de asfaltare <strada Putnei>")
        st.db.commit()
        sed, ev = C.export(st, azi=date(2026, 11, 22))
        self.assertEqual(len(sed["urmatoare"]), 1)
        u = sed["urmatoare"][0]
        self.assertEqual((u["data"], u["ora"], u["tip"]), ("2026-11-27", "10:00", "ordinara"))
        self.assertEqual(u["ordinea_de_zi"][0]["proiect"]["nr"], "99582")
        self.assertEqual(sed["consultare"][0]["termen"], "2026-11-30")
        self.assertTrue(sed["consultare"][0]["deschis"])
        self.assertEqual([e["tip"] for e in ev], ["sedinta", "consultare", "contract"])
        x = ET.fromstring(C.rss(ev, date(2026, 11, 22)))   # XML valid, cu caracterele speciale escapate
        self.assertEqual(len(x.findall("./channel/item")), 3)
        self.assertTrue(x.find("./channel/item/link").text.startswith("https://monitor.radautiulcivic.ro/#consiliu/urmatoare"))
        ev2 = C.export(st, azi=date(2026, 11, 22))[1]
        self.assertEqual([e["id"] for e in ev], [e["id"] for e in ev2])   # GUID-uri stabile între rulări


class TestRezumate(unittest.TestCase):
    def test_ident_si_unire(self):
        from monitor_colector import video as V
        self.assertEqual(V.ident({"data": "2026-11-18", "url": "https://www.facebook.com/61559725245078/videos/1152024740560456/"}), "2026-11-18-1152024740560456")
        self.assertEqual(V.ident({"data": "2026-11-18", "url": "https://www.youtube.com/watch?v=abcDEF12345"}), "2026-11-18-abcDEF12345")
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        for k, segs in ((0, [[0.0, 4.0, "Bună ziua."]]), (1, [[2.5, 6.0, "Punctul doi."]])):
            with open(os.path.join(tmp, f"parte{k:03d}.json"), "w", encoding="utf-8") as f:
                json.dump(segs, f)
        self.assertEqual(V.uneste([os.path.join(tmp, "parte001.json"), os.path.join(tmp, "parte000.json")]),
                         [[0.0, 4.0, "Bună ziua."], [1202.5, 1206.0, "Punctul doi."]])

    def test_plan(self):
        from monitor_colector import video as V

        class I:
            def json(self, p, implicit=None):
                return [{"data": "2026-11-18", "url": "https://www.facebook.com/x/videos/111/"}, {"data": "2026-10-30", "url": "https://www.facebook.com/x/videos/222/"}]
            def lista(self, folder):
                return ["2026-10-30-222.json"]
        self.assertEqual(V.plan(I())["id"], "2026-11-18-111")
        self.assertEqual(V.plan(I(), {"data": "2026-09-01", "url": "https://www.facebook.com/x/videos/333/"})["id"], "2026-09-01-333")

    def test_de_refacut(self):
        from monitor_colector import video as V
        c = {"rezumat": {"rezumat": "x"}, "are_pv": False, "generat_la": "2026-11-20T10:00:00"}
        self.assertFalse(V.de_refacut(c, None, False))
        self.assertTrue(V.de_refacut(c, None, True))                                   # a apărut procesul-verbal
        self.assertFalse(V.de_refacut(c, {"stare": "ciorna", "la": "2026-11-21"}, True))  # cineva a umblat deja
        self.assertTrue(V.de_refacut(c, {"stare": "refa", "la": "2026-11-21T09:00:00"}, False))
        self.assertFalse(V.de_refacut(c, {"stare": "refa", "la": "2026-11-19T09:00:00"}, False))
        self.assertTrue(V.de_refacut({}, None, False))

    def test_transcriere_si_apel(self):
        from monitor_colector import rezumat as R
        segs = [[0, 5, "Bună ziua, începem ședința."], [12, 20, "Dau cuvântul domnului consilier Popescu."], [31, 40, "Mulțumesc."], [3700, 3705, "Vot: adoptat."]]
        self.assertEqual(R.transcriere_text(segs).splitlines()[0], "[0:00:00] Bună ziua, începem ședința. Dau cuvântul domnului consilier Popescu. Mulțumesc.")
        self.assertIn("[1:01:40] Vot: adoptat.", R.transcriere_text(segs))
        ctx = {"data": "2026-11-18", "convocare": {"tip": "extraordinara", "ordinea_de_zi": [{"nr": 1, "text": "Proiect de hotărâre privind taxele"}]},
               "hcl": [{"an": 2026, "nr": 180, "titlu": "privind taxele"}], "pv": None, "proiecte": []}
        trimis = {}

        class Raspuns:
            status_code = 200
            def json(self):
                return {"model": "m", "usage": {"input_tokens": 10}, "content": [{"type": "text", "text": '```json\n{"rezumat": "S-au aprobat taxele.", "puncte": []}\n```'}]}

        class Sesiune:
            def post(self, url, **kw):
                trimis.update(kw)
                return Raspuns()
        r = R.genereaza(ctx, segs, {"url": "https://fb/v", "titlu": "Ședința"}, cheie="k", sesiune=Sesiune())
        self.assertEqual(r["rezumat"], "S-au aprobat taxele.")
        msg = trimis["json"]["messages"][0]["content"]
        self.assertIn("1. Proiect de hotărâre privind taxele", msg)
        self.assertIn("HCL 180/2026", msg)
        self.assertIn("procesul-verbal nu e încă publicat", msg)
        self.assertEqual(trimis["headers"]["x-api-key"], "k")
        vechi = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            with self.assertRaises(RuntimeError):   # fără cheie nu se trimite nimic
                R.genereaza(ctx, segs, {}, cheie=None)
        finally:
            if vechi:
                os.environ["ANTHROPIC_API_KEY"] = vechi

    def test_context(self):
        from monitor_colector import rezumat as R
        from monitor_colector.store import Store
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        st = Store(os.path.join(tmp, "t.db"))
        st.upsert_post("dispozitii", {"id": 5, "title": {"rendered": "Dispoziția nr. 794/13.11.2026 privind convocarea Consiliului Local în ședință extraordinară, în data de 18.11.2026 ora 09:00"},
                                      "content": {"rendered": ""}, "date": "2026-11-13T10:00:00", "modified": "2026-11-13T10:00:00", "link": "https://x/5/"})
        st.upsert_hcl({"year": 2026, "number": 181, "date": date(2026, 11, 18), "title": "privind ceva", "origin": "site", "wp_id": 9, "posted": None, "pdf_url": None})
        st.db.commit()
        c = R.context(st.db, "2026-11-19")   # data din titlul videoclipului poate fi cu o zi alături
        self.assertEqual((c["data"], c["convocare"]["tip"], [h["nr"] for h in c["hcl"]]), ("2026-11-18", "extraordinara", [181]))


class TestDistribuie(unittest.TestCase):
    def test_elemente_si_pagina(self):
        from monitor_colector import distribuie as D
        sed = {"urmatoare": [{"data": "2026-11-26", "ora": "10:00", "tip": "ordinara",
                              "ordinea_de_zi": [{"nr": 1, "text": "Proiect de hotărâre nr. 99582/20.11.2026 privind stabilirea impozitelor"}]}],
               "recente": [], "consultare": [{"nr": "99582", "obiect": "Privind stabilirea impozitelor", "postat": "2026-11-20",
                                              "termen": "2026-11-30", "deschis": True}]}
        hcl = [{"an": 2026, "nr": 245, "titlu": "privind aprobarea bugetului", "data": "2026-10-30"}]
        el = D.elemente(sed, hcl, [{"data": "2026-11-26", "rezumat": {"rezumat": "S-au aprobat taxele."}}], date(2026, 11, 22))
        k = {e["cheie"]: e for e in el}
        self.assertEqual(set(k), {"sedinta-2026-11-26", "proiect-99582", "hcl-2026-245"})
        self.assertEqual(k["sedinta-2026-11-26"]["tip"], "rezumat")
        self.assertEqual(k["sedinta-2026-11-26"]["link"], "#consiliu/sedinte/2026-11-26")
        self.assertEqual(k["proiect-99582"]["titlu"], "Stabilirea impozitelor")
        self.assertEqual(k["hcl-2026-245"]["titlu"], "Aprobarea bugetului")
        h = D.pagina(k["hcl-2026-245"])
        self.assertIn('og:image" content="https://monitor.radautiulcivic.ro/s/img/hcl-2026-245.png"', h)
        self.assertIn("location.replace(\"https://monitor.radautiulcivic.ro/#consiliu/hcl/2026/245\")", h)

    def test_imagine(self):
        import tempfile
        from PIL import Image
        from monitor_colector import distribuie as D
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "x.png")
            D.imagine({"tip": "hcl", "eticheta": "Hotărârea nr. 1/2026", "titlu": "Un titlu foarte lung " * 12, "jos": "Adoptată"}, p)
            self.assertEqual(Image.open(p).size, (1200, 630))


class TestPoveste(unittest.TestCase):
    def test_anul(self):
        import sqlite3
        from monitor_colector import poveste
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE hcl (year, number, adoption_date)")
        db.executemany("INSERT INTO hcl VALUES (?,?,?)", [(2026, 1, "2026-01-10"), (2026, 2, "2026-02-10"), (2025, 9, "2025-12-01")])
        ind = {"sedinte_pe_tip": {"2026": {"ordinara": 10, "extraordinara": 3}}, "urbanism": {"ac": {"pe_ani": {"2026": 5}}}}
        expl = {"inst": [[1, "Primăria", "4244148", "Primăria"]], "furn": [["1", "FIRMA SRL"]],
                "da": [[7, 0, "2026-03-01", 0, 0, 1000.0, 200, "Rechizite", "", 0, 0, 1],
                       [8, 0, "2026-03-02", 0, 0, 9e9, 0, "Aberant", "", 2, 0, 1],
                       [9, 0, "2026-03-03", 0, 0, 500.0, 0, "Neîncheiat", "", 0, 0, 0]],
                "can": [[5, 0, "2026-05-01", 0, 50000.0, 0, "Asfaltare", "", "", "", 0, "", 1],
                        [6, 0, "2026-05-01", 0, 9e6, 0, "Acord-cadru", "", "", "", 0, "", 2]]}
        a = poveste.anul(db, ind, expl, [{"an": 2026, "posturi": 2}, {"an": 2025}], {"consultare": [{"postat": "2026-11-01"}]}, date(2026, 11, 22))
        self.assertEqual((a["hotarari"], a["sedinte"], a["autorizatii"], a["concursuri"], a["posturi_scoase"], a["proiecte_consultare"]), (2, 13, 5, 1, 2, 1))
        self.assertEqual((a["achizitii_lei"], a["achizitii_nr"]), (51000, 2))
        self.assertEqual(a["cel_mai_mare"]["obiect"], "Asfaltare")
        self.assertEqual(a["furnizor_principal"], {"nume": "FIRMA SRL", "lei": 51000})


class TestComponenta(unittest.TestCase):
    HTML = ('<table class="tablepress"><thead><tr class="row-1"><th>Nume</th><th>Fotografie</th><th>Partid</th><th>Decl. avere</th><th>Decl. interese</th></tr></thead><tbody>'
            '<tr class="row-2"><td class="column-1">Airinei Cristina</td><td class="column-2"><img src="https://x.ro/CS_Airinei-225x300.jpeg" alt=""></td>'
            '<td class="column-3"><img src="https://x.ro/Partidul_Social_Democrat_logo.svg_-150x150-1.png" alt=""></td>'
            '<td class="column-4"><a href="https://x.ro/DA1.pdf">Declaratie 2024/1</a><br><a href="https://x.ro/DA2.pdf">Declaratie 2024/2</a></td>'
            '<td class="column-5"><a href="https://x.ro/DI.pdf">Declaratie 2024</a></td></tr>'
            '<tr class="row-3"><td class="column-1">Hritcan Constantin-Cristinel</td><td class="column-2"></td>'
            '<td class="column-3"><img src="https://x.ro/images.jpeg" alt=""></td><td class="column-4"></td><td class="column-5"></td></tr></tbody></table>')

    def test_parse_si_legare(self):
        from monitor_colector import componenta as K
        P = K.parse(self.HTML)
        self.assertEqual([x["nume"] for x in P], ["Airinei Cristina", "Hritcan Constantin-Cristinel"])
        self.assertEqual(P[0]["partid"], "PSD")
        self.assertIsNone(P[1]["partid"])
        self.assertEqual([d["url"] for d in P[0]["avere"]], ["https://x.ro/DA1.pdf", "https://x.ro/DA2.pdf"])
        self.assertIsNone(P[1]["foto"])
        cons = [{"id": "airinei-cristina"}, {"id": "constantin-cristinel-hritean"}]
        self.assertEqual(K.leaga("Airinei Cristina", cons), "airinei-cristina")
        self.assertEqual(K.leaga("Hritcan Constantin-Cristinel", cons), "constantin-cristinel-hritean")
        self.assertIsNone(K.leaga("Popescu Ion", cons))
        self.assertEqual(K.partid_din("Sigla_noua_PNL-150x150-1.png"), "PNL")

    def test_corectii(self):
        import tempfile
        from monitor_colector import componenta as K
        P = K.parse(self.HTML)
        P[1]["sigla"] = None
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump({"partide": {"constantin-cristinel-hritcan": "AUR"}, "iesiti": {"constantin-cristinel-hritcan": {"pana_la": "2026-10-22", "text": "x"}},
                       "adaugati": [{"nume": "Anuței Eugen-Dorin", "partid": "AUR", "din": "2026-10-22"}]}, f)
        P = K.corecteaza(P, [], f.name)
        self.assertEqual(P[1]["partid"], "AUR")
        self.assertEqual(P[1]["iesit"]["pana_la"], "2026-10-22")
        self.assertEqual(P[2]["nume"], "Anuței Eugen-Dorin")
        os.unlink(f.name)


class TestTeme(unittest.TestCase):
    def test_suma(self):
        from monitor_colector.teme import suma
        for s, mii, v in (("67,095,20", 0, 67095.20), ("222 566.000", 0, 222566.0), ("1.003,067", 1, 1003067), ("50.000", 0, 50000), ("99954.396", 0, 99954.396)):
            self.assertAlmostEqual(suma(s, bool(mii)), v, places=2)

    def test_nume_obiectiv(self):
        from monitor_colector.teme import nume_obiectiv
        self.assertEqual(nume_obiectiv("Hotărâre privind aprobarea indicatorilor pentru obiectivul de investiții «Reabilitare rețea de apă pe str. Vânătorilor»"),
                         "Reabilitare rețea de apă pe str. Vânătorilor")
        self.assertEqual(nume_obiectiv("privind obiectivul de investiții ,,Reparații la Școala Gimnazială ,,Gheorghe Popadiuc” din Rădăuți”"),
                         "Reparații la Școala Gimnazială ,,Gheorghe Popadiuc” din Rădăuți")

    def test_valoare_si_taxe(self):
        from monitor_colector.teme import valoare_investitie, niveluri_taxe
        self.assertEqual(valoare_investitie("1. Valoarea totala\\nValoarea totala (cu TVA) este de: 130.273,32 lel"), (130273.32, "cu TVA"))
        n = niveluri_taxe("au fost indexate pentru anul 2026 cu 5,59%. Cota impozitului pentru clădirile rezidențiale şi clădirile 0,08% - 0,2% 0,08% anexă")
        self.assertEqual(n, {"indexare_pct": 5.59, "cladiri_rezidentiale_pf_pct": 0.08})

    def test_teme_pe_baza_de_date(self):
        from monitor_colector import teme as T
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE hcl (year, number, adoption_date, title, pdf_url)")
        db.execute("CREATE TABLE documents (url, wp_id, link_text, text_path)")
        db.execute("CREATE TABLE posts (wp_id, source, title, date, link)")
        db.executemany("INSERT INTO hcl VALUES (?,?,?,?,?)", [
            (2026, 10, "2026-03-01", "Hotărâre privind aprobarea indicatorilor tehnico-economici pentru obiectivul de investiții «Modernizare strada Putnei»", None),
            (2026, 40, "2026-09-01", "Hotărâre privind aprobarea finalizării proiectului «Modernizare strada Putnei»", None),
            (2026, 12, "2026-03-01", "Hotărâre privind aprobarea vânzării directe a imobilului situat în str. Mică nr. 23, în suprafață de 300 mp", None),
            (2026, 13, "2026-03-01", "Hotărâre privind repartizarea unei locuințe sociale vacante din str. Gării", None)])
        db.executemany("INSERT INTO posts VALUES (?,?,?,?,?)", [(1, "dispozitii", "Dispoziția nr. 807/20.11.2026 privind convocarea Consiliului Local", "2026-11-20", "x"),
                                                                (2, "dispozitii", "Dispoziție nr. 733/2026 privind aprobarea virărilor de credite", "2026-10-27", "y")])
        I = T.investitii(db)
        self.assertEqual(len(I), 1)
        self.assertEqual([p["pas"] for p in I[0]["pasi"]], ["indicatori", "finalizat"])
        self.assertEqual(I[0]["stare"], "finalizat")
        P = T.patrimoniu(db)
        self.assertEqual([(x["fel"], x.get("strada"), x.get("suprafata")) for x in P], [("vanzare", "Mică", 300.0)])
        D = T.dispozitii(db)
        self.assertEqual(D["pe_ani"]["2026"]["numar_maxim"], 807)
        self.assertEqual(D["pe_ani"]["2026"]["pe_feluri"], {"convocare": 1, "buget": 1})


class TestPaginiStatice(unittest.TestCase):
    def test_pagini_si_csv(self):
        import tempfile
        from monitor_colector import pagini_statice as P, date_deschise as DD
        with tempfile.TemporaryDirectory() as d:
            json.dump({"hcl": [{"an": 2026, "nr": 201, "data": "2026-10-30", "titlu": "Hotărâre privind ceva", "pdf": "https://x.ro/a.pdf"}], "pv": [], "proiecte": []},
                      open(os.path.join(d, "liste.json"), "w"))
            json.dump({"ac": [{"nr": "1", "data": "2026-01-01", "strada": "Putnei", "scop": "casă"}, {"nr": "2", "data": "2026-02-01", "strada": "Putnei", "scop": "gard"}], "cu": []},
                      open(os.path.join(d, "urbanism.json"), "w"))
            pagini = P.construieste(None, d, os.path.join(d, "static"))
            self.assertIn("p/hcl/2026-201.html", pagini)
            self.assertIn("p/sedinta/2026-10-30.html", pagini)
            self.assertIn("p/strada/putnei.html", pagini)
            h = open(os.path.join(d, "static", "p/hcl/2026-201.html"), encoding="utf-8").read()
            self.assertIn('<link rel="canonical" href="https://monitor.radautiulcivic.ro/p/hcl/2026-201.html">', h)
            self.assertIn('href="../../#consiliu/hcl/2026/201"', h)
            r = DD.scrie(d)
            self.assertEqual(r["hotarari.csv"], 1)
            self.assertTrue(open(os.path.join(d, "deschise", "hotarari.csv"), encoding="utf-8-sig").read().startswith("an;nr;data_adoptarii"))
        self.assertEqual(P.extras_hcl("ROMÂNIA ... adoptă prezenta hotărâre:\nArt. 1 Se aprobă X."), "Art. 1 Se aprobă X.")


class TestDeclaratii(unittest.TestCase):
    def test_firme(self):
        from monitor_colector import declaratii as D
        t = ("Subsemnata POPESCU MARIA, având funcția de consilier local. Asociat: Unitatea - denumirea - S.C. BEST STYLE CONSTRUCT S.R.L. Rădăuți. "
             "Membru: SC „NORD GAZ” SRL. Cont la Banca Transilvania S.A.")
        self.assertEqual([f["nucleu"] for f in D.firme_din_text(t)], ["best style construct", "nord gaz"])
        self.assertEqual(D._nucleu('s.c."best style construct"s.r.l.'), "best style construct")


class TestNotaSiAsfaltari(unittest.TestCase):
    def test_vorbitori(self):
        from monitor_colector import voturi as V
        t = ("DI Primar propune suplimentarea ordinii de zi.\n"
             "DI Jecalo intervine şi propune ca proiectele să fie discutate.\n"
             "Dna Blanaru intervine şi precizează că nu participă la discuţii şi nici la vot la proiectul 3.\n"
             "Dna Blanaru intervine şi întreabă dacă se poate o corelare?\n"
             "D-ul consilier Mitric Emanuel anunță că are o propunere.\n"
             "D-ul Carcalete supune la vot amendamentul.\n"
             "Dl Jecalo răspunde că da.\n")
        self.assertEqual(V.vorbitori(t), {"Jecalo": 2, "Blanaru": 1, "Mitric Emanuel": 1})

    def test_initiatori(self):
        from monitor_colector import voturi as V
        t = ("2. Proiect de hotărâre privind conferirea titlului de Cetăţean de Onoare doamnei doctor Popescu Angelica- iniţiatori, consilieri locali "
             "Airinei Cristina, Nistor Tatar şi Vasiloschi Iulian-Teodor;\n- Se solicită aviz\n"
             "3. Proiect de hotărâre privind bugetul - iniţiator primar LOGHIN Bogdan-Andrei;\n")
        r = V.initiatori(t)
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0][1], ["Airinei Cristina", "Nistor Tatar", "Vasiloschi Iulian-Teodor"])
        self.assertTrue(r[0][0].startswith("conferirea titlului"))

    def test_strazi_in_oras_si_km(self):
        from monitor_colector import teme
        L = [[[47.80, 25.90], [47.83, 25.90], [47.84, 25.90], [47.88, 25.91]]]
        self.assertEqual(teme.taie_in_oras(L), [[[47.83, 25.90], [47.84, 25.90]]])
        self.assertAlmostEqual(teme.lungime_km(teme.taie_in_oras(L)), 1.11, places=2)
        inv = [{"categorie": "strazi", "strazi": ["Str. Luncii"], "chei": ["luncii"],
                "pasi": [{"pas": "indicatori", "data": "2023-02-01"}, {"pas": "finalizat", "data": "2025-05-01"}]},
               {"categorie": "scoli", "chei": ["luncii"], "pasi": [{"pas": "indicatori", "data": "2023-02-01"}]}]
        a = teme.asfaltari(inv, {"luncii": {"km": 1.2}})
        self.assertEqual(a["2023"]["aprobat"]["km"], 1.2)
        self.assertEqual(a["2023"]["aprobat"]["lista"], [["Str. Luncii", 1.2]])
        self.assertEqual(a["2025"]["finalizat"]["obiective"], 1)
