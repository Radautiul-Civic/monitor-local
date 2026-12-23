"""Imaginile de previzualizare (WhatsApp, Facebook) ale județelor: site/assets/og/<județ>.jpg, 1200x630, din ilustrațiile lor.
Rulare: python tools/og_judete.py [calea browserului]   (cere playwright)"""
import html
import json
import os
import sys

from playwright.sync_api import sync_playwright

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(RAD, "site", "assets")


def main():
    with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
        J = {j["slug"]: j["nume"] for j in json.load(f)["judete"]}
    J["romania"] = "România"
    os.makedirs(os.path.join(A, "og"), exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": sys.argv[1]} if len(sys.argv) > 1 else {}))
        g = b.new_page(viewport={"width": 1200, "height": 630})
        for s, n in J.items():
            t = "Ce se hotărăște la tine în localitate?" if s == "romania" else "Consiliile județene" if s == "consilii-judetene" else "București" if s == "bucuresti" else "Județul " + n
            st = f'<img src="file://{A}/embleme/{s}.png" style="height:120px">' if os.path.exists(f"{A}/embleme/{s}.png") else ""
            pag = f"""<!doctype html><meta charset=utf-8><style>@font-face{{font-family:N;src:url(file://{A}/fonts/nunito.woff);font-weight:600 800}}
body{{margin:0;width:1200px;height:630px;background:#dcebf8;font-family:N;color:#1f2328;position:relative;overflow:hidden}}img.p{{position:absolute;left:0;bottom:0;width:1560px;margin-left:-180px}}
.t{{position:absolute;left:64px;top:52px;display:flex;gap:30px;align-items:center}}h1{{margin:0;font-size:{66 if len(t) > 24 else 84}px;font-weight:800;line-height:1.05;max-width:1000px}}p{{margin:12px 0 0;font-size:32px;font-weight:600;color:#3d444b}}
.a{{position:absolute;right:44px;bottom:30px;background:#1c5cab;color:#fff;font-weight:800;font-size:30px;padding:12px 24px;border-radius:18px}}</style>
<img class=p src="file://{A}/img/judete/{s}.svg"><div class=t>{st}<div><h1>{html.escape(t)}</h1><p>Decizii, ședințe și știri din fiecare localitate</p></div></div><div class=a>accessinfo.ro</div>"""
            f = os.path.join(A, "og", ".pagina.html")
            with open(f, "w", encoding="utf-8") as h:
                h.write(pag)
            g.goto("file://" + f)
            g.wait_for_timeout(120)
            g.screenshot(path=os.path.join(A, "og", s + ".jpg"), type="jpeg", quality=78)
        os.remove(f)
        b.close()
    print(len(J), "imagini")


if __name__ == "__main__":
    main()
