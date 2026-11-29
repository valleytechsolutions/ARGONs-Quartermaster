#!/usr/bin/env python3
"""Build the ARGON's Quartermaster package for a Raspberry Pi with the Argon POD 2.8 inch display module:

    python3 tools/build_deb.py --out build

Writes build/argons-quartermaster_<version>_all.deb.
"""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parents[1]
PACKAGE = "argons-quartermaster"
HOMEPAGE = "https://github.com/valleytechsolutions/ARGONs-Quartermaster"
MAINTAINER = "Valleytech Solutions <178694271+valleytechsolutions@users.noreply.github.com>"
COPYRIGHT = ("ARGON's Quartermaster, Quartermaster for the Argon POD 2.8 inch display module\n"
             "Copyright (c) 2026 Valleytech Custom Solutions (Your Pal Kal)\n"
             "License: GPL-3.0-only.\n\n"
             "Deep scan: deauth, 5 GHz slice and evil-twin logic ported from SquachWatch-CYD (GPL-3.0).\n"
             "Flock probe tiers and IE signature from flock-you by colonelpanichacks (MIT), with community research "
             "by @NitekryDPaul and DeFlockJoplin.\n\n")
UNITS = ("quartermaster-radio.socket", "quartermaster-radio.service", "quartermaster@.service")
# rtl-sdr brings rtl_adsb for aircraft, the stick's udev rules and the TV driver blacklist, and starts no service.
# usb-modeswitch turns adapters that first show a driver disc into Wi-Fi adapters.
DEPENDS = ("python3 (>= 3.9), python3-pil, python3-numpy, python3-serial, python3-dbus, iw, iproute2, "
           "ca-certificates, network-manager, bluez, alsa-utils, rtl-sdr, python3-spidev, "
           "python3-smbus | python3-smbus2, python3-libgpiod, python3-cryptography, usb-modeswitch")
WIFI_FIRMWARE = ("firmware-realtek", "firmware-mediatek", "firmware-atheros")
PI_DEPENDS = "python3-rpi-lgpio | python3-rpi.gpio, python3-gpiozero"
CONFLICTS = "quartermaster, quartermaster-pi"


def version():
    text = (HERE / "quartermaster" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'^__version__ = "([0-9][0-9A-Za-z.+~-]*)"$', text, re.MULTILINE).group(1)


def build(out):
    release = version()
    stage = Path(tempfile.mkdtemp(prefix="deb-"))
    stage.chmod(0o755)
    try:
        launcher = stage / "usr/bin/quartermaster"
        launcher.parent.mkdir(parents=True)
        launcher.write_text('#!/bin/sh\nset -e\ncd /usr/lib/quartermaster/app\nexport QUARTERMASTER_DISPLAY=argon-pod\n'
                            'exec /usr/bin/python3 -m quartermaster --display argon-pod "$@"\n')
        launcher.chmod(0o755)
        app_dir = stage / "usr/lib/quartermaster/app"
        shutil.copytree(HERE / "quartermaster", app_dir / "quartermaster",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        shutil.copy2(HERE / "packaging" / "radiod.py", stage / "usr/lib/quartermaster/radiod.py")
        units = stage / "usr/lib/systemd/system"
        units.mkdir(parents=True)
        for unit in UNITS:
            shutil.copy2(HERE / "packaging" / unit, units / unit)
        rules = stage / "usr/lib/udev/rules.d/70-quartermaster.rules"
        rules.parent.mkdir(parents=True)
        shutil.copy2(HERE / "packaging" / "70-quartermaster.rules", rules)
        doc = stage / "usr/share/doc" / PACKAGE
        doc.mkdir(parents=True)
        notices = HERE / "quartermaster" / "assets" / "node-firmware-notices.txt"
        (doc / "copyright").write_text(COPYRIGHT + (HERE / "LICENSE").read_text(encoding="utf-8") + "\n\n" +
                                       notices.read_text(encoding="utf-8"), encoding="utf-8")
        shutil.copy2(HERE / "docs" / "guide.md", doc / "guide.md")
        shutil.copytree(HERE / "docs" / "screens", doc / "screens")
        control = stage / "DEBIAN"
        control.mkdir()
        size = sum(f.stat().st_size for f in stage.rglob("*") if f.is_file()) // 1024
        depends = ", ".join((DEPENDS, *WIFI_FIRMWARE, PI_DEPENDS))
        (control / "control").write_text(
            "Package: %s\nVersion: %s\nArchitecture: all\nMaintainer: %s\nInstalled-Size: %d\n"
            "Depends: %s\nConflicts: %s\nSection: net\nPriority: optional\nHomepage: %s\n"
            "Description: ARGON's Quartermaster, a GPS wardriver for the Argon POD\n"
            " Wi-Fi and Bluetooth wardriver for a Raspberry Pi with the Argon POD 2.8 inch\n"
            " touchscreen display module, with WiGLE logs and uploads.\n"
            % (PACKAGE, release, MAINTAINER, size, depends, CONFLICTS, HOMEPAGE))
        for script in ("postinst", "prerm"):
            shutil.copy2(HERE / "packaging" / script, control / script)
            (control / script).chmod(0o755)
        for path in stage.rglob("*"):
            if path.is_dir():
                path.chmod(0o755)
            elif path.parent.name != "DEBIAN" and not os.access(path, os.X_OK):
                path.chmod(0o644)
        out.mkdir(parents=True, exist_ok=True)
        deb = out / ("%s_%s_all.deb" % (PACKAGE, release))
        subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--threads-max=1", "-z3", "-b", str(stage),
                        str(deb)], check=True, stdout=subprocess.DEVNULL)
        return deb
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(HERE / "build"))
    args = parser.parse_args()
    print(build(Path(args.out)))


if __name__ == "__main__":
    main()
