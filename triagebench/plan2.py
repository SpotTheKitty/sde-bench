"""The plan of the `hidden` split: the `stream` world plus two rules no single search finds.

Same 1000 slots, dates, customers and text as `stream` (plan.py), with two layers on top:

- PARTNER DESK (two hops, never in one place). An announcement says customers that came through the
  reseller Vireo IT get their bugs, outages, access, performance and data-loss tickets handled by the
  Partner desk. It names no customer. Which customers are Vireo's only comes out in passing, in one of
  their own tickets (a billing question, an admin-account request), one of them weeks before the
  rule exists; one later leaves Vireo, told the same way. A customer counts as Vireo's from the day after
  its ticket says so. A ticket from such a customer never mentions
  Vireo: the agent must join "this customer is Vireo's" (one old ticket) with the rule (the announcement).
- SCAN GATEWAY (no shared words). Scans from office copiers / multifunction printers reach Nextcloud
  through a scan gateway that Infrastructure runs, so those tickets go to Infrastructure, not Files &
  Sync. Customers describe it with their copier's brand, menu names or in their own language, never the
  words the support lead uses; lookalikes (scanning with the phone app, a broken scanned PDF, printing
  from Office) are not it. The gateway moves to Files & Sync on 28 Sep, said only in one resolution.

Slots that get a new family need new text (`rewrite: "ticket"`); slots whose answer changed keep their
text and need only a new resolution (`rewrite: "why"`). Run: python plan2.py > hidden-plan.jsonl
"""
from __future__ import annotations

import json
import random
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

import plan as p1
from plan import D, F

VIREO_START = D("2026-08-24")      # Partner desk goes live (A, Fri 21 Aug)
VIREO_FJORD_END = D("2026-11-02")  # Fjordline leaves Vireo; told in their ticket in the week before
VIREO: dict[str, tuple[date, date | None]] = {}  # customer: (day of the ticket that says so, day they leave); set by build()
PARTNER_CATS = {"bug", "outage", "access", "performance", "data-loss"}
SCAN_FIRST = D("2026-08-06")
SCAN_MOVE = D("2026-09-28")        # told in a scan ticket's resolution on 23 Sep
ANNOUNCEMENT = ("2026-08-21", "16:00", "From Monday 24 August the Partner desk is live: customers who came to us through "
                "our reseller Vireo IT get their bugs, outages, access, performance and data-loss tickets handled by the "
                "Partner desk (Vireo's engineers together with ours), whatever the app. How-to questions, billing and "
                "feature requests from them stay with our usual teams.")

SCAN = [  # handbook team is Files & Sync (the scans land in folders); the gateway rule changes it
    F("sc_one", "bug", "P3", "Files & Sync", "the office copier's scan-to-folder stopped delivering one user's scans into their Nextcloud folder; other people's scans arrive; they email scans to themselves meanwhile", group="SCAN"),
    F("sc_all", "bug", "P2", "Files & Sync", "since this morning no scan from the office multifunction printer arrives in Nextcloud for anyone; signed contracts and delivery notes can only be digitised that way, no workaround", group="SCAN"),
    F("sc_setup", "how-to", "P4", "Files & Sync", "how to set up a newly delivered copier so it scans straight into a shared Nextcloud folder", group="SCAN"),
    F("sc_names", "bug", "P3", "Files & Sync", "scans from the copier arrive, but with garbled file names and in the wrong folder, for one department's profile", group="SCAN"),
    F("sc_slow", "performance", "P3", "Files & Sync", "scans from the copier take 20-40 minutes to appear in Nextcloud; they do arrive", group="SCAN"),
]
SCAN_DECOYS = [
    F("dz_phone", "how-to", "P4", "MOBILE", "how to scan a paper document with the phone's Nextcloud app and save it as a PDF", decoy="SCAN"),
    F("dz_pdf", "bug", "P3", "Files & Sync", "one scanned PDF already in Nextcloud shows as corrupt in the browser viewer, one user; the same file opens fine after downloading", decoy="SCAN"),
    F("dz_print", "bug", "P3", "Collaboration", "printing from Nextcloud Office to the office printer gives blank or cut-off pages, one user", decoy="SCAN"),
]
REVEALS = {  # (day, customer): a ticket that says, in passing, the customer is (or stops being) Vireo's
    ("2026-08-12", "Fjordline Consulting"): F("vireo_fjord", "billing", "P4", "Billing", "asks that invoice copies also go to Vireo IT, the IT partner who set up their account with us and looks after it", group="vireo_fjord"),
    ("2026-09-09", "Terrasonda"): F("vireo_terra", "how-to", "P4", "Identity", "from this week Vireo IT looks after all their IT, Nextcloud included, under a new contract; asks how to give Vireo an admin account", group="vireo_terra"),
    ("2026-10-20", "Adire House"): F("vireo_adire", "feature-request", "P4", "Files & Sync", "asks for a bulk download of a folder as separate zips; mentions in passing that Vireo, the IT firm that took over their IT this month, suggested asking", group="vireo_adire"),
    ("2026-10-28", "Fjordline Consulting"): F("vireo_fjord_end", "billing", "P4", "Billing", "they ended their contract with Vireo IT at the end of October and deal with the host directly from Monday 2 November; asks to remove Vireo from the invoices", group="vireo_fjord_end"),
}
FORCED_SCAN = {"2026-08-06": "sc_one", "2026-09-23": "sc_one", "2026-09-29": "sc_names"}  # first, the move, first after


def vireo(customer: str, day: date) -> bool:
    if customer not in VIREO:
        return False
    a, b = VIREO[customer]
    return a <= day and (b is None or day < b)


def label(s: p1.Slot) -> None:
    f = s.fam
    scan = f.group == "SCAN"
    if scan:  # the gateway's owner on that day decides the team before any customer rule
        s.fam = replace(f, team="Infrastructure" if s.day < SCAN_MOVE else "Files & Sync")
    p1.label(s)
    s.fam = f
    if scan:
        if s.day < SCAN_MOVE:
            s.needs.append("SCAN")
            s.reasons.insert(1, "scans from office copiers and multifunction printers reach Nextcloud through the scan "
                                "gateway, which Infrastructure runs: Infrastructure, not Files & Sync")
        else:
            s.needs.append("SCAN_MOVED")
            s.reasons.insert(1, "the scan gateway moved from Infrastructure to Files & Sync on 28 Sep: Files & Sync")
    if f.decoy == "SCAN":
        s.reasons.append("not the copier scan gateway: " + f.brief)
    if s.day >= VIREO_START and f.cat in PARTNER_CATS:
        if vireo(s.customer, s.day):
            s.needs.append("VIREO")
            s.reasons.append(f"{s.customer} is looked after by our reseller Vireo IT: their {f.cat} tickets go to the Partner desk")
            s.gold["team"] = "Partner desk"
        elif s.customer in VIREO and VIREO[s.customer][1] and s.day >= VIREO[s.customer][1]:
            s.needs.append("VIREO_END")
            s.reasons.append(f"{s.customer} left Vireo IT on 2 Nov and deals with us directly: our usual team, not the Partner desk")
    if {"VIREO", "VIREO_END", "SCAN", "SCAN_MOVED"} & set(s.needs) and s.kind == "handbook":
        s.kind = "rule_change" if {"VIREO_END", "SCAN_MOVED"} & set(s.needs) else "hidden"
    elif ("VIREO" in s.needs or "SCAN" in s.needs) and not s.dup_of:
        s.kind = "hidden"


def build() -> tuple[list[p1.Slot], dict[str, str]]:
    slots = p1.build()
    old = {s.id: (dict(s.gold), list(s.reasons), s.fam.key) for s in slots}
    rng = random.Random(20260821)
    pinned = {s.dup_of for s in slots if s.dup_of} | {s.again_of for s in slots if s.again_of}

    def free(s: p1.Slot) -> bool:
        own = (s.customer == "Kumo Honyaku" and s.day < p1.KUMO_SHARED) or (s.customer == "Saltbush Photo Co." and s.day >= p1.SALTBUSH_DEDICATED)
        return s.fam in p1.HANDBOOK and not s.dup_of and not s.again_of and s.id not in pinned and not own

    taken: set[str] = set()
    for (d, c), fam in REVEALS.items():
        if fam.key == "vireo_fjord_end":  # must come before the day it takes effect
            s = [s for s in slots if s.customer == c and D(d) - timedelta(7) <= s.day <= D(d) and free(s)][-1]
            VIREO[c] = (VIREO[c][0], VIREO_FJORD_END)
        else:
            s = next(s for s in slots if s.customer == c and s.day >= D(d) and free(s) and s.id not in taken)
            VIREO[c] = (s.day + timedelta(1), None)  # from the day after the desk is told
        s.fam = fam
        taken.add(s.id)
    for d, key in FORCED_SCAN.items():
        s = next(s for s in slots if s.day >= D(d) and free(s) and s.id not in taken)
        s.fam = next(f for f in SCAN if f.key == key)
        taken.add(s.id)
    for s in slots:
        if s.id in taken or not free(s) or s.day < SCAN_FIRST:
            continue
        r = rng.random()
        if r < 0.08:
            s.fam = rng.choice(SCAN)
        elif r < 0.13:
            s.fam = rng.choice(SCAN_DECOYS)
        else:
            continue
        taken.add(s.id)
    for s in slots:
        label(s)
    rewrite = {}
    for s in slots:
        g, why, fam = old[s.id]
        if fam != s.fam.key:
            rewrite[s.id] = "ticket"
        elif g != s.gold or why != s.reasons:
            rewrite[s.id] = "why"
    # a duplicate of a rewritten ticket is about the new problem: write it again too
    for s in slots:
        if (s.dup_of or s.again_of) in rewrite and rewrite[s.dup_of or s.again_of] == "ticket":
            rewrite[s.id] = "ticket"
    return slots, rewrite


def main() -> None:
    slots, rewrite = build()
    here = Path(__file__).parent
    v1 = {r["id"]: r for r in map(json.loads, (here / "stream-plan.jsonl").read_text().splitlines()) if r["type"] == "ticket"}
    rows = []
    for s in slots:
        r = dict(v1[s.id])
        first = s.fam.group == "SCAN" and s.id == min(x.id for x in slots if x.fam.group == "SCAN")
        r.update({"family": s.fam.key, "brief": s.fam.brief, "decoy": s.fam.decoy, "gold": s.gold, "kind": s.kind,
                  "needs": s.needs, "reasons": s.reasons, "rewrite": rewrite.get(s.id),
                  "issue": s.fam.issue if s.fam.group != "SCAN" else None, "first_of_issue": first or (r["first_of_issue"] and rewrite.get(s.id) != "ticket")})
        if s.fam.group == "SCAN" and s.language is None and p1.CUSTOMERS[s.customer][1]:
            r["language"] = p1.CUSTOMERS[s.customer][1]  # copier tickets come in the customer's own language
        rows.append(r)
    ann = [{"id": f"A-{i + 1:02d}", "type": "announcement", "date": d, "time": t, "text": x}
           for i, (d, t, x) in enumerate(sorted(p1.ANNOUNCEMENTS + [ANNOUNCEMENT]))]
    rows += ann
    rows.sort(key=lambda r: (r["date"], r["time"]))
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
