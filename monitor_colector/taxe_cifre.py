"""Cifrele dintr-o hotărâre anuală de taxe locale, citite cu reguli, fără model de limbaj. Se întoarce doar ce se poate verifica în text:

  c    cota impozitului pe locuințele persoanelor fizice, în % (Codul fiscal, art. 457: între 0,08% și 0,2%)
  v    valoarea impozabilă a unei clădiri din beton sau cărămidă, cu toate instalațiile, lei/mp (art. 457 alin. (2)); perechea fără instalații e mereu 60% din ea
  m    factorul față de tabelul legii la autoturisme (art. 470): 1 = exact nivelurile din lege; doar dacă cel puțin trei rânduri din tabel se potrivesc
  s    pentru 2027: "da" / "nu", cei 7,3% adăugați la casă, teren și mașină (OUG 52/2026, art. II alin. (2))
  ad   o cotă adițională (art. 489) la case ("c"), la mașini ("m") sau la amândouă: documentul o pune peste nivelurile din tabele, deci suma nu se poate socoti
  b    reducerea pentru plata întregului an până la 31 martie, persoane fizice, în %
  g    taxa de salubrizare pe persoană și lună, în lei (un singur nivel în document)

Tabelele legii au proporții fixe, iar consiliile înmulțesc tot tabelul cu același procent. De aceea o valoare citită greșit din scanare nu trece: nu se
potrivește cu celelalte din rândul ei. Unde documentul dă mai multe valori pentru același lucru și nu e limpede care e a anului, cifra lipsește."""
import re
import unicodedata
from collections import Counter, defaultdict

# nivelurile din lege de la 1.01.2026 (Legea nr. 239/2025), pe norme de poluare: E0-E3, E4, E5, E6, hibride peste 50 g CO2/km; lei pentru fiecare 200 cmc
AUTO = {"m1": (19.5, 18.8, 17.6, 16.5, 16.2), "m2": (22.1, 21.3, 19.9, 18.7, 18.4), "a1": (29.7, 28.5, 26.7, 25.1, 24.6),
        "a2": (92.2, 88.6, 82.8, 77.8, 76.3), "a3": (182.9, 172.8, 154.1, 151.2, 149.8), "a4": (319.0, 297.3, 294.4, 290.0, 275.5)}
AUTO_VECHI = (8, 18, 72, 144, 290)   # până în 2025: pe capacitate, aceleași pentru orice normă; indexate de fiecare consiliu
CLADIRE_2026 = 2677
# coeficientul zonei A, după rangul localității (art. 457 alin. (6)); rangurile: Legea nr. 351/2001
COEF_A = {0: 2.60, 1: 2.50, 2: 2.40, 3: 2.30, 4: 1.10, 5: 1.05}

NUM = re.compile(r"(?<![\d.,/])(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,3} \d{3}(?:,\d{1,2})?(?![\d.])|\d+(?:[.,]\d{1,2})?)(?![\d]|[.,/]\d)")


def plat(t):
    out = []
    for c in t:
        d = unicodedata.normalize("NFD", c)[0].lower()
        out.append(d if len(d) == 1 else c)
    return "".join(out)


def val(s):
    s = s.replace(" ", "")
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", s):
        s = s.replace(".", "")
    return float(s.replace(",", "."))


def numere(t):
    return [(m.start(), val(m.group(1))) for m in NUM.finditer(t)]


def _citat(t, a, b):
    """Textul dintre două locuri, scurtat la început: valoarea e la sfârșit."""
    s = " ".join(t[max(0, a):b].split())
    return s if len(s) <= 200 else "... " + s[-196:].split(" ", 1)[-1]


# ---- autoturisme
def _rand(N, i, B, pas, tol):
    """Câte valori din rândul B (înmulțit cu un factor) urmează după numărul i, în ordine; (câte, factor, sfârșit)."""
    best = (0, 0, 0)
    for s in (0, 1):
        k = N[i][1] / B[s]
        if not 0.95 < k < 3.2:
            continue
        j, ok, q = i + 1, 1, N[i][0]
        for b in B[s + 1:]:
            for jj in range(j, min(j + 3, len(N))):
                if N[jj][0] - q < pas and abs(N[jj][1] / b / k - 1) < tol:
                    ok, j, q = ok + 1, jj + 1, N[jj][0]
                    break
        best = max(best, (ok, k, q))
    return best


def auto(t):
    """[(câte rânduri din tabelul legii se potrivesc, factorul, unde)], cele mai sigure întâi."""
    N, K = numere(t), defaultdict(list)
    for r, B in AUTO.items():
        for i in range(len(N)):
            ok, k, q = _rand(N, i, B, 160, 0.012 if B[0] < 25 else 0.008)
            if ok >= 4:
                K[r].append((k, N[i][0]))
    toate = [(k, r, p) for r, L in K.items() for k, p in L]
    out = []
    for k, r, p in toate:
        R = {r2 for k2, r2, _ in toate if abs(k2 / k - 1) < 0.006}
        out.append((len(R), round(k, 3), p))
    bune = []
    for n, k, p in sorted(out, key=lambda x: (-x[0], abs(x[1] - 1))):
        if n >= 3 and all(abs(k / q - 1) > 0.01 for _, q, _ in bune):
            bune.append((n, k, p))
    return bune


def auto_vechi(t):
    """[(factor, unde)]: coloana 8 - 18 - 72 - 144 - 290, cu motocicletele sau fără, înmulțită cu același factor."""
    N, out = numere(t), []
    for i in range(len(N)):
        k = N[i][1] / 18
        if not 0.98 < k < 2.6:
            continue
        j, ok, q = i + 1, 1, N[i][0]
        for b in AUTO_VECHI[2:]:
            for jj in range(j, min(j + 9, len(N))):
                if N[jj][0] - q < 420 and abs(N[jj][1] / b / k - 1) < 0.02:
                    ok, j, q, k = ok + 1, jj + 1, N[jj][0], N[jj][1] / b
                    break
        if ok == 4 and any(abs(x / 8 / k - 1) < 0.06 for p, x in N[max(0, i - 14):i]):
            if all(abs(k / a - 1) > 0.01 for a, _ in out):
                out.append((round(k, 3), N[i][0]))
    return out


# ---- clădiri
def cladire(t):
    """[(lei/mp, unde)]: perechea „cu instalații, fără instalații” din rândul clădirilor cu cadre din beton (nu al anexelor)."""
    p, out = plat(t), []
    for m in re.finditer(r"cadre (?:din|de) beton", p):
        if "anex" in p[max(0, m.start() - 28):m.start()]:
            continue
        seg = t[m.start():m.start() + 430]
        u = re.search(r"anex|pereti exteriori din lemn", p[m.start():m.start() + 430])
        N = numere(seg[:u.start()] if u and u.start() > 60 else seg)
        for i in range(len(N) - 1):
            for j in range(i + 1, min(i + 4, len(N))):
                if 900 < N[i][1] < 6000 and abs(N[j][1] / N[i][1] - 0.6) < 0.0035:
                    x = CLADIRE_2026 if abs(N[i][1] / CLADIRE_2026 - 1) < 0.005 else N[i][1]   # 2.667 în loc de 2.677: o cifră greșită, nu alt nivel
                    if all(abs(x - a) > 1.5 for a, _ in out):
                        out.append((x, m.start()))
                    break
    return out


_P = r"(?<![\d.,])([0Oo][.,]\s?\d{1,3})\s?(?:%|la suta)"
R_INTERVAL = re.compile(r"[0o]\s?[.,]\s?0?\s?8\d?\s?[%0-9]?\s*(?:-|\u2013|\u2014|\bsi\b|\bla\b|\bpana la\b|--)\s*[0o]\s?[.,]\s?2\d?\s?[%4]?4?")
R_ANCORA = re.compile(r"\bart\.? ?4 ?57\b|\bcladiril\w*[ ,]*rezident\w*|\bcladiri(?: cu destinatie)? rezident\w*")
R_STOP = re.compile(r"\b4 ?58\b|nerezident|ne-rezident|\b4 ?60\b|juridic|proprietatea\s+sau|destinatie mixta|\b4 ?59\b|\bscutir|\breducer|neingrijit")
R_ALTA = re.compile(r"minim|maxim|nu poate fi mai mica|adition|major|suplimentar|indexa|inflati|redu[cs]|anului? 2025|pe anul anterior")


def cota(t):
    """(cota, citat) sau None. Cota din lege („0,08% - 0,2%”) nu e cota votată; două cote votate diferite înseamnă că nu știm."""
    p = plat(t)
    q = R_INTERVAL.sub(lambda m: " " * len(m.group(0)), p)
    L = []

    def numar(s):
        v = float(s.replace("O", "0").replace("o", "0").replace(",", ".").replace(" ", ""))
        return v if 0.05 <= v <= 0.25 else None   # 0,3% e cota din lege când proprietarul nu declară ce parte din clădire e firmă, nu cota caselor
    for m in R_ANCORA.finditer(p):
        s = R_STOP.search(q, m.end())
        e = min(m.end() + 420, s.start() if s else len(q))
        for c in re.finditer(_P, q[m.end():e]):
            v, a = numar(c.group(1)), m.end() + c.start()
            b = re.match(r"[\s|]{0,40}" + _P, q[m.end() + c.end():e])   # două coloane alăturate (anul trecut și anul nou), cu cote diferite: nu se știe care e care
            if b and numar(b.group(1)) not in (None, v):
                break
            if re.search(r"(?:\bintre|\bcuprins\w*|\bp\.?j\.?|08\s?\d?\s?%?\s?[-\u2013\u2014])\W*$", q[max(0, a - 24):a]):   # „cuprinse între 0,08%”, cu restul intervalului stricat de scanare
                break
            if v and not R_ALTA.search(q[max(m.end(), a - 60):a]):
                L.append((v, _citat(t, m.start(), a + c.end() - c.start())))
                break
    for c in re.finditer(r"cot\w*(?: de(?: impozit\w*)?)?(?: este)?(?: de)?\s*" + _P + r"(?P<intre>[^.;%]{0,90}?)\bcladiri\w*(?: cu destinatie)? rezident\w*", q):
        v = numar(c.group(1))
        dupa = q[c.end():c.end() + 90]
        if v and not R_STOP.search(c.group("intre")) and not re.search(r"juridic", dupa.split(";")[0][:70]):
            L.append((v, _citat(t, c.start(), c.end())))
    C = Counter(v for v, _ in L)
    if not C:
        return None
    (v, n), *rest = C.most_common()
    if rest and not (n >= 3 * rest[0][1]):
        return None
    return v, next(x for y, x in L if y == v)


# ---- cei 7,3% din 2027
R_NU73 = re.compile(r"fara (?:aplicarea |adaugarea |a se aplica |stabilirea )?(?:unei |a )?(?:cot\w* (?:adition\w*|suplimentar\w*)|(?:sa se )?index\w*|actualizarea)"
                    r"|nu se (?:mai )?(?:aplica|stabileste|stabilesc|adopta|adauga|instituie|percepe)[^.;]{0,40}cot\w* suplimentar"
                    r"|(?:art\.? ?457|cladiri|transport|terenuri?|470)[^.;]{0,330}nu se (?:mai )?index"
                    r"|nu se (?:mai )?index\w*[^.;]{0,130}(?:cladiri|457)"
                    r"|(?:cladiri|457|mijloace\w* de transport)[^.;]{0,330}(?:se mentin|mentinandu-se|raman)[^.;]{0,60}nivel[^.;]{0,60}2026"
                    r"|se mentin[^.;]{0,80}(?:nivelul|nivelurile)[^.;]{0,160}2026[^.;]{0,60}fara")
R_DA73 = re.compile(r"(?:se (?:stabileste|aproba|aplica|adopta|instituie)|stabilirea|aprobarea|aplicarea)[^.;]{0,60}cot\w* suplimentar\w*[^.;]{0,30}7[.,] ?3")


def adaos(t, v, m):
    """"da", "nu" sau None. Întâi tabelele, apoi textul hotărârii; dacă se contrazic, None."""
    p = re.sub(r"\s+", " ", plat(t))
    i = p.find("hotaras")
    corp = p[i:] if i > 0 else p
    nu, da = bool(R_NU73.search(corp)), bool(R_DA73.search(corp)) and not re.search(r"fara[^.;]{0,40}cot\w* suplimentar", corp)
    T = set()
    for x in ([a / CLADIRE_2026 for a, _ in v]) + [k for _, k, _ in m]:
        T.add("da" if abs(x - 1.073) < 0.0035 else "nu" if abs(x - 1) < 0.003 else "alt")
    if {"da", "nu"} <= T:   # și coloana legii, și cea cu 7,3%: hotărăște doar textul
        return "nu" if nu and not da else "da" if da and not nu else None
    if "da" in T:   # coloana cu 7,3% apare doar unde se aplică; la „nu” ar fi o coloană de comparație
        return None if nu and not da else "da"
    if T == {"nu"}:
        return None if da and not nu else "nu"
    return "nu" if nu and not da else "da" if da and not nu else None


# ---- cotele adiționale (art. 489), altele decât majorările pentru clădiri și terenuri neîngrijite
R_ADIT = re.compile(r"(?:cot[aei]\w*|cola) adi?tiona\w*(?P<a>[^.;%]{0,110}?)(?<![\d.,])(?P<n>\d{1,3}(?:[.,]\d)?)\s?%")
R_MAJOR = re.compile(r"major(?:area|eaza|ate|arii)\b(?P<a>[^.;%]{0,90}?)\bcu (?:o cota de )?(?P<n>\d{1,2})\s?%")


R_LA = ((re.compile(r"nerezid|juridic|\b458\b|\b460\b|teren|\b465\b|firm|afisaj|reclam|\b478\b|certificat|autorizat|\b474\b|amenz|\b493\b|spectacol|\b481\b|hotel|\b484\b|neingrij|nelucrat|reevalu|substant|chimic|12 tone|marfa|alin\.? ?\(?[56]\)?"), ""),
        (re.compile(r"mijloac\w* (?:de )?transport|\b470\b|autoturism|motocicl|tractoare|capacitate\w* cilindric|\bauto\b"), "m"),
        (re.compile(r"(?<!ne)rezidential|\b457\b|(?:impozit\w*|taxa|/)\s?(?:pe|asupra) cladiri(?!\w* ne)|categoriile de cladiri"), "c"))


def _la_ce(s):
    """La ce se referă o majorare: "c" casa, "m" mașina, "" altceva; None când nu spune."""
    s = re.sub(r"(?:mijloac\w* (?:de )?transport[^;]{0,60}?)?\b470,? alin\W{0,4}\(?[56]\b", " 12 tone ", s)   # art. 470 alin. (5) și (6): doar camioanele
    L = {k for rx, k in R_LA if rx.search(s)}
    return None if not L else "".join(sorted(L))


def aditional(t):
    """La ce se pune o cotă adițională: "c" (case), "m" (mașini), "cm" (amândouă ori nu se înțelege), sau None. Ce privește doar firmele, terenurile,
    camioanele ori clădirile neîngrijite nu contează aici. Citatele din lege („pot fi de până la 100%”) nu sunt hotărâri."""
    p = re.sub(r"\s+", " ", plat(t))
    L = set()
    for rx in (R_ADIT, R_MAJOR):
        for m in rx.finditer(p):
            a, n = m.group("a"), float(m.group("n").replace(",", "."))
            jur = p[max(0, m.start() - 170):m.end() + 130]
            if re.search(r"pana la|maxim|nu pot|pot fi|intre|inflati|index", a) or re.search(r"nu se (?:stabil|aplic)|fara", p[max(0, m.start() - 45):m.start()]) or not 0 < n <= 100 or abs(n - 7.3) < 0.01:
                continue
            if rx is R_MAJOR and (re.search(r"succesiv|intarzier|neingrij|nelucrat|paragina|parasit|a treilea an|al treilea|handicap|supraimpoz|creant|inflati|agricol|salubr", jur) or not re.search(r"impozit", p[max(0, m.start() - 120):m.end() + 90])):
                continue
            dupa = re.split(r"[;]|\.\s(?!\(?\d)|\blit\b|\([2-9]\)\s?se ", p[m.end():m.end() + 210])[0]
            la = _la_ce(a + dupa)
            if la is None:
                la = _la_ce(re.split(r"[;]", p[max(0, m.start() - 190):m.start()])[-1])
            L |= set("cm" if la is None else la)
    if not L and re.search(r"(?:mentin\w*|raman|aplica)[^.;]{0,25}cotel\w* aditional\w*[^.;]{0,60}2026", p) and not re.search(r"cot\w* aditional\w*[^.;]{0,30}\b0 ?%", p):
        return "cm"   # „se mențin cotele adiționale din 2026”: există, dar nu spune la ce
    return "".join(sorted(L)) or None


# ---- restul
def bonificatie(t):
    p, L = re.sub(r"\s+", " ", plat(t)), []
    for m in re.finditer(r"bonificati\w*[^;]{0,230}?(?<![\d.,])(\d{1,2})\s?%", p):
        s = m.group(0)
        if re.search(r"pana la (?:un nivel de )?(?:maxim )?\d+ ?%|maxim|juridic|intre \d", s[-60:]) or re.search(r"\bjuridic", s) and "fizic" not in s:
            continue
        if 0 < int(m.group(1)) <= 10:
            L.append(int(m.group(1)))
    C = Counter(L)
    return C.most_common(1)[0][0] if C and len(C) == 1 else None


R_GUNOI = re.compile(r"(?<![\d.,])(\d{1,2}(?:[.,]\d{1,2})?)\s?lei\s?(?:/|pe|pentru)?\s?(?:persoan[ae]|pers\.?|membru)[^.;\d]{0,18}?lun[ai]|(?<![\d.,])(\d{1,2}(?:[.,]\d{1,2})?)\s?lei\s?/\s?lun[ai]\s?/\s?(?:persoan[ae]|pers)")


def gunoi(t):
    p, L = re.sub(r"\s+", " ", plat(t)), set()
    for m in R_GUNOI.finditer(p):
        if re.search(r"salubr|deseuri|menajer|gunoi", p[max(0, m.start() - 420):m.end() + 60]):
            v = val(m.group(1) or m.group(2))
            if re.search(r"fara contract|nu (?:au|are|a) incheiat", p[max(0, m.start() - 160):m.end() + 130]):
                continue   # taxa celor fără contract, alta decât tariful obișnuit
            if 1 < v < 60:
                L.add(v)
    return L.pop() if len(L) == 1 else None


def _alege(L, an, baza):
    """Dintre valorile din document, cea a anului: consiliile pun alături anul trecut, legea și anul nou. None dacă nu e limpede."""
    if not L:
        return None
    L = sorted(set(L))
    if an >= 2026:
        L = [x for x in L if x >= baza * 0.995]   # sub lege sunt nivelurile de dinainte
        if len(L) == 2 and abs(L[0] / baza - 1) < 0.004 and L[1] / baza < 1.55:
            return L[1]   # nivelul din lege și cel votat
    else:
        L = [x for x in L if x > baza * 1.002] or L
        if len(L) == 2 and L[1] / L[0] < 1.17:
            return L[1]
    return L[0] if len(L) == 1 else None


def cifre(texte, an, zi=None):
    """texte: textele hotărârii și ale modificărilor ei, cea de bază întâi."""
    t = "\f".join(x for x in texte if x)
    if len(t) < 1200:
        return {}
    out, ref = {}, {}
    k = cota(t)
    if k:
        out["c"], ref["c"] = k
    C = cladire(t)
    v = _alege([a for a, _ in C], an, CLADIRE_2026 if an >= 2026 else 1000)
    if an >= 2026:
        M = auto(t)
        m = _alege([x for _, x, _ in M], an, 1)
    else:
        M = [(0, a, b) for a, b in auto_vechi(t)]
        m = _alege([a for _, a, _ in M], an, 1)
    if an < 2026 and v and m and abs(v / 1000 / m - 1) > 0.05:   # până în 2025 toate nivelurile se indexau la fel; dacă nu se potrivesc, unul e citit greșit ori are o majorare
        m = None
    s = adaos(t, C, M) if an == 2027 else None
    if an == 2027:
        if s == "nu" and v is None and any(abs(a - CLADIRE_2026) < 2 for a, _ in C):
            v = CLADIRE_2026
        if s == "nu" and len(M) > 1 and any(abs(x - 1) < 0.003 for _, x, _ in M) and all(abs(x - 1) < 0.003 or abs(x - 1.073) < 0.004 for _, x, _ in M):
            m = 1.0
        if s == "nu" and v and abs(v / CLADIRE_2026 - 1.073) < 0.003:
            v = None
        if s is None:   # tabelele și textul se contrazic: nu știm care se aplică
            v = None if v and abs(v / CLADIRE_2026 - 1.073) < 0.003 else v
            m = None if m and abs(m - 1.073) < 0.005 else m
    for x in (1.0, 1.073):   # valorile din tabel sunt rotunjite, deci factorul iese 1,069 sau 1,071
        if m and an >= 2026 and abs(m / x - 1) < 0.006:
            m = x
    if v and 900 < v < 6000:
        out["v"] = round(v, 2)
        p = next((b for a, b in C if abs(a - v) < 2), None)
        ref["v"] = _citat(t, p or 0, (p or 0) + 300) if p is not None else ""
    if m and 0.95 < m < 3.2:
        out["m"] = round(m, 3)
        p = next((b for _, a, b in M if abs(a - m) < 0.005), None)
        ref["m"] = _citat(t, (p or 0) - 90, (p or 0) + 120) if p is not None else ""
    if s:
        out["s"] = s
    ad = aditional(t)
    if ad:
        out["ad"] = ad
    b, g = bonificatie(t), gunoi(t)
    if b:
        out["b"] = b
    if g:
        out["g"] = g
    if ref:
        out["ref"] = ref
    return out


# ---- socoteala pentru exemplele din comparator
CASA_MP = 100   # casă de 100 mp; 1.600 cmc Euro 6 și 1.900 cmc Euro 4 (fracțiunea de 200 cmc se ia întreagă)


def sume(x, an, rang, trecut=None):
    """{"casa": lei, "mica": lei, "diesel": lei} pe an, pentru exemplele fixe; lipsește ce nu se poate socoti sigur. trecut: cifrele anului dinainte."""
    out = {}
    ad, adt = x.get("ad") or "", (trecut or {}).get("ad") or ""
    v = x.get("v") or (CLADIRE_2026 if an == 2026 else None)
    if an == 2027 and not v and x.get("s") and "c" not in adt:
        v = ((trecut or {}).get("v") or CLADIRE_2026) * (1.073 if x["s"] == "da" else 1)
    if x.get("c") and v and "c" not in ad:
        out["casa"] = CASA_MP * v * COEF_A[rang] * x["c"] / 100
    m = x.get("m")
    if an == 2027 and not m and x.get("s") and (trecut or {}).get("m") and "m" not in adt:
        m = trecut["m"] * (1.073 if x["s"] == "da" else 1)
    if "m" in ad:
        pass
    elif m and an >= 2026:
        out["mica"], out["diesel"] = 8 * AUTO["m1"][3] * m, 10 * AUTO["a1"][1] * m
    elif m:
        out["mica"], out["diesel"] = 8 * 8 * m, 10 * 18 * m
    return {k: round(y) for k, y in out.items()}
