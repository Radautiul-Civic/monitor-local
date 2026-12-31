"""„Cuvintele grele, explicate” (site/assets/termeni.js): titluri reale din căutarea națională, pentru proba regulilor.
   python tools/proba_termeni.py 4     scrie în jurnal cel mult 4 titluri din fiecare localitate și cele mai dese expresii din toată țara
Doar date publice, deja aflate în căutare (actele care numesc o persoană nu sunt acolo); nu deschide niciun site."""
import collections
import json
import os
import random
import re
import sys

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
from monitor_colector.intern_ftp import Intern  # noqa: E402
from monitor_colector.parse import norm  # noqa: E402


def main(cate):
    with Intern() as I:
        L = [x.split("\t") for x in I.citeste("accessinfo/judete/hotarari.dat").decode("utf-8", "replace").split("\n")]
    L = [x for x in L if len(x) >= 8]
    print("rânduri", len(L), flush=True)
    G, N = collections.defaultdict(list), collections.Counter()
    for x in L:
        G[x[1], x[2]].append(x)
        c = re.findall(r"[a-z]+", norm(x[6]))
        N.update({" ".join(c[i:i + n]) for n in (1, 2, 3) for i in range(len(c) - n + 1)})
    print("##N" + json.dumps(N.most_common(9000), ensure_ascii=False, separators=(",", ":")))
    random.seed(31)
    for k in sorted(G):
        for x in random.sample(G[k], min(cate, len(G[k]))):
            print("@@" + json.dumps([x[1], x[2], x[3], int(x[4] or 0), x[0], x[6]], ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main(int((sys.argv[1:] or ["4"])[0]))
