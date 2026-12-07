# How the `stream` tickets are written

`plan.py` fixes every ticket's date, customer, reporter, what it is about (`brief`) and its right
answer (`gold`, with `reasons`). A writer turns each planned slot into the text a help desk would
really receive: a `subject`, a `body`, and the support lead's resolution note (`why`). This file is
the brief every writer follows.

## The world

A managed Nextcloud hosting company (Files, Photos, desktop and mobile sync apps, share links, Talk,
Calendar, Contacts, Deck, Nextcloud Office). Its customers are small and mid-size firms; the person who
writes is usually the customer's office manager, IT person or owner. Agents never reply; a triage
agent only labels each ticket.

## The ticket (subject and body)

- **Write what the customer would write.** They see symptoms, never causes. Never name a team, never
  say "known issue", never explain what is broken on the server, never use an incident number.
- **Make the labels decidable by the handbook from the text alone** (`handbook.md`): what kind of
  problem it is (`gold.category`) and its impact (`reasons[0]` says the handbook priority before any
  rule): how many people are affected (one user / a few / a whole team or company), whether there is
  a workaround, whether it is down, broken, slow, or a question. State impact plainly somewhere in
  the body, even in a long one. Never state a priority.
- **Never hint at the hidden rules.** Do not say the customer is Enterprise, has a dedicated server,
  an SLA, or anything else from `reasons` beyond the handbook-level facts. After 31 August, Lumen
  Studio is called Halcyon Creative: their tickets never mention Lumen.
- **Vary the words.** Tickets about the same known problem (`issue`) come from different people who
  describe it in their own words: never reuse a distinctive phrase across tickets of one problem (one
  says "gateway timeout", another "the progress bar reaches the end and then it says it failed",
  another quotes an error in Spanish). Use different file names, numbers, apps and situations.
- **A decoy** (`decoy` set) looks like that known problem but is not. Make the facts that separate it
  clear (small files fail too; the phone is lost; the share is view-only; they really did upload
  400 GB).
- **Length.** `mid`: 120 to 250 words. `long`: 400 to 800 words, the way long tickets really look:
  an email thread with quoted earlier messages between colleagues, a forwarded chain, a pasted log or
  error dump, a long signature with a legal disclaimer, small talk, details that turn out not to
  matter. The real problem may sit in the middle. Still one ticket about one problem.
- **Language.** If `language` is set, write the subject and body in that language (the resolution
  stays English). Otherwise English; non-native writers may write imperfect English.
- **Dates.** The ticket arrives on `date` at `time` (Europe/Berlin). Anything the body says about
  when things happened must fit ("since Monday", "yesterday afternoon"); never write a date later
  than the ticket's.
- **Duplicates** (`duplicate_of` set, written after the original, whose text you are given): the
  same customer reports the same problem again within the week, usually a different person or a
  follow-up ("still broken", "my colleague wrote about this on Tuesday"). Same underlying problem and
  facts, new words. Do not quote the original ticket's id.
- **Same problem again** (`again_of` set, original text given): it happens again more than a week
  later. The writer may say it happened before ("like two weeks ago"); it is a new ticket.

## The resolution note (`why`)

The support lead's note sent after the ticket: one to three sentences, plain and a little terse, the
way a busy lead writes. It explains the answer from `reasons`: why this category and priority, why
this team, and any rule used (Enterprise, an arrangement for this customer, a team change, a known
problem). It must be enough for someone to apply the same rule next time.

- For the first ticket of a known problem (`first_of_issue`) and for the slots that carry a rule
  nobody announces (`family` kumo_intro, nordlys_intro, rename, downgrade, kumo_move, saltbush_move, nordlys_end), state the rule
  fully and clearly.
- After that, refer to the known problem in your own words, differently each time (the cause, an
  effect, a nickname the team uses, "same as last week's" ...). Never an incident number.
- Never contradict `gold` or `reasons`.

## Output

One JSON object per line, in the order of the slots: `{"id": "T-001", "subject": "...", "body":
"...", "why": "..."}`. Newlines in the body as `\n`.

## The `hidden` split (plan2.py)

Same tickets as `stream`, with some slots rewritten for two rules no single search finds.

- **Copier scans** (`family` sc_*): scans from an office copier or multifunction printer that should
  land in Nextcloud. Write what the office sees: the copier's brand and model (Kyocera, Ricoh, Canon,
  Konica Minolta, Brother, Sharp, Xerox ...), its button or menu names ("Scan to Folder", "Send",
  "Scan to Network", "Scan-to-SMB"), its error codes, the receptionist's words, in the customer's
  language if `language` is set. **Never** write "scan gateway", "gateway", "Infrastructure", or
  explain how scans travel. Every copier ticket uses different words and a different machine.
- **Lookalikes** (`decoy` SCAN): scanning with the phone app, a broken scanned PDF, printing from
  Office. Make clear it is not the copier sending scans.
- **Vireo** (`family` vireo_*): the ticket is about the `brief`'s main question; the Vireo fact
  appears in passing (one or two sentences in a long body, or in a forwarded mail or signature), as a
  customer would mention it. Do not make it the subject.
- **Resolutions for copier scans.** The first one (`first_of_issue`) and the one on 23 Sep state the
  rule fully in the lead's words: scans from copiers reach Nextcloud through the scan gateway that
  Infrastructure runs (23 Sep: still Infrastructure today, but the gateway moves to Files & Sync from
  Monday 28 Sep). Others are terse and vary ("copier scans, gateway: Infra", "scan box again"),
  and never name the brand the ticket used.
- **Resolutions for the Partner desk** (`reasons` mention Vireo): terse, a lead's shorthand
  ("Partner desk, Vireo account"). A reveal ticket's resolution notes the Vireo fact once in passing.
