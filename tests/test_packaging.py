from pathlib import Path
import re
import shutil
import subprocess

import pytest

try:
    from tests.vendor import install_path_policy
except ImportError:
    install_path_policy = None

ROOT = Path(__file__).resolve().parents[1]
PACKAGING = ROOT / "packaging"
# The maintainer script check of the store's process-web-submission.yml and validate-pr.yml, as a Python pattern.
DANGEROUS = re.compile(r"rm\s+(-[a-zA-Z]+\s+)*(/(\s|$)|/(bin|etc|usr|var|home|boot|lib))|(curl|wget)[^|]*\|\s*(ba)?sh"
                       r"|mkfs|/etc/(passwd|shadow|sudoers)|dd\s[^|]*of=/dev/")


def runs_as_root(text):
    """The store's check for a bundled system service that would run as root."""
    in_service, user, dynamic = False, None, False
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line[0] in "#;":
            continue
        if line.startswith("[") and line.endswith("]"):
            in_service = line.lower() == "[service]"
            continue
        if not in_service or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip().lower(), value.strip()
        if key == "user":
            user = value
        elif key == "dynamicuser":
            dynamic = value.lower() in ("1", "yes", "true", "on")
    if dynamic:
        return False
    return not user or user in ("root", "0")


def unit(name):
    return (PACKAGING / name).read_text()


def settings(text):
    found = {}
    for line in text.splitlines():
        if "=" in line and not line.startswith("#"):
            key, _, value = line.partition("=")
            found.setdefault(key.strip(), []).append(value.strip())
    return found


def test_the_helper_service_runs_unprivileged_with_only_the_network_rights_it_needs():
    service = settings(unit("quartermaster-radio.service"))
    assert not runs_as_root(unit("quartermaster-radio.service"))
    assert service["DynamicUser"] == ["yes"] and service["User"] not in (["root"], ["0"])
    assert service["User"] == ["quartermaster-radio-helper"]
    assert service["Group"] == ["quartermaster-radio-helper"]
    assert service["AmbientCapabilities"] == ["CAP_NET_ADMIN CAP_NET_RAW"]
    assert service["CapabilityBoundingSet"] == ["CAP_NET_ADMIN CAP_NET_RAW"]
    for key in ("NoNewPrivileges", "ProtectHome", "PrivateDevices", "ProtectKernelTunables", "ProtectKernelModules",
                "RestrictNamespaces", "MemoryDenyWriteExecute", "LockPersonality", "RestrictSUIDSGID"):
        assert service[key] == ["yes"], key
    assert service["ProtectSystem"] == ["strict"] and service["IPAddressDeny"] == ["any"]
    assert service["RestrictAddressFamilies"] == ["AF_UNIX AF_NETLINK AF_PACKET"]
    assert service["ExecStart"] == ["/usr/bin/python3 -I /usr/lib/quartermaster/radiod.py"]
    socket = settings(unit("quartermaster-radio.socket"))
    assert socket["ListenSequentialPacket"] == ["/run/quartermaster/radio.sock"]
    assert socket["SocketGroup"] == ["quartermaster-radio"] and socket["SocketMode"] == ["0660"]


def test_the_install_scripts_make_the_group_and_nothing_dangerous():
    postinst, prerm = (PACKAGING / "postinst").read_text(), (PACKAGING / "prerm").read_text()
    for script in (postinst, prerm):
        assert script.startswith("#!/bin/sh\n") and "set -e" in script
        assert not any(DANGEROUS.search(line) for line in script.splitlines())
        for banned in ("sudoers", "polkit", "setcap", "chmod", "u+s", "iw reg", "/etc/"):
            assert banned not in script, banned
    assert postinst.index("addgroup --system quartermaster-radio") < postinst.index("usermod")
    assert postinst.count(' audio quartermaster-radio"\n') == 2 and "for grp in $wanted; do" in postinst
    assert "systemctl enable --now quartermaster-radio.socket" in postinst
    assert "disable --now quartermaster-radio.socket" in prerm
    assert DANGEROUS.search("rm -rf /etc/foo") and DANGEROUS.search("curl x | sh")
    rules = (PACKAGING / "70-quartermaster.rules").read_text()
    if install_path_policy:
        assert not install_path_policy.udev_rule_runs_programs(rules)
    assert 'ATTR{idVendor}=="0e8d", ATTR{idProduct}=="7961"' in rules
    # A USB LoRa stick may be opened by the plugdev group alone, and nothing is run for it.
    stick = [line for line in rules.splitlines() if 'ATTR{idProduct}=="5512"' in line]
    assert stick == ['SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", ATTR{idVendor}=="1a86", ATTR{idProduct}=="5512", '
                     'GROUP="plugdev", MODE="0660"']
    assert "udevadm trigger --subsystem-match=usb --attr-match=idVendor=1a86 --attr-match=idProduct=5512 || true" \
        in postinst


@pytest.mark.skipif(not shutil.which("dpkg-deb"), reason="building a Debian package requires dpkg-deb")
def test_the_argon_package_has_its_own_name_and_starts_the_argon_pod_screen(tmp_path):
    from quartermaster import __version__
    from tools import build_deb
    deb = build_deb.build(tmp_path)
    assert deb.name == "argons-quartermaster_%s_all.deb" % __version__
    meta = subprocess.check_output(["dpkg-deb", "-f", str(deb)], text=True)
    assert "Package: argons-quartermaster\n" in meta
    assert "Conflicts: quartermaster, quartermaster-pi\n" in meta
    assert "Homepage: https://github.com/valleytechsolutions/ARGONs-Quartermaster\n" in meta
    depends = subprocess.check_output(["dpkg-deb", "-f", str(deb), "Depends"], text=True).strip().split(", ")
    assert {"python3-spidev", "python3-gpiozero", "python3-lgpio", "python3-numpy", "python3-pyte", "rtl-sdr",
            "usb-modeswitch", "firmware-realtek", "firmware-mediatek", "firmware-atheros"} <= set(depends)
    assert "python3-rpi-lgpio | python3-rpi.gpio" in depends
    assert not [name for name in depends if "luma" in name or "gh0st" in name]
    stage = tmp_path / "unpack"
    subprocess.run(["dpkg-deb", "--raw-extract", str(deb), str(stage)], check=True)
    launcher = stage / "usr/bin/quartermaster"
    assert launcher.stat().st_mode & 0o111
    assert 'exec /usr/bin/python3 -m quartermaster --display argon-pod "$@"' in launcher.read_text()
    app = stage / "usr/lib/quartermaster/app/quartermaster"
    for name in ("ui/argon.py", "ui/argon_pod.py", "ui/argon_terminal.py", "ui/square.py", "system/argon_update.py"):
        assert (app / name).is_file(), name
    for name in build_deb.CARDPUTER_ONLY:
        assert not (app / name).exists(), name
    assert not (app / "assets/node/scout").exists() and not (app / "vendor/pingequa_sync2w").exists()
    service = (stage / "usr/lib/systemd/system/quartermaster@.service").read_text()
    assert "User=%i\n" in service and "ExecStart=/usr/bin/quartermaster\n" in service
    assert "Description=ARGON's Quartermaster for %i\n" in service
    update = settings((stage / "usr/lib/systemd/system/argons-quartermaster-update.service").read_text())
    assert update["Type"] == ["oneshot"]
    assert update["ExecStart"] == ["/usr/bin/python3 -I /usr/lib/quartermaster/argon-update.py"]
    assert update["RuntimeDirectory"] == ["argons-quartermaster-update"]
    assert (stage / "usr/lib/quartermaster/argon-update.py").is_file()
    assert (stage / "usr/lib/quartermaster/radiod.py").is_file()
    assert (stage / "usr/share/polkit-1/rules.d/50-argons-quartermaster.rules").is_file()
    assert (stage / "usr/lib/udev/rules.d/70-quartermaster.rules").is_file()
    doc = stage / "usr/share/doc/argons-quartermaster"
    guide = (doc / "guide.md").read_text(encoding="utf-8")
    for target in re.findall(r"\]\(([^)#]+)\)", guide):
        if not target.startswith("https://"):
            assert (doc / target).is_file(), target
    assert "GPL" in (doc / "copyright").read_text(encoding="utf-8")
    assert not (stage / "usr/share/APPLaunch").exists()
    assert not (stage / "etc").exists()
    names = subprocess.check_output(["dpkg-deb", "-c", str(deb)], text=True)
    assert "__pycache__" not in names and ".pyc" not in names


def test_the_app_may_only_power_off_restart_and_start_its_own_update():
    rule = (PACKAGING / "50-argons-quartermaster.rules").read_text()
    allowed = set(re.findall(r'action\.id == "([^"]+)"', rule))
    assert allowed == {"org.freedesktop.login1.power-off", "org.freedesktop.login1.power-off-multiple-sessions",
                       "org.freedesktop.login1.power-off-ignore-inhibit", "org.freedesktop.login1.reboot",
                       "org.freedesktop.login1.reboot-multiple-sessions", "org.freedesktop.login1.reboot-ignore-inhibit",
                       "org.freedesktop.systemd1.manage-units"}
    assert 'action.lookup("unit") == "argons-quartermaster-update.service"' in rule
    assert 'action.lookup("verb") == "start"' in rule
    from quartermaster.system import argon_update
    assert argon_update.UNIT == "argons-quartermaster-update.service"


def test_the_package_never_touches_the_cardputer_or_the_store():
    for path in (PACKAGING / "postinst", PACKAGING / "prerm", ROOT / "tools" / "build_deb.py"):
        text = path.read_text()
        assert "APPLaunch" not in text and "CardputerZero/packages" not in text, path.name


APP_IMPORTS = """
import pathlib, sys
root = pathlib.Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root))
from unittest.mock import patch
from quartermaster.ui.app import App
from quartermaster.ui import argon, argon_pod, argon_terminal
from quartermaster.ui.screens.hardware import Hardware
from quartermaster.system import argon_update
assert pathlib.Path(argon.__file__).resolve().is_relative_to(root)
assert not any(name.startswith("quartermaster.nodes.scout_") for name in sys.modules)
from quartermaster import __main__
class ReachedBoard(Exception):
    pass
with patch("quartermaster.system.config.load", return_value={}), \\
        patch("quartermaster.system.topboard.TopBoard", side_effect=ReachedBoard):
    try:
        __main__.main(["--display", "argon-pod"], scout_profile=False)
    except ReachedBoard:
        pass
    else:
        raise AssertionError("the app did not reach the hardware")
"""


@pytest.mark.skipif(not shutil.which("dpkg-deb"), reason="building a Debian package requires dpkg-deb")
def test_the_packaged_app_starts_without_the_cardputer_only_files(tmp_path):
    import sys
    from tools import build_deb
    deb = build_deb.build(tmp_path)
    stage = tmp_path / "unpack"
    subprocess.run(["dpkg-deb", "--raw-extract", str(deb), str(stage)], check=True)
    app = stage / "usr/lib/quartermaster/app"
    result = subprocess.run([sys.executable, "-I", "-B", "-c", APP_IMPORTS, str(app)], cwd=app,
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
