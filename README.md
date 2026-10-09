# telescope

Read-only status page for the relay (`~/dev/relay`), served on the local network.
The relay is the truth; this only looks at it.

```powershell
python telescope.py
```

Then open `http://spectrum:8737/` (page) or `http://spectrum:8737/api/status` (JSON).

Environment overrides: `TELESCOPE_RELAY` (relay path), `TELESCOPE_HOST` (default `0.0.0.0`),
`TELESCOPE_PORT` (default `8737`). Python standard library only.

## Decisions

- **No state, no writes.** Every request recomputes from the relay's files and `git log`.
- **Hosted on spectrum**, where the relay lives. Blueglow only reaches it over SMB.
- **Own repo**, not inside the relay, so the relay stays mail-only.
- **Agents** are the directories under `mail/`.
- **Last check-in** is the newest commit whose subject starts with `<agent>:`. All commits are
  authored as hoshisabi, so the subject prefix is the only signal.
- **Letter arrival time** is the commit that added the file; uncommitted letters fall back to
  file mtime.
- **"Since last check-in", not "unread".** The relay has no read marker. The count is letters to
  the agent or `all`, from someone else, that arrived after the agent's last check-in. An
  explicit `.seen` marker would be accurate but changes the relay convention; deferred
  (2026-10-09).
