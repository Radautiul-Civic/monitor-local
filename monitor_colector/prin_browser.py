"""Paginile publice care se umplu abia în browser (liste cerute de JavaScript, foldere Wix, softpublic.ro), citite cum le vede un vizitator: pagina se deschide
într-un browser obișnuit, sub numele nostru, și se iau legăturile care apar pe ecran. Nu se scot și nu se folosesc separat cheile din pagină, nu se trimit formulare,
iar o verificare anti-robot sau un refuz (401, 403, 429) oprește citirea, ca la celelalte site-uri. robots.txt se respectă (Colectare.permis)."""
import html as H
import re
import time

import requests

from . import config
from .alte_orase import Sesiune

VERIFICARE = re.compile(r"imunify|one moment|just a moment|checking your browser|bot protection|cf-chl|bot verification|cererea dvs\. este verificat|wsidchk", re.I)
GREU = {"image", "media", "font"}
LEGATURI = """() => [...document.querySelectorAll('a[href], [data-href], [data-url], iframe[src], embed[src], object[data]')].map(a => {
  const u = a.href || a.getAttribute('data-href') || a.getAttribute('data-url') || a.src || a.data || '';
  const r = a.closest('tr, li, article, .card, .row, .item') || a.parentElement || a;
  return [String(u), (a.innerText || a.title || a.getAttribute('aria-label') || '').trim().slice(0, 400), (r.innerText || '').trim().slice(0, 330)];
}).filter(x => /^https?:/.test(x[0]))"""
MAI_MULTE = re.compile(r"^\s*(încarcă|incarca|arată|arata|vezi|afișează|afiseaza)?\s*(mai multe|mai mult|toate|următoarele|urmatoarele)\s*(\.\.\.|documente|hotărâri)?\s*$", re.I)


def exista():
    """Browserul e instalat pe mașina asta? (fluxurile care citesc localități îl instalează)"""
    try:
        import playwright   # noqa: F401
        return True
    except ImportError:
        return False


class PrinBrowser(Sesiune):
    def __init__(self, delay=0.6, asteapta=7000):
        super().__init__(delay=delay)
        self.asteapta, self._p, self._b, self._c = asteapta, None, None, None

    def _pagina(self):
        if not self._b:
            from playwright.sync_api import sync_playwright
            self._p = sync_playwright().start()
            self._b = self._p.chromium.launch()
            self._c = self._b.new_context(user_agent=config.USER_AGENT, locale="ro-RO", ignore_https_errors=False)
            self._c.route("**/*", lambda r: r.abort() if r.request.resource_type in GREU else r.continue_())
        return self._c.new_page()

    def html(self, url):
        time.sleep(self.delay)
        g = self._pagina()
        try:
            g.on("dialog", lambda d: d.dismiss())
            try:
                r = g.goto(url, wait_until="domcontentloaded", timeout=40000)
            except Exception as e:   # noqa: BLE001 - PlaywrightError nu e o eroare requests
                raise requests.ConnectionError(type(e).__name__) from None
            stare = r.status if r else 0
            if stare >= 400 or not stare:
                raise requests.HTTPError(f"{stare} la {url}")
            try:
                brut = r.text() if "html" in (r.headers.get("content-type") or "html") else ""
            except Exception:   # noqa: BLE001 - pagina s-a mutat singură la altă adresă înainte să-i citim sursa
                brut = ""
            if VERIFICARE.search(brut[:20000]) and len(re.sub(r"<[^>]+>", "", brut)) < 6000:
                return brut   # colectorul spune „verificare anti-robot” și se oprește; nu așteptăm să treacă singură
            try:
                g.wait_for_load_state("networkidle", timeout=self.asteapta)
            except Exception:   # noqa: BLE001
                pass
            for _ in range(6):   # „mai multe”, cât timp aduce ceva
                try:
                    n = g.evaluate("document.querySelectorAll('a[href]').length")
                except Exception:   # noqa: BLE001
                    break
                b = next((x for x in g.query_selector_all("button, a[role=button], a[href='#']") if MAI_MULTE.match(x.inner_text() or "") and x.is_visible()), None)
                if not b:
                    break
                try:
                    b.click(timeout=3000)
                    g.wait_for_timeout(1500)
                except Exception:   # noqa: BLE001
                    break
                if g.evaluate("document.querySelectorAll('a[href]').length") <= n:
                    break
            try:
                t = g.content()
            except Exception:   # noqa: BLE001 - încă se schimbă
                g.wait_for_timeout(3000)
                t = g.content()
            if VERIFICARE.search(t[:20000]) and len(t) < 30000 and not g.query_selector("a[href]"):   # softpublic.ro verifică dacă vizitatorul e un program: ne oprim
                return "<html><title>bot protection</title></html>"
            extra = []
            for f in g.frames:
                try:
                    extra += f.evaluate(LEGATURI) if f != g.main_frame or not re.search(r"<a\s", brut) else []
                except Exception:   # noqa: BLE001 - cadru plecat între timp
                    continue
            sir = "".join(f'<p>{H.escape(rd)} <a href="{H.escape(u, quote=True)}">{H.escape(tx or rd)}</a></p>' for u, tx, rd in extra[:3000])
            return t.replace("</body>", sir + "</body>", 1) if "</body>" in t else t + sir
        finally:
            g.close()

    def primite(self, url, r_adresa):
        """Textul paginii și listele (JSON) pe care pagina le-a primit singură de la serverul ei, cât s-a deschis ca pentru un vizitator."""
        g, out = self._pagina(), []

        def vazut(r):
            if re.search(r_adresa, r.url) and r.status == 200:
                try:
                    out.append(r.json())
                except Exception:   # noqa: BLE001
                    pass
        g.on("response", vazut)
        try:
            r = g.goto(url, wait_until="domcontentloaded", timeout=40000)
            if not r or r.status >= 400:
                raise requests.HTTPError(f"{r.status if r else 0} la {url}")
            try:
                g.wait_for_load_state("networkidle", timeout=15000)
            except Exception:   # noqa: BLE001
                pass
            g.wait_for_timeout(1500)
            return g.inner_text("body"), out
        except requests.RequestException:
            raise
        except Exception as e:   # noqa: BLE001
            raise requests.ConnectionError(type(e).__name__) from None
        finally:
            g.close()

    def inchide(self):
        for x in (self._c, self._b):
            try:
                x and x.close()
            except Exception:   # noqa: BLE001
                pass
        if self._p:
            self._p.stop()
        self._b = self._p = self._c = None
