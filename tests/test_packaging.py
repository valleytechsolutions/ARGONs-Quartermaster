import re
import shutil
import subprocess
from pathlib import Path

import pytest

from quartermaster import __version__
from tools import build_deb

ROOT = Path(__file__).resolve().parents[1]
PACKAGING = ROOT / "packaging"


def unit(name):
    return (PACKAGING / name).read_text()


def settings(text):
    found = {}
    for line in text.splitlines():
        if "=" in line and not line.startswith(("#", ";")):
            key, _, value = line.partition("=")
            found.setdefault(key.strip(), []).append(value.strip())
    return found


@pytest.mark.skipif(not shutil.which("dpkg-deb"), reason="building a Debian package requires dpkg-deb")
def test_the_argon_package_has_its_own_name_and_starts_the_argon_pod_screen(tmp_path):
    deb = build_deb.build(tmp_path)
    assert deb.name == "argons-quartermaster_%s_all.deb" % __version__
    meta = subprocess.check_output(["dpkg-deb", "-f", str(deb)], text=True)
    assert "Package: argons-quartermaster\n" in meta
    assert "Conflicts: quartermaster, quartermaster-pi\n" in meta
    assert "Homepage: https://github.com/valleytechsolutions/ARGONs-Quartermaster\n" in meta
    depends = subprocess.check_output(["dpkg-deb", "-f", str(deb), "Depends"], text=True).strip().split(", ")
    assert {"python3-spidev", "python3-gpiozero", "python3-numpy", "firmware-realtek", "firmware-mediatek",
            "firmware-atheros"} <= set(depends)
    assert "python3-rpi-lgpio | python3-rpi.gpio" in depends
    assert not [name for name in depends if "luma" in name]
    stage = tmp_path / "unpack"
    subprocess.run(["dpkg-deb", "--raw-extract", str(deb), str(stage)], check=True)
    launcher = stage / "usr/bin/quartermaster"
    assert launcher.stat().st_mode & 0o111
    assert "exec /usr/bin/python3 -m quartermaster --display argon-pod \"$@\"" in launcher.read_text()
    assert (stage / "usr/lib/quartermaster/app/quartermaster/ui/argon.py").is_file()
    service = (stage / "usr/lib/systemd/system/quartermaster@.service").read_text()
    assert "User=%i\n" in service and "ExecStart=/usr/bin/quartermaster\n" in service
    assert "Description=ARGON's Quartermaster for %i\n" in service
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


def test_the_package_never_touches_the_cardputer_or_the_store():
    for path in (PACKAGING / "postinst", PACKAGING / "prerm", ROOT / "tools" / "build_deb.py"):
        text = path.read_text()
        assert "APPLaunch" not in text and "CardputerZero/packages" not in text, path.name
