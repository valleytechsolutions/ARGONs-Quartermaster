import importlib.util
import json
from pathlib import Path

import pytest

from quartermaster.online import updates_check
from quartermaster.system import argon_update, config
from quartermaster.ui import gfx, recon_screens, screens
from quartermaster.ui.argon import ArgonUI
from quartermaster.ui.argon_pod import (DEFAULT_TOUCH, HEIGHT, TARGETS, WIDTH, ButtonKey, Buttons, Touch,
                                        Touchscreen, fit, load_touch, save_touch)
from quartermaster.ui.keys import Key
from tests.fakes import Display
from tests.test_ui import make_app, press

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setattr(Display, "profile", "argon-pod", raising=False)
    monkeypatch.setattr(Display, "width", WIDTH, raising=False)
    monkeypatch.setattr(Display, "height", HEIGHT, raising=False)
    made = make_app(tmp_path)
    yield made
    made.shutdown()


def raw_for(x, y, matrix=DEFAULT_TOUCH):
    a, b, c, d, e, f = matrix
    det = a * e - b * d
    x0, y0 = x - c, y - f
    return (e * x0 - b * y0) / det, (a * y0 - d * x0) / det


def tap(app, x, y, held=False, start=None):
    app.compose()
    app.square.handle(Touch("TAP", raw_for(x, y), held=held,
                            start=None if start is None else raw_for(*start)), app)
    app.dirty = True


def drawn(app, monkeypatch):
    found, put = [], gfx.Canvas.put

    def record(canvas, xy, text, f, fill=gfx.TEXT, anchor="la", *, direction=None):
        if canvas.image.size == (WIDTH, HEIGHT):
            found.append((text,) + canvas.ink(xy, text, f, anchor, direction=direction))
        return put(canvas, xy, text, f, fill, anchor, direction=direction)
    with monkeypatch.context() as patch:
        patch.setattr(gfx.Canvas, "put", record)
        image = app.compose()
    assert image.size == (WIDTH, HEIGHT)
    overflow = [entry for entry in found if entry[1] < -1 or entry[2] > WIDTH + 1]
    assert not overflow, overflow
    return " ".join(text for text, *_ in found)


def tile(app, label):
    index = [name for _, name, _ in app.screen.TILES].index(label)
    return 6 + 39 + 78 * (index % 4), 85 + 100 * (index // 4)


def test_the_pod_gets_its_own_touch_layout_on_the_full_screen(app, monkeypatch):
    assert isinstance(app.square, ArgonUI) and app.argon
    words = drawn(app, monkeypatch)
    for label in ("Wardrive", "Recon", "Logs", "Radio", "Hardware", "Settings", "Stats", "Node"):
        assert label in words
    for hint in ("Hold K3", "K2", "OK ·", "select ·"):
        assert hint not in words


def test_tapping_a_tile_opens_it_and_the_back_arrow_returns(app):
    tap(app, *tile(app, "Settings"))
    assert isinstance(app.screen, screens.Settings)
    tap(app, 12, 16)
    assert isinstance(app.screen, screens.Home)
    tap(app, *tile(app, "Logs"))
    assert app.screen.title.upper() == "LOGS"


def test_swipes_scroll_lists_and_a_held_finger_opens_more(app):
    tap(app, *tile(app, "Settings"))
    first = app.screen.index
    tap(app, 160, 60, start=(160, 200))
    app.compose()
    assert app.screen.index > first
    app.home()
    tap(app, 160, 120, held=True)
    labels = [label for label, _ in app.square.actions]
    assert app.square.mode == "actions"
    assert {"Settings", "Calibrate touch", "Shut down or restart"} <= set(labels)


def test_the_buttons_move_open_and_go_back(app):
    press(app, "DOWN")
    assert app.screen.index == 1
    press(app, "UP", "ENTER")
    assert app.wardriving or app.screen.title.upper() == "WARDRIVE"
    app.stop_wardrive()
    app.home()
    press(app, "DOWN", "ENTER")
    assert isinstance(app.screen, recon_screens.Recon)
    press(app, "ESC")
    assert isinstance(app.screen, screens.Home)
    press(app, "ESC")
    assert isinstance(app.screen, screens.Confirm) and "Restart" in app.screen.labels


def test_a_question_takes_a_tap_or_the_up_and_down_buttons(app):
    app.ask_quit()
    question = app.screen
    first = question.choice
    app.square.handle(ButtonKey("DOWN"), app)
    assert question.choice == (first + 1) % len(question.labels)


def test_the_pod_section_of_settings_is_only_on_the_pod(app, monkeypatch, tmp_path):
    tap(app, *tile(app, "Settings"))
    keys = [item[0] for item in app.screen.items]
    for key in config.ARGON_ACTIONS + ("screen_flip", "screen_swap_colours"):
        assert key in keys
    for key in ("pi_hat", "hg_status", "top_usb", "top_port", "top_board", "gps_power", "scout_status"):
        assert key not in keys
    assert config.ARGON_SECTION not in [item[1] for item in screens.Settings(diy=True).items]


def test_the_screen_colors_setting_changes_the_panel_at_once(app):
    seen = []
    app.display.configure = lambda flipped, swap: seen.append((flipped, swap))
    app.cfg["screen_swap_colours"] = True
    app.square.apply_screen()
    assert seen[-1] == (False, True)


def test_calibration_fits_four_taps_and_is_kept(app, tmp_path):
    app.square.setting("touch_calibrate", app)
    assert app.square.calibrating
    for x, y in TARGETS:
        app.square.handle(Touch("TAP", raw_for(x + 3, y - 2)), app)
    assert not app.square.calibrating
    assert load_touch(tmp_path / "touch.json") != DEFAULT_TOUCH
    assert app.square.point(raw_for(163, 118)) == (160, 120)


def test_calibration_matrix_round_trips(tmp_path):
    spots = [(32, 32), (288, 32), (288, 208), (32, 208)]
    matrix = fit([raw_for(x, y) for x, y in spots], spots)
    save_touch(tmp_path / "touch.json", matrix)
    assert load_touch(tmp_path / "touch.json") == pytest.approx(matrix)
    (tmp_path / "bad.json").write_text("{}")
    assert load_touch(tmp_path / "bad.json") == DEFAULT_TOUCH


def test_the_keyboard_types_with_taps_and_buttons(app, monkeypatch):
    app.open("Keys")
    press(app, "DOWN", "ENTER")
    assert isinstance(app.screen, screens.TextInput)
    words = drawn(app, monkeypatch)
    assert "q" in words and "OK" in words
    app.square.handle(ButtonKey("ENTER"), app)
    assert app.screen.value.endswith("1")


def test_a_usb_keyboard_still_types_into_a_text_box(app):
    app.open("Keys")
    press(app, "DOWN", "ENTER")
    app.screen.insert("x")
    assert app.screen.value.endswith("x")


def test_every_pod_screen_draws_within_the_screen(app, monkeypatch):
    for name in ("Wardrive", "Recon", "Logs", "Radio", "Hardware", "Settings", "Stats", "Node", "Keys"):
        app.open(name)
        drawn(app, monkeypatch)
        if app.wardriving:
            app.stop_wardrive()
        app.home()
    app.push(screens.About())
    assert "ARGON's Quartermaster" in drawn(app, monkeypatch)
    app.home()
    app.square.setting("touch_calibrate", app)
    drawn(app, monkeypatch)


def test_updates_show_an_install_button_only_when_a_newer_release_is_out(app, monkeypatch, tmp_path):
    monkeypatch.setattr(argon_update, "STATUS", tmp_path / "status.json")
    monkeypatch.setattr(app, "update_state", lambda: ("github", "1.5.20 is ready to install."))
    app.push(screens.Updates())
    words = drawn(app, monkeypatch)
    assert "Install update" in words
    started = []
    monkeypatch.setattr(argon_update, "start", lambda: started.append(1) or True)
    app.square.ask_install()
    assert isinstance(app.screen, screens.Confirm)
    app.screen.callback()
    assert started == [1]
    monkeypatch.setattr(app, "update_state", lambda: ("latest", "You have the latest version (1.5.16)."))
    app.home()
    app.push(screens.Updates())
    assert "Check again" in drawn(app, monkeypatch)


def test_no_update_starts_during_a_scan(app, monkeypatch):
    started = []
    monkeypatch.setattr(argon_update, "start", lambda: started.append(1) or True)
    app.start_wardrive()
    app.square.ask_install()
    assert not isinstance(app.screen, screens.Confirm) and not started
    app.stop_wardrive()


def test_the_update_status_file_is_read_safely(tmp_path):
    path = tmp_path / "status.json"
    assert argon_update.status(path) is None
    path.write_text("not json")
    assert argon_update.status(path) is None
    path.write_text(json.dumps({"state": "downloading", "words": "Downloading", "progress": 0.5, "at": 100}))
    assert argon_update.status(path, clock=lambda: 200)["progress"] == 0.5
    assert argon_update.status(path, clock=lambda: 100 + 46 * 60)["state"] == "failed"
    assert argon_update.busy(path) is False


def test_starting_an_update_asks_systemd_for_the_one_unit():
    calls = []

    class Done:
        returncode = 0
    assert argon_update.start(run=lambda args, **kw: calls.append(args) or Done())
    assert calls == [["systemctl", "start", "--no-block", "argons-quartermaster-update.service"]]


def release(tag, assets, **extra):
    return dict(tag_name=tag, draft=False, prerelease=False, assets=assets, **extra)


def deb(version, digest="sha256:" + "a" * 64):
    return {"name": "argons-quartermaster_%s_all.deb" % version, "digest": digest,
            "browser_download_url": "https://github.com/x/%s.deb" % version}


def test_the_app_looks_for_releases_of_this_project_only():
    assert "ARGONs-Quartermaster" in updates_check.ARGON_RELEASES
    releases = [release("v1.5.20", [deb("1.5.20")]), release("v1.5.30", [], ), dict(release("v1.5.40", [deb("1.5.40")]), prerelease=True), release("pi-v1.5.50", [deb("1.5.50")])]
    assert updates_check.argon_version(releases) == "1.5.20"
    body = json.dumps(releases).encode()
    state, version, text = updates_check.check_argon("1.5.16", opener=lambda url, current: body)
    assert (state, version) == (updates_check.GITHUB, "1.5.20") and "1.5.20" in text
    assert updates_check.check_argon("1.5.20", opener=lambda url, current: body)[0] == updates_check.LATEST


def helper():
    spec = importlib.util.spec_from_file_location("argon_update_helper", ROOT / "packaging" / "argon-update.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_updater_picks_the_newest_published_package_with_its_checksum():
    up = helper()
    sums = {"name": "argons-quartermaster_1.5.20_all.deb.sha256", "browser_download_url": "https://github.com/s"}
    releases = [release("v1.5.18", [deb("1.5.18")]), release("v1.5.20", [deb("1.5.20"), sums]),
                {"tag_name": "v1.6.0", "draft": True, "assets": [deb("1.6.0")]}]
    version, asset, found = up.newest(releases)
    assert version == "1.5.20" and found == sums
    assert up.expected_sha256(asset, None) == "a" * 64
    assert up.newest([]) is None and up.newest({"message": "rate limited"}) is None


def test_the_updater_downloads_only_from_github():
    up = helper()
    up.checked_url("https://objects.githubusercontent.com/x")
    for bad in ("http://github.com/x", "https://evil.example/x", "https://github.com.evil.example/x", "file:///x"):
        with pytest.raises(ValueError):
            up.checked_url(bad)


def test_the_updater_refuses_a_download_that_does_not_match(monkeypatch, tmp_path):
    up = helper()
    said = []
    monkeypatch.setattr(up, "say", lambda state, words, version="", progress=None: said.append(state))
    monkeypatch.setattr(up, "CACHE", tmp_path)
    monkeypatch.setattr(up, "installed", lambda: "1.5.16")
    releases = json.dumps([release("v1.5.20", [deb("1.5.20")])]).encode()

    def fetch(url, accept=None, largest=None, into=None, progress=None):
        if into is None:
            return releases
        into.write(b"not the package")
        return "b" * 64
    monkeypatch.setattr(up, "fetch", fetch)
    ran = []
    monkeypatch.setattr(up.subprocess, "run", lambda *a, **k: ran.append(a))
    up.run()
    assert said[-1] == "failed" and not ran
    monkeypatch.setattr(up, "installed", lambda: "1.5.20")
    up.run()
    assert said[-1] == "latest"


def test_button_roles_and_the_upside_down_pod():
    buttons = Buttons()
    assert [buttons.role(pin) for pin in (16, 20, 21, 26)] == ["up", "back", "ok", "down"]
    buttons.flipped = True
    assert [buttons.role(pin) for pin in (16, 26)] == ["down", "up"]


def touch(screen, points, start=0.0, step=0.05):
    from quartermaster.ui.argon_pod import ABS_X, ABS_Y, BTN_TOUCH, EV_ABS, EV_KEY, EV_SYN
    keys, now = screen.feed(EV_KEY, BTN_TOUCH, 1, start), start
    for x, y in points:
        now += step
        screen.feed(EV_ABS, ABS_X, x, now)
        screen.feed(EV_ABS, ABS_Y, y, now)
        keys += screen.feed(EV_SYN, 0, 0, now)
        keys += screen.timers(now)
    return keys + screen.feed(EV_KEY, BTN_TOUCH, 0, now), now


def test_a_drag_is_a_swipe_and_never_a_hold():
    screen = Touchscreen(path="/nonexistent")
    keys, _ = touch(screen, [(1000 + i * 150, 2000) for i in range(20)])
    assert [key.held for key in keys] == [False]
    assert keys[0].raw[0] - keys[0].start[0] > 1500


def test_a_still_finger_is_a_tap_or_a_hold():
    screen = Touchscreen(path="/nonexistent")
    keys, _ = touch(screen, [(1500, 1500)] * 6)
    assert len(keys) == 1 and not keys[0].held and keys[0].raw == (1500, 1500)
    keys, _ = touch(screen, [(1500, 1500)] * 20)
    assert keys[0].held and len([k for k in keys if not k.held]) == 0


def test_holding_k3_opens_more_and_holding_k2_goes_home():
    from quartermaster.ui.argon_pod import BACK_HOLD, OK_HOLD
    buttons = Buttons()
    assert buttons.edge(21, True, 0.0) == []
    assert [k.name for k in buttons.timers(OK_HOLD + 0.01)] == ["TAB"]
    assert buttons.edge(21, False, 1.0) == []
    buttons.edge(20, True, 2.0)
    assert [k.name for k in buttons.timers(2.0 + BACK_HOLD + 0.01)] == ["HAT_HOME"]
    buttons.edge(21, True, 5.0)
    assert [k.name for k in buttons.edge(21, False, 5.1)] == ["ENTER"]
    assert all(isinstance(k, ButtonKey) for k in buttons.edge(16, True, 6.0))


def test_terminal_draws_and_takes_keys(app, monkeypatch):
    pyte = pytest.importorskip("pyte")
    from quartermaster.ui import argon_terminal
    terminal = argon_terminal.Terminal()
    sent = []
    terminal.screen = pyte.Screen(argon_terminal.COLS, terminal.rows())
    terminal.stream = pyte.ByteStream(terminal.screen)
    terminal.process = object()
    monkeypatch.setattr(terminal, "send", sent.append)
    monkeypatch.setattr(terminal, "close", lambda app=None: setattr(terminal, "process", None))
    app.push(terminal)
    terminal.stream.feed(b"pi@quartermaster:~ $ ")
    assert app.compose().size == (WIDTH, HEIGHT)
    app.square.handle(Key("x", "x"), app)
    assert sent[-1] == b"x"
    terminal.typed("Ctrl")
    terminal.typed("c")
    assert sent[-1] == b"\x03"
    app.square.handle(ButtonKey("ESC"), app)
    assert not isinstance(app.screen, argon_terminal.Terminal)


def test_the_terminal_logs_in_as_the_pis_user():
    import pwd
    from quartermaster.ui import argon_terminal
    entries = [pwd.struct_passwd(e) for e in (("root", "x", 0, 0, "", "/root", "/bin/bash"),
                                              ("_quartermaster", "x", 59999, 59999, "", "/", "/usr/sbin/nologin"),
                                              ("pi", "x", 1000, 1000, "", "/home/pi", "/bin/bash"))]
    assert argon_terminal.login_user(entries) == "pi"
    assert argon_terminal.login_user(entries[:2]) is None


def test_the_package_ships_the_pod_files():
    from tools import build_deb
    assert build_deb.PACKAGE == "argons-quartermaster"
    assert "--display argon-pod" in (ROOT / "tools" / "build_deb.py").read_text()
    assert "python3-pyte" in build_deb.DEPENDS
