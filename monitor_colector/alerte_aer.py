"""Alertele de aer din Rădăuți, ca story pe Facebook și Instagram, din măsurătorile stațiilor asociației.

Regula și aspectul au fost aprobate de Luca Ciubotaru pe 24.12.2026; pornite din 27.12.2026:
  - alertă: cel puțin două stații peste 90 µg/m³ (PM2,5) două ore la rând, între 8:00 și 21:59; cel mult una pe zi;
  - titlul, după cea mai mare valoare din ultima oră: până la 140 „foarte poluat”, peste 140 „extrem de poluat”;
  - „Aerul e mai curat acum”: după cel puțin două zile la rând cu alertă, când toate stațiile sunt sub 50 trei ore la rând.
    În plus, doar în primele trei zile de la ultima alertă, nu în aceeași zi cu ea, o singură dată;
  - stația fără date apare „fără date”, nu se ascunde.

Datele sunt mediile orare publicate de IQAir pentru fiecare stație (ultimele 48 de ore). Fluxul „Alerte de aer” rulează o dată pe oră,
pornit de cron-ul din cPanel (site_intern/programate.php). Ce s-a publicat se ține în intern/date/alerte-aer.json.

  python -m monitor_colector.alerte_aer            # aplică regula și publică, dacă e cazul
  python -m monitor_colector.alerte_aer --proba    # arată decizia și desenează story-ul zilei în proba-aer/, fără să publice nimic
"""
import argparse
import base64
import ftplib
import os
import sys
import tempfile
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import requests

from . import social as S

RO = ZoneInfo("Europe/Bucharest")
START = date(2026, 12, 27)
STARE = "intern/date/alerte-aer.json"
SEMN_CRON = "intern/date/programate-rulat.json"
RES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "alerte_aer_res")
FIRA = os.path.join(os.path.dirname(RES), "cartoane_res", "fonturi")
FORMATE = ["ig_story", "fb_story"]
# cheia, id-ul IQAir, numele de pe hartă, locul pe hartă (x, y), cum se spune în text
STATII = [
    ("nord", "6459535510aeff833de477c3", "Bazar Auto", 413, 735, "de la Bazar Auto"),
    ("est", "630ab5439b6b1e6ddca76f80", "Ieșire Dornești", 779, 925, "de la ieșirea spre Dornești"),
    ("centru", "5ded3e13994dfe107f7013a0", "Piața Garoafelor", 406, 1025, "din Piața Garoafelor"),
    ("sud-est", "645cd59455088ddb89850740", "Ieșire Suceava", 669, 1295, "de la ieșirea spre Suceava"),
    ("sud-vest", "648365f4e609264917f93c90", "Ieșire Volovăț", 340, 1299, "de la ieșirea spre Volovăț"),
]
LUNI = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august", "septembrie", "octombrie", "noiembrie", "decembrie"]
ZILE = ["luni", "marți", "miercuri", "joi", "vineri", "sâmbătă", "duminică"]
# pragurile și culorile de pe calitateaer.radautiulcivic.ro (Indicele european de calitate a aerului, PM2,5 pe oră): fundal, text, halo
NIVEL = [(5, "#50F0E6", "#17241F", "60,200,190"), (15, "#50CCAA", "#17241F", "60,180,150"), (50, "#F0E641", "#17241F", "215,200,40"),
         (90, "#FF5050", "#17241F", "255,80,80"), (140, "#960032", "#FFFFFF", "150,0,50"), (10 ** 9, "#7D2181", "#FFFFFF", "125,33,129")]


# ---------- datele ----------
def ore_din_raspuns(j):
    """{ora de început, în România: PM2,5} din mediile orare ale unei stații."""
    out = {}
    for o in ((j or {}).get("historical") or {}).get("hourly") or []:
        p = o.get("pm25")
        v = p.get("conc") if isinstance(p, dict) else p
        if v is None and o.get("p2_count"):   # aparatul din centru, alt model: suma și numărul citirilor
            v = o["p2_sum"] / o["p2_count"]
        try:
            v = float(v)
        except (TypeError, ValueError):
            continue
        if v < 0 or v > 2000:
            continue
        t = datetime.fromisoformat(o["ts"].replace("Z", "+00:00")).replace(minute=0, second=0, microsecond=0)
        out[t.astimezone(RO)] = v
    return out


def citeste(ses=None):
    ses = ses or requests.Session()
    D = {}
    for cheie, id_, *_ in STATII:
        D[cheie] = {}
        for _i in range(3):
            try:
                r = ses.get("https://device.iqair.com/v2/" + id_, timeout=30)
                if r.status_code == 200:
                    D[cheie] = ore_din_raspuns(r.json())
                    break
            except (requests.RequestException, ValueError, KeyError):
                pass
    return D


def valori(D, ora):
    return {k: D[k][ora] for k, *_ in STATII if ora in D.get(k, {})}


def inapoi(ora, n):
    """Ora de dinainte cu n ore; aritmetica prin UTC, ca schimbarea orei să nu o strice."""
    return (ora.astimezone(ZoneInfo("UTC")) - timedelta(hours=n)).astimezone(RO)


def maxim_zi(D, zi):
    """(valoarea, cheia stației, ora) pentru cea mai mare medie orară dintre 8:00 și 21:59; None fără date.
    Vârful izolat, de o singură oră (un foc lângă aparat), nu se ia în seamă."""
    L = [(v, k, o.hour) for k in D for o, v in D[k].items() if o.date() == zi and 8 <= o.hour <= 21
         and max(D[k].get(inapoi(o, 1), 0), D[k].get(inapoi(o, -1), 0)) >= v / 2]
    return max(L) if L else None


# ---------- regula ----------
def alerta(D, ora):
    """Valorile din `ora` dacă regula de alertă e îndeplinită, altfel None. `ora` e începutul ultimei ore încheiate."""
    p = inapoi(ora, 1)
    if not (8 <= p.hour < ora.hour <= 21):
        return None
    a, b = valori(D, ora), valori(D, p)
    return a if all(sum(x > 90 for x in v.values()) >= 2 for v in (a, b)) else None


def curat(D, ora, zile_alerta, curate):
    """(valorile, ultima zi cu alertă) dacă se poate anunța că aerul e mai curat, altfel None."""
    azi = ora.date()
    Z = {date.fromisoformat(z) for z in zile_alerta}
    trecute = [z for z in Z if z <= azi]
    if not trecute or not 8 <= ora.hour <= 21:
        return None
    u = max(trecute)
    if not 1 <= (azi - u).days <= 3 or u - timedelta(days=1) not in Z or any(date.fromisoformat(c) > u for c in curate):
        return None
    for i in range(3):
        v = valori(D, inapoi(ora, i))
        if len(v) < 3 or max(v.values()) >= 50:
            return None
    return valori(D, ora), u


# ---------- story-ul ----------
def nivel(v):
    return next(x[1:] for x in NIVEL if round(v) <= x[0])


def _uri(cale, tip):
    with open(cale, "rb") as f:
        return f"data:{tip};base64," + base64.b64encode(f.read()).decode()


def _ziua(d):
    return f"{ZILE[d.weekday()]}, {d.day} {LUNI[d.month - 1]}"


def texte_alerta(v):
    s = "<b>Copiii și cei cu boli de plămâni sau de inimă</b>"
    if round(max(v.values())) > 140:
        return "#7D2181", "Aer extrem<br>de poluat", ["Redu efortul fizic în aer liber.", s + " să evite efortul fizic afară."]
    return "#960032", "Aer foarte<br>poluat", ["Redu efortul intens afară dacă te ustură ochii, tușești sau te doare gâtul.", s + " să reducă efortul fizic, mai ales afară."]


def texte_curat(v, ora, u, varf):
    """`varf`: [valoarea, cheia stației, ora] din ultima zi cu alertă."""
    R = []
    if varf:
        loc = next(x[5] for x in STATII if x[0] == varf[1])
        cand = "Ieri" if (ora.date() - u).days == 1 else ZILE[u.weekday()].capitalize()
        acum = f"Acum arată {round(v[varf[1]])}." if varf[1] in v else f"Acum, cea mai mare valoare din oraș e {round(max(v.values()))}."
        R.append(f"{cand}, la ora {varf[2]}:00, aparatul {loc} arăta {round(varf[0])}. {acum}")
    R.append("<b>E un moment " + ("bun de ieșit afară" if round(max(v.values())) <= 15 else "mai bun de ieșit") + " și de aerisit casa.</b>")
    return "#163E33", "Aerul e mai<br>curat acum", R


def pagina(v, ora, culoare, titlu, randuri):
    halo = pct = ""
    for cheie, _id, nume, x, y, _t in STATII:
        if cheie in v:
            f, c, h = nivel(v[cheie])
            halo += f'<i class="h" style="left:{x - 230}px;top:{y - 230}px;background:radial-gradient(circle,rgba({h},.5) 0%,rgba({h},.28) 45%,rgba({h},0) 70%)"></i>'
            k = f'<div class="v" style="background:{f};color:{c}">{round(v[cheie])}</div>'
        else:
            k = '<div class="v fd">fără<br>date</div>'
        pct += f'<div class="s" style="left:{x - 160}px;top:{y - 62}px">{k}<div class="n">{nume}</div></div>'
    F = "".join(f"@font-face{{font-family:'Fira Sans';font-weight:{g};src:url({_uri(os.path.join(FIRA, n), 'font/ttf')})}}"
                for g, n in ((400, "FiraSans-Regular.ttf"), (600, "FiraSans-SemiBold.ttf")))
    F += f"@font-face{{font-family:Bricolage;font-weight:800;src:url({_uri(os.path.join(RES, 'BricolageGrotesque-ExtraBold.ttf'), 'font/ttf')})}}"
    return f"""<!doctype html><html lang="ro"><meta charset="utf-8"><style>{F}
*{{box-sizing:border-box;margin:0;padding:0}}body{{position:relative;width:1080px;height:1920px;overflow:hidden;background:#E9EDE4;color:#fff;font-family:'Fira Sans',sans-serif}}
.m{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover}}.h{{position:absolute;width:460px;height:460px;border-radius:50%}}
.s{{position:absolute;width:320px;display:flex;flex-direction:column;align-items:center;gap:8px}}
.v{{width:124px;height:124px;border-radius:50%;border:6px solid #fff;display:flex;align-items:center;justify-content:center;font-size:52px;font-weight:600}}
.fd{{border:5px dashed #5E6C65;background:rgba(255,255,255,.92);color:#35433C;text-align:center;font-size:28px;line-height:1.05}}
.n{{padding:5px 14px 7px;border-radius:8px;background:#fff;color:#17241F;font-size:31px;line-height:1.1;font-weight:600;white-space:nowrap}}
.u{{position:absolute;right:36px;top:684px;padding:8px 16px 10px;border-radius:8px;background:#fff;color:#17241F;font-size:29px;line-height:1.2}}
.o{{position:absolute;right:36px;top:1392px;padding:3px 10px 4px;border-radius:6px;background:rgba(255,255,255,.88);color:#35433C;font-size:21px;line-height:1.2}}
.t{{position:absolute;left:0;top:206px;width:1080px;height:444px;background:{culoare}}}.d{{position:absolute;left:72px;top:42px;font-size:41px;line-height:1.25}}
.g{{position:absolute;right:60px;top:34px;width:118px;height:166px;background:#fff;border-radius:10px;display:flex;align-items:center;justify-content:center}}.g img{{width:100px;height:149px;object-fit:contain}}
h1{{position:absolute;left:70px;top:156px;font-family:Bricolage,'Fira Sans',sans-serif;font-weight:800;font-size:146px;line-height:.92;letter-spacing:-2px}}
.a{{position:absolute;left:0;top:1436px;width:1080px;padding:26px 72px 30px;background:{culoare};display:flex;flex-direction:column;gap:12px;font-size:39px;line-height:1.22}}
b{{font-weight:600}}.l{{margin-top:4px;font-size:34px;font-weight:600}}</style><body>
<img class="m" src="{_uri(os.path.join(RES, 'harta.jpg'), 'image/jpeg')}">{halo}{pct}
<div class="u">Praf fin PM2,5, µg/m³</div><div class="o">© OpenStreetMap</div>
<div class="t"><div class="d">Rădăuți, {_ziua(ora)}<br>între orele {ora.hour} și {ora.hour + 1}</div><div class="g"><img src="{_uri(os.path.join(RES, 'sigla-completa.png'), 'image/png')}"></div><h1>{titlu}</h1></div>
<div class="a">{''.join(f'<div>{r}</div>' for r in randuri)}<div class="l">Valorile de acum: calitateaer.radautiulcivic.ro</div></div></body></html>"""


def deseneaza(html, dest):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.set_content(html, wait_until="load")
        pg.evaluate("document.fonts.ready")
        pg.screenshot(path=dest, type="jpeg", quality=92)
        b.close()
    return dest


# ---------- rularea ----------
def decide(D, ora, stare):
    """Ce e de publicat: {"tip", "culoare", "titlu", "randuri", "valori"} sau None."""
    azi = ora.date().isoformat()
    A = stare.get("alerte") or {}
    if azi not in A:
        v = alerta(D, ora)
        if v:
            c, t, r = texte_alerta(v)
            return {"tip": "alerta", "culoare": c, "titlu": t, "randuri": r, "valori": v}
    x = curat(D, ora, A, stare.get("curat") or [])
    if x:
        v, u = x
        varf = maxim_zi(D, u) if inapoi(ora, 47).date() < u else None   # ziua întreagă e încă în cele 48 de ore
        c, t, r = texte_curat(v, ora, u, varf or (A.get(u.isoformat()) or {}).get("varf"))
        return {"tip": "curat", "culoare": c, "titlu": t, "randuri": r, "valori": v}
    return None


def publica(I, M, d, ora, stare, desen=deseneaza):
    """Starea se scrie înainte de publicare: un story nu iese de două ori nici dacă fluxul cade la mijloc."""
    azi, A = ora.date().isoformat(), stare.setdefault("alerte", {})
    if d["tip"] == "alerta":
        A[azi] = {"ora": ora.hour, "valori": d["valori"], "stare": "in_lucru", "la": S.acum()}
    else:
        stare.setdefault("curat", []).append(azi)
    I.scrie(STARE, stare)
    c = {"tip": "libera", "sursa": f"postari/aer-{ora:%Y%m%d%H}/", "cartoane": ["1.jpg"], "story": ["1.jpg"], "formate": FORMATE, "texte": {}}
    rez = {}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            img = desen(pagina(d["valori"], ora, d["culoare"], d["titlu"], d["randuri"]), os.path.join(tmp, "story.jpg"))
            I.urca(img, "intern/" + c["sursa"] + "1.jpg")
            rez = S.publica_cerere(I, M, c, tmp)
    finally:
        ok = [r["ok"] for r in rez.values()]
        if not any(ok):   # n-a ieșit nicăieri: se mai încearcă ora următoare, cel mult de trei ori pe zi
            n = stare["esecuri"] = {azi: (stare.get("esecuri") or {}).get(azi, 0) + 1}
            if d["tip"] == "alerta" and n[azi] < 3:
                del A[azi]
            elif d["tip"] == "curat":
                stare["curat"].remove(azi)
                if n[azi] >= 3:
                    stare["curat"].append(azi)
        elif d["tip"] == "alerta":
            A[azi]["stare"] = "publicat" if all(ok) else "partial"
        I.scrie(STARE, stare)
        S.curata(I, c)
    return rez


def ruleaza(proba=False, acum=None, I=None, D=None):
    from .intern_ftp import Intern
    acum = acum or datetime.now(RO)
    if not proba and acum.date() < START:
        print(f"alertele pornesc pe {START:%d.%m.%Y}")
        return 0
    ora = inapoi(acum.replace(minute=0, second=0, microsecond=0), 1)
    D = D or citeste()
    v = valori(D, ora)
    print(f"ora {ora:%d.%m.%Y %H}:00 -", ", ".join(f"{n}: {round(v[k]) if k in v else 'fără date'}" for k, _i, n, *_ in STATII), flush=True)
    if not any(D.values()):
        print("::warning::IQAir nu a răspuns pentru nicio stație")
        return 0
    if proba:
        try:
            with (I or Intern()) as I2:
                print("cron-ul din cPanel a rulat ultima dată la:", (I2.json(SEMN_CRON, {}) or {}).get("la", "necunoscut"))
        except (RuntimeError, *ftplib.all_errors) as e:
            print("zona internă nu răspunde:", e)
        d = decide(D, ora, {})
        print("decizia după regulă:", d["tip"] if d else "nimic de publicat")
        if not d:   # tot desenăm un exemplu, ca să se vadă imaginea
            c, t, r = texte_alerta(v or {"est": 0})
            d = {"culoare": c, "titlu": t, "randuri": r, "valori": v}
        os.makedirs("proba-aer", exist_ok=True)
        print("exemplu desenat:", deseneaza(pagina(d["valori"], ora, d["culoare"], d["titlu"], d["randuri"]), "proba-aer/story.jpg"))
        return 0
    # fără nimic posibil de anunțat, nu mai deschidem zona internă
    if not alerta(D, ora) and not (len(v) >= 3 and max(v.values()) < 50):
        varfuri = maxim_zi(D, ora.date())
        if not varfuri or varfuri[0] <= 90:
            print("nimic de publicat")
            return 0
    with (I or Intern()) as I2:
        stare = I2.json(STARE, {}) or {}
        A = stare.get("alerte") or {}
        x = A.get(ora.date().isoformat())
        if x is not None:   # vârful zilei cu alertă, pentru „Aerul e mai curat acum”
            x["varf"] = list(maxim_zi(D, ora.date()) or []) or None
        d = decide(D, ora, stare)
        if not d:
            if x is not None:
                I2.scrie(STARE, stare)
            print("nimic de publicat" + (" (alerta de azi a ieșit deja)" if x is not None else ""))
            return 0
        cfg = [os.environ.get(k) for k in ("META_PAGE_ID", "META_PAGE_TOKEN", "META_IG_USER_ID")]
        if not all(cfg):
            print("::error::lipsesc datele de acces Meta")
            return 1
        print("de publicat:", d["tip"], flush=True)
        rez = publica(I2, S.Meta(*cfg).ca_pagina(), d, ora, stare)
        return 0 if any(r["ok"] for r in rez.values()) else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--proba", action="store_true", help="arată decizia și desenează imaginea, fără publicare")
    a = ap.parse_args(argv)
    try:
        return ruleaza(a.proba)
    except ftplib.all_errors as e:   # hostingul nu răspunde unor servere GitHub: fluxul se reia pe altul
        print(f"::warning::zona internă nu răspunde ({e})")
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write("rezultat=retea\n")
        return 0


if __name__ == "__main__":
    sys.exit(main())
