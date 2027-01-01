"""Adresa primăriei mai e a primăriei? Un domeniu neplătit ajunge la vânzare sau la altcineva (29-30.12.2026: Curtea de Argeș și Heleșteni duceau
la reclame de cazinou). Folosit la fiecare citire a unei localități (national.py) și la proba pe toată lista (tools/domenii.py)."""
import html
import re
import unicodedata

VANZARE = re.compile(r"domain (?:name )?(?:is |may be )?for sale|buy this domain|domeniul?(?: este| e)? (?:de vanzare|parcat|expirat)|domain (?:has )?expired|parkingcrew|sedoparking|nameshift|afternic|hugedomains|//(?:www\.)?dan\.com", re.I)
JOCURI = r"(?:casino|cazino|cazinou|slots?|pacanele|pariuri sportive|betting|poker|jackpot|viagra)"
TITLU = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)
# ce are aproape orice site de primărie
SEMNE = re.compile(r"\b(hotarar|hcl\b|declaratii de (?:avere|interese)|544\b|monitorul oficial|consiliul? local|stare civila|registrul agricol|urbanism|achizitii publice|buget|viceprimar|secretar general|polgarmester|helyi tanacs)")


def text(t):
    t = html.unescape(re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", t or "", flags=re.S | re.I))
    return " ".join(unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().lower().split())


def pierdut(t):
    """Prima pagină e a unui vânzător de domenii sau o reclamă la jocuri de noroc, nu a primăriei. La îndoială, nu."""
    c = text(t)
    if re.search(rf"\b{JOCURI}\b", text(" ".join(TITLU.findall(t or "")))):
        return True
    if len(set(SEMNE.findall(c))) >= 3:   # o primărie cu un cuvânt nepotrivit într-un script sau într-o știre
        return False
    return bool(len(c) < 3000 and VANZARE.search(text(t) + " " + (t or "")[:60000]) or len(re.findall(rf"\b{JOCURI}\b", c)) >= 5)
