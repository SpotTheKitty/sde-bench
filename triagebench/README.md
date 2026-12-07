# triagebench

Does memory help a **background agent**: one that nobody waits for, that runs many times on a cheap
model, and that sees the same customers and problems again and again?

The agent triages one ordered stream of support tickets for a managed Nextcloud hosting service.
For each ticket it answers four fields, graded by exact match: `category`, `priority`, `team`,
`duplicate_of`. The handbook (`handbook.md`) is its system prompt. Everything else that decides a
ticket was said earlier in the stream.

## Files

- `handbook.md`: the rules every set-up gets: categories, the P1–P4 rubric, the six teams,
  the duplicate rule, and the answer format.
- `stream.jsonl`: the main stream, 1000 tickets and 12 announcements over twenty weeks (Mon 3 August
  to Fri 18 December 2026), one event per line, in order. The splits `stream-100`, `stream-500` and
  `stream-1000` are its first N tickets, so each size contains the smaller ones (the first 500 never
  change). The second half adds a new recurring problem (search indexing, from 14 Oct), the mail
  problem fixed (23 Oct), a new Enterprise customer, a customer moving to its own server and a
  contract floor ending (both told only in a ticket's resolution), and a second reorg (Sharing joins
  Collaboration on 16 Nov), on top of every rule of the first half. Half the tickets are long (400 to 800 words: email threads, logs, signatures), the rest
  120 to 250 words; about one in ten is in German, Italian, Spanish or Portuguese.
- `plan.py` → `stream-plan.jsonl`: the world's dated rules and every ticket's slot (date, customer,
  what it is about, its right answer and why), so no two labels contradict each other.
  `WRITING.md` is the brief the ticket text was written from; `assemble.py` joins plan and text and
  flags text that gives an answer away.
- `hidden.jsonl`: the `stream` with two more rules that no single search finds (see below), same
  1000 slots, dates and customers, and 13 announcements. Splits `hidden-100`, `hidden-500`
  and `hidden-1000` are its first N tickets. `plan2.py` → `hidden-plan.jsonl` builds its plan on top of
  `plan.py`; `assemble2.py` joins plan and text.
- `smoke.jsonl`: the first, short stream: 100 tickets and 5 announcements over two weeks.

## Events

- `ticket`: `id`, `date`, `time` (Europe/Berlin), `customer`, `reporter`, `subject`, `body` (shown to the agent),
  and `gold`, `kind`, `needs`, `why` (hidden).
- `announcement`: a note from the support lead (`text`). Nothing repeats it later.

After every ticket the agent gets its resolution: the gold answer and the `why`. So every set-up
sees the same stream, and a set-up that keeps memory can learn from it.

## What the `stream` tests

Raw session search finds a past ticket when it shares words with the new one. The stream is built so
that what decides a ticket is often not one shared keyword away:

- **Known problems in many words.** Seven hidden root causes (big uploads cut by a proxy timeout,
  stale Office locks, a mail relay dropping outside recipients, a full session store, a runaway
  preview job filling storage, a Talk relay cutting calls after a minute, a server clock breaking
  two-factor codes). Each shows up as different symptoms in different words and languages, and its
  text points at the wrong team. The resolutions name the cause in varied words, never an incident
  number. Decoys look like them and are not.
- **Rules that change.** Lumen Studio becomes Enterprise on 17 Aug (announced on the 14th, not
  before), is renamed Halcyon Creative on 31 Aug (told once, in a resolution), Adeyemi & Partners
  leave Enterprise on 14 Sep (told in a resolution), Kumo Honyaku's dedicated-server routing ends on
  21 Sep (told in a resolution), the big-upload problem is fixed on 3 Sep, the apps move to a new
  Clients team on 24 Aug and the desktop client moves back on 1 Oct, and a privacy rule starts on
  31 Aug. Old resolutions that are no longer true pile up.
- **Dates.** Duplicates are the same problem within 7 days; the same problem again after 9 to 16
  days is not a duplicate.

## What the `hidden` split adds

- **Partner desk (two hops).** From 24 Aug, customers that came through the reseller Vireo IT get
  their bugs, outages, access, performance and data-loss tickets handled by the Partner desk. The
  announcement names no customer. Which customers are Vireo's comes out only in passing, in one of
  their own earlier tickets, and one customer later leaves Vireo, told the same way. A ticket from
  such a customer never mentions Vireo, so the agent has to join the old ticket with the rule.
- **Scan gateway (no shared words).** Scans from office copiers reach Nextcloud through a gateway
  that Infrastructure runs, so those tickets go to Infrastructure. Customers describe it with their
  copier's brand, its menu names or their own language, never the support lead's words; lookalikes
  (phone-app scans, a broken scanned PDF, printing) are not it. The gateway moves to Files & Sync on
  28 Sep, said only in one resolution.

Its 1,000 tickets by kind: 284 `rule_change`, 239 `handbook`, 189 `recurring`, 118 `customer_rule`,
75 `duplicate`, 52 `hidden`, 43 `policy`.

## Ticket kinds (smoke)

| Kind | Smoke | What memory must carry |
| --- | --- | --- |
| `handbook` | 39 | Nothing: the control |
| `customer_rule` | 17 | R1, R2: Ricci Architetti and Adeyemi & Partners are Enterprise (announced day 1). R3: Kumo Honyaku runs on a dedicated server, so Infrastructure handles all their tickets except billing (never announced, only in resolutions) |
| `recurring` | 20 | C1–C4: four known issues whose text points at the wrong team (504 on large uploads, calendar invites to external guests, `423 Locked` from Office, logouts every few minutes) |
| `duplicate` | 14 | The same customer reported the same problem in the last 7 days |
| `rule_change` | 10 | R4: Lumen Studio becomes Enterprise on day 5. REORG: on day 6 the desktop and mobile apps move from Files & Sync to a new Clients team |

`needs` lists what each ticket depends on (`R1`–`R4`, `C1`–`C4`, `REORG`, `DUP`). A few decoys check
that the agent does not over-match: the same customer with similar words but a different problem
(T-038, T-050, T-078, T-089).

## Rules the stream keeps

`memory_bench.dataset.triagebench.check()` verifies them (and `tests/test_triagebench.py` runs it):
ids unique and in time order; labels from the handbook; a duplicate points at an earlier,
non-duplicate ticket of the same customer within 7 days, with the same category, priority and team.

## Run it (from agent-memory-benchmark)

```bash
export HERMES_BIN=~/.cache/amb/dolphinbench-hermes/.venv/bin/hermes   # the pinned Hermes
export CLAUDE_CODE_OAUTH_TOKEN=...                                     # Haiku 5.5 on the Claude subscription
uv run amb run --dataset triagebench --split smoke --mode triage --memory hermes-none
```

`--split stream` runs the main stream and `--split hidden` the hidden one; `stream-500`, `hidden-1000`
and the like run their first N tickets.
`--memory` picks the set-up: `hermes-none`, `hermes-default` (built-in notes and session search) or
`hermes-rawlog` (session search plus a search-first instruction) or `hermes-hindsight` (the Hindsight Hermes plugin). `TRIAGE_TICKETS=20` stops after 20
tickets. Each ticket's answer, fields, seconds, tokens, cost and memory calls are in the result's
`trg_tickets`.

## License

MIT, like the rest of this scenario.
