"""Componența consiliului local, de pe pagina primăriei „Componența” (primariaradauti.ro/componenta/): pentru fiecare
consilier, fotografia, sigla partidului și declarațiile de avere și de interese.

Pagina e un tabel TablePress (Nume | Fotografie | Partid | Decl. avere | Decl. interese). Fotografiile și siglele le
copiem la noi (micșorate), ca monitorul să nu depindă de site-ul primăriei (care cere uneori o verificare anti-robot).
Consilierii se leagă de profilurile din procesele-verbale după nume (aceeași cheie ca în voturi.py, cu toleranță la o
literă greșită de OCR: „Hrițcan” / „Hrițean”).
"""
import hashlib
import html
import io
import json
import os
import shutil
import re

from .voturi import _tok

PARTIDE = [(r"social.?democrat|\bpsd\b", "PSD"), (r"\bpnl\b|national.?liberal", "PNL"), (r"\busr\b|salvati", "USR"),
           (r"\baur\b|unirea.?romanilor", "AUR"), (r"\budmr\b", "UDMR"), (r"\bpmp\b|miscarea.?populara", "PMP"),
           (r"\balde\b", "ALDE"), (r"forta.?dreptei", "Forța Dreptei"), (r"\bsos\b", "S.O.S. România"),
           (r"\bpot\b|oamenilor.?tineri", "POT"), (r"independent", "Independent")]


def partid_din(text):
    t = re.sub(r"[_\-.]+", " ", (text or "").lower())
    for rx, nume in PARTIDE:
        if re.search(rx, t):
            return nume
    return None


def _text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def parse(continut):
    """Rândurile tabelului: [{nume, foto, sigla, avere:[{text,url}], interese:[...]}]."""
    out = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", continut or "", re.S | re.I):
        cel = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S | re.I)
        if len(cel) < 3:
            continue
        nume = _text(cel[0])
        if not nume or len(nume) > 80:
            continue
        img = lambda c: (re.search(r'<img[^>]+src="([^"]+)"', c) or [None, None])[1]
        lk = lambda c: [{"text": _text(t) or "declarație", "url": html.unescape(u)}
                        for u, t in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', c, re.S)]
        alt_sigla = (re.search(r'<img[^>]+alt="([^"]*)"', cel[2]) or [None, ""])[1]
        sigla = img(cel[2])
        out.append({"nume": nume, "foto": img(cel[1]), "sigla": sigla,
                    "partid": partid_din((sigla or "").rsplit("/", 1)[-1] + " " + alt_sigla + " " + _text(cel[2])),
                    "avere": lk(cel[3]) if len(cel) > 3 else [], "interese": lk(cel[4]) if len(cel) > 4 else []})
    return out


def _lev1(a, b):
    """Diferă prin cel mult o literă (înlocuire, adăugare sau lipsă)?"""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    s, l = (a, b) if len(a) < len(b) else (b, a)
    return any(l[:i] + l[i + 1:] == s for i in range(len(l)))


def leaga(nume, consilieri):
    """ID-ul profilului din voturi.json pentru un nume de pe pagina primăriei (sau None)."""
    t = sorted(_tok(nume))
    k = "-".join(t)
    ids = [c["id"] for c in consilieri]
    if k in ids:
        return k
    for c in consilieri:
        u = c["id"].split("-")
        if len(u) == len(t) and all(any(_lev1(a, b) for b in u) for a in t):
            return c["id"]
    return None


CORECTII = os.path.join(os.path.dirname(os.path.dirname(__file__)), "surse", "componenta", "corectii.json")


def _performanta_manual(cale=CORECTII):
    """Ce nu se poate citi automat pentru nota consilierilor: schimbarea partidului, președinții de comisii, calitatea rapoartelor
    (0 lipsă sau copiat, 1 general, 2 detaliat), completate de echipă în corectii.json, la „performanta”."""
    try:
        with open(cale, encoding="utf-8") as f:
            return json.load(f).get("performanta") or {}
    except (OSError, ValueError):
        return {}


def corecteaza(rows, cons, cale=CORECTII):
    """Pagina primăriei nu e mereu la zi: partidele lipsă, consilierii plecați și cei noi vin din surse/componenta/corectii.json."""
    try:
        with open(cale, encoding="utf-8") as f:
            c = json.load(f)
    except (OSError, ValueError):
        return rows
    k = lambda n: "-".join(sorted(_tok(n)))
    for x in rows:
        if not x.get("partid") and k(x["nume"]) in c.get("partide", {}):
            x["partid"] = c["partide"][k(x["nume"])]
        if k(x["nume"]) in c.get("iesiti", {}):
            x["iesit"] = c["iesiti"][k(x["nume"])]
    nume = {k(x["nume"]) for x in rows}
    for a in c.get("adaugati", []):
        if k(a["nume"]) not in nume:
            rows.append({"nume": a["nume"], "foto": None, "sigla": None, "partid": a.get("partid"), "avere": [], "interese": [],
                         "nou": {"din": a.get("din"), "text": a.get("text")}, "id": leaga(a["nume"], cons)})
    # sigla partidului pentru cei adăugați sau corectați: aceeași ca la ceilalți consilieri ai partidului
    sigle = {}
    for x in rows:
        if x.get("partid") and x.get("sigla"):
            sigle.setdefault(x["partid"], x["sigla"])
    for x in rows:
        if x.get("partid") and not x.get("sigla") and x["partid"] in sigle:
            x["sigla"] = sigle[x["partid"]]
    return rows


def _imagine(sesiune, url, cale, latura):
    from PIL import Image
    r = sesiune.get(url, timeout=60)
    r.raise_for_status()
    im = Image.open(io.BytesIO(r.content))
    im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
    im.thumbnail((latura, latura))
    os.makedirs(os.path.dirname(cale), exist_ok=True)
    if cale.endswith(".png"):
        im.save(cale, "PNG", optimize=True)
    else:
        im.convert("RGB").save(cale, "JPEG", quality=84, optimize=True, progressive=True)


def parse_campulung(pagina, baza="https://campulungmoldovenesc.ro"):
    """Pagina „Consiliul Local” de la Câmpulung Moldovenesc: câte un <div class="consilier"> cu fotografia, numele,
    partidul (ex. „P.N.L.”) și linkurile spre declarațiile de avere și de interese."""
    from urllib.parse import urljoin
    out = []
    for bloc in re.split(r'<div class="consilier">', pagina or "")[1:]:
        nume = re.search(r'<p class="link-bold center">(.*?)</p>', bloc, re.S)
        if not nume:
            continue
        part = re.search(r'<p class="paragraph-standard[^"]*">(.*?)</p>', bloc, re.S)
        lk = [(html.unescape(u), _text(t)) for u, t in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', bloc, re.S)]
        decl = lambda fel: [{"text": t or "declarație", "url": urljoin(baza, u)} for u, t in lk if fel in t.lower()]
        out.append({"nume": _text(nume.group(1)), "foto": None, "sigla": None,
                    "partid": partid_din(re.sub(r"[.\s]", "", _text(part.group(1)) if part else "")) or (_text(part.group(1)) if part else None),
                    "avere": decl("avere"), "interese": decl("interese")})
    return out


def parse_falticeni(pagina, baza="https://www.falticeni.ro"):
    """Pagina „Componență” de la Fălticeni: un tabel Nr.crt | Nume și prenume (cu majuscule) | Apartenența politică.
    Declarațiile sunt pe altă pagină; aici doar numele și partidul."""
    t = (pagina or "").split("Componența consiliului local", 1)[-1]
    t = t.split("</table>", 1)[0]
    out = []
    for rand in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [_text(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", rand, re.S)]
        if len(c) < 3 or not c[0].strip().isdigit():
            continue
        nume = " ".join("-".join(p.capitalize() for p in w.split("-")) for w in c[1].split())
        out.append({"nume": nume, "foto": None, "sigla": None,
                    "partid": partid_din(re.sub(r"[.\s]", "", c[2])) or (c[2].strip() or None), "avere": [], "interese": []})
    return out


# orașele noi care nu au pagina „Componența” din șablonul WordPress al Rădăuțiului: adresa paginii și cititorul ei
def parse_fratautiinoi(pagina, baza="https://www.primaria-fratautii-noi.ro"):
    """Lista numerotată a consilierilor (<ol class="consilieri-grila">): doar numele; partidul nu e pe pagină."""
    return [{"nume": _text(n), "partid": None, "avere": [], "interese": []}
            for n in re.findall(r'<span class="consilier-nume">(.*?)</span>', pagina or "", re.S) if _text(n)]


PAGINI_ALT = {"campulung": ("https://campulungmoldovenesc.ro/consiliul-local/", parse_campulung),
              "falticeni": ("https://www.falticeni.ro/componenta/", parse_falticeni),
              "fratautiinoi": ("https://www.primaria-fratautii-noi.ro/consilieri", parse_fratautiinoi)}
ALEGERI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "surse", "alegeri", "consilii-locale-2024-suceava.json")


def mandate_2024(nume):
    """Mandatele pe partide de la alegerile din 9 iunie 2024 (procesele-verbale AEP), pentru UAT-ul cu numele dat."""
    try:
        with open(ALEGERI, encoding="utf-8") as f:
            A = json.load(f)
    except (OSError, ValueError):
        return None
    u = A.get("uat", {}).get(nume)
    if not u:
        return None
    return {"alegeri": A.get("alegeri"), "mandate": sum(p["mandate"] for p in u["partide"]),
            "partide": [p for p in u["partide"] if p["mandate"]], "sursa": "Autoritatea Electorală Permanentă, procesele-verbale finale"}


def _nume_uat(oras):
    try:
        with open(os.path.join(os.path.dirname(ALEGERI), "..", "uat", "uat.json"), encoding="utf-8") as f:
            return next((u["nume"] for u in json.load(f)["uat"] if u["slug"] == oras), None)
    except (OSError, ValueError):
        return None


def _scrie_alt(data_dir, oras):
    """La celelalte orașe: doar numele, partidul și linkurile declarațiilor (fără fotografii copiate la noi)."""
    import requests
    from . import config
    M = mandate_2024(_nume_uat(oras))
    url, rows = None, []
    if oras in PAGINI_ALT:
        url, citeste = PAGINI_ALT[oras]
        try:
            r = requests.get(url, timeout=60, headers={"User-Agent": config.USER_AGENT})
            r.raise_for_status()
            rows = citeste(r.text)
        except requests.RequestException as e:
            print(f"componența de pe site nu s-a putut citi ({e}); rămân mandatele de la alegeri")
    if not rows and not M:
        return {"eroare": "nu am găsit consilierii pe pagină"}
    try:
        with open(os.path.join(data_dir, "intern-date", "voturi.json"), encoding="utf-8") as f:
            cons = json.load(f).get("consilieri") or []
    except (OSError, ValueError):
        cons = []
    for x in rows:
        x["id"] = leaga(x["nume"], cons)
    from datetime import date
    with open(os.path.join(data_dir, "componenta.json"), "w", encoding="utf-8") as f:
        json.dump({"sursa": url, "actualizat": date.today().isoformat(), "consilieri": rows, "mandate_2024": M}, f, ensure_ascii=False, separators=(",", ":"))
    return {"consilieri": len(rows), "legati": sum(1 for x in rows if x["id"]), "partide": sorted({x["partid"] or "?" for x in rows}),
            "mandate_2024": M and M["mandate"]}


def scrie(data_dir, client=None, slug="componenta"):
    from . import config
    if config.ALT_UAT and os.environ.get("ORAS", "radauti") != "radauti":
        return _scrie_alt(data_dir, os.environ["ORAS"])
    from .wp import WPClient
    c = client or WPClient()
    r = c._get("/wp-json/wp/v2/pages", {"slug": slug, "_fields": "link,modified,content"})
    d = r.json() if r is not None else []
    if not d:
        return {"eroare": "pagina nu a fost găsită"}
    rows = parse(d[0]["content"]["rendered"])
    try:
        with open(os.path.join(data_dir, "intern-date", "voturi.json"), encoding="utf-8") as f:
            cons = json.load(f).get("consilieri") or []
    except (OSError, ValueError):
        cons = []
    folder = os.path.join(data_dir, "consilieri")
    out, erori = [], 0
    for x in rows:
        x["id"] = leaga(x["nume"], cons)
        cheie = x["id"] or "-".join(sorted(_tok(x["nume"])))
        for camp, nume_f, lat in (("foto", cheie + ".jpg", 320), ("sigla", None, 96)):
            u = x.get(camp)
            if not u:
                continue
            if camp == "sigla":
                nume_f = "partid-" + hashlib.sha1(u.encode()).hexdigest()[:10] + ".png"
            p = os.path.join(folder, nume_f)
            try:
                if not os.path.exists(p):
                    _imagine(c.s, u, p, lat)
                x[camp] = "consilieri/" + nume_f
            except Exception:
                erori += 1
                x[camp] = None
        out.append(x)
    if not config.ALT_UAT:   # corecțiile și fotografiile din surse/componenta sunt ale Rădăuțiului
        out = corecteaza(out, cons)
    # fotografiile lipsă de pe pagina primăriei, din surse/componenta/foto/<id>.jpg (primite de la echipă)
    manual = os.path.join(os.path.dirname(CORECTII), "foto")
    for x in (out if not config.ALT_UAT else []):
        cheie = x.get("id") or "-".join(sorted(_tok(x["nume"])))
        f = os.path.join(manual, cheie + ".jpg")
        if not x.get("foto") and os.path.exists(f):
            os.makedirs(folder, exist_ok=True)
            shutil.copyfile(f, os.path.join(folder, cheie + ".jpg"))
            x["foto"] = "consilieri/" + cheie + ".jpg"
    rez = {"sursa": d[0]["link"], "actualizat": d[0]["modified"][:10], "consilieri": out, "performanta": _performanta_manual() if not config.ALT_UAT else {}}
    with open(os.path.join(data_dir, "componenta.json"), "w", encoding="utf-8") as f:
        json.dump(rez, f, ensure_ascii=False, separators=(",", ":"))
    return {"consilieri": len(out), "legati": sum(1 for x in out if x["id"]), "fara_foto": sum(1 for x in out if not x["foto"]),
            "partide": sorted({x["partid"] or "?" for x in out}), "erori_imagini": erori}
