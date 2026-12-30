"""„Ce poți influența acum”: proiectele de hotărâre pentru care anunțul primăriei spune până când se primesc propuneri.

    python -m monitor_colector.propuneri proba [județ ...]   # doar arată ce ar găsi (jurnalul e public: cuvintele rare sunt ascunse)
    python -m monitor_colector.propuneri aduna               # scrie judete/propuneri.json și date/<județ>/propuneri.json
    python -m monitor_colector.propuneri aseaza              # la fel, din ce s-a citit deja, fără să deschidă vreun site

Pornește de la proiectele deja găsite pe site-urile primăriilor (fișa localității, `proiecte`) și de la cele în consultare din monitoarele orașelor. Fiecare
document recent se deschide o singură dată (Cititor din subiecte.py: robots.txt respectat, un refuz nu se ocolește), iar din el se păstrează doar termenul,
felul în care îl spune anunțul și adresa de e-mail a primăriei. Documentul și textul lui nu se păstrează.

Termenul se ia doar când scrie negru pe alb: „până la data de 11.01.2027”, „în perioada 28.12.2026 - 11.01.2027”. Un termen spus în zile („10 zile de la publicare”)
nu se socotește în locul primăriei. Regulile și temeiurile: docs/EDUCATIE.md."""
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.parse import unquote, urlparse

from . import national as N
from . import subiecte as S
from . import taxe_an
from .cetateni import _cuvinte
from .parse import norm

VERSIUNE = 1   # se mărește când se schimbă citirea termenului: documentele se citesc încă o dată
AZI = date.today().isoformat()
ZILE = 45      # cât de vechi poate fi un anunț
PAUZA = 7      # câte zile e lăsat în pace un site care refuză
CATE = 15      # documente de localitate, la o rulare
INAINTE = 75   # un termen mai îndepărtat de atât e altceva (plata taxelor, de exemplu)

R_ANUNT = re.compile(r"\banunt|consultar|dezbater|dezabater|transparen|propuneri|\b52[ _/.-]{1,3}2003|\bl52\b")
R_NORMA = re.compile(r"\btax|impozit|regulament|\bbuget|\btarif|\bpuz\b|\bpug\b|urbanistic|strategi|\bnorme\b|program\w* (?:anual|local|de actiun|de investit)|gospodarire|salubri|parcar|\bpret")
R_NU = re.compile(r"\bregistru|\braport|\breferat|proces\w*[ _-]*verbal|convoc|\banex|sedint\w* (?:ordinar|extraordinar|de indata)|expunere|\baviz\b|comunicat de presa|\brezultat|raspuns|retras|anulat|minuta")
LUNI = {x: i + 1 for i, x in enumerate(N.LUNI_T)}
LUNA = r"(?:" + "|".join(N.LUNI_T) + r")"
DATA = r"(?<!\d)(?:\d{1,2} ?[./-] ?\d{1,2} ?[./-] ?20\d\d|\d{1,2} " + LUNA + r",? (?:anul )?20\d\d)(?!\d)"
R_DATA = re.compile(DATA)
R_PANA = re.compile(r"(?:\bpana|\btermen\w*(?: (?:limita|final|maxim))?|cel tarziu|data limita)\b(?: (?:cel tarziu|cel mult|inclusiv|la|in|pe|de|data|ziua|ora|orele|h|limita|este|pentru|a|al|cel|\d{1,2}(?:[:.,]\d\d)?|luni|marti|miercuri|joi|vineri|sambata|duminica)|[ :,.=-])*$")
R_TERMEN_P = re.compile(r"\btermen\w*[ -]?(?:limita)?[^.;]{0,90}(?:depuner|transmiter|trimiter|primir|formular|propuner|sugest|opini)[^.;:]{0,150}(?::| este| -| la| pana)(?: (?:la|in|data|de|pana|este|cel|tarziu))*[ :]*$")
R_INTERVAL = re.compile(r"(?:\bperioada|\bintre|\bintervalul|\bincepand cu)(?: (?:de|datele|zilele|data|consultarii|cuprinsa|cuprins|intre))*(?: de (?:transmitere|depunere|primire)[^.;:]{0,170} este)?[ :]*" + DATA + r"(?: ?- ?| si | pana (?:la|in)(?: data)?(?: de)? | ?/ ?)$")
R_PROPUNERI = re.compile(r"\bpropuner|\bsugesti|\bopini[ie]|\brecomandar|\bobservati|\bpunct\w* de vedere")
R_ALT_TERMEN = re.compile(r"\bplat[aei]\b|plateste|\bachit|scadent|bonificati|\bdepun\w* (?:ofert|declarati|cerer|dosar)|inscrier|ofertel|dezbater\w* public\w* (?:va avea loc|se va|are loc|din data)|va avea loc|sedint\w* (?:va|din|se)|valabil|\bin vigoare|executi\w* (?:lucr|contr)|contract\w* de|prelungi|trebuie adopt|se adopt|\bconsultat|\brespinger")
R_ZILE = re.compile(r"(?:\btermen\w*|\btimp|\bintervalul?|\bin|\bperioada) (?:de |limita )*(?:cel putin |cel mult |maxim(?:um)? )?(\d{1,2}) ?(?:\([a-z ]{2,20}\) ?)?(?:de )?zile(?: lucratoare| calendaristice)?,? (?:de la|incepand|din|socotit)[a-z ]{0,30}(?:public|afis|anunt|postar|aduc)")
R_MAIL = re.compile(r"[\w.+-]+ ?@ ?[\w-]+(?: ?\. ?[\w-]+)+")
R_MAIL_BUN = re.compile(r"prim[a-z]*r|comun|oras|municip|registr|secret|contact|office|consili|transparen|urbanism|juridic|relatii|dezbater|propuneri|\bcl[._-]|\bps\d")


def zi(t):
    """„11.01.2027” sau „11 ianuarie 2027” -> 2027-01-11."""
    m = re.match(r"(\d{1,2}) ?[./-] ?(\d{1,2}) ?[./-] ?(20\d\d)", t)
    try:
        if m:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        m = re.match(r"(\d{1,2}) ([a-z]+),? (?:anul )?(20\d\d)", t)
        return date(int(m.group(3)), LUNI[m.group(2)], int(m.group(1))).isoformat()
    except (ValueError, KeyError, AttributeError):
        return None


def termen(text, postat, azi=AZI):
    """(termenul, locul din text) sau (None, None). Doar o dată scrisă în anunț, lângă propuneri. Dacă anunțul spune mai multe, cea mai apropiată:
    mai bine omul trimite prea devreme."""
    t, G = norm(text), []
    de_la = postat or (date.fromisoformat(azi) - timedelta(days=ZILE)).isoformat()
    pana = (date.fromisoformat(max(de_la, azi)) + timedelta(days=INAINTE)).isoformat()
    for m in R_DATA.finditer(t):
        d, i = zi(m.group(0)), m.start()
        if not d or not de_la <= d <= pana:
            continue
        scurt, lung = t[max(0, i - 90):i], t[max(0, i - 260):i]
        if not (R_PANA.search(scurt) or R_INTERVAL.search(lung) or R_TERMEN_P.search(lung)):
            continue
        dupa = t[m.end():m.end() + 160]
        if not R_PROPUNERI.search(lung) and not R_PROPUNERI.search(dupa):
            continue
        p = max((x.start() for x in R_PROPUNERI.finditer(lung)), default=-1)
        a = max((x.start() for x in R_ALT_TERMEN.finditer(lung)), default=-1)
        if a > p:   # „va avea loc”, „plata” stau mai aproape de dată decât „propuneri”
            continue
        G.append((d, i))
    return min(G) if G else (None, None)


def zile(text):
    """Câte zile dă anunțul de la publicare, dacă așa spune termenul; nu se face socoteala în locul primăriei."""
    t = norm(text)
    for m in R_ZILE.finditer(t):
        if R_PROPUNERI.search(t[max(0, m.start() - 260):m.end() + 160]) and 5 <= int(m.group(1)) <= 45:
            return int(m.group(1))
    return None


def email(text, u=""):
    """Adresa de e-mail a primăriei din anunț. O adresă care pare a unui om nu se preia."""
    gazda = re.sub(r"^www\.", "", urlparse(u).hostname or "").split(".")[0]
    for m in R_MAIL.finditer(text or ""):
        a = re.sub(r"\s", "", m.group(0)).lower().strip(".-_")
        nume, dom = a.split("@", 1)
        if re.fullmatch(r"[a-z0-9._+-]{3,60}@[a-z0-9-]+(\.[a-z]{2,6}){1,3}", a) and R_MAIL_BUN.search(nume) and not re.search(r"dataprotection|anspdcp|prefect|noreply", a) \
                and (re.search(r"primar|comun|oras|municip|\.gov\.ro|yahoo|gmail", dom) or gazda and gazda in dom):
            return a
    return None


R_OBIECT = re.compile(r"\bproiect\w*(?: de)?(?: hotar[ai]r\w*| act\w* normativ\w*| phcl\b| h\.?c\.?l\b)[^.;:]{0,70}?[ ,:\u201e\u201d\"]+(privind|pentru|cu privire la|referito[a-z]* la) (?=[a-z\u201e\"])")
R_CAPAT = re.compile(r"[;\u201d\"]|\.(?= |$)|\b(?:in conformitate|in temeiul|in baza|potrivit|proiect\w* de|proiectul|documentati[ae] (?:aferent\w*|poate|de fundam\w*)|propuneri|romania|avand in vedere|initiat|supus|care (?:urmeaz|are)|primari[ae]|primarul|se poate|poate fi|anunt|art\.|nr\. ?inreg|referat|raport|expuner|temeiul|consiliul local al .{3,40} intrunit|judetul \w+ (?:comuna|orasul)|hotaraste|acest\w*|cu urmatoarele|precum si (?:proiect|raport|referat))\b")
R_GOL = re.compile(r"\b(?:anunt\w*|proiect\w*|hotar[ai]r\w*|p?\.?h\.?c?\.?l?|de|la|nr|din|privind|pentru|referitor|elaborare\w*|initiere\w*|consultare|dezbatere|public\w*|transparent\w*|decizional\w*|procedur\w*|deschider\w*|act\w*|normativ\w*|anex\w*|referat\w*|raport\w*|aprobare|specialitate|document\w*|pdf|docx?|previzualizare|vizualiz\w*|descarc\w*|vezi|detalii|format|si|a|al|unui|in|semnat|redacted)\b|\d+|[^a-z]+")


def obiect(text):
    """„privind aprobarea ...”, din anunț; None dacă nu se vede limpede sau dacă numește o persoană."""
    t = " ".join(re.sub(r"(\w)[-\u00ad]\s*\n\s*(?=[a-zăâîșț])", r"\1", text or "").split())
    p = S.plat(t)
    for m in list(R_OBIECT.finditer(p))[:4]:
        c = R_CAPAT.search(p, m.end() + 12)
        o = t[m.start(1):min(c.start() if c else len(t), m.end() + 330)].strip(" .,:-–„”\"")
        if len(o) > 230:
            o = o[:230].rsplit(" ", 1)[0].rstrip(" ,-")
            o = o + "..."
        if len(re.sub(r"[\W\d_]", "", o)) < 24:
            continue
        if S.persoana(o) or S.prea_stricat(o):
            return None
        return o[0].lower() + (S.fara_majuscule(o)[1:] if o[12:].isupper() else o[1:])
    return None


def titlu(t, o=None):
    """Titlul de pe site, dacă spune despre ce e vorba; altfel obiectul citit din document; altfel numărul proiectului ori nimic (pagina scrie „Anunț de consultare
    publică”)."""
    t = re.sub(r"\.(?:pdf|docx?|odt|rtf)\b", "", t or "", flags=re.I)
    t = re.sub(r"^\s*(?:vizualizare|previzualizare|descarc[aă]|vezi)\s*(?:pdf)?[\s:-]*", "", " ".join(re.sub(r"_+", " ", t).split()), flags=re.I)
    t = N.fara_dublura(re.sub(r"^(?:20\d{6}|\d{1,2}[./]\d{1,2}[./]20\d\d)\s*[-–:]?\s*(?=[A-Za-zȘșȚțĂăÂâÎî])", "", t))
    if len(R_GOL.sub("", norm(t))) >= 8:
        return t[:260]
    m = re.search(r"\b(?:p\.?h\.?(?:c\.?l\.?)?|proiect\w*(?: de hotar\w*)?)[ -]*(?:nr\.? ?)?0*(\d{1,3})(?![\d.])", norm(t))
    return "Proiect de hotărâre " + o if o else f"Proiectul de hotărâre nr. {m.group(1)}" if m else ""


def _luna(u):
    """Prima zi a lunii în care a fost urcat fișierul („/uploads/2026/12/”), dacă adresa o spune."""
    m = re.search(r"/(20[0-2]\d)/(0[1-9]|1[0-2])/", u)
    return f"{m.group(1)}-{m.group(2)}-01" if m else None


def rang(t, u=""):
    """0 = anunț de consultare, 1 = proiect de interes general (taxe, regulament, buget), None = altceva."""
    n = re.sub(r"[_%+-]+", " ", norm(t + " " + unquote(N.nume_fisier(u) or "")))
    if R_ANUNT.search(n):
        return None if re.search(r"\bregistru|proces\w* ?verbal|comunicat de presa|\brezultat|raspuns|retras|anulat|minuta|sedint\w* (?:ordinar|extraordinar|de indata)", n) else 0
    return 1 if R_NORMA.search(n) and not R_NU.search(n) else None


def candidati(r, consultari=(), azi=AZI):
    """Documentele de deschis: [[publicat, titlu, document, pagina]], anunțurile întâi. r: fișa localității; consultari: „consultare” din sedinte.json."""
    de_la, out, vazut = (date.fromisoformat(azi) - timedelta(days=ZILE)).isoformat(), [], set()
    P = [[c.get("postat"), c.get("titlu"), c.get("pdf") or c.get("pagina"), c.get("pagina")] for c in consultari if not c.get("adoptat")] or [[p[0], p[1], p[2], None] for p in (r or {}).get("proiecte") or []]
    for d, t, u, pg in P:
        if d and d > azi:
            d = None
        k = re.sub(r"^https?://(www\.)?", "", u or "").rstrip("/")
        luna = _luna(u or "")
        nou = d >= de_la if d else bool(luna and luna >= de_la[:8] + "01")
        g = 0 if consultari and rang(t or "", u or "") is None and not R_NU.search(norm(t or "")) else rang(t or "", u or "")
        if not u or not u.startswith("http") or k in vazut or not nou or g is None or N.numeste_persoana(t or ""):
            continue
        vazut.add(k)
        out.append((g, d or luna, [d, (t or "")[:300], u, pg]))
    out.sort(key=lambda x: x[1], reverse=True)
    out.sort(key=lambda x: x[0])
    return [x[2] for x in out[:CATE]]


def citeste(C, x, arata=None):
    """Ce spune documentul: {"t": termen, "n": zile de la publicare, "e": e-mail, "o": obiectul, "s": "termen" | "zile" | "fara" | "gol"}."""
    d, _, u, _ = x
    e, vazut = {"s": "gol", "v": VERSIUNE, "d": AZI}, 0
    for txt in C.texte(u):
        if sum(c.isalpha() for c in txt) < 80:
            continue
        e["s"] = "fara" if e["s"] == "gol" else e["s"]
        e.setdefault("e", email(txt, u))
        if not e.get("o"):
            e["o"] = obiect(txt)
        t, i = termen(txt, d)
        if arata:
            arata(u, txt, t, i)
        if t:
            e.update(t=t, s="termen")
            e["e"] = e["e"] or email(txt, u)
            break
        n = zile(txt)
        if n:
            e.update(n=n, s="zile")
        vazut += 1
        if vazut >= 2:
            break
    return {k: v for k, v in e.items() if v}


def localitatea(L, stiute, pana, arata=None):
    """({document: ce s-a citit}, refuzat?)"""
    C, out, erori = S.Cititor(), {}, 0
    for x in L:
        v = stiute.get(x[2])
        if v and v.get("v") == VERSIUNE and (v["s"] != "eroare" or v.get("n", 0) >= 3 or v["d"] == AZI):
            continue
        if time.time() > pana:
            break
        try:
            out[x[2]] = citeste(C, x, arata)
            erori = 0
        except S.Refuz as ex:
            return out, str(ex)
        except Exception as ex:   # noqa: BLE001 - un document care nu se deschide nu oprește localitatea
            out[x[2]] = {"s": "eroare", "v": VERSIUNE, "d": AZI, "n": (v or {}).get("n", 0) + 1}
            print("   eroare", type(ex).__name__, urlparse(x[2]).hostname, flush=True)
            erori += 1
            if erori >= 3:
                break
    return out, None


def _judetele(cerute=()):
    with open(os.path.join(N.JUDETE, "index.json"), encoding="utf-8") as f:
        return [j["slug"] for j in json.load(f)["judete"] if j["slug"] != N.CONSILII and (not cerute or j["slug"] in cerute)]


def _un_judet(j):
    from .intern_ftp import Intern
    out = {}
    with Intern() as I:
        for u in (I.json(f"accessinfo/judete/date/{j}/judet.json", None) or {}).get("uat") or []:
            if not (u.get("proiecte") or u.get("inrolat")):
                continue
            c, H_ = [], []
            if u.get("inrolat"):
                b = "date/" if u["inrolat"] == "radauti" else f"accessinfo/uat/{u['inrolat']}/date/"
                c = (I.json(b + "sedinte.json", None) or {}).get("consultare") or []
                H_ = [[h.get("nr"), h.get("an"), (h.get("data") or "")[:10], h.get("titlu"), h.get("pagina") or h.get("pdf")] for h in (I.json(b + "liste.json", None) or {}).get("hcl") or [] if c]
            r = {} if c else I.json(f"accessinfo/judete/date/{j}/loc/{u['slug']}.json", None) or {}
            L = candidati(r, c)
            if L:
                out[(j, u["slug"])] = (u["nume"], L, [h for h in H_ or r.get("hcl") or [] if (h[2] or "") >= (date.today() - timedelta(days=ZILE + 31)).isoformat()])
    return out


def _toate(J):
    F = {}
    with ThreadPoolExecutor(3) as ex:
        for x in ex.map(_un_judet, J):
            F.update(x)
    return F


def proba(cerute):
    from .intern_ftp import Intern
    with Intern() as I:
        S._cuvinte(I)
    F, cifre = _toate(_judetele(cerute)), {}
    print(len(F), "localități,", sum(len(x[1]) for x in F.values()), "documente", flush=True)
    X, L_ = {}, threading.Lock()

    def arata(u, txt, t, i):
        n = norm(txt)
        i = i if t else next((m.start() for m in re.finditer(r"\bpropuner|\bsugesti", n)), None)
        with L_:
            X.setdefault(u, []).append((t, S.mascat(n[max(0, i - 230):i + 110]) if i is not None else S.mascat(n[:160])))

    def una(k):
        return k, localitatea(F[k][1], {}, time.time() + 2400, arata)
    with ThreadPoolExecutor(12) as ex:
        for k, (e, refuz) in ex.map(una, F):
            print("##", "/".join(k), refuz or "", flush=True)
            for d, t, u, _ in F[k][1]:
                y = e.get(u)
                if y:
                    cifre[y["s"]] = cifre.get(y["s"], 0) + 1
                    print(f"   {y['s']} | {d} | {y.get('t')} | {y.get('n')} | {y.get('e') or '-'} | {titlu(t, y.get('o'))[:230]} | {t[:60]} | {u}", flush=True)
                    for a, b in X.get(u) or []:
                        print("       ", a or "-", ":", b)
    print(dict(cifre))


OBISNUITE = frozenset("""regulamentului regulament organizare functionare organizarea functionarea stabilirea stabilire actualizarea anului anul pentru unor unui consiliului hotararea hotararii
comunei orasului municipiului judetul judetului cadrul nivelul aferent elaborarea proiectului normativ referitor consultare publica dezbatere transparenta decizionala""".split())


def votat(t, de_la, hcl, nume=""):
    """[data, documentul] hotărârii care pare să fi votat proiectul: adoptată după publicarea lui și cu un titlu asemănător. Unde știm doar luna urcării, hotărârea poate
    fi și dinainte: pagina spune „pare deja votat”, nu mai îl arată printre cele deschise și trimite omul la document."""
    fara = OBISNUITE | _cuvinte(nume)
    A, taxe, best = _cuvinte(t) - fara, taxe_an.fel(t) == "toate", None
    for h in hcl or []:
        zi_, tit = h[2], h[3] or ""
        if not zi_ or zi_ < de_la:
            continue
        B = _cuvinte(tit) - fara
        n = len(A & B)
        if (taxe and taxe_an.fel(tit, h[4]) == "toate" or n >= 2 and n / min(len(A), len(B)) >= 0.7 and n / max(len(A), len(B)) >= 0.35) and (not best or zi_ > best[0]):
            best = [zi_, h[4]]
    return best


def aranjeaza(F, X, azi=AZI):
    """Ce ajunge pe site. F: {(județ, slug): (nume, candidați, hotărâri)}; X: {document: ce s-a citit}.
    Întoarce {județ: {slug: [[termen, titlu, document, e-mail, publicat, zile, votat]]}}: anunțurile cu termen (și cele încheiate de curând, ca să se vadă că primăria le
    face) și cele care spun doar „N zile de la publicare”, cu ziua publicării știută. Același proiect, urcat de două ori, apare o dată."""
    out = {}
    for (j, s), (nume, L, H) in sorted(F.items()):
        R, vazut = [], set()
        for d, t, u, _ in L:
            e = X.get(u) or {}
            if e.get("s") not in ("termen", "zile") or e["s"] == "zile" and not d:
                continue
            tt = titlu(t, e.get("o"))
            if S.persoana(tt):
                continue
            k = (e.get("t"), R_GOL.sub("", norm(tt))[:60] or tt or u)
            if k in vazut:
                continue
            vazut.add(k)
            R.append([e.get("t"), tt, u, e.get("e"), d, e.get("n") if e["s"] == "zile" else None, votat(tt, d or _luna(u) or azi, H, nume)])
        if R:
            out.setdefault(j, {})[s] = sorted(R, key=lambda x: x[0] or x[4], reverse=True)[:12]
    return out


def tara(P, nume, azi=AZI):
    """judete/propuneri.json: ce e deschis azi (cu termen, sau cu zilele de la publicare netrecute), cel mai apropiat termen întâi."""
    R = [[x[0], j, s, nume[(j, s)], x[1], x[2], x[3], x[4], x[5]] for j, L in P.items() for s, V in L.items() for x in V
         if not x[6] and ((x[0] and x[0] >= azi) or (not x[0] and (date.fromisoformat(x[4]) + timedelta(days=x[5])).isoformat() >= azi))]
    R.sort(key=lambda x: (x[0] or "9", x[1], x[2]))
    return {"actualizat": azi, "anunturi": sum(len(V) for L in P.values() for V in L.values()), "localitati": sum(len(L) for L in P.values()), "r": R}


def aduna(cerute=(), minute=75):
    from .intern_ftp import Intern
    b, pana = "accessinfo/judete/", time.time() + minute * 60
    J = _judetele(cerute)
    with Intern() as I:
        S._cuvinte(I)
        X = I.json(b + "propuneri-citite.json", None) or {}
    F, cifre, refuzuri = _toate(J), {}, {}
    pauza = (date.today() - timedelta(days=PAUZA)).isoformat()
    if not F:
        sys.exit("nicio localitate cu proiecte: datele județelor nu s-au putut citi")
    print(len(F), "localități,", sum(len(x[1]) for x in F.values()), "documente recente,", len(X), "citite înainte", flush=True)

    def una(k):
        return localitatea(F[k][1], X, pana)
    with ThreadPoolExecutor(12) as ex:
        ordine = sorted((k for k in F if (X.get("_refuz") or {}).get("/".join(k), "") < pauza), key=lambda k: k[1])
        for k, (e, refuz) in zip(ordine, ex.map(una, ordine)):
            if refuz:
                refuzuri[k] = refuz
            for u, y in e.items():
                if y["s"] != "eroare" or (X.get(u) or {}).get("s") not in ("termen", "zile"):   # un site căzut azi nu șterge ce știam
                    X[u] = y
                cifre[y["s"]] = cifre.get(y["s"], 0) + 1
    azi_ = {x[2] for v in F.values() for x in v[1]}
    veche = (date.today() - timedelta(days=90)).isoformat()
    R = {k: d for k, d in (X.pop("_refuz", None) or {}).items() if d >= pauza}
    if len(refuzuri) <= 0.4 * len(ordine):   # când refuză mai toate deodată, refuzul e al mașinii GitHub din ziua aceea, nu al site-ului
        R.update({"/".join(k): AZI for k in refuzuri})
    X = {u: e for u, e in X.items() if u in azi_ or e["d"] >= veche}
    P = aranjeaza(F, X)
    T = tara(P, {k: v[0] for k, v in F.items()})
    with Intern() as I:
        I.scrie(b + "propuneri-citite.json", dict(X, _refuz=R))
        for j in J:
            I.scrie(f"{b}date/{j}/propuneri.json", {"actualizat": AZI, "loc": P.get(j) or {}})
        if not cerute:
            I.scrie(b + "propuneri.json", T)
    print("citite azi:", cifre, "| refuzuri:", len(refuzuri), "din", len(ordine), "localități | anunțuri cu termen sau zile:", T["anunturi"], "din", T["localitati"], "localități | deschise azi:", len(T["r"]))
    motive = list(refuzuri.values())
    print("motivele refuzurilor:", {m: motive.count(m) for m in set(motive)})
    azi_citite = {u for u, e in X.items() if e["d"] == AZI}
    for j, L in P.items():   # de citit cu ochiul: ce s-a adăugat azi
        for s, V in L.items():
            for x in V:
                if x[2] in azi_citite:
                    print("   +", x[0] or f"{x[5]} zile", f"{j}/{s}", "|", x[1] or "-", "|", x[3] or "-")
    for j, L in P.items():
        for s, V in L.items():
            for x in V:
                if x[6] and (x[0] or AZI) >= AZI:
                    h = next(h for h in F[(j, s)][2] if h[4] == x[6][1] and h[2] == x[6][0])
                    print("   votat?", x[0], f"{j}/{s}", "|", x[1], "|", x[4], "|", h[2], "[cu nume]" if S.persoana(h[3] or "") else h[3], x[6][1])
    for x in T["r"]:
        print("  ", x[0] or f"{x[8]} zile de la {x[7]}", f"{x[1]}/{x[2]}", "|", x[4] or "-", "|", x[6] or "-", "|", x[5])


if __name__ == "__main__":
    if sys.argv[1:2] == ["proba"]:
        proba([x for y in sys.argv[2:] for x in y.split()])
    elif sys.argv[1:2] in (["aduna"], ["aseaza"]):   # „aseaza”: doar scrie din nou paginile, din ce s-a citit deja; nu deschide niciun site
        aduna([x for y in sys.argv[2:] for x in y.split()], 75 if sys.argv[1] == "aduna" else 0)
