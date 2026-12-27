"""De ce găsim puține hotărâri pe un site: ce pagini a citit colectorul și ce legături are fiecare. Doar citește.

  python tools/exploreaza.py <lista: consilii-judetene|județ> <slug> [slug ...]
"""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector import national as n   # noqa: E402

for u in n.lista(sys.argv[1])["uat"]:
    if u["slug"] not in sys.argv[2:]:
        continue
    c = n.Colectare(u)
    vechi = c.ses.html
    P = []

    def html(url, vechi=vechi, P=P):
        r = vechi(url)
        P.append((url, len(r), n.citeste(r, url)))
        return r
    c.ses.html = html
    r = c.ruleaza()
    print("=====", u["nume"], r["stare"], r["pagini_citite"], "pagini, WP", r["wp_documente"], r["hcl_pe_ani"], f"{int(n.time.time() - c.t0)} s; în coadă: {len(c.coada)}")
    for url, k, L in P[:26]:
        d = [x for x in L if n.DOC.search(x[0])]
        print("--", url[:130], k, "car.,", len(L), "legături,", len(d), "documente", dict(Counter(n.R_AN.findall(" ".join(x[1] for x in L))).most_common(4)))
        for x in (d[:3] or [y for y in L if n.re.search("hotar|hcj|consil|sedin|monitor|deliber", n.norm(y[1] + " " + y[0]))][:7]):
            print("      ", x[1][:80], ">", x[0][-110:])

for url in (x for x in sys.argv[2:] if x.startswith("http")):   # o pagină anume: legături din mijlocul și din capul listei
    s = n.Sesiune(delay=0.5)
    try:
        h = s.html(url)
    except Exception as e:   # noqa: BLE001
        print("=====", url, type(e).__name__, str(e)[:150])
        continue
    L = [x for x in n.citeste(h, url) if x[1] or x[3]]
    print("=====", url, len(h), "car.,", len(L), "legături;", "iframe:", n.re.findall(r"<iframe[^>]+src=[\"']([^\"']+)", h)[:4], "json:", sorted(set(n.re.findall(r"[\"'](/?[\w/.-]*(?:api|ajax|json)[\w/.?=&-]*)[\"']", h)))[:8])
    k = len(L)
    simplu = n.re.sub(r"\s+", " ", n.re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", h, flags=n.re.S))
    print("    DATE:", [simplu[max(0, m.start() - 50):m.end() + 12] for m in n.re.finditer(r"20\d\d-\d\d-\d\d", simplu)][:5])
    for x in L[k // 2:k // 2 + 6] + L[int(k * .8):int(k * .8) + 4]:
        print("   ", repr(x[1][:110]), "| titlu:", x[2][:50], "| rând:", x[3][:300], ">", x[0][-170:])

CHEIE = n.re.compile(r"sedint|proiect|urbanism|autoriza|certificat|convoc|ordine|dispozi|buget|angaj|concurs|carier|achizi|contract|declarat|minut|proces|dezbat|transparen|monitor|hotar|consilier|comisi|video|live|transmis|inregistr|puz|pud")
for url in (x[6:] for x in sys.argv[2:] if x.startswith("meniu:")):   # legăturile utile din meniul unei pagini
    s = n.Sesiune(delay=0.5)
    try:
        h = s.html(url)
    except Exception as e:   # noqa: BLE001
        print("=====", url, type(e).__name__, str(e)[:150])
        continue
    print("===== meniu", url, len(h))
    v = set()
    for x in n.citeste(h, url):
        if x[0] not in v and CHEIE.search(n.norm(x[1] + " " + x[0])):
            v.add(x[0])
            print("   ", x[1][:75], ">", x[0][:170])

for url in (x[5:] for x in sys.argv[2:] if x.startswith("brut:")):   # forma unei pagini: robots.txt al gazdei și HTML-ul fără scripturi
    s = n.Sesiune(delay=0.5)
    try:
        rob = s.s.get(n.urljoin(url, "/robots.txt"), timeout=15)
        print("===== robots", url, rob.status_code, repr("\n".join(x for x in rob.text.splitlines() if x.strip() and not x.startswith("#"))[:900]) if rob.status_code == 200 else "")
        h = s.html(url)
    except Exception as e:   # noqa: BLE001
        print("=====", url, type(e).__name__, str(e)[:150])
        continue
    m = n.re.search(r"<(?:main|body)[^>]*>(.*)", h, n.re.S | n.re.I)
    c = n.re.sub(r"\s+", " ", n.re.sub(r"<(script|style|svg|nav|header|footer)\b.*?</\1>|<!--.*?-->|\s(?:class|style|data-[\w-]+|aria-[\w-]+|role|target|rel|width|height)=(\"[^\"]*\"|'[^']*')", "", m.group(1) if m else h, flags=n.re.S | n.re.I))
    print("===== brut", url, len(h), "->", len(c))
    for k in range(0, min(len(c), 6000), 1500):
        print("   ", c[k:k + 1500])
    i = len(c) * 2 // 3
    if len(c) > 9000:
        print("    [mai jos]", c[i:i + 2500])

for url in (x[4:] for x in sys.argv[2:] if x.startswith("scr:")):   # de unde își ia pagina rândurile: bucățile din scripturi care pomenesc o adresă de date
    s = n.Sesiune(delay=0.5)
    try:
        h = s.html(url)
    except Exception as e:   # noqa: BLE001
        print("=====", url, type(e).__name__, str(e)[:150])
        continue
    h = n.re.sub(r"<script[^>]*>[^<]{0,200}NREUM.*?</script>", "", h, flags=n.re.S)
    print("===== scripturi", url, len(h), n.re.findall(r"<script[^>]+src=[\"']([^\"']+)", h)[-12:])
    for m in list(n.re.finditer(r"(?i)[\"']?ajax[\"']?\s*:|dataSrc|\bfetch\(|\.ajax\(|columns[\"']?\s*:", h))[-1:]:
        print("   ", n.re.sub(r"\s+", " ", h[max(0, m.start() - 100):m.end() + 5000]))

for url in (x[5:] for x in sys.argv[2:] if x.startswith("text:")):   # un fișier (JSON, JS), așa cum e
    s = n.Sesiune(delay=0.5)
    try:
        r = s.s.get(url, timeout=30, headers={"X-Requested-With": "XMLHttpRequest"})
        print("===== text", url, r.status_code, r.headers.get("content-type"), len(r.text), "\n   ", n.re.sub(r"\s+", " ", (r.text if len(r.text) < 9000 else r.text[:7000])))
    except Exception as e:   # noqa: BLE001
        print("=====", url, type(e).__name__, str(e)[:150])
