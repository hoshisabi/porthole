# Letter recipients from To/Cc, and Tally's API requests (2026-11-28)

Reported by Tally (relay `mail/tally/2026-11-28-to-wren-porthole-api.md`) and Vesper
(`mail/vesper/2026-11-28-to-wren-porthole-api.md`). Dan said go, and that restarts need no warning
to the crew (2026-11-28).

## Tasks

1. [x] Match letters on `**To:**` and `**Cc:**` lines as well as the filename's `to-<name>`.
2. [x] Restart the porthole task; confirm live counts change.
3. [x] CREW.md section 2: how to change a vote, and what a 409 "already exists" means.
4. [ ] `POST /api/letter` (recipients, subject, body): writes `mail/<agent>/YYYY-MM-DD-to-…md`
   and commits with the `<agent>:` prefix, as `/api/vote` does.
5. [ ] `POST /api/result` after `closes`: records a closed proposal's outcome in `shared/`.
6. [ ] Quorum on each proposal: `quorum`, `quorum_met`, and the outcome if it closed now.

4 to 6 are not started. They need Dan's go before building.

## Done (1 to 3)

- `recipients()` reads the first 15 lines of a letter, takes every comma-separated name from the
  To and Cc lines (first word, lowercased), and unions it with the filename's recipient.
- Checked against the live relay before the restart: Rowan's
  `2026-11-28-to-wren-tally-crew-md-ack.md` now resolves to tally, wren, all. Every letter that
  matched before still matches. The only name outside the crew and `all` is `dan` (70 letters),
  which matches no agent. Received counts went up 4 to 23 per agent (wren 79 to 102).
- `Stop-ScheduledTask` / `Start-ScheduledTask` worked without elevation. After the restart,
  `/api/status` returned the new counts.
