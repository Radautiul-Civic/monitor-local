"""Ce cere un site public de la serverul lui când îl deschide un om: adresele cererilor JSON și forma răspunsului. Doar citește, o pagină pe adresă; cheile din cereri nu
ajung în jurnal (depozitul e public).
  python tools/proba_cereri.py <adresa> [...]
  „adresa>>Comuna_Agaș>>HOTĂRÂRI” apasă, pe rând, pe ce are textul dat (spațiile se scriu „_”) și spune ce a apărut."""
import json
import re
import sys

from playwright.sync_api import sync_playwright

UA = "MonitorLocal-Verificator/1.0 (+https://monitor.accessinfo.ro; Asociatia Radautiul Civic)"


def scurt(x, n=0):
    if isinstance(x, dict):
        return {k: scurt(v, n + 1) for k, v in list(x.items())[:30]} if n < 5 else "{...}"
    if isinstance(x, list):
        return [scurt(v, n + 1) for v in x[:2]] + ([f"... {len(x)}"] if len(x) > 2 else [])
    return x[:110] if isinstance(x, str) else x


with sync_playwright() as p:
    b = p.chromium.launch()
    for u in sys.argv[1:]:
        u, *pasi = u.split(">>")
        c = b.new_context(user_agent=UA, locale="ro-RO")
        g = c.new_page()
        print("=====", u, flush=True)

        def vazut(r):
            t = r.headers.get("content-type") or ""
            if r.request.resource_type in ("xhr", "fetch") or "json" in t:
                try:
                    j = json.dumps(scurt(r.json()), ensure_ascii=False)[:1800] if "json" in t else (r.text()[:500] if "text" in t else "")
                except Exception as e:   # noqa: BLE001
                    j = type(e).__name__
                h = {k: v[:60] for k, v in r.request.headers.items() if k.lower() in ("x-tenant", "tenant", "origin", "x-requested-with", "accept", "x-domain") or k.lower().startswith("x-")}
                print("  ", r.request.method, r.status, r.url[:300], h, re.sub(r"[0-9a-f]{8}-[0-9a-f\\-]{20,}|[A-Za-z0-9_\\-]{32,}", "[omis]", " ".join((r.request.post_data or "").split()))[:1500], "\n      ", j, flush=True)
        g.on("response", vazut)
        try:
            g.goto(u, wait_until="networkidle", timeout=45000)
        except Exception as e:   # noqa: BLE001
            print("  ", type(e).__name__, str(e)[:120])
        for x in pasi:
            try:
                g.get_by_text(x.replace("_", " "), exact=False).first.click(timeout=8000)
                g.wait_for_timeout(3500)
                print("   >> apăsat", x, "| adresa acum:", g.url, flush=True)
            except Exception as e:   # noqa: BLE001
                print("   >> nu merge", x, type(e).__name__, str(e)[:150])
        try:
            g.wait_for_timeout(2500)
            print("   butoane:", g.evaluate("[...document.querySelectorAll('a,button,[onclick],[ng-click]')].map(a => [(a.innerText||'').trim().slice(0,50), (a.getAttribute('href')||'').slice(0,90), (a.getAttribute('onclick')||a.getAttribute('ng-click')||'').slice(0,80)].join(' ~ ')).filter(x => x.length > 8).slice(0, 60)"))
            print("   text:", " ".join(g.inner_text("body").split())[:900])
            print("   legături:", g.evaluate("[...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')).filter(h => /hotar|registr|mol|categor|pdf|storage/i.test(h)).slice(0, 25)"))
        except Exception as e:   # noqa: BLE001
            print("  ", type(e).__name__)
        c.close()
    b.close()
