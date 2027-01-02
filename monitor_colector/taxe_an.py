"""„Taxele pe anul viitor”: a votat consiliul local impozitele și taxele pentru anul următor? Din hotărârile și proiectele deja strânse.

Scrie accessinfo/judete/date/<județ>/taxe.json, la noutățile zilnice (national.scrie_noutati); pagina: site_accessinfo/taxe/, site/assets/taxe.js.
Regulile și temeiurile: docs/EDUCATIE.md. Se spune doar ce scrie în titlu: numere din document nu se dau. „Nu am găsit” nu înseamnă „nu s-a votat”."""
import json
import os
import re
from datetime import date

from .parse import norm

R_TAXE = re.compile(r"\bimpozit\w*|\btax\w*")
R_GENERAL = re.compile(r"impozit\w*[^.;]{0,60}?\btax\w*|\btax\w*[^.;]{0,40}?\b(?:impozit\w*|imp\b)|\bimp\.? si tax\w*|\bimpozit\w* locale?\b|\btax(?:e|elor) locale\b(?! special)|valori\w* impozabil"
                       r"|\bimpozit(?:e|ele|elor)? (?:(?:pe|pt|pentru|an|anul|fiscal) )*20\d\d")
# hotărâri despre un singur fel de vehicule, un singur teren, o scutire sau încasarea datoriilor: nu răspund la întrebare
R_TONE = re.compile(r"\b1[02] ?(?:t\b|to\b|tone)|transport\w* (?:de )?marfa|autovehicul\w*[^.;]{0,40}marfa|\bmarfa\b|vehicul\w* grel\w*|art\.? ?470\b")
R_UNUL = re.compile(r"major\w*[^.;]{0,40}\bcu (?:pana la )?\d+ ?(?:%|la suta)|supraimpozit|\bcu \d{3} ?%|neingrijit|nelucrat|parasit|paragin|pentru (?:terenul|cladirea|cladirile|imobilul)\b")
R_SCUTIRE = re.compile(r"\bs?c+uti|\bfacilitat|\bbonificati|\breducer|\besalon|\banular|\bamnisti|\bstinger|\bstimular|\bincasarii? impoz|\bcriterii")
R_ALTELE = re.compile(r"\bsalubri|\btax(?:a|ei|e|elor|elo|ele)\b|\btarif")
R_NU = re.compile(r"\binformar|executi\w* buget|\brespins|retras\w* de pe|taxa pe valoarea adaugata|servicii juridice|inspect\w* fiscal|statul de functii|organigram|achiziti|\bimpozit\w* pe venit|program\w* informatic|\binventarier|acord\w* de cooperare|taxa pentru utilizarea|\bexec\w* silit")
R_RETRAS = re.compile(r"\b(?:revoc|abrog|incetar\w* aplicabil)\w*")
R_INLOC = re.compile(r"\bsi (?:aprobar|stabilir|indexar|adoptar)|\b(?:stabilir|aprobar|indexar|adoptar)\w*.*\b(?:revoc|abrog)")   # „revocarea HCL 43 și aprobarea ...”, „stabilirea ... și abrogarea ...”
R_PROIECT = re.compile(r"^\W*p\.? ?h\.? ?c\.? ?l\b|^\W*(?:anunt\w*|proiect)\b")
R_MODIF = re.compile(r"\b(?:modificar(?:ea|e)|completar(?:ea|e)|rectificar\w*|indreptar\w*|modifica)\b")   # nu „cu modificările și completările ulterioare”
R_NR_AN = re.compile(r"\b(?:hcl|h\.c\.l\.?|hotarar\w*|nr)\.? ?(?:nr\.? ?)?\d{1,3} (?:din )?20\d\d(?!\d)")
R_MENTIN = re.compile(r"\bmentin|\bneindex|fara index")
R_INDEX = re.compile(r"\bindex")


def anul_tinta(azi):
    """Anul despre care vorbește pagina: din mai, anul viitor; până în aprilie, anul în curs (hotărârile se votează până la 31 decembrie)."""
    d = date.fromisoformat(azi)
    return d.year if d.month < 5 else d.year + 1


def text(t, u=""):
    """Titlul și numele fișierului, fără diacritice, cu despărțitorii făcuți spații."""
    from .national import nume_fisier
    f = nume_fisier(u or "") if u and "#" not in u else ""
    return [" ".join(re.sub(r"[_\-+,/]+", " ", norm(x or "")).split()) for x in (t, f)]


def pentru_an(t, u, an):
    """Titlul (sau, dacă el nu spune niciun an, numele fișierului) vorbește despre anul cerut, nu despre o dată din anul acela."""
    T = [R_NR_AN.sub(" ", re.sub(r"(?<!\d)\d{1,2}[ .]\d{1,2}[ .]20\d\d", " ", x)) for x in text(t, u)]   # fără date și fără „nr. 12/2027”, anul hotărârii
    r = re.compile(r"(?<!\d)%d(?!\d)" % an)
    return bool(r.search(T[0]) or not re.search(r"(?<!\d)%d(?!\d)" % (an - 1), T[0]) and r.search(T[1]))


def fel(t, u=""):
    """„toate” = impozitele și taxele locale; „altele” = o taxă anume; „tone” = doar camioanele; None = nu e despre stabilirea taxelor."""
    a, b = text(t, u)
    n = a if R_TAXE.search(a) else a + " " + b
    if not R_TAXE.search(n) or R_NU.search(n) or R_RETRAS.search(n) and not R_INLOC.search(n):
        return None
    if R_UNUL.search(n) and not re.search(r"stabilir|impozitel\w* si tax", n):
        return None
    if R_SCUTIRE.search(n) and not re.search(r"\b(?:stabilir|aprobarea? (?:nivel|impoz|tax)|index)\w*[^.;]{0,60}impozit\w*[^.;]{0,20}tax|a scutirilor", n):
        return None
    if R_TONE.search(n):
        return "tone"
    if R_GENERAL.search(n):
        return "toate"
    return "altele" if R_ALTELE.search(n) else None


def retrage(t, an):
    """Numerele hotărârilor revocate sau abrogate de titlul acesta: „revocarea H.C.L. Nr.21/2026” -> {21}."""
    n = text(t)[0]
    out = set()
    for m in re.finditer(r"\b(?:revoc|abrog)\w* (?:(?:a|al|hot\w*|h\.? ?c\.? ?l\.?|consiliului|local\w*|comunei|orasului|municipiului|nr|numarul)[. ]*)*(\d{1,3})\b(?:\D{0,12}(?:\d{1,2}[ .]\d{1,2}[ .])?(20\d\d))?", n):
        if not m.group(2) or int(m.group(2)) == an:
            out.add(int(m.group(1)))
    return out


def cum(t):
    """Ce spune chiar titlul despre nivel: „mentinute”, „indexate” sau nimic."""
    n = text(t)[0]
    return "mentinute" if R_MENTIN.search(n) else "indexate" if R_INDEX.search(n) else ""


def _an_strain(t, u, an):
    """Titlul vorbește despre alt an (nu data ședinței): „taxe și impozite 2026”, „modificarea H.C.L. nr. 290/2025”."""
    T = [re.sub(r"(?<!\d)\d{1,2}[ .]\d{1,2}[ .]20\d\d", " ", x) for x in text(t, u)]
    T[0] = re.sub(r"^\W*(?:hot\w*|h\.? ?c\.? ?l\.?)\D{0,40}\d{1,3}\D{0,8}20\d\d", " ", T[0])   # „Hotărârea nr. 12/2026 privind ...”: anul hotărârii
    return bool(re.search(r"(?:pentru|pe|in|an|anul|anului|fiscal|taxe|impozite|imp|locale|cu) (?:anul )?(?:fiscal )?(?!%d)20\d\d" % an, " ".join(T)) or R_MODIF.search(T[0]))


def localitate(hcl, proiecte, an, azi):
    """hcl: [[nr, an, data, titlu, url]]; proiecte: [[data, titlu, url]]. Întoarce ce s-a găsit pentru anul cerut:
    {"s": "votat" | "posibil" | "proiect" | "", "h": [[data, nr, fel, cum, titlu, url]], "a": [la fel, alte taxe], "p": [[data, titlu, url]]}.
    fel: "n" = hotărârea, "m" = o modificare a ei."""
    from .national import numeste_persoana
    A = an - 1   # se votează în anul dinainte
    V, retrase, H, L, P, X = [], set(), [], [], [], []
    for nr, a, zi, t, u in hcl:
        if a == A or a == an and zi and zi < f"{an}-05-01":
            V.append((nr, a, zi, t or "", u))
            retrase |= {(x, a) for x in retrage(t or "", a) if x != nr}
    for nr, a, zi, t, u in V:
        f = fel(t, u)
        if f not in ("toate", "altele") or (nr, a) in retrase or numeste_persoana(t):
            continue
        if R_PROIECT.search(text(t)[0]):
            if f == "toate" and pentru_an(t, u, an):
                X.append([zi, t[:260], u])
            continue
        r = [zi, nr, "m" if R_MODIF.search(text(t)[0]) and not R_INLOC.search(text(t)[0]) else "n", cum(t), t[:260], u]
        if pentru_an(t, u, an):
            (H if f == "toate" else L).append(r)
        elif f == "toate" and zi and zi >= f"{A}-11-15" and a == A and not _an_strain(t, u, an):
            P.append(r)
    cheie = lambda r: (r[0] or "", r[1] or 0)   # noqa: E731
    H, L, P = (sorted(x, key=cheie, reverse=True) for x in (H, L, P))
    for zi, t, u in proiecte:
        t = t or ""
        if zi and not f"{A}-01-01" <= zi <= max(azi, f"{A}-12-31"):
            zi = None
        if pentru_an(t, u, an) and fel(t, u) == "toate" and not numeste_persoana(t):
            X.append([zi, t[:260], u])

    def rang(x):   # întâi proiectul, apoi anunțul, apoi raportul, anexa sau procesul-verbal de afișare
        n = " ".join(text(x[1], x[2]))
        return (2 if re.search(r"\braport|\breferat|\banex|\bnota\b|proces\w* verbal|\bamendament|\btabl?ou", n) else 1 if re.search(r"\banunt|dezbater|consultar", n) else 0)
    X.sort(key=lambda x: x[0] or "", reverse=True)
    X.sort(key=rang)
    s = "votat" if any(r[2] == "n" for r in H) or H else "posibil" if P else "proiect" if X else ""
    out = {"s": s}
    if H or P:
        out["h"] = (H or P)[:5]
    if L:
        out["a"] = L[:6]
    if X and s != "votat":
        out["p"] = X[:3]
    return out


R_LITERE = re.compile(r"\b(?:[a-z] ){4,}[a-z]\b")   # „H O T Ă R Â R E”


def felul_documentului(t):
    """Ce e, de fapt, documentul, după antetul lui: „proiect” (proiect de hotărâre, nu hotărâre), „alta” (nu e despre impozite) sau "".
    Antetul se oprește la „privind”: orice hotărâre adoptată pomenește mai jos proiectul ei. Control pe 278 de documente, 2.01.2027: patru proiecte, toate adevărate."""
    n = " ".join(norm((t or "")[:6000]).split())
    if len(n) < 300:
        return ""
    n = R_LITERE.sub(lambda m: m[0].replace(" ", ""), n)
    m = re.search(r"\bprivind|\bprivito|\breferito|\bcu privire|\bavand in vedere|\bintrunit|\bpentru (?:stabil|aprob)", n[:2500])
    if re.search(r"\bpro[ei]{1,3}ct (?:de ?)?hot|\bhotarare\w* proiect\b", n[:m.start()] if m else n[:500]):
        return "proiect"
    return "alta" if re.search(r"\bhotarar", n[:1500]) and not re.search(r"impozit|\btax", n[:3000]) else ""


def documente_citite(noi=None):
    """{adresa: „proiect” | „alta”}: surse/taxe/documente.json (controlul din 2.01.2027) și ce a găsit de atunci citirea zilnică (taxe_sume.py)."""
    with open(os.path.join(SURSE, "documente.json"), encoding="utf-8") as f:
        D = {u: x for u, x in json.load(f).items() if u != "_"}
    return dict(D, **((noi or {}).get("_documente") or {}))


def dupa_document(x, D):
    """Răspunsul unei localități, îndreptat după documentele deschise: un proiect nu e vot, iar o legătură greșită pe site-ul primăriei se spune."""
    H = x.get("h") or []
    if not any(D.get(h[5]) for h in H):
        return x
    x, pr = dict(x), [h for h in H if D.get(h[5]) == "proiect"]
    H = [h for h in H if D.get(h[5]) != "proiect"]
    bune = [h for h in H if D.get(h[5]) != "alta"]
    x.pop("h")
    if H:
        x["h"] = bune or [h[:6] + ["alta"] for h in H]
    else:
        x["s"], x["p"] = "proiect", ([[h[0], h[4], h[5], 1] for h in pr] + (x.get("p") or []))[:3]
    return x


def _randuri(m):
    """liste.json al unui monitor complet, în forma fișei naționale."""
    return ([[h.get("nr"), h.get("an"), h.get("data"), h.get("titlu"), h.get("pagina") or h.get("pdf")] for h in m.get("hcl") or []],
            [[p.get("postat") or p.get("data"), p.get("titlu"), p.get("pagina") or p.get("pdf")] for p in m.get("proiecte") or []])


SURSE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "surse", "taxe")


def verificate():
    """surse/taxe/verificate.json: cifrele și voturile verificate de om."""
    try:
        with open(os.path.join(SURSE, "verificate.json"), encoding="utf-8") as f:
            return json.load(f)
    except OSError:
        return {}


def judet(J, rezultate, liste=None, azi=None, documente=None):
    """taxe.json al unui județ. rezultate: {slug: fișa localității}; liste: {slug: liste.json al monitorului complet}, mai nou decât fișa națională.
    La București taxele le stabilește Consiliul General: liste["bucuresti"] răspunde pentru toate sectoarele."""
    azi = azi or date.today().isoformat()
    an, L, cg = anul_tinta(azi), {}, J.get("slug") == "bucuresti"
    for u in J["uat"]:
        r, m = rezultate.get(u["slug"]) or {}, (liste or {}).get("bucuresti" if cg else u["slug"]) or {}
        H, P = _randuri(m)
        if not cg:
            H, P = H or r.get("hcl") or [], P or r.get("proiecte") or []
        x = dict(dupa_document(localitate(H, P, an, azi), documente or {}), n=u["nume"])
        ultima = max((h[2] for h in H if h[2] and h[2] <= azi), default=None)
        if ultima:
            x["u"] = ultima
        if cg:
            x["cg"] = 1
        elif not x["s"]:   # de ce nu știm: registrul e pe alt site, site-ul nu s-a lăsat citit ori nu îl avem
            stare = r.get("stare") or ""
            if r.get("registru") and re.search(r"nu permite|cheie de acces|unde lista|cere dovada", stare):
                x["x"], x["w"] = "registru", r["registru"]
            elif not u.get("site"):
                x["x"] = "fara"
            else:
                x["w"] = u["site"]
                if not H and stare != "ok":
                    x["x"] = "refuz"
        v = (verificate().get(f"{J.get('slug')}/{u['slug']}") or {}).get(str(an)) or {}
        if x["s"] == "proiect" and v.get("z"):   # votul știut din ședință, înainte ca hotărârea să apară pe site
            x.update(s="votat", v=v["z"])
        L[u["slug"]] = x
    return {"an": an, "actualizat": azi, "loc": L}


def tara(T, azi=None):
    """Rezumatul național, din fișierele județelor: {județ: [votat, posibil, proiect, localități]}."""
    azi = azi or date.today().isoformat()
    an, J = anul_tinta(azi), {}
    for j, d in T.items():
        if d and d.get("an") == an:
            S = [x.get("s") for x in d["loc"].values()]
            J[j] = [S.count("votat"), S.count("posibil"), S.count("proiect"), len(S)] if j != "bucuresti" else [0, 0, 0, len(S)]
    return {"an": an, "actualizat": azi, "votat": sum(x[0] for x in J.values()), "proiect": sum(x[2] for x in J.values()), "localitati": sum(x[3] for x in J.values()), "judete": J}
