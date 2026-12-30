"""Harta unui site de primărie, pentru configurarea cititorului (surse/uat/sectiuni.json): secțiunile utile, câte documente
au, cum arată un rând, cum se paginează. Doar citește, cu pauze, respectă robots.txt și nu scrie conținut personal.

  python tools/harta_site.py <slug>=<adresa> [...]           # caută singur paginile utile
  python tools/harta_site.py +<adresa paginii> [...]         # doar paginile date
"""
import os
import re
import sys
import time
import urllib.robotparser
from collections import Counter
from urllib.parse import urljoin, urlparse

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector import config   # noqa: E402
from monitor_colector.national import ALTELE, DOC, PERSONALE, Sesiune, citeste, fara_rest   # noqa: E402
from monitor_colector.alte_orase import randuri_robots   # noqa: E402
from monitor_colector.parse import norm   # noqa: E402

# secțiunea -> ce o recunoaște în textul sau adresa legăturii
SECT = [
    ("hcl", r"hotarar|\bhcl\b|autoritatii?.deliberativ"),
    ("proiecte", r"proiect\w*.{0,12}hotar|dezbater|transparenta.decizional|consultare"),
    ("pv", r"proces\w*.{0,3}verbal|minut[ae]"),
    ("sedinte", r"sedint|convoc|ordin\w+.de.zi"),
    ("dispozitii", r"dispozitii|autoritatii?.executiv"),
    ("urbanism", r"urbanism|certificat\w*.de.urb|autorizati\w*.de.constr|\bpuz\b|\bpud\b"),
    ("angajari", r"concurs|angajar|carier|posturi"),
    ("contracte", r"contracte|achiziti"),
    ("mol", r"monitorul?.oficial"),
    ("video", r"inregistrar\w*.*(sedint|video)|sedinte.*(video|online|live)"),
]
NU = re.compile(r"facebook|youtube|twitter|instagram|/feed|share=|\?replytocom|wp-login|logout|mailto|google\.", re.I)


def tipul(t, u):
    n = norm(t) + " | " + norm(urlparse(u).path + "?" + urlparse(u).query).replace("-", " ").replace("_", " ")
    return next((k for k, r in SECT if re.search(r, n)), None)


def sablon(u):
    p = urlparse(u)
    return re.sub(r"\d+", "9", p.path)[:70] + ("?" + re.sub(r"\d+", "9", p.query)[:40] if p.query else "")


class Harta:
    def __init__(self, baza):
        self.baza, self.ses, self.citite = baza, Sesiune(delay=0.8), 0
        self.gazda = ".".join((urlparse(baza).hostname or "").split(".")[-2:])
        self.rob = urllib.robotparser.RobotFileParser()
        try:
            r = self.ses.s.get(urljoin(baza, "/robots.txt"), timeout=15)
            L = randuri_robots(r.text) if r.status_code == 200 else []
        except requests.RequestException:
            L = []
        self.rob.parse(L)

    def ia(self, u):
        if not self.rob.can_fetch(config.USER_AGENT, u):
            print("   robots.txt nu permite:", u)
            return None
        self.citite += 1
        try:
            return self.ses.html(u)
        except Exception as e:   # noqa: BLE001
            print("   !!", u[:150], type(e).__name__, str(e)[:110])
            return None

    def arata(self, k, u, meniu, amanunt=False):
        h = self.ia(u)
        if h is None:
            return []
        L = [x for x in citeste(h, u) if x[0] not in meniu]
        D = [x for x in L if DOC.search(x[0]) and not PERSONALE.search(norm(x[1] + x[3]))]
        P = [x for x in L if not DOC.search(x[0]) and not ALTELE.search(x[0]) and not NU.search(x[0]) and (urlparse(x[0]).hostname or "").endswith(self.gazda)]
        ani = Counter(re.findall(r"(?<!\d)20[012]\d(?!\d)", " ".join(x[1] + " " + x[0] for x in L)))
        print(f"-- [{k}] {u[:170]} | {len(h) // 1024} KB, {len(D)} doc, {len(P)} leg., ani {dict(sorted(ani.items())[-6:])}",
              "| iframe " + str(re.findall(r"<iframe[^>]+src=[\"']([^\"']+)", h)[:2]) if "<iframe" in h else "")
        for x in ([D[0], D[len(D) // 2], D[-1]] if len(D) > 2 else D)[: 6 if amanunt else 3]:
            print("     doc:", fara_rest(x[1])[:90], "| titlu:", x[2][:40], "| rând:", fara_rest(x[3])[:110], ">", x[0][-110:])
        C = Counter(sablon(x[0]) for x in P)
        for s, n in C.most_common(7 if amanunt else 4):
            e = next(x for x in P if sablon(x[0]) == s)
            if n > 1 or tipul(e[1], e[0]):
                print(f"     {n}x {s} | ex.: {e[1][:80]} > {e[0][:150]}")
        return P


def oras(slug, baza):
    t0 = time.time()
    H = Harta(baza)
    h = H.ia(baza)
    print(f"\n######## {slug} {baza} {'NU RĂSPUNDE' if h is None else str(len(h) // 1024) + ' KB'}")
    if h is None:
        return
    M = citeste(h, baza)
    print("   generator:", re.findall(r"<meta[^>]+generator[^>]+content=[\"']([^\"']+)", h)[:2], "| legături:", len(M), "| wp:", "wp-content" in h,
          "| text:", " ".join(re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", h, flags=re.S).split())[:80] if len(M) < 15 else "")
    wp = False
    if "wp-content" in h or "wp-json" in h:
        try:
            C = H.ses.s.get(urljoin(baza, "/wp-json/wp/v2/categories"), params={"per_page": 100, "orderby": "count", "order": "desc", "_fields": "slug,count"}, timeout=40)
            if C.status_code == 200:
                wp = True
                print("   categorii WP:", " ".join(f"{x['slug']}:{x['count']}" for x in C.json() if x["count"])[:1500])
                T = H.ses.s.get(urljoin(baza, "/wp-json/wp/v2/types"), timeout=40).json()
                print("   tipuri WP:", " ".join(v.get("rest_base", k) for k, v in T.items() if not k.startswith(("wp_", "nav_", "attach", "elementor", "e-")))[:300])
            else:
                print("   wp-json:", C.status_code)
        except Exception as e:   # noqa: BLE001
            print("   wp-json:", type(e).__name__)
    meniu = {x[0] for x in M}
    coada, vazute, cate = [], {baza}, Counter()

    def pune(L, ad):
        for u, t, _s, _r in L:
            if u in vazute or DOC.search(u) or ALTELE.search(u) or NU.search(u) or not (urlparse(u).hostname or "").endswith(H.gazda):
                continue
            k = tipul(t, u)
            if k:
                vazute.add(u)
                coada.append((ad, k, u, t))
    pune(M, 1)
    print("   meniu:")
    for _a, k, u, t in coada[:60]:
        print(f"      {k}: {t[:60]} > {u[:140]}")
    while coada and H.citite < 32 and time.time() - t0 < 700:
        coada.sort(key=lambda x: (cate[x[1]] >= 4, x[0], cate[x[1]]))
        ad, k, u, t = coada.pop(0)
        if cate[k] >= 7:
            continue
        cate[k] += 1
        P = H.arata(k, u, meniu)
        if ad < 3:
            pune(P[:80], ad + 1)
    print(f"   ({H.citite} pagini, {int(time.time() - t0)} s, wp {wp})", flush=True)


if __name__ == "__main__":
    P = [a[1:] for a in sys.argv[1:] if a.startswith("+")]
    H = {}
    for u in P:
        g = urlparse(u).netloc
        H.setdefault(g, Harta(f"{urlparse(u).scheme}://{g}/"))
        H[g].arata("pagina", u, set(), True)
    for a in sys.argv[1:]:
        if not a.startswith("+"):
            s, u = a.split("=", 1)
            try:
                oras(s, u)
            except Exception as e:   # noqa: BLE001
                print("######## eroare", s, type(e).__name__, str(e)[:200])
