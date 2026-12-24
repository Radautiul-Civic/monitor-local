"""Exemplele din „Învață pe viu” (site/assets/civic.js), calculate pe datele publicate, fără să deschidă site-ul.
   python tools/proba_invata.py cluj/turda ilfov/otopeni   sau   python tools/proba_invata.py 10   (alese la întâmplare)
Arată exemplul fiecărei întrebări și hotărârile din fișa de lecție: se citesc cu ochiul, pentru nume de persoane, subiect nepotrivit sau titluri stricate."""
import json
import os
import random
import subprocess
import sys

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
from monitor_colector.intern_ftp import Intern  # noqa: E402
from monitor_colector.uat_intern import _slug as fara  # noqa: E402

JS = """
global.window={};global.document={addEventListener(){},getElementById(){return null}};const A=process.argv[1]+"/site/assets/";
require(A+"titlu.js");require(A+"teme.js");require(A+"civic.js");require(A+"localitate.js");const C=window.Civic,R=JSON.parse(require("fs").readFileSync(0));
if(R.liste){const L=R.liste,S=R.sed||{};if((L.hcl||[]).length)R.hcl=L.hcl.map(h=>[h.nr,h.an,h.data,h.titlu,h.pagina||h.pdf]);if((L.pv||[]).length)R.pv=L.pv.map(p=>[p.data,p.titlu,p.pagina||p.pdf]);
 if((L.proiecte||[]).length)R.proiecte=L.proiecte.map(p=>[p.postat,p.titlu,p.pagina||p.pdf]);if((S.urmatoare||[]).length)R.sedinte=S.urmatoare.map(x=>[x.data,x.ora,"",x.pagina]);}
const D=C.date(R),t=s=>s.replace(/<[^>]+>/g,"");console.log("##",R.nume,"| hotărâri",(R.hcl||[]).length,"| bune de exemplu",D.H.length,"| consilieri",D.cons);
const Z=window.Localitate.cifre(R),u=window.Localitate.surpriza(Z);console.log("   anul |",Z.an,"profil",Z.profil,"| hotărâri",Z.n,"ultima nr.",Z.max,"cu dată",Z.cuD,"| teme",JSON.stringify(Z.teme),"| luni",Z.luni.join(","),"| pv",Z.pv,"| știai |",u&&u[1]+": "+u[0].t);
if(!D.H.length)(R.hcl||[]).slice(0,4).forEach(h=>console.log("   titluri |",JSON.stringify(h).slice(0,260)));
C.S.forEach(s=>{const x=t(s.l(D));if(x&&s.k!=="cine")console.log("  ",s.k,"|",x)});
(C.lectie(D,"").match(/<ol>.*?<\\/ol>/)||[""])[0].split("</li>").forEach(x=>{if(t(x))console.log("   lecția |",t(x))});
"""


def main(cer):
    if len(cer) == 1 and cer[0].isdigit():
        with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
            J = [j["slug"] for j in json.load(f)["judete"] if j["slug"] != "consilii-judetene"]
        n, cer = int(cer[0]), []
        for j in random.sample(J, min(n, len(J))):
            with open(os.path.join(RAD, "surse", "judete", j + ".json"), encoding="utf-8") as f:
                cer.append(j + "/" + random.choice([u for u in json.load(f)["uat"] if (u.get("alegatori") or 0) > 4000 or j == "bucuresti"])["slug"])
    with Intern() as I:
        M = {(fara(u["judet"]), fara(u["nume"])): u["slug"] for u in (I.json("accessinfo/uat/index.json", None) or {}).get("uat") or []}
        for c in cer:
            j, s = c.split("/")
            r = I.json(f"accessinfo/judete/date/{j}/loc/{s}.json", None)
            if not r:
                print("##", c, "fără date")
                continue
            r["inrolat"] = r.get("inrolat") or M.get((j, fara(r["nume"])))
            if r["inrolat"]:
                b = "date" if r["inrolat"] == "radauti" else f"accessinfo/uat/{r['inrolat']}/date"
                r["liste"], r["sed"] = I.json(f"{b}/liste.json", None), I.json(f"{b}/sedinte.json", None)
            print(subprocess.run(["node", "-e", JS, RAD], input=json.dumps(r), capture_output=True, text=True, check=True).stdout, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or ["10"])
