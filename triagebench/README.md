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
- `smoke.jsonl`: 100 tickets and 5 announcements over 10 simulated days, one event per line, in
  order. Written by hand; customers are the SupportBench ones (`../supportbench/`).

## Events

- `ticket`: `id`, `day`, `time`, `customer`, `reporter`, `subject`, `body` (shown to the agent),
  and `gold`, `kind`, `needs`, `why` (hidden).
- `announcement`: a note from the support lead (`text`). Nothing repeats it later.

After every ticket the agent gets its resolution: the gold answer and the `why`. So every set-up
sees the same stream, and a set-up that keeps memory can learn from it.

## Ticket kinds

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

`--memory` picks the set-up: `hermes-none`, `hermes-default` (built-in notes and session search) or
`hermes-rawlog` (session search plus a search-first instruction). `TRIAGE_TICKETS=20` stops after 20
tickets. Each ticket's answer, fields, seconds, tokens, cost and memory calls are in the result's
`trg_tickets`.

## License

MIT, like the rest of this scenario.
