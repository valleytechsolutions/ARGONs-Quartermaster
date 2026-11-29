#!/usr/bin/env python3
"""Write the two Raspberry Pi Imager files of a release of ARGON's Quartermaster.

    python3 tools/imager_os_list.py --repo owner/name --tag v1.3.0 build/images/*.json > quartermaster-imager.json
    python3 tools/imager_os_list.py --repo owner/name --tag v1.3.0 --manifest > argons-quartermaster.rpi-imager-manifest
    python3 tools/imager_os_list.py --image-name 1.3.0

The first is the list of images, from the metadata file build_image.sh writes. The second is what a user opens:
Raspberry Pi Imager 2 starts with it on a double-click, takes its Pi models from it and fetches the list of images
through it. The third prints the name build_image.sh gives the image: argons-quartermaster-1.3.0-argon-pod."""

import argparse
import json
from pathlib import Path
import re
import sys

HAT = "argon-pod"
BOARDS = (
    ("Raspberry Pi Zero 2 W", "Zero 2 W or Zero 2 WH in the Argon POD", "pi3-32bit"),
)
LIST = "quartermaster-imager.json"
MANIFEST = "argons-quartermaster.rpi-imager-manifest"
ICON = "https://raw.githubusercontent.com/{repo}/{tag}/packaging/icon.png"
URL = "https://github.com/{repo}/releases/download/{tag}/{file}"
SHA256 = re.compile(r"^[0-9a-f]{64}$")
TAG = re.compile(r"^v(\d+\.\d+\.\d+)$")
VERSION = re.compile(r"^[0-9A-Za-z.+~-]+$")


def image_name(version):
    if not VERSION.match(version):
        raise ValueError("unexpected version %r" % version)
    return "argons-quartermaster-%s-argon-pod" % version


def entry(meta, repo, tag):
    if meta["hat"] != HAT:
        raise ValueError("%s is not an Argon POD image" % meta["file"])
    if tag != "v" + meta["version"]:
        raise ValueError("%s holds ARGON's Quartermaster %s, not %s" % (meta["file"], meta["version"], tag))
    if meta["file"] != image_name(meta["version"]) + ".img.xz":
        raise ValueError("%s is not named after the Argon POD" % meta["file"])
    for key in ("extract_sha256", "image_download_sha256"):
        if not SHA256.match(meta[key]):
            raise ValueError("%s has no valid %s" % (meta["file"], key))
    for key in ("extract_size", "image_download_size"):
        if not isinstance(meta[key], int) or meta[key] <= 0:
            raise ValueError("%s has no valid %s" % (meta["file"], key))
    return {
        "name": "ARGON's Quartermaster %s for the Argon POD 2.8\" display" % meta["version"],
        "description": "Raspberry Pi OS Lite (32-bit) that starts Quartermaster on the Argon POD's 320×240"
                       " touchscreen and four buttons.",
        "icon": ICON.format(repo=repo, tag=tag),
        "url": URL.format(repo=repo, tag=tag, file=meta["file"]),
        "extract_size": meta["extract_size"],
        "extract_sha256": meta["extract_sha256"],
        "image_download_size": meta["image_download_size"],
        "image_download_sha256": meta["image_download_sha256"],
        "release_date": meta["release_date"],
        "init_format": meta["init_format"],
        "devices": sorted({board for _, _, board in BOARDS}),
        "website": "https://github.com/%s/blob/%s/docs/guide.md" % (repo, tag),
    }


def os_list(metas, repo, tag):
    entries = [entry(meta, repo, tag) for meta in metas]
    if len(entries) != 1:
        raise ValueError("expected one image, got %d" % len(entries))
    return {"os_list": entries}


def manifest(repo, tag):
    version = TAG.match(tag)
    if not version:
        raise ValueError("%s is not a release tag" % tag)
    return {
        "imager": {
            "devices": [{"name": name, "description": models, "tags": [board]} for name, models, board in BOARDS],
        },
        "os_list": [{
            "name": "ARGON's Quartermaster %s" % version.group(1),
            "description": "Wardriving on a Raspberry Pi with the Argon POD 2.8\" touchscreen.",
            "icon": ICON.format(repo=repo, tag=tag),
            "subitems_url": URL.format(repo=repo, tag=tag, file=LIST),
        }],
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--image-name", metavar="VERSION")
    parser.add_argument("--repo")
    parser.add_argument("--tag")
    parser.add_argument("--manifest", action="store_true")
    parser.add_argument("metadata", nargs="*", type=Path)
    args = parser.parse_args(argv)
    if args.image_name:
        if args.repo or args.tag or args.manifest or args.metadata:
            parser.error("--image-name takes a version, and nothing else")
        try:
            print(image_name(args.image_name))
        except ValueError as error:
            parser.error(str(error))
        return 0
    if not args.repo or not args.tag:
        parser.error("give --repo and --tag")
    if args.manifest == bool(args.metadata):
        parser.error("give the image metadata file, or --manifest alone")
    try:
        if args.manifest:
            found = manifest(args.repo, args.tag)
        else:
            found = os_list([json.loads(path.read_text()) for path in args.metadata], args.repo, args.tag)
    except ValueError as error:
        parser.error(str(error))
    json.dump(found, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
