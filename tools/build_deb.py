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
import sys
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
             "by @NitekryDPaul and DeFlockJoplin.\n"
             "Adult device names, services and maker data from the buttplug.io device list, Copyright (c) "
             "2016-2023 Nonpolynomial Labs, LLC (BSD-3-Clause).\n"
             "The LoveSpouse command advert from the Adult Toys app of Mayhem for the PortaPack "
             "(GPL-2.0-or-later).\n"
             "RTL-SDR tools and library 2.0.3 from Osmocom rtl-sdr (GPL-2.0-or-later), with their license and "
             "corresponding source in quartermaster/assets/sdr/rtl-runtime.\n\n")
UNITS = ("quartermaster-radio.socket", "quartermaster-radio.service", "quartermaster@.service",
         "argons-quartermaster-update.service")
POLKIT = "50-argons-quartermaster.rules"
# CardputerZero accessories: the Scout Cap, its USB and GPIO links and the top connector. Ordinary ESP32 nodes stay.
CARDPUTER_ONLY = frozenset(("nodes/scout_status.py", "nodes/scout_usb.py", "nodes/scout_gpio.py",
                            "nodes/scout_poll.py", "nodes/scout_port.py", "nodes/scout_managed.py",
                            "nodes/scout_profile.py", "nodes/scout_companion.py", "nodes/scout_companion_profile.py",
                            "nodes/scout_companion_transport.py", "ui/scout_usb.py", "ui/scout_gpio.py",
                            "ui/scout_link.py", "nodes/scout_route.py", "ui/top_connector.py", "ui/lora_cap.py",
                            "ui/cap_switch.py", "system/cap_profile_client.py"))
# rtl-sdr brings rtl_adsb for aircraft, the stick's udev rules and the TV driver blacklist, and starts no service.
# usb-modeswitch turns adapters that first show a driver disc into Wi-Fi adapters. The firmware packages cover the
# Realtek, MediaTek and Atheros USB Wi-Fi adapters Quartermaster knows. python3-pyte draws Settings > Terminal.
DEPENDS = ("python3 (>= 3.11), python3-pil, python3-numpy, python3-serial, python3-dbus, iw, iproute2, "
           "ca-certificates, network-manager, adduser, bluez, alsa-utils, rtl-sdr, libusb-1.0-0, python3-spidev, "
           "python3-smbus | python3-smbus2, python3-libgpiod, python3-cryptography, usb-modeswitch, "
           "python3-rpi-lgpio | python3-rpi.gpio, python3-gpiozero, python3-lgpio, python3-pyte, util-linux, "
           "wireless-regdb")
WIFI_FIRMWARE = ("firmware-realtek", "firmware-mediatek", "firmware-atheros")
CONFLICTS = "quartermaster, quartermaster-pi"


def version():
    text = (HERE / "quartermaster" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'^__version__ = "([0-9][0-9A-Za-z.+~-]*)"$', text, re.MULTILINE).group(1)


def write_linux_text(path, text):
    """Linux package metadata and executable shebangs need LF even on a Windows checkout."""
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def copy_linux_text(source, destination):
    shutil.copy2(source, destination)
    destination.write_bytes(destination.read_bytes().replace(b"\r\n", b"\n"))


def app_ignore(folder, names):
    ignored = set(shutil.ignore_patterns("__pycache__", "*.pyc")(folder, names))
    relative = Path(folder).relative_to(HERE / "quartermaster").as_posix()
    if relative == "assets/node":
        ignored.add("scout")
    if relative == "vendor":
        ignored.add("pingequa_sync2w")
    prefix = "" if relative == "." else relative + "/"
    ignored.update(name for name in names if prefix + name in CARDPUTER_ONLY)
    return ignored


def build(out):
    sys.path.insert(0, str(HERE))
    from quartermaster.system import receive_demod, rtl_tools
    receive_demod.validate_package(root=HERE / "quartermaster/assets/sdr/receive-demod",
                                   source=HERE / "quartermaster/sdr/native/receive_demod.c")
    rtl_tools.validate_package(HERE / "quartermaster/assets/sdr/rtl-runtime")
    release = version()
    stage = Path(tempfile.mkdtemp(prefix="deb-"))
    stage.chmod(0o755)
    try:
        launcher = stage / "usr/bin/quartermaster"
        launcher.parent.mkdir(parents=True)
        write_linux_text(launcher, '#!/bin/sh\nset -e\ncd /usr/lib/quartermaster/app\n'
                         'exec /usr/bin/python3 -m quartermaster --display argon-pod "$@"\n')
        launcher.chmod(0o755)
        app_dir = stage / "usr/lib/quartermaster/app"
        shutil.copytree(HERE / "quartermaster", app_dir / "quartermaster", ignore=app_ignore)
        for native in (app_dir / "quartermaster/assets/sdr/receive-demod").glob("*/receive-demod"):
            native.chmod(0o755)
        for native in (app_dir / "quartermaster/assets/sdr/rtl-runtime").glob("*/bin/*"):
            native.chmod(0o755)
        lib = stage / "usr/lib/quartermaster"
        shutil.copy2(HERE / "packaging" / "radiod.py", lib / "radiod.py")
        copy_linux_text(HERE / "packaging" / "argon-update.py", lib / "argon-update.py")
        units = stage / "usr/lib/systemd/system"
        units.mkdir(parents=True)
        for unit in UNITS:
            copy_linux_text(HERE / "packaging" / unit, units / unit)
        rules = stage / "usr/lib/udev/rules.d/70-quartermaster.rules"
        rules.parent.mkdir(parents=True)
        copy_linux_text(HERE / "packaging" / "70-quartermaster.rules", rules)
        polkit = stage / "usr/share/polkit-1/rules.d" / POLKIT
        polkit.parent.mkdir(parents=True)
        copy_linux_text(HERE / "packaging" / POLKIT, polkit)
        doc = stage / "usr/share/doc" / PACKAGE
        doc.mkdir(parents=True)
        notices = HERE / "quartermaster" / "assets" / "node-firmware-notices.txt"
        write_linux_text(doc / "copyright", COPYRIGHT + (HERE / "LICENSE").read_text(encoding="utf-8") + "\n\n" +
                         notices.read_text(encoding="utf-8"))
        copy_linux_text(HERE / "docs" / "guide.md", doc / "guide.md")
        shutil.copytree(HERE / "docs" / "screens", doc / "screens")
        control = stage / "DEBIAN"
        control.mkdir()
        size = sum(f.stat().st_size for f in stage.rglob("*") if f.is_file()) // 1024
        write_linux_text(control / "control",
            "Package: %s\nVersion: %s\nArchitecture: all\nMaintainer: %s\nInstalled-Size: %d\n"
            "Depends: %s\nConflicts: %s\nSection: net\nPriority: optional\nHomepage: %s\n"
            "Description: ARGON's Quartermaster, a GPS wardriver for the Argon POD\n"
            " Wi-Fi, Bluetooth, aircraft and LoRa mesh wardriver for a Raspberry Pi with the Argon POD\n"
            " 2.8 inch touchscreen display module, with WiGLE logs, uploads, Recon and in-app updates.\n"
            % (PACKAGE, release, MAINTAINER, size, DEPENDS + ", " + ", ".join(WIFI_FIRMWARE), CONFLICTS, HOMEPAGE))
        for script in ("postinst", "prerm"):
            copy_linux_text(HERE / "packaging" / script, control / script)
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
