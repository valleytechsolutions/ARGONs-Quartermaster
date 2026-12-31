#!/usr/bin/python3 -I
"""Install the newest ARGON's Quartermaster release from GitHub. Runs as root from argons-quartermaster-update.service.

Takes no input from the app: the repository, the package name and the checks are fixed here. The package is only
installed when its SHA-256 matches the one GitHub lists for the release asset (or the .sha256 file published beside
it), its name is argons-quartermaster and its version is the release's.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

REPO = "valleytechsolutions/ARGONs-Quartermaster"
RELEASES = "https://api.github.com/repos/%s/releases?per_page=100" % REPO
PACKAGE = "argons-quartermaster"
STATUS = Path("/run/argons-quartermaster-update/status.json")
CACHE = Path("/var/cache/argons-quartermaster")
LARGEST_LIST = 4 << 20
LARGEST_DEB = 256 << 20
TIMEOUT = 30
TAG = re.compile(r"v(\d+(?:\.\d+)+)")
DIGEST = re.compile(r"sha256:([0-9a-f]{64})")
ALLOWED_HOSTS = ("github.com", "api.github.com", "objects.githubusercontent.com",
                 "release-assets.githubusercontent.com", "github-releases.githubusercontent.com")


def say(state, words, version="", progress=None):
    STATUS.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(STATUS.parent, 0o755)
    tmp = STATUS.with_name(".status.json")
    tmp.write_text(json.dumps({"state": state, "words": words, "version": version, "progress": progress,
                               "at": time.time()}) + "\n", encoding="utf-8")
    os.chmod(tmp, 0o644)
    os.replace(tmp, STATUS)


def key(version):
    return tuple(int(part) for part in version.split("."))


def installed():
    try:
        out = subprocess.run(["dpkg-query", "-W", "-f", "${Version}", PACKAGE], capture_output=True, text=True,
                             timeout=30, check=False).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return out if re.fullmatch(r"\d+(?:\.\d+)+", out) else None


def checked_url(url):
    match = re.fullmatch(r"https://([A-Za-z0-9.-]+)(/[^\s]*)?", url or "")
    if not match or match.group(1).lower() not in ALLOWED_HOSTS:
        raise ValueError("unexpected download address")
    return url


class Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        checked_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(Redirects())


def fetch(url, accept="application/vnd.github+json", largest=LARGEST_LIST, into=None, progress=None):
    request = urllib.request.Request(checked_url(url), headers={"Accept": accept, "User-Agent": PACKAGE})
    with OPENER.open(request, timeout=TIMEOUT) as answer:
        size = int(answer.headers.get("Content-Length") or 0)
        if size > largest:
            raise ValueError("the download is too large")
        if into is None:
            body = answer.read(largest + 1)
            if len(body) > largest:
                raise ValueError("the answer is too large")
            return body
        got, digest = 0, hashlib.sha256()
        while True:
            chunk = answer.read(1 << 16)
            if not chunk:
                break
            got += len(chunk)
            if got > largest:
                raise ValueError("the download is too large")
            digest.update(chunk)
            into.write(chunk)
            if progress and size:
                progress(got / size)
        return digest.hexdigest()


def newest(releases):
    best = None
    for release in releases if isinstance(releases, list) else ():
        if not isinstance(release, dict) or release.get("draft") or release.get("prerelease"):
            continue
        match = TAG.fullmatch(str(release.get("tag_name") or ""))
        if match is None:
            continue
        version = match.group(1)
        name = "%s_%s_all.deb" % (PACKAGE, version)
        assets = {a.get("name"): a for a in release.get("assets") or () if isinstance(a, dict)}
        if name in assets and (best is None or key(version) > key(best[0])):
            best = version, assets[name], assets.get(name + ".sha256")
    return best


def expected_sha256(asset, sums):
    match = DIGEST.fullmatch(str(asset.get("digest") or ""))
    if match:
        return match.group(1)
    if sums is not None:
        text = fetch(sums["browser_download_url"], accept="application/octet-stream", largest=4096).decode()
        match = re.match(r"([0-9a-f]{64})\b", text.strip())
        if match:
            return match.group(1)
    return None


def run():
    say("checking", "Looking for a newer version…")
    try:
        releases = json.loads(fetch(RELEASES).decode("utf-8"))
    except Exception:
        return say("failed", "Could not reach GitHub. Is Wi-Fi connected?")
    found = newest(releases)
    current = installed()
    if found is None:
        return say("failed", "No release with a package was found.")
    version, asset, sums = found
    if current is not None and key(version) <= key(current):
        return say("latest", "You have the latest version (%s)." % current, current)
    try:
        sha256 = expected_sha256(asset, sums)
    except Exception:
        sha256 = None
    if sha256 is None:
        return say("failed", "The release lists no checksum, so it was not installed.", version)
    CACHE.mkdir(parents=True, exist_ok=True)
    os.chmod(CACHE, 0o755)
    for old in CACHE.glob("*.deb"):
        old.unlink(missing_ok=True)
    work = Path(tempfile.mkdtemp(prefix="update-", dir=CACHE))
    os.chmod(work, 0o755)
    deb = work / ("%s_%s_all.deb" % (PACKAGE, version))
    try:
        say("downloading", "Downloading %s…" % version, version, 0.0)
        last = [0.0]

        def progress(part):
            if part - last[0] >= 0.05:
                last[0] = part
                say("downloading", "Downloading %s…" % version, version, round(part, 2))
        try:
            with open(deb, "wb") as out:
                got = fetch(asset["browser_download_url"], accept="application/octet-stream", largest=LARGEST_DEB,
                            into=out, progress=progress)
        except Exception:
            return say("failed", "The download did not finish. Try again.", version)
        if got != sha256:
            return say("failed", "The download did not match its checksum, so it was not installed.", version)
        os.chmod(deb, 0o644)
        fields = {}
        for field in ("Package", "Version"):
            fields[field] = subprocess.run(["dpkg-deb", "-f", str(deb), field], capture_output=True, text=True,
                                           timeout=60, check=False).stdout.strip()
        if fields != {"Package": PACKAGE, "Version": version}:
            return say("failed", "The download is not the expected package, so it was not installed.", version)
        say("installing", "Installing %s. Keep the POD powered…" % version, version)
        env = dict(os.environ, DEBIAN_FRONTEND="noninteractive", APT_LISTCHANGES_FRONTEND="none")
        subprocess.run(["apt-get", "update"], env=env, check=False, timeout=900,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        done = subprocess.run(["apt-get", "-y", "--no-install-recommends", "-o", "Dpkg::Options::=--force-confold",
                               "install", str(deb)], env=env, check=False, timeout=1800,
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if done.returncode != 0 or installed() != version:
            return say("failed", "Installing did not finish. The old version is still there.", version)
        return say("done", "Installed %s. Quartermaster restarts when nothing is running." % version, version)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    try:
        run()
    except Exception:
        say("failed", "The update stopped. Try again.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
