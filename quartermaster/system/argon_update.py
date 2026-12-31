"""Installs a newer ARGON's Quartermaster from inside the app.

The app only asks systemd to start argons-quartermaster-update.service (a polkit rule lets its user start that one
unit, and nothing else). The service runs as root, finds the newest release on GitHub by itself, checks the package's
SHA-256 and installs it with apt. It reports how far it got in a small status file, which the app reads. When the
new files are in place the app restarts itself, as it does after any update.
"""

import json
from pathlib import Path
import subprocess
import time

UNIT = "argons-quartermaster-update.service"
STATUS = Path("/run/argons-quartermaster-update/status.json")
BUSY = ("starting", "checking", "downloading", "installing")
STALE = 45 * 60


def status(path=STATUS, clock=time.time):
    """What the updater last said: {"state", "words", "version", "progress"}, or None before it first ran."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("state"), str):
        return None
    at = data.get("at")
    if data["state"] in BUSY and isinstance(at, (int, float)) and clock() - at > STALE:
        data = dict(data, state="failed", words="The update stopped. Try again.")
    progress = data.get("progress")
    return {"state": data["state"], "words": str(data.get("words") or ""), "version": str(data.get("version") or ""),
            "progress": float(progress) if isinstance(progress, (int, float)) else None}


def busy(path=STATUS):
    state = status(path)
    return state is not None and state["state"] in BUSY


def start(run=subprocess.run):
    """Ask systemd to run the updater. True when it was started; the status file says how it goes."""
    try:
        done = run(["systemctl", "start", "--no-block", UNIT], check=False, timeout=20,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except (OSError, subprocess.SubprocessError):
        return False
    return done.returncode == 0
