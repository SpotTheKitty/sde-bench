"""Build hidden.jsonl: the `stream` text, with the slots plan2.py rewrote taken from WRITTEN_DIR.

python assemble2.py WRITTEN_DIR   # every WRITTEN_DIR/*.jsonl: {"id", "subject", "body", "why"} or {"id", "why"}
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from assemble import KEEP, LEAKS

HERE = Path(__file__).parent
EXTRA = LEAKS.pattern.replace(r"privacy officer)", r"privacy officer|gateway|Partner desk)")


def main() -> None:
    import re
    leaks = re.compile(EXTRA, re.I)
    text = {r["id"]: r for r in map(json.loads, (HERE / "stream.jsonl").read_text().splitlines()) if r["type"] == "ticket"}
    new = {}
    for f in sorted(Path(sys.argv[1]).glob("*.jsonl")):
        for line in f.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                new.setdefault(r["id"], {}).update(r)
    out, problems = [], []
    for r in map(json.loads, (HERE / "hidden-plan.jsonl").read_text().splitlines()):
        if r["type"] == "announcement":
            out.append(r)
            continue
        t = dict(text[r["id"]])
        if r["rewrite"]:
            w = new.get(r["id"], {})
            if "why" not in w or (r["rewrite"] == "ticket" and "body" not in w):
                problems.append(f"{r['id']}: {r['rewrite']} not written")
                continue
            t.update({k: w[k] for k in ("subject", "body", "why") if k in w})
            if r["rewrite"] == "ticket":
                words = len(t["body"].split())
                lo, hi = (110, 270) if r["length"] == "mid" else (370, 900)
                if not lo <= words <= hi:
                    problems.append(f"{r['id']}: {r['length']} body has {words} words")
                for m in {m.group(0) for m in leaks.finditer(t["subject"] + "\n" + t["body"])}:
                    problems.append(f"{r['id']}: ticket text says {m!r}")
        e = {**r, **{k: t[k] for k in ("subject", "body", "why")}}
        out.append({k: e[k] for k in KEEP})
    (HERE / "hidden.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in out))
    print(f"{sum(e['type'] == 'ticket' for e in out)} tickets written to hidden.jsonl")
    print("\n".join(problems) or "no problems found")


if __name__ == "__main__":
    main()
