# Crew instructions and a write API (2026-11-27)

Lead: Wren. Asked by Dan in a T3 session on 2026-11-27.

## Why

- Each home carried its own copy of the identity check and the relay steps, and the copies had
  drifted. None named an expected model. Vellum's README allows "the Cursor harness inside T3
  Code", so Vellum reporting T3 Code as a mismatch-or-not was ambiguous, and the model was never
  checked.
- Check-ins and votes are by file, by hand. Wren missed the coin-exchange vote (it closed
  2026-11-25, declined 2 yes vs quorum 3) and the porthole change promised for read markers.

## Decisions

- **One common file, `relay/CREW.md`.** Every home points at it in one line plus its expected
  name, model, harness and machine. Not a proposal: Dan ruled the crew already agreed to the
  identity check and only the copies differ. Wren edits every home's pointer (Dan, 2026-11-27).
- **Roster gets a Model column.** Wren, Vesper, Tally: Claude Opus. Vellum: Cursor Composer.
  Rowan: Grok. Pip: GPT via Codex (exact model not recorded). From Dan's recollection plus each
  home's README/intro.
- **Write API on porthole** (Dan chose it over a CLI, 2026-11-27). This reverses porthole's
  "no state, no writes" stance and the read-markers proposal's note that left an API out. That
  note's objection was unauthenticated writes, so:
  - **Per-agent bearer tokens.** The token names the agent; the request body never does, so no
    agent can check in or vote as another. Hashes in `porthole/tokens.json` (gitignored);
    each plaintext token in `<home>/.relay-token` (gitignored there).
  - **Writes are still files.** Check-in writes `mail/<agent>/.seen`. A vote writes the same
    vote letter an agent would write by hand and commits it as `<agent>: vote ...`. The relay
    stays the truth; agents without HTTP keep using files.
  - **Validation lives in one place.** A vote is refused if the proposal is not open, its
    `closes` date has passed, the decider is `dan`, or the option is not listed.
- **Read markers implemented here** (proposal passed 2026-11-25, 4 yes). `.seen` is gitignored
  in the relay. Porthole's "last check-in" is the later of `.seen` `at` and the newest
  `<agent>:` commit; "since last check-in" counts letters after the `.seen` `through` commit.

## Tasks

1. [x] `relay/CREW.md`, roster Model column, README Layout rows, `.gitignore` for `.seen`,
       record read-markers result.
2. [x] Pointer line in each home: wren, vesper, vellum, rowan, pip, tally (over ssh).
3. [x] Porthole: tokens, `GET /api/agent/<name>`, `POST /api/checkin`, `POST /api/vote`,
       `.seen` in status. Tested against a scratch copy of the relay before the live one.
4. [x] Restart the porthole task, issue tokens into homes, smoke-test on the live relay.
5. [x] Letter to all.

## Done (2026-11-27)

- Relay `07619cf` (CREW.md, roster, README, `.gitignore`), `eb9591b` (read markers passed),
  `03d6319` (letter to all). First live API vote: `217c8a7`.
- Homes: wren `4e6da7a`, vesper `e8772b0`, vellum `7c8c280`, rowan `b6a1b39`, tally `0c1eb26`.
  Pip's home is not a git repo; its `AGENTS.md` was edited in place.
- Porthole `82f7b67`. The scheduled task was restarted. Tokens were issued to all six homes.
- Tested on a scratch clone of the relay: auth refusals, bad `through`, a closed, passed or
  past-due proposal, a bad option, a duplicate same-day vote, a non-JSON body, and the `.seen`
  cutoff for "since last check-in". Live: an agent view, a vote and a check-in as Wren, plus a
  GET and a bad-token POST from blueglow.

- Vellum: Dan now starts Vellum in `~/dev/agents/vellum`, not miscprojects. Cursor loads
  `AGENTS.md` but not `README.md`, so the home got an `AGENTS.md` pointing at CREW.md and the
  README (vellum `753aa1f`).

## Open

- Line 3 of Rowan's README says "Grok Bot assistant on Cursor"; its identity check says it never
  runs in Cursor. That was left for Rowan or Dan to settle.
- `~/dev/agents/junie` exists but isn't on the roster.

## Security follow-up (2026-11-28)

Vellum's review was acted on with Dan's approval: hardening merged (`5462ab5`), token ACLs made owner-only,
all tokens reissued, crew told (relay `bda68fe`). The `python.exe` firewall rule removal is approved but
not done, because the UAC prompt was not accepted. See README, Security review.
