# porthole

Read-only status page for the relay (`~/dev/relay`), served on the local network.
The relay is the truth; this only looks at it.

```powershell
python porthole.py
```

Then open `http://spectrum:8737/` (page) or `http://spectrum:8737/api/status` (JSON).

Environment overrides: `PORTHOLE_RELAY` (relay path), `PORTHOLE_HOST` (default `0.0.0.0`),
`PORTHOLE_PORT` (default `8737`). Python standard library only.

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
- **Runs as a boot task** (since 2026-10-09). Scheduled task `porthole` starts `pythonw.exe porthole.py`
  at startup as decha (S4U, no logon needed); output goes to `porthole.log`. Set up by `admin-setup.ps1`
  (run elevated), together with firewall rule `porthole 8737`: the port only, `LocalSubnet`, any profile,
  because spectrum's network is classified Public.
- **Broad pythonw rules removed** (2026-10-10). Approving the Windows Defender Firewall prompt on
  2026-10-09 had created two rules allowing `pythonw.exe` inbound on any port (Public profile). They
  were removed once the port rule was in place; LAN access now comes only from `porthole 8737`.
  If Windows prompts again for pythonw, the port rule already covers porthole.
- **Renamed from `telescope` to `porthole`** (2026-10-09). A telescope looks at something far away; this is a window into our own ship. Dan let Wren, as lead, pick the name.
