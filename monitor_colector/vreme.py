"""Vremea pe trei zile pentru fiecare localitate, de la Open-Meteo.com (date sub licența CC BY 4.0, cu menționarea sursei):
accessinfo/judete/date/<județ>/vreme.json. Se cere de pe serverul fluxului, nu din browserul cititorului: adresa lui nu ajunge la terți.

    python -m monitor_colector.vreme [județe]      două ori pe zi, sub limita gratuită de 10.000 de locuri pe zi
"""
import json
import os
import sys
import time

import requests

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.open-meteo.com/v1/forecast"
CAMPURI = ("weather_code", "temperature_2m_max", "temperature_2m_min", "precipitation_probability_max", "wind_gusts_10m_max")


def intreg(x):
    return None if x is None else round(x)


def cere(L, incercari=4):
    """L: [[lat, lon, ...]]. Întoarce lista prognozelor, în aceeași ordine."""
    for i in range(incercari):
        try:
            r = requests.get(API, params={"latitude": ",".join(str(x[0]) for x in L), "longitude": ",".join(str(x[1]) for x in L), "daily": ",".join(CAMPURI),
                                          "timezone": "Europe/Bucharest", "forecast_days": 3}, timeout=60)
            if r.status_code == 200:
                d = r.json()
                return d if isinstance(d, list) else [d]
            print("  răspuns", r.status_code, r.text[:120])
        except (requests.RequestException, ValueError) as e:
            print("  eroare", type(e).__name__)
        time.sleep(61)   # limita e pe minut
    return []


def fisa(sluguri, R):
    """{zile, loc: {localitate: [[cod, maxima, minima, șansa de precipitații, rafale] pe zile]}, alt: {localitate: metri}}"""
    zile = R[0]["daily"]["time"] if R else []
    return {"sursa": "Open-Meteo.com", "zile": zile, "loc": {s: [[intreg(r["daily"][c][i]) for c in CAMPURI] for i in range(len(zile))] for s, r in zip(sluguri, R) if r["daily"]["time"] == zile},
            "alt": {s: intreg(r.get("elevation")) for s, r in zip(sluguri, R)}}


def main(cerute):
    from .intern_ftp import Intern
    with open(os.path.join(RAD, "surse", "locuri-judete.json"), encoding="utf-8") as f:
        J = json.load(f)
    gata = {}
    for j in [x for x in J if not cerute or x in cerute]:
        S = list(J[j])
        R = cere([J[j][s] for s in S])
        if len(R) == len(S):
            gata[j] = dict(fisa(S, R), actualizat=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        else:
            print("::warning::fără vreme:", j)
        time.sleep(len(S) / 9)   # sub 600 de locuri pe minut
    with Intern() as I:
        for j, d in gata.items():
            I.scrie(f"accessinfo/judete/date/{j}/vreme.json", d)
    print("vremea:", len(gata), "județe,", sum(len(d["loc"]) for d in gata.values()), "localități")
    return 0 if gata else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
