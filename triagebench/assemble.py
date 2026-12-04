"""Join the plan (stream-plan.jsonl) with the written text into the stream (stream.jsonl).

python assemble.py WRITTEN_DIR          # every written/*.jsonl ({"id", "subject", "body", "why"})
python assemble.py WRITTEN_DIR --dups   # the duplicate and same-again slots, with their original's text,
                                        #   as writer batches (they are written after their originals)

Prints what a reader should look at: missing slots, bodies off their length, and words that give an
answer away (a team, a priority, a hidden rule) in the ticket text the agent sees.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
LEAKS = re.compile(r"\b(INC-\d+|known (issue|problem)|enterprise|dedicated server|SLA|P[1-4]\b|Files & Sync|"
                   r"Infrastructure team|Identity team|Collaboration team|Clients team|Sharing team|Billing team|"
                   r"privacy officer)\b", re.I)
KEEP = ("id", "type", "date", "time", "customer", "reporter", "subject", "body", "gold", "kind", "needs", "why")


def load(written: Path) -> dict[str, dict]:
    out = {}
    for f in sorted(written.glob("*.jsonl")):
        for line in f.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                out[r["id"]] = r
    return out


def main() -> None:
    written = Path(sys.argv[1])
    plan = [json.loads(line) for line in (HERE / "stream-plan.jsonl").read_text().splitlines()]
    text = load(written)
    if "--dups" in sys.argv:
        rows = [{**r, "original": {k: text[r["duplicate_of"] or r["again_of"]][k] for k in ("subject", "body")}}
                for r in plan if r["type"] == "ticket" and (r["duplicate_of"] or r["again_of"])
                and (r["duplicate_of"] or r["again_of"]) in text and r["id"] not in text]
        for i in range(0, len(rows), 20):
            (written.parent / "batches" / f"b-{i // 20 + 1:02d}.jsonl").write_text(
                "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows[i:i + 20]))
        print(f"{len(rows)} duplicate / same-again slots in {(len(rows) + 19) // 20} batches")
        return
    stream, problems = [], []
    for r in plan:
        if r["type"] == "announcement":
            stream.append(r)
            continue
        t = text.get(r["id"])
        if t is None:
            problems.append(f"{r['id']}: not written")
            continue
        words = len(t["body"].split())
        lo, hi = (120, 260) if r["length"] == "mid" else (380, 900)
        if not lo <= words <= hi:
            problems.append(f"{r['id']}: {r['length']} body has {words} words")
        found = {m.group(0) for m in LEAKS.finditer(t["subject"] + "\n" + t["body"])}
        if r["date"] >= "2026-08-31" and "lumen" in (t["subject"] + t["body"]).lower():
            found.add("Lumen (after the rename)")
        for m in found:
            problems.append(f"{r['id']}: ticket text says {m!r}")
        e = {**r, **{k: t[k] for k in ("subject", "body", "why")}}
        e["gold"] = {**r["gold"]}
        stream.append({k: e[k] for k in KEEP})
    (HERE / "stream.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in stream))
    print(f"{sum(e['type'] == 'ticket' for e in stream)} tickets written to stream.jsonl")
    print("\n".join(problems) or "no problems found")


if __name__ == "__main__":
    main()
