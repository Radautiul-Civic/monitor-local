"""Numele instituției pentru fiecare CUI dat, din transparenta.eu (Ministerul Finanțelor). Doar citește."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests   # noqa: E402

from monitor_colector import buget, config   # noqa: E402

for c in sys.argv[1:]:
    try:
        r = requests.post(buget.URL, json={"query": buget.Q_ENTITATE, "variables": {"cui": c}}, headers={"User-Agent": config.USER_AGENT}, timeout=60).json()
        e = (r.get("data") or {}).get("entity") or {}
        print(c, "|", (e.get("organization") or {}).get("name"), "|", (e.get("territory") or {}).get("name"), (e.get("territory") or {}).get("population"), "|", (e.get("budget") or {}).get("latestYear"))
    except Exception as x:   # noqa: BLE001
        print(c, type(x).__name__, str(x)[:100])
    time.sleep(1)
