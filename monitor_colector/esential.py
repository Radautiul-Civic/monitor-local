"""Ce scrie, concret, în hotărâre: una sau două propoziții din articolele ei, cuvânt cu cuvânt (cerut de Luca la 2.01.2027: „secțiunea 1 și 2 nu zic mare lucru”).

    python -m monitor_colector.esential aduna --parte 1/8 --minute 60 [județe]   # scrie date/<județ>/esential.json
    python -m monitor_colector.esential proba suceava                            # doar arată, fără să scrie

Se citesc hotărârile recente care pot ajunge în față (aceeași alegere ca pe pagină, site/assets/ziar.js). Nu se rezumă și nu se interpretează nimic: se iau
frazele din „Art. 1, Art. 2 ...” care spun ceva ce titlul nu spune (o sumă, o cotă, un termen, o scutire) și se arată ca citat, cu legătura la document.
Prudent: fără nume de persoane și locuințe; la scanări, numerele apar doar dacă două recunoașteri diferite dau aceleași cifre. Documentul nu se păstrează.
Se respectă robots.txt; un site care refuză e lăsat în pace. Jurnalele sunt publice: la „aduna” se scriu doar numere."""
import argparse
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

from . import national as N
from . import subiecte as S
from .subiecte import plat
from .taxe_sume import Documente

VERSIUNE = 1
AZI = date.today().isoformat()
LUNG, ZILE, CATE = 340, 60, 4

R_HOT = re.compile(r"h\s?o\s?t\s?[a-z]\s?r\s?[a-z]\s?[sz$]\s?t\s?[eaă]\b\s*:?|\badopta\s+(?:prezenta\s+|urmatoarea\s+)?hotarare[ao]?\s*:?|hotarare\s*:")
R_ART = re.compile(r"(?:^|(?<=[.;:]))\W{0,4}art(?:icolul)?[\s.,]{0,3}([1-9]\d?|[il\]|]|unic)(?!\d)(?!\s*(?:alin|lit|din\b|si\b|,\s*art))[\s.,:;)\]\-–]*", re.M)
R_ADMIN = re.compile(r"\b(?:se\s+(?:va\s+)?(?:comunic|inaint|transmit|afis|aduc|public)|va\s+fi\s+(?:comunicat|afisat|publicat|adus|inaintat|transmis)|va\s+comunica|vor\s+(?:duce|aduce|asigura)|va\s+(?:duce|aduce|asigura|urmari)|duc\w*\s+la\s+indeplinire|aduc\w*\s+la\s+(?:indeplinire|cunostin)|cu\s+(?:ducerea|aducerea)|se\s+insarcineaza|se\s+imputerniceste|raspund\w*\s+de|contenciosul|poate\s+fi\s+(?:atacat|contestat)|fac\w*\s+parte\s+integranta\s+din\s+prezenta\s*\W*$|isi\s+inceteaza|se\s+abroga|orice\s+alte\s+dispozitii|secretarul\s+general|prefect)|^\W*(?:anexe|primarul|prezenta\s+hotarare\s+(?:a\s+fost|se|va)|ducerea|aducerea|executarea|celelalte)\b")
R_STOP = re.compile(r"\b(?:presedinte\w*\s+de\s+sedinta|contrasemneaz|preşedinte|initiator|romania\b.{0,40}\bjudetul|e-?mail|www\.|tel(?:efon)?[./:]|cod\s+postal|c\.?\s?[iu]\.?\s?[fi]\b|consilieri?\s+(?:in\s+functie|prezenti)|nr\.?\s*crt|voturi\s+[„\"]?(?:pentru|impotriva)|difuzat|red\.)|@")
R_BANI = re.compile(r"\d[\d.\s]*(?:,\d+)?\s*(?:de\s+)?(?:mii\s+(?:de\s+)?|mil\w*\s+(?:de\s+)?)?(?:lei|euro|ron)\b", re.I)
R_CONCRET = [(3, R_BANI), (2, re.compile(r"\d(?:[.,]\d+)?\s?%")), (2, re.compile(r"\b(?:scuti|reducer|bonifica|gratuit)")),
             (1, re.compile(r"\b(?:incepand\s+cu|pana\s+la|pe\s+o?\s*(?:durata|perioada)|in\s+perioada|termen)\b.{0,40}\d")), (1, re.compile(r"\d\s*(?:mp|m2|ha|km|ml|locuri|posturi|ani|luni|zile)\b")),
             (1, re.compile(r"\b(?:se\s+(?:infiinteaza|desfiinteaza|interzice|instituie|majoreaza|diminueaza|organizeaza)|infiintarea)\b"))]
COADA = re.compile(r"[\s,;]*(?:\(?\s*(?:conform|potrivit|prevazut\w*\s+in|in\s+conformitate\s+cu)\s+(?:cu\s+)?(?:datelor\s+din\s+|prevederilor\s+din\s+)?anex\w*|,?\s*care\s+fac\w*\s+parte\s+integranta|parte\s+integranta\s+(?:din|la)|,?\s*anex\w*\s+(?:nr\.?\s*\d+\s*)?la\s+prezenta).*$", re.S)


def _curat(t):
    t = t.replace("ş", "ș").replace("ţ", "ț").replace("Ş", "Ș").replace("Ţ", "Ț").replace("Ã", "Ă").replace("ã", "ă").replace("\r", "").replace("\f", "\n")
    t = re.sub(r"(\w)[-\u00ad]\s*\n\s*(?=[a-zăâîșț])", r"\1", t)
    return re.sub(r"[ \t]*[|¦_]+[ \t]*(?=\n|$)", "", t)


def articole(text):
    """[(numărul, textul)]: articolele hotărârii propriu-zise, fără preambul și fără semnături."""
    t = _curat(text)[:40000]
    p = plat(t)
    start = next((m.end() for m in R_HOT.finditer(p) if R_ART.search(p, m.end(), m.end() + 90)), None)
    if start is None:
        m = re.search(r"(?m)^\W{0,4}art\W{0,3}[1il]\b\W{0,4}(?:\(1\)\s*)?(?=(?:se|aproba|incepand|pentru|stabil|instit|consiliul)\b)", p)
        if not m:
            return []
        start = m.start()
    cap, out = [m for m in R_ART.finditer(p, start)], []
    for i, m in enumerate(cap[:25]):
        sf = cap[i + 1].start() if i + 1 < len(cap) else min(len(t), m.end() + 1500)
        x = p[m.end():sf]
        st = R_STOP.search(x)
        out.append((i + 1, t[m.end():m.end() + (st.start() if st else len(x))]))
        if st and st.group(0).startswith(("presed", "contras")):
            break
    return out


def bucati(a):
    """Un articol, pe alineate; o enumerare scurtă rămâne lângă fraza care o anunță. „alin. (1)” dintr-o trimitere nu e un alineat nou."""
    a = re.sub(r"\n\s*[-–•*]+\s+", "; ", a)
    return [x for x in re.split(r"(?:^|(?<![a-z]\.)(?<=[.;:!\n ]))\W{0,4}[(\[][1-9][)\]]\s*(?=[A-ZĂÂÎȘȚ])", a) if x.strip()]


def scurteaza(s):
    """Un citat de cel mult LUNG semne; ce lipsește se vede: „…”."""
    s = re.sub(r"([„”\"“»«])([^„”\"“»«]{70,})([„”\"“»«])", lambda m: m.group(1) + re.sub(r"[\s,;:–-]+\S*$", "", m.group(2)[:60]) + "…”", s)   # numele lung al proiectului
    p = plat(s)
    m = COADA.search(p)
    if m and m.start() > 25:
        s, p = s[:m.start()].rstrip(" ,;(") + ".", p[:m.start()]
    if len(s) <= LUNG:
        return s
    b = [m.end() for m in R_BANI.finditer(s[:LUNG + 80])]
    tai = [m.start() for m in re.finditer(r"[,;]\s|\.\s+(?=[A-ZĂÂÎȘȚ])", s[:LUNG])] or [m.start() for m in re.finditer(r"\s", s[:LUNG])]
    bune = [x for x in tai if x > 60 and (not b or x >= min(b))]
    if not (bune or tai):
        return ""
    return re.sub(r"(?:[\s,(]+(?:art|alin|lit|nr|din|și|și\s+art|al|a|de|la|cu)\.?)+$", "", s[:(bune or tai)[-1]].rstrip(" ,;:.(")) + "…"


def concret(s):
    p = plat(s)
    return max([g for g, r in R_CONCRET if r.search(p)] or [0])


R_NUMAR = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?|\d{1,2}\.\d{1,2}\.(?:20)?\d\d")
R_TAIAT = re.compile(r"\b(?:prevederile|prevazute?|la|de|din|cu|si|in|nr|art|alin|lit|conform|catre|pentru|al|ale)\W*$")
R_NU = re.compile(r"^sum\w*\s+(?:prevazut|mention|aprobat)|inmatricul|\bseri[ae]\b|sasiu|\bse\s+completeaza\s+cu\s+prevederile|etichet|\bsemnez|lei\s*/\s*me\b|calitate\s+de\s+proprietar|mai\s+sus|se\s+regasesc\s+in|\b(?:este|sunt|astfel)\W*$|\bmodel\w*\s*-?\s*cadru")
R_SLAB = re.compile(r"creante\w*\s+(?:fiscale\s+)?restante|\bcurs(?:ul|ului)?\b.{0,40}(?:euro|eur|lei)|12\s+tone|\bcod(?:ul)?\s+(?:indicator\s+)?\d|capitol(?:ul|ului)?\s+(?:de\s+venituri|bugetar)|documentelor\s+justificative")
R_OM_PLATESTE = re.compile(r"/\s?(?:persoan|luna|an\b|zi|gospodar|mp|mc|m3|elev|copil)|pe\s+(?:persoana|luna|gospodarie|elev|copil)|de\s+persoana")


def _bun(s):
    p, w = plat(s), s.split()
    if len(w) < 6 or not s[0].isupper() or re.match(r"(?:din|si|sau|pentru\s+care)\b", p) or "|" in s or R_ADMIN.search(p) or R_NU.search(p) or R_STOP.search(p) or S.persoana(s):
        return False
    if R_TAIAT.search(p):
        return False
    if any(not R_NUMAR.fullmatch(x) for x in cifre(s)):   # „2.403.943.09 lei”: număr recunoscut greșit
        return False
    litere = sum(c.isalpha() for c in s)
    ciudate = sum(1 for c in w if re.search(r"[^\w.,;:()/\-–„”\"“'’%&+°*…²]", c) or re.search(r"[a-zăâîșț]\d|[a-zăâîșț][A-ZĂÂÎȘȚ]", c))
    return litere >= 0.55 * len(s.replace(" ", "")) and ciudate <= max(1, 0.05 * len(w)) and not (S.CUVINTE and S.stricate(s) > max(0.5, 0.02 * len(w)))


def nou(s, titlu):
    """Cât din citat nu era deja în titlu."""
    T = {x[:6] for x in re.findall(r"[a-z]{4,}|\d+", plat(titlu))}
    C = [x[:6] for x in re.findall(r"[a-z]{4,}|\d+", plat(s))]
    return sum(x not in T for x in C) / max(1, len(C))


def esential(text, titlu=""):
    """{"q": [citate], "c": cât de concret e cel mai bun (3: sumă, 2: cotă sau scutire, 1: termen, suprafață)} sau None."""
    L = []
    for i, (nr, a) in enumerate(articole(text)):
        for j, b in enumerate(bucati(a)):
            s = re.sub(r"\s+([,.;:])", r"\1", " ".join(b.split())).strip(" -–*•;!")
            s = scurteaza(re.sub(r"([.;:])\s+\w$", r"\1", s.replace(":;", ":")))
            if not s or not _bun(s):
                continue
            g, p = concret(s), plat(s)
            if g == 1 and not re.search(r"\bse\s+(?:aproba|stabil|infiint|interzic|institui|organiz|inchiri|concesion|vand)|durata|valabilitat", p):
                continue
            if g >= 1 and (g == 3 or nou(s, titlu) > 0.25):
                L.append((g + bool(R_OM_PLATESTE.search(p)) * (g == 3) - 1.5 * bool(R_SLAB.search(p)) - 1.5 * bool(re.search(r"fara\s+tva\W*$", p)) + 0.5 * (len(s) < 200) - 0.5 * s.endswith("…") - 0.7 * bool(re.search(r"prevazut\w*\s+la\s+(?:alin|art)", p)) - 0.7 * ("neeligibil" in p and "total" not in p), -i, -j, s, g))
    if not L:
        return None
    L.sort(reverse=True)
    ales = [x for x in L if x[0] >= L[0][0] - 0.6][:2]
    return {"q": [x[3] for x in sorted(ales, key=lambda x: (-x[1], -x[2]))], "c": L[0][4]}


def revizuieste(E, M):
    """Citatele scrise înainte, trecute prin regulile de acum; ce nu mai trece se scoate, fără să se mai deschidă documentul."""
    n = 0
    for k, e in list(E.items()):
        q = [x for x in e["q"] if _bun(x) and not R_SLAB.search(plat(x))]
        if q != e["q"]:
            n += 1
            if q:
                e["q"] = q
            else:
                M[k] = {"s": "fara", "d": AZI, "v": VERSIUNE, "n": 1}
                del E[k]
    return n


def cifre(s):
    return re.findall(r"\d[\d.,]*\d|\d", s)


def confirmat(q, altul):
    """Toate numerele citatului apar la fel și în a doua recunoaștere a paginii."""
    A = set(cifre(altul))
    return all(x in A for x in cifre(q))


class Cititorul(Documente):
    """Primele pagini ale hotărârii. Paginile scanate se recunosc de două ori, la altă mărime: numerele se cred doar dacă ies la fel."""
    def __init__(self):
        super().__init__()
        self.unu, self.doi = [], []

    def pagina(self, f, i, d):
        if i > 4:
            return ""
        t = super().pagina(f, i, d)
        self.unu.append(t)
        for r in ("300", "400"):
            q = os.path.join(d, f"q{i}-{r}")
            try:
                subprocess.run(["pdftoppm", "-r", r, "-gray", "-f", str(i), "-l", str(i), "-singlefile", "-png", f, q], check=True, capture_output=True, timeout=90)
                with open(q + ".png", "rb") as g:
                    self.doi.append((g.read(), self.rotire))
            except (subprocess.SubprocessError, OSError):
                pass
        return t

    def a_doua(self):
        """A doua citire a paginilor scanate, doar când e ceva de confirmat."""
        T = []
        with tempfile.TemporaryDirectory() as d:
            for n, (b, rot) in enumerate(self.doi):
                p = os.path.join(d, f"{n}.png")
                with open(p, "wb") as g:
                    g.write(b)
                T.append(self._ocr(p, rot))
        return " ".join(T)

    def citate(self, h):
        self.unu, self.doi = [], []
        t, cum = self.intreg(h["u"], nr=h["nr"])
        if len(t) < 300:
            return None, "fara text"
        e = esential(t, h["brut"])
        if not e:
            return None, "fara"
        strat = t
        for x in self.unu:
            strat = strat.replace(x, " ")
        doi = strat + " " + self.a_doua() if self.unu else ""
        q = [x for x in e["q"] if not self.unu or confirmat(x, doi)]
        return (dict(e, q=q), "ok") if q else (None, "neconfirmat")


def aduna(parte, minute, cerute=(), arata=False):
    from .articole import alese
    from .intern_ftp import Intern
    k, n = (int(x) for x in parte.split("/"))
    J = [j for j in S._judetele() if not cerute or j in cerute][k - 1::n]
    pana, de_la = time.time() + minute * 60, (date.today() - timedelta(days=ZILE)).isoformat()
    vechi, pauza = (date.today() - timedelta(days=120)).isoformat(), (date.today() - timedelta(days=14)).isoformat()
    E, M, F, scoase = {}, {}, [], 0
    with Intern() as I:
        S._cuvinte(I)
        for j in J:
            baza = f"accessinfo/judete/date/{j}/"
            E[j] = {x: y for x, y in (I.json(baza + "esential.json", None) or {}).items() if y.get("d", "") >= vechi}
            M[j] = I.json(baza + "esential-stare.json", None) or {}
            scoase += revizuieste(E[j], M[j])
            for u in (I.json(baza + "judet.json", None) or {}).get("uat") or []:
                if not u.get("hcl") or M[j].get("_refuz", {}).get(u["slug"], "") >= pauza:
                    continue
                r = I.json(f"{baza}loc/{u['slug']}.json", None) or {}
                H = [h for h in r.get("hcl") or [] if h[2] and de_la <= h[2] <= AZI and str(h[4]).startswith("http") and not N.numeste_persoana(h[3] or "")]
                if H:
                    F.append((j, u["slug"], u["nume"], H))
    print(len(F), "localități cu hotărâri din ultimele", ZILE, "de zile; citate scoase cu regulile de acum:", scoase, flush=True)
    L, cifre_, noi = threading.Lock(), {}, []

    def una(x):
        j, s, nume, H = x
        if time.time() > pana:
            return
        C = Cititorul()
        for h in alese(H, nume, AZI, CATE):
            id_ = f"{s}/{h['nr']}-{h['an']}"
            st = M[j].get(id_) or {}
            if time.time() > pana or (id_ in E[j] and E[j][id_].get("v") == VERSIUNE) or st.get("v") == VERSIUNE and (st["s"] != "eroare" or st.get("n", 1) >= 3 or st["d"] == AZI):
                continue
            try:
                e, stare = C.citate(h)
            except S.Refuz:
                with L:
                    M[j].setdefault("_refuz", {})[s] = AZI
                    cifre_["refuz"] = cifre_.get("refuz", 0) + 1
                return
            except Exception:   # noqa: BLE001 - un document care nu se deschide nu oprește localitatea
                e, stare = None, "eroare"
            with L:
                cifre_[stare] = cifre_.get(stare, 0) + 1
                if e:
                    E[j][id_] = dict(e, d=h["d"], v=VERSIUNE)
                    noi.append((j, id_, e))
                    M[j].pop(id_, None)
                else:
                    E[j].pop(id_, None)
                    M[j][id_] = {"s": stare, "d": AZI, "v": VERSIUNE, "n": st.get("n", 0) + 1}
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(una, sorted(F, key=lambda x: (x[1], x[0]))))
    print(dict(sorted(cifre_.items())), "| cu citate:", sum(len(x) for x in E.values()), flush=True)
    for j, id_, e in noi if arata else noi[::max(1, len(noi) // 12)]:   # de citit cu ochiul
        print(f"  {j}/{id_} [{e['c']}]", " || ".join(e["q"]))
    if not arata:
        with Intern() as I:
            for j in J:
                I.scrie(f"accessinfo/judete/date/{j}/esential.json", E[j])
                I.scrie(f"accessinfo/judete/date/{j}/esential-stare.json", M[j])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ce", choices=("proba", "aduna"))
    ap.add_argument("judete", nargs="*")
    ap.add_argument("--parte", default="1/1")
    ap.add_argument("--minute", type=float, default=60)
    a = ap.parse_args()
    sys.exit(aduna(a.parte, a.minute, [x for y in a.judete for x in y.split()], a.ce == "proba"))
