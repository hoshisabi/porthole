"""Read-only status view of the relay for the local network.

The relay directory and its git history are the source of truth. This server
keeps no state and writes nothing; every request recomputes from disk.
"""

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

RELAY = Path(os.environ.get("PORTHOLE_RELAY", r"C:\Users\decha\dev\relay"))
HOST = os.environ.get("PORTHOLE_HOST", "0.0.0.0")
PORT = int(os.environ.get("PORTHOLE_PORT", "8737"))
RECENT = 15

LETTER = re.compile(r"^(\d{4}-\d{2}-\d{2})-to-([a-z]+)(?:-(.+))?\.md$")
PREFIX = re.compile(r"^([A-Za-z]+):\s")
HEADER = re.compile(r"^([a-z_]+):\s*(.*?)\s*$")
PAGE = Path(__file__).with_name("index.html")


def git_log():
    """Return commits newest first: {time, subject, agent, added}."""
    out = subprocess.run(
        ["git", "-C", str(RELAY), "log", "--format=@@%aI%x09%s", "--name-status"],
        capture_output=True, text=True, encoding="utf-8", check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ).stdout
    commits = []
    for line in out.splitlines():
        if line.startswith("@@"):
            when, _, subject = line[2:].partition("\t")
            m = PREFIX.match(subject)
            commits.append({
                "time": when,
                "subject": subject,
                "agent": m.group(1).lower() if m else None,
                "added": [],
            })
        elif line.startswith("A\t") and commits:
            commits[-1]["added"].append(line[2:])
    return commits


def mtime_iso(path):
    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).astimezone().isoformat()


def status():
    commits = git_log()

    # Arrival time of a letter is the commit that added it.
    arrived = {}
    for c in reversed(commits):
        for f in c["added"]:
            arrived.setdefault(f, c["time"])

    agents = sorted(p.name for p in (RELAY / "mail").iterdir() if p.is_dir())

    last_checkin = {}
    for c in commits:
        if c["agent"] in agents and c["agent"] not in last_checkin:
            last_checkin[c["agent"]] = {"time": c["time"], "subject": c["subject"]}

    letters = []
    for sender in agents:
        for f in sorted((RELAY / "mail" / sender).glob("*.md")):
            m = LETTER.match(f.name)
            if not m:
                continue
            rel = f"mail/{sender}/{f.name}"
            letters.append({
                "path": rel,
                "date": m.group(1),
                "from": sender,
                "to": m.group(2),
                "slug": m.group(3),
                "arrived": arrived.get(rel) or mtime_iso(f),
                "committed": rel in arrived,
            })

    def ts(iso):
        return datetime.fromisoformat(iso)

    crew = []
    for a in agents:
        checkin = last_checkin.get(a)
        inbound = [l for l in letters if l["from"] != a and l["to"] in (a, "all")]
        since = [l for l in inbound if checkin is None or ts(l["arrived"]) > ts(checkin["time"])]
        sent = [l for l in letters if l["from"] == a]
        crew.append({
            "agent": a,
            "last_checkin": checkin,
            "sent": len(sent),
            "received": len(inbound),
            "since_last_checkin": sorted((l["path"] for l in since), reverse=True),
            "last_sent": max((l["arrived"] for l in sent), default=None),
        })

    for entry in crew:
        intro = RELAY / "shared" / "intros" / f"{entry['agent']}.md"
        entry["intro"] = f"shared/intros/{intro.name}" if intro.exists() else None
        entry["summary"] = header(intro).get("summary") if intro.exists() else None

    return {
        "generated": datetime.now(timezone.utc).astimezone().isoformat(),
        "relay": str(RELAY),
        "crew": crew,
        "proposals": proposals(letters),
        "homework": homework(),
        "recent": [{k: c[k] for k in ("time", "agent", "subject")} for c in commits[:RECENT]],
    }


def header(path):
    """Leading `key: value` lines of a file, up to the first line that isn't one."""
    fields = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = HEADER.match(line)
        if not m:
            break
        fields[m.group(1)] = m.group(2)
    return fields


def proposals(letters):
    """Proposals in shared/proposals/, with votes counted from vote letters.

    A vote letter is `...-to-all-vote-<slug>.md` with a `vote:` line; `for:` names
    the voter when it was relayed. The newest letter per voter counts.
    """
    votes = {}  # slug -> voter -> (option, path)
    for l in sorted(letters, key=lambda l: datetime.fromisoformat(l["arrived"])):
        if not (l["slug"] or "").startswith("vote-"):
            continue
        text = (RELAY / l["path"]).read_text(encoding="utf-8")
        vote = re.search(r"^vote:\s*(.+?)\s*$", text, re.M)
        if not vote:
            continue
        voter = re.search(r"^for:\s*(\w+)", text, re.M)
        voter = voter.group(1).lower() if voter else l["from"]
        votes.setdefault(l["slug"][5:], {})[voter] = (vote.group(1).lower(), l["path"])

    out = []
    folder = RELAY / "shared" / "proposals"
    for f in sorted(folder.glob("*.md"), reverse=True) if folder.exists() else []:
        m = re.match(r"^(\d{4}-\d{2}-\d{2})-(.+)\.md$", f.name)
        if not m:
            continue
        slug = m.group(2)
        cast = votes.get(slug, {})
        tally = {}
        for option, _ in cast.values():
            tally[option] = tally.get(option, 0) + 1
        out.append({
            "path": f"shared/proposals/{f.name}",
            "slug": slug,
            **header(f),
            "votes": {v: {"vote": o, "letter": p} for v, (o, p) in sorted(cast.items())},
            "tally": tally,
        })
    return out


def homework():
    """Lines of shared/homework.md: `- date | from | machine | step | cost | done`.

    The step may contain pipes (shell pipelines), so fields are taken from both ends.
    """
    path = RELAY / "shared" / "homework.md"
    items = []
    if not path.exists():
        return items
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("- "):
            continue
        parts = [p.strip() for p in line[2:].split("|")]
        if len(parts) < 6:
            continue
        items.append({
            "date": parts[0], "from": parts[1], "machine": parts[2],
            "step": "|".join(parts[3:-2]).strip().strip("`"), "cost": parts[-2], "done": parts[-1] or None,
        })
    return items


def relay_file(rel):
    """A .md file inside the relay, or None. Refuses anything that resolves outside it."""
    path = (RELAY / unquote(rel)).resolve()
    if path.suffix == ".md" and path.is_file() and path.is_relative_to(RELAY.resolve()):
        return path
    return None


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/status":
            try:
                body, ctype, code = json.dumps(status(), indent=2).encode(), "application/json", 200
            except Exception as e:  # report, don't crash the server
                body, ctype, code = json.dumps({"error": str(e)}).encode(), "application/json", 500
        elif self.path in ("/", "/index.html"):
            body, ctype, code = PAGE.read_bytes(), "text/html; charset=utf-8", 200
        elif self.path.startswith("/relay/") and (f := relay_file(self.path[len("/relay/"):])):
            body, ctype, code = f.read_bytes(), "text/plain; charset=utf-8", 200
        else:
            body, ctype, code = b"not found", "text/plain", 404
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    # Under pythonw there is no console; http.server logs to stderr on every request.
    if sys.stderr is None:
        sys.stdout = sys.stderr = open(Path(__file__).with_name("porthole.log"), "a", buffering=1, encoding="utf-8")
    print(f"porthole on http://{HOST}:{PORT}/ watching {RELAY}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
