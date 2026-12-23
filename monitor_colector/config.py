"""Configurația colectorului. Valorile pot fi suprascrise prin variabile de mediu."""
import os

BASE_URL = os.environ.get("MC_BASE_URL", "https://primariaradauti.ro")
ARCHIVE_URL = os.environ.get("MC_ARCHIVE_URL", "https://arhiva.primariaradauti.ro")
DATA_DIR = os.environ.get("MC_DATA_DIR", "data")
DB_PATH = os.environ.get("MC_DB_PATH", os.path.join(DATA_DIR, "monitor.sqlite"))

USER_AGENT = os.environ.get(
    "MC_USER_AGENT",
    "MonitorLocal/0.1 (Asociatia Radautiul Civic) (+https://monitor.radautiulcivic.ro; colectare date publice)",
)
REQUEST_DELAY = float(os.environ.get("MC_DELAY", "1.0"))   # secunde între cereri
TIMEOUT = float(os.environ.get("MC_TIMEOUT", "30"))
OCR_LANG = os.environ.get("MC_OCR_LANG", "ron")
CUI_UAT = os.environ.get("MC_CUI_UAT") or "4244148"
# Alt UAT decât Rădăuți (pilotul „Colectare alte municipii”): bugetul și achizițiile se iau doar după CUI-ul
# municipiului și al instituțiilor lui din raportările bugetare, nu după numele orașului.
ALT_UAT = CUI_UAT != "4244148" or os.environ.get("ORAS", "radauti") not in ("", "radauti")   # comunele fără CUI cunoscut: după ORAS

# Sursele colectate din API-ul WordPress: tip intern -> slug-ul categoriei.
# ID-urile observate la 10.10.2026 sunt doar informative; colectorul le rezolvă după slug.
CATEGORIES = {
    "hcl": "hotarari-hcl",                         # id 17, 461 postări
    "proiecte": "proiecte-hcl",                    # id 26, 141 postări
    "pv": "pv-sedinte-cl",                         # id 27, 67 postări
    "cu": "certificate-de-urbanism",               # id 86
    "ac": "autorizatii-de-constructie-desfiintare",  # id 87
    "contracte": "contractele-achizitiilor-publice-cu-valoarea-de-peste-5000",  # id 46
    "buget": "buget-pe-surse-financiare",          # id 40
    "bilanturi": "bilanturile-contabile-trimestriale",  # id 51
    "angajari": "angajari",                        # id 6, 109 postări la 22.11.2026 (concursuri, din noiembrie 2024)
    # registrul dispozițiilor primarului (id 53, 82 postări), cu dispozițiile de convocare a consiliului
    "dispozitii": "registrul-pentru-evidenta-dispozitiilor-autoritatii-executive",
    # declarațiile de avere și de interese ale consilierilor locali (analiza lor rămâne doar în zona internă)
    "decl_avere_cl": "declaratii-de-avere-consilieri-local",
    "decl_interese_cl": "declaratii-de-interese-consilieri-locali",
}

# Surse care nu intră în indexul public de căutare și nici în paginile publice (decizie 23.11.2026: declarațiile doar intern)
SURSE_DOAR_INTERN = ("decl_avere_cl", "decl_interese_cl", "comunale")   # comunale: documentele Servicii Comunale (CNP în contracte, AGA)

# Categorii din API-ul WordPress al arhivei (site-ul vechi): sursa internă -> slug.
# ID-urile postărilor din arhivă se salvează mutate (concursuri.ID_ARHIVA + id), ca să nu se suprapună cu cele de pe site.
ARCHIVE_CATEGORIES = {
    "angajari_arhiva": "anunturi-angajare",        # id 3, 481 postări (concursuri aprox. 2017-2025)
}

# Arhiva HCL 2013-2024 de pe site-ul vechi (din registrul HCL, 10.10.2026).
# Linkul „2022” din registru trimite greșit la 2021; aici e pagina 2022 de verificat la prima rulare.
ARCHIVE_HCL_PAGES = {
    2013: "/monitorul-oficial-local/hotarari-cl/anul-2013/",
    2014: "/monitorul-oficial-local/hotarari-cl/anul-2014/",
    2015: "/monitorul-oficial-local/hotarari-cl/anul-2015/",
    2016: "/monitorul-oficial-local/hotarari-cl/anul-2016/",
    2017: "/monitorul-oficial-local/hotarari-cl/anul-2017/",
    2018: "/monitorul-oficial-local/hotarari-cl/anul-2018/",
    2019: "/monitorul-oficial-local/hotarari-cl/hotarari-adoptate-in-anul-2019/",
    2020: "/monitorul-oficial-local/hotarari-cl/hotarari-adoptate-in-anul-2020/",
    2021: "/monitorul-oficial-local/hotarari-cl/hotarari-adoptate-in-anul-2021/",
    # 2022: pagina stă sub „Proiecte de hotărâri”, cu adresa anului 2021 (de aceea linkul „Anul 2022” părea greșit)
    2022: "/consiliul-local/sedinte/proiecte-de-hotarari-de-cl/hotarari-adoptate-in-anul-2021/",
    2023: "/monitorul-oficial-local/hotarari-cl/hotarari-adoptate-in-anul-2023/",
    2024: "/monitorul-oficial-local-hotarari-cl-hotarari-adoptate-in-anul-2024/",
    2025: "/monitorul-oficial-local/hotarari-cl/",
}

# Pagini (nu categorii) cu liste de documente: rapoartele primăriei și dispozițiile mai vechi din arhivă.
# Sursa internă -> listă de pagini; „site:<slug>” = pagină de pe site-ul nou (citită prin API), restul = cale în arhivă.
PAGINI_DOCUMENTE = {
    "rapoarte": ["site:raport-anual", "site:raport-de-evaluare", "site:rapoarte-de-activitate", "site:arhiva-rapoarte-de-activitate-cl-2024",
                 "site:raport-stadiu-implementare-sna", "/primarie/rapoarte-si-studii/", "/consiliul-local/rapoartele-membrilor-consiliului-local/"],
    "dispozitii_arhiva": [f"/monitorul-oficial-local/dispozitii-ale-primarului/dispozitii-anul-{an}/" for an in range(2012, 2025)],
}

DOC_EXTENSIONS = (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".odt", ".ods", ".zip")

# Verificări manuale ale problemelor semnalate automat (an/număr -> rezultat).
# "fals": semnalarea nu e o problemă reală și nu se afișează.
# "confirmat": problema e reală și se afișează public, cu nota de mai jos.
VERIFICARI_HCL = {
    "2014/188": {"stare": "fals", "nota": "Doar numele fișierului are o greșeală de tastare (1881); documentul atașat e HCL 188/2014."},
    "2023/288": {"stare": "confirmat", "nota": "La HCL 288/2023 este atașat documentul hotărârii nr. 301/2023."},
}

# Alte liste din arhiva site-ului vechi (o singură pagină fiecare, PDF-uri grupate pe ani).
ARCHIVE_PV_PAGE = "/consiliul-local/sedinte/procese-verbale-ale-sedintelor-de-cl/"
ARCHIVE_REGISTRE = {
    "cu": "/servicii-cetateni/certificate-de-urbanism/",
    "ac": "/servicii-cetateni/autorizatii-de-construire/",
}

# SICAP: instituțiile se găsesc automat după „Rădăuți” în nume; aici se adaugă CUI-uri ale
# instituțiilor care nu au orașul în denumire (ex. o școală numită doar după patron).
SICAP_CUI_EXTRA = (
    "2563140",   # SERVICII COMUNALE S.A. (societatea municipiului; în SICAP numele nu conține „Rădăuți”)
    "713519",    # ACET S.A. Suceava (operatorul regional de apă și canalizare, care furnizează apa în Rădăuți)
)
# Termeni de căutare suplimentari în lista autorităților SICAP: pentru CUI-urile de mai sus și pentru
# instituții din oraș care s-ar putea să nu aibă „Rădăuți” în nume (nume unice, ca să nu aducă jumătate de țară).
# Cele găsite, dar neincluse, apar pe pagina internă; de acolo li se adaugă CUI-ul în SICAP_CUI_EXTRA.
SICAP_TERMENI_EXTRA = ("ACET", "SERVICII COMUNALE", "HURMUZACHI", "MOTRESCU", "FLONDOR", "IONET", "POLITIA LOCALA RADAUTI",
                       "POLITIEI LOCALE RADAUTI", "CASA MUNICIPALA DE CULTURA", "MUZEUL DE ETNOGRAFIE RADAUTI",
                       "ZOOLOGIC RADAUTI", "GALERIILE DE ARTA RADAUTI")

if ALT_UAT:   # orașele cu server lent sau sensibil: pauza și răbdarea din surse/uat/sectiuni.json țin și la descărcarea documentelor
    try:
        import json as _json
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "surse", "uat", "sectiuni.json"), encoding="utf-8") as _f:
            _c = _json.load(_f).get(os.environ.get("ORAS", ""), {})
        REQUEST_DELAY = max(REQUEST_DELAY, float(_c.get("pauza", 0)))
        TIMEOUT = max(TIMEOUT, float(_c.get("rabdare", 0)))
    except (OSError, ValueError, AttributeError):
        pass
    SICAP_CUI_EXTRA = tuple(x for x in os.environ.get("MC_SICAP_CUI", "").split(",") if x.strip())
    SICAP_TERMENI_EXTRA = ()

# Soldul datoriei publice a municipiului (cât mai are de rambursat), din documentele publice ale primăriei:
# anexa „Situația datoriei publice locale” / „Gradul de îndatorare” de la aprobarea bugetului, registrul
# datoriei publice etc. Execuția bugetară arată doar banii trași, ratele și dobânzile, nu soldul.
# Format: "AAAA-LL-ZZ": {"lei": suma, "sursa": "link sau HCL nr/an"}
DATORIE_SOLD = {
}

# Mandatele consiliului local (începutul aproximativ, după alegeri). Dacă procesele-verbale conțin ședința de
# constituire, data ei o înlocuiește automat. Se folosesc la profilurile consilierilor.
CONSILIU_MANDATE = {
    "2012-2016": "2012-06-25",
    "2016-2020": "2016-06-27",
    "2020-2024": "2020-10-26",
    "2024-2028": "2024-07-01",
}
# Datele alegerilor locale: o ședință „de constituire” găsită într-un PV mută începutul mandatului doar dacă
# e în cel mult 200 de zile după alegeri (altfel e o mențiune întâmplătoare, ex. constituirea comisiilor).
ALEGERI_LOCALE = ("2012-06-10", "2016-06-05", "2020-09-27", "2024-06-09")
# Începutul fiecărei legislaturi, verificat de echipă (ex. ("2016-06-23", "2020-10-23", "2023-03-13", ...)), inclusiv
# consiliile alese la alegeri parțiale după o dizolvare. Dacă lista e goală, se deduce din PV-uri și hotărâri.
CONSILIU_LEGISLATURI = ()
