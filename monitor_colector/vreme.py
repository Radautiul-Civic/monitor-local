"""Vremea pe trei zile pentru fiecare localitate, de la Institutul Meteorologic Norvegian (MET Norway, api.met.no; date sub
licența CC BY 4.0, cu menționarea sursei): accessinfo/judete/date/<județ>/vreme.json. Se cere din fluxul nostru, nu din browserul
cititorului: adresa lui nu ajunge la terți. (Open-Meteo refuză des adresele GitHub Actions, 23.12.2026.)

    python -m monitor_colector.vreme [județe]      de două ori pe zi; regulile lor: ne identificăm, sub 20 de cereri pe secundă
"""
import json
import os
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests

from . import config

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.met.no/weatherapi/locationforecast/2.0/compact"
RO = ZoneInfo("Europe/Bucharest")


def cod(S, mm):
    """Simbolurile orelor de zi (07-21) și precipitațiile zilei, ca un singur cod WMO (cele pe care le știe pagina)."""
    if not S:
        return None
    S = [s.split("_")[0] for s in S]
    ud = [s for s in S if "rain" in s or "snow" in s or "sleet" in s]
    if any("thunder" in s for s in S) and mm >= 1:
        return 95
    if len(ud) >= 2 and mm >= .3 or mm >= 1.5 and ud:
        zap = sum("snow" in s for s in ud)
        if zap * 2 >= len(ud):
            return 71 if mm < 1 else 73 if mm < 6 else 75
        return 80 if sum("showers" in s for s in ud) * 2 > len(ud) else 61 if mm < 2 else 63 if mm < 10 else 65
    if S.count("fog") * 2 >= len(S):
        return 45
    n = [{"clearsky": 0, "fair": 1, "partlycloudy": 2}.get(s, 3) for s in S]
    return round(sum(n) / len(n))


def zile(J, azi, cate=3):
    """[[cod, maxima, minima, mm de precipitații, rafale (nu le dă)], ...] pe zilele calendaristice din România."""
    T, S, P = {}, {}, Counter()
    vazut = None
    for x in J["properties"]["timeseries"]:
        t = datetime.fromisoformat(x["time"].replace("Z", "+00:00")).astimezone(RO)
        z, d = t.date().isoformat(), x["data"]
        T.setdefault(z, []).append(d["instant"]["details"]["air_temperature"])
        o = 1 if "next_1_hours" in d else 6 if "next_6_hours" in d else 0
        if not o or vazut and t < vazut:
            continue
        vazut = t + timedelta(hours=o)
        n = d[f"next_{o}_hours"]
        P[z] += (n.get("details") or {}).get("precipitation_amount") or 0
        if 7 <= t.hour < 21 or o == 6 and t.hour >= 2:
            S.setdefault(z, []).extend([n["summary"]["symbol_code"]] * (o if o == 1 else 3))
    L = []
    for i in range(cate):
        z = (azi + timedelta(days=i)).isoformat()
        L.append([cod(S.get(z) or [], P[z]), round(max(T[z])), round(min(T[z])), round(P[z], 1), None] if T.get(z) else [None, None, None, None, None])
    return L


def cu_dimineata(nou, vechi, azi):
    """După-amiaza, prognoza nu mai cuprinde dimineața: maxima și minima de azi le țin și pe cele știute de la prima rulare."""
    if vechi and azi in (vechi.get("zile") or []):
        i = vechi["zile"].index(azi)
        for s, L in nou.items():
            v = ((vechi.get("loc") or {}).get(s) or [])[i:i + 1]
            if v and v[0][1] is not None and L[0][1] is not None:
                L[0][1], L[0][2] = max(L[0][1], v[0][1]), min(L[0][2], v[0][2])
                if L[0][0] is None:
                    L[0][0] = v[0][0]
    return nou


def main(cerute):
    from .intern_ftp import Intern
    with open(os.path.join(RAD, "surse", "locuri-judete.json"), encoding="utf-8") as f:
        J = json.load(f)
    azi = datetime.now(RO).date()
    ses = requests.Session()
    ses.headers["User-Agent"] = config.USER_AGENT
    ses.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=8))

    alt = {}

    def una(x):
        for i in range(3):
            try:
                r = ses.get(API, params={"lat": round(x[0], 2), "lon": round(x[1], 2)}, timeout=30)   # două zecimale: răspunsurile lor se țin în cache
                if r.status_code in (200, 203):
                    d = r.json()
                    alt[(x[0], x[1])] = (d.get("geometry") or {}).get("coordinates", [0, 0, None])[-1]   # altitudinea: relieful din ilustrație
                    return zile(d, azi)
                if r.status_code in (403, 429):
                    time.sleep(20 * (i + 1))
            except (requests.RequestException, ValueError, KeyError):
                time.sleep(3)
        return None
    gata = {}
    with ThreadPoolExecutor(6) as ex:
        for j in [x for x in J if not cerute or x in cerute]:
            L = {s: v for s, v in zip(J[j], ex.map(una, J[j].values())) if v}
            if L:
                gata[j] = L
            if len(L) < len(J[j]):
                print("::warning::fără vreme:", j, len(J[j]) - len(L), "din", len(J[j]))
                if not L and len(gata) == 0:   # nu răspunde deloc: nu insistăm pentru toată țara
                    break
    Z = [(azi + timedelta(days=i)).isoformat() for i in range(3)]
    with Intern() as I:
        for j, L in gata.items():
            cale = f"accessinfo/judete/date/{j}/vreme.json"
            I.scrie(cale, {"sursa": "MET Norway", "actualizat": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "zile": Z, "alt": {s: alt.get((J[j][s][0], J[j][s][1])) for s in L}, "loc": cu_dimineata(L, I.json(cale, None), Z[0])})
    print("vremea:", len(gata), "județe,", sum(map(len, gata.values())), "localități")
    return 0 if gata else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
