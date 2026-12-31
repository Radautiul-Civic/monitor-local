"""Documentele cu mai multe hotărâri la un loc („HCL ședința 04.05.2026”, „Hotărâri CL nr. 80 - 81 din 02.11.2026”, „Hotărâri MARTIE 2026”) și
hotărârile puse cu dată, dar fără număr („Hotărârea din 30.01.2026 - Aprobarea ...”).

Nu știm ce numere sunt înăuntru, deci nu intră în lista hotărârilor și nu se numără. Pagina localității le arată ca atare, cu legătura la document
(31.12.2026, grupa c). Anul se ia doar din titlu: dosarul în care a fost urcat documentul nu e o dovadă.
"""
import re

from .parse import norm

LUNA = r"(?:ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)"
ZI = r"(?P<z>\d{1,2})[ ./\-]{1,3}(?P<l>\d{1,2})[ ./\-]{1,3}(?P<a>20\d\d)(?!\d)"
ZI_T = r"\d{1,2} +" + LUNA + r" +20\d\d(?!\d)"
MULTE = r"^\W*(?:[a-z]+ ?- ?)?(?:hotarar(?:i|ile)|h\.? ?c\.? ?l\.?(?:[ \-]*uri(?:le)?)?)(?![a-z])"
CUV = r"(?:[ ,.\-]+(?:ale?|adoptate|c\.? ?l\.?|consiliul(?:ui)?|local|in|de|la|din|data|sed|sedint\w*|ordinar\w*|extraordinar\w*|indata|publica|lunara?|luna))*"
R_ZI = re.compile(MULTE + CUV + r"[ .\-]+(?:" + ZI + "|(?P<t>" + ZI_T + "))")
R_LUNI = re.compile(MULTE + CUV + r"[ .\-]+" + LUNA + r"(?: ?[-,] ?" + LUNA + r"| si " + LUNA + r")*[ .\-]+(?P<a>20\d\d)(?!\d)")
R_NUMERE = re.compile(MULTE + CUV + r"[ .\-]*(?:nr\.? ?)?(?P<n1>\d{1,3})(?: ?, ?\d{1,3})*(?: ?[-,] ?| si | (?:pana )?la )(?:nr\.? ?)?(?P<n2>\d{1,3})(?![\d./])\W*(?:sedint\w*(?: (?:din|\w*ordinar\w*))*|din|/)\W*(?:data de )?(?:" + ZI + r"|(?P<an>20\d\d)(?!\d))")
R_UNA = re.compile(r"^\W*hotararea?(?: (?:a )?consiliului local)? din (?:data (?:de )?)?(?:" + ZI + "|(?P<t>" + ZI_T + "))")
R_NU = re.compile(r"proiect|\bph?r?\.? ?hcl|proces\w*[- ]verbal|\bp\.? ?v\b|anunt|convoc|invitat|\banex|ordine\w* de zi|referat|raport|erata|regist|model|dispozi|\bcjsu|guvern|\bh\.?g\b|comunic|minut[ae]|adunar|\baga\b|electoral|asociat")


def grupat(texte, azi, context=""):
    """(an, data sau None, textul) dacă primul text limpede e al unui document cu mai multe hotărâri ori al unei hotărâri cu dată, dar fără număr."""
    from .national import an_valid, data_text
    if re.search(r"proiect|dispozi|adunar|electoral|\baga\b", norm(context)):
        return None
    gasit = None
    for i, t0 in enumerate(texte):
        t = " ".join(re.sub(r"[_\u2013\u2014]+", lambda m: " " if "_" in m.group(0) else "-", t0 or "").split())
        n = norm(t if " " in t else t.replace("-", " "))
        if not n:
            continue
        if R_NU.search(n):
            if i < len(texte) - 1:   # „Hotarari Sedinta CL 13.07.2026”, dar fișierul e „PV-Sedinta-CL-13.07.2026.pdf”
                return None
            continue
        for r in (R_NUMERE, R_ZI, R_UNA, R_LUNI):
            m = r.search(n)
            if not m:
                continue
            g = m.groupdict()
            if r is R_NUMERE and int(g["n1"]) >= int(g["n2"]):
                continue
            zi = None
            if g.get("z"):
                zi = data_text(f"{int(g['z']):02d}.{int(g['l']):02d}.{g['a']}")
            elif g.get("t"):
                zi = data_text(g["t"])
            an = int(zi[:4]) if zi else int(g.get("an") or (g.get("a") if r is R_LUNI else 0) or 0)
            if not gasit and an and an_valid(an) and (not zi or zi <= azi):
                if len(n) == len(t) and re.match(r"\W+\d{1,2}[ ./]\w+[ ./]20\d\d", n[m.end():]):   # „HCL IUNIE 2026 28 July 2026 Vezi document”: data publicării
                    t = t[:m.end()]
                gasit = an, zi, t
    return gasit
