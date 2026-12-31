"""The package leaves CardputerZero modules out. The POD's screens must work without them."""

import builtins

import pytest

from quartermaster.ui import screens
from tests.fakes import Display
from tests.test_nodes import HUB, hub_rig
from tests.test_ui import make_app, press
from tools import build_deb


def dotted(names):
    return {"quartermaster." + name[:-3].replace("/", ".") for name in names}


@pytest.fixture
def host(monkeypatch):
    package = build_deb
    monkeypatch.setattr(Display, "profile", "argon-pod", raising=False)
    monkeypatch.setattr(Display, "width", 320, raising=False)
    monkeypatch.setattr(Display, "height", 240, raising=False)
    missing, original = dotted(package.CARDPUTER_ONLY), builtins.__import__

    def installed(name, globals=None, locals=None, fromlist=(), level=0):
        wanted = {name} | {name + "." + item for item in fromlist or ()}
        absent = sorted(wanted & missing)
        if absent:
            raise ModuleNotFoundError("No module named %r" % absent[0], name=absent[0])
        return original(name, globals, locals, fromlist, level)
    monkeypatch.setattr(builtins, "__import__", installed)


@pytest.mark.parametrize("auto_start", [False, True])
def test_startup_finishes_and_auto_start_records(host, tmp_path, auto_start):
    app = make_app(tmp_path, auto_start=auto_start, country_set=True)
    try:
        app.step(0)
        assert app._booted and app.wardriving is auto_start
        assert isinstance(app.screen, screens.Wardrive if auto_start else screens.Home)
    finally:
        app.shutdown()


def test_hardware_and_node_details_open(host, tmp_path):
    rig = hub_rig(tmp_path / "bus", allow_scout=False)
    app = make_app(tmp_path, manager=rig.manager)
    try:
        rig.manager.scan()
        rig.settle()
        for page in (screens.Hardware(), screens.Nodes(), screens.NodeDetail(HUB)):
            app.push(page)
            assert app.compose().getbbox() and app.screen is page
            press(app, "DOWN", "UP")
            assert app.screen is page
    finally:
        app.shutdown()
