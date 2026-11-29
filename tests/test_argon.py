import json
import re
import sys
from types import SimpleNamespace
from unittest.mock import Mock

from PIL import Image
import pytest

from quartermaster import config, updates_check
from quartermaster.ui import argon, gfx, screens
from quartermaster.ui.argon import Buttons, Touch, Touchscreen
from quartermaster.ui.keys import EV_KEY
from tests.fakes import Display
from tests.test_ui import make_app, press, screen_text


pytestmark = pytest.mark.skipif(gfx.H != argon.HEIGHT, reason="runs with QUARTERMASTER_DISPLAY=argon-pod, see "
                                                         "test_argon_layout.py")


def raw_for(x, y, matrix=argon.DEFAULT_TOUCH):
    a, b, c, d, e, f = matrix
    det = a * e - b * d
    return (e * (x - c) - b * (y - f)) / det, (a * (y - f) - d * (x - c)) / det


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setattr(Display, "profile", argon.PROFILE, raising=False)
    monkeypatch.setattr(Display, "width", argon.WIDTH, raising=False)
    monkeypatch.setattr(Display, "height", argon.HEIGHT, raising=False)
    return make_app(tmp_path)


def tap(app, x, y, held=False, repeat=False):
    app.square.handle(Touch("TAP", raw_for(x, y), held=held, repeat=repeat), app)
    app.step(0)
    return app.compose()


def test_every_frame_is_the_native_320_by_240_screen(app):
    assert isinstance(app.square, argon.ArgonUI)
    assert app.compose().size == (320, 240)
    for _, label, _ in screens.Home.TILES:
        if label == "Wardrive":
            continue
        app.open(label)
        assert app.compose().size == (320, 240)
    app.busy("Starting wardrive…")
    assert app.display.last.size == (320, 240)


def test_tapping_an_icon_opens_it_and_the_status_line_names_the_chosen_one(app, drawn):
    for index, (x, y, w, h) in enumerate(app.square.tiles()):
        assert app.square.tile_at(x + w // 2, y + h // 2) == index
    text = screen_text(app, drawn)
    assert "WARDRIVE · " in text
    x, y, w, h = app.square.tiles()[5]
    tap(app, x + w // 2, y + h // 2)
    assert isinstance(app.screen, screens.Settings)


def test_the_menu_shows_only_icons(app, drawn):
    text = screen_text(app, drawn)
    for _, label, _ in screens.Home.TILES:
        assert label not in text.split("\n")


def test_a_finger_held_on_the_menu_opens_its_more_list_without_opening_an_icon(app):
    x, y, w, h = app.square.tiles()[0]
    tap(app, x + w // 2, y + h // 2, held=True)
    tap(app, x + w // 2, y + h // 2, held=True, repeat=True)
    assert app.square.mode == "actions" and isinstance(app.screen, screens.Home)
    assert [label for label, _ in app.square.actions][-2:] == ["Calibrate touch", "Shut down"]
    assert not app.wardriving


def test_outer_buttons_move_through_the_icons_and_ok_opens(app):
    press(app, "ARGON_NEXT", "ARGON_NEXT")
    assert app.screen.index == 2
    press(app, "ARGON_PREV", "ARGON_PREV", "ARGON_PREV")
    assert app.screen.index == len(screens.Home.TILES) - 1
    press(app, "ARGON_OK")
    assert isinstance(app.screen, screens.About)


def test_back_never_quits_from_the_menu(app):
    press(app, "ARGON_BACK", "ESC", "Q", "BACKSPACE")
    assert isinstance(app.screen, screens.Home) and app.running


def test_in_a_list_the_outer_buttons_move_up_and_down_and_back_returns(app):
    app.open("Settings")
    start = app.screen.index
    press(app, "ARGON_NEXT")
    assert app.screen.index > start
    press(app, "ARGON_PREV")
    assert app.screen.index == start
    press(app, "ARGON_BACK")
    assert isinstance(app.screen, screens.Home)


def test_held_back_or_a_double_press_goes_to_the_menu_from_deep_inside(app):
    app.open("Settings")
    press(app, "ARGON_OK")
    assert isinstance(app.screen, screens.Picker)
    press(app, "ARGON_HOME")
    assert isinstance(app.screen, screens.Home) and len(app.stack) == 1








def test_there_are_no_touch_pads_and_a_held_finger_opens_more_anywhere(app, drawn):
    app.open("Settings")
    start = app.screen.index
    for x in (30, 96, 160, 224, 288):
        tap(app, x, 200)
    assert isinstance(app.screen, screens.Settings) and app.square.mode == ""
    assert app.screen.index == start
    text = screen_text(app, drawn)
    assert "K3\nChange\nK2\nBack" in text
    app.open("Logs")
    tap(app, 160, 120, held=True)
    tap(app, 160, 120, held=True, repeat=True)
    assert app.square.mode == "actions" and isinstance(app.screen, screens.Logs)


def test_every_screen_uses_the_full_height(app):
    app.open("Settings")
    assert type(app.screen).VISIBLE > 7
    frame = app.compose()
    assert frame.size == (320, 240)
    rows = [y for y in range(gfx.STATUS_H, 240 - gfx.FOOTER_H) if any(
        sum(frame.getpixel((x, y))) > 300 for x in range(10, 200, 4))]
    assert max(rows) > 185


def test_tapping_the_chosen_line_opens_it(app):
    app.open("Settings")
    app.compose()
    top, bottom = app.square.content
    tap(app, 100, (top + bottom) // 2)
    assert isinstance(app.screen, screens.Picker)


def test_more_lists_the_keys_of_a_screen_and_runs_one(app):
    press(app, "ARGON_OK")
    assert app.wardriving
    filtered = app.screen.filter
    tap(app, 160, 100, held=True)
    assert app.square.mode == "actions"
    assert app.square.actions[0][0].startswith("Filter: ")
    press(app, "ARGON_OK")
    assert app.square.mode == "" and app.screen.filter != filtered
    press(app, "ARGON_MORE")
    assert app.square.mode == "actions"
    press(app, "ARGON_BACK")
    assert app.square.mode == "" and app.wardriving


def test_tapping_a_choice_of_a_question_picks_it_then_a_second_tap_confirms(app):
    press(app, "ARGON_OK", "ARGON_OK")
    assert isinstance(app.screen, screens.Confirm)
    assert app.screen.choice == 1
    labels = app.screen.labels
    x0, _, x1, y1 = app.screen.box()
    width = (x1 - x0 - 24 - 6 * (len(labels) - 1)) // len(labels)
    cancel = x0 + 12 + width // 2
    tap(app, cancel, y1 - 16)
    assert isinstance(app.screen, screens.Confirm) and app.screen.choice == 0
    tap(app, cancel, y1 - 16)
    assert not isinstance(app.screen, screens.Confirm) and app.wardriving


def test_shut_down_asks_first_then_quits_for_the_power_off(app):
    press(app, "ARGON_MORE")
    labels = [label for label, _ in app.square.actions]
    assert labels[-2:] == ["Calibrate touch", "Shut down"]
    app.square.index = len(labels) - 1
    press(app, "ARGON_OK")
    assert isinstance(app.screen, screens.Confirm) and app.screen.title == "Shut down the Pi?"
    press(app, "ARGON_NEXT", "ARGON_OK")
    assert not app.running and app.power_off


def test_the_on_screen_keyboard_types_erases_and_saves(app):
    saved = []
    app.push(screens.TextInput("Name", saved.append))
    app.compose()
    rows = argon.LAYERS["abc"]

    def key_at(char):
        for r, row in enumerate(rows):
            if char in row:
                c = row.index(char)
                return c * argon.KEY_W + argon.KEY_W // 2, argon.KEYS_TOP + r * argon.KEY_H + argon.KEY_H // 2
        raise KeyError(char)
    for char in "qmx":
        tap(app, *key_at(char))
    tap(app, *key_at("\b"))
    tap(app, *key_at("\x0e"))
    assert app.square.layer == "ABC"
    tap(app, *key_at("a"))
    assert app.square.layer == "abc"
    assert app.screen.value == "qmA"
    press(app, "ARGON_NEXT", "ARGON_OK")
    assert app.screen.value == "qmAs"
    tap(app, *key_at("\n"))
    assert saved == ["qmAs"]


def test_calibration_learns_the_panel_and_keeps_it(app, tmp_path):
    turned = (0.05, -0.08, 300.0, 0.09, 0.0, -20.0)
    app.square.calibrate()
    for x, y in argon.TARGETS:
        app.square.handle(Touch("TAP", raw_for(x, y, turned)), app)
    assert app.square.mode == ""
    assert all(abs(a - b) < 1e-6 for a, b in zip(app.square.matrix, turned))
    stored = json.loads((tmp_path / "touch.json").read_text())["matrix"]
    assert argon.load_touch(tmp_path / "touch.json") == tuple(stored)
    assert app.square.point(raw_for(100, 50, turned)) == (100, 50)


def test_calibration_refuses_taps_that_do_not_line_up(app):
    app.square.calibrate()
    for raw in ((100, 100), (3000, 200), (100, 3500), (3500, 3600)):
        app.square.handle(Touch("TAP", raw), app)
    assert app.square.mode == "calibrate" and app.square.calibration == []
    press(app, "ARGON_BACK")
    assert app.square.mode == "" and app.square.matrix == argon.DEFAULT_TOUCH


def test_a_flipped_screen_turns_touch_and_buttons_round(app):
    app.change("screen_flip", True)
    app.compose()
    assert app.square.point(raw_for(10, 20)) == (309, 219)
    buttons = Buttons()
    buttons.flipped = True
    assert [buttons.role(pin) for pin in argon.BUTTONS] == ["next", "ok", "back", "prev"]


def test_settings_offer_the_screen_choices_and_hide_tones_on_the_pod(app):
    app.open("Settings")
    keys = [key for key, *_ in app.screen.items]
    assert {"screen_flip", "screen_swap_colours", "touch_calibrate"} <= set(keys)
    assert not {"drive_alert_tones", "drive_alert_volume", "recon_sound", "lora", "gps_power"} & set(keys)
    assert {"screen_flip", "touch_calibrate"}.isdisjoint(key for key, *_ in screens.Settings(diy=True).items)
    assert {"screen_flip", "touch_calibrate"}.isdisjoint(key for key, *_ in screens.Settings().items)


def test_the_screen_settings_are_saved(tmp_path):
    cfg = config.load(tmp_path / "config.json")
    assert cfg["screen_flip"] is False and cfg["screen_swap_colours"] is False
    cfg.update(screen_flip=True, screen_swap_colours=True)
    config.save(cfg, tmp_path / "config.json")
    again = config.load(tmp_path / "config.json")
    assert again["screen_flip"] is True and again["screen_swap_colours"] is True


def test_screens_name_the_pods_controls(app, drawn):
    app.open("Keys")
    press(app, "ARGON_NEXT")
    assert "Hold K3 and choose Test" in screen_text(app, drawn)
    app.open("About")
    text = screen_text(app, drawn)
    assert "ARGON's Quartermaster" in text and "K2\nBack\nHold K3\nMore" in text


def test_buttons_tap_hold_repeat_and_press_twice():
    b = Buttons()
    k1, k2, k3, k4 = argon.BUTTONS
    assert b.edge(k1, True, 0.0) == ["ARGON_PREV"]
    assert b.timers(0.3) == []
    assert [k.repeat for k in b.timers(0.46)] == [True]
    assert b.edge(k1, False, 0.5) == []
    assert b.edge(k3, True, 1.0) == []
    assert b.edge(k3, False, 1.2) == ["ARGON_OK"]
    b.edge(k3, True, 2.0)
    assert b.timers(2.61) == ["ARGON_MORE"]
    assert b.edge(k3, False, 2.8) == []
    assert b.edge(k2, True, 3.0) == ["ARGON_BACK"]
    b.edge(k2, False, 3.1)
    assert b.edge(k2, True, 3.3) == ["ARGON_HOME"]
    b.edge(k2, False, 3.4)
    assert b.edge(k2, True, 5.0) == ["ARGON_BACK"]
    assert b.timers(5.71) == ["ARGON_HOME"]
    assert b.edge(k4, True, 6.0) == ["ARGON_NEXT"]


def test_the_touch_panel_reports_a_tap_at_the_middle_reading_and_a_hold():
    t = Touchscreen(path="/nonexistent")
    feed = []
    feed += t.feed(EV_KEY, argon.BTN_TOUCH, 1, 0.0)
    for i, (x, y) in enumerate([(4000, 10), (1200, 2100), (1210, 2090), (1190, 2110), (1205, 2100), (1200, 2105),
                                (10, 4000)]):
        feed += t.feed(argon.EV_ABS, argon.ABS_X, x, 0.01 * i)
        feed += t.feed(argon.EV_ABS, argon.ABS_Y, y, 0.01 * i)
        feed += t.feed(argon.EV_SYN, 0, 0, 0.01 * i)
    feed += t.feed(EV_KEY, argon.BTN_TOUCH, 0, 0.2)
    assert len(feed) == 1 and not feed[0].held
    assert abs(feed[0].raw[0] - 1200) <= 10 and abs(feed[0].raw[1] - 2100) <= 10
    t.feed(EV_KEY, argon.BTN_TOUCH, 1, 1.0)
    t.feed(argon.EV_SYN, 0, 0, 1.01)
    held = t.timers(1.61)
    assert len(held) == 1 and held[0].held and not held[0].repeat
    assert t.timers(1.77)[0].repeat
    assert t.feed(EV_KEY, argon.BTN_TOUCH, 0, 1.8) == []


def test_the_touchscreen_is_found_by_its_driver_name(tmp_path):
    listing = tmp_path / "devices"
    listing.write_text("I: Bus=0003\nN: Name=\"Logitech USB Keyboard\"\nH: Handlers=sysrq kbd event0\n\n"
                       "I: Bus=001c\nN: Name=\"ADS7846 Touchscreen\"\nH: Handlers=mouse0 event3\n")
    assert argon.find_touchscreen(listing) == "/dev/input/event3"


@pytest.fixture
def panel(monkeypatch):
    gpio, bus = Mock(), Mock()
    gpio.LOW, gpio.HIGH, gpio.OUT, gpio.BCM = 0, 1, "out", "bcm"
    sent = []
    bus.writebytes.side_effect = lambda data: sent.append(("cmd", bytes(data)))
    bus.writebytes2.side_effect = lambda data: sent.append(("data", bytes(data)))
    monkeypatch.setitem(sys.modules, "RPi", SimpleNamespace(GPIO=gpio))
    monkeypatch.setitem(sys.modules, "RPi.GPIO", gpio)
    monkeypatch.setitem(sys.modules, "spidev", SimpleNamespace(SpiDev=lambda: bus))
    monkeypatch.setattr(argon.time, "sleep", lambda s: None)
    return gpio, bus, sent


def test_the_screen_starts_like_argons_overlay_and_sends_only_changed_rows(panel):
    gpio, bus, sent = panel
    display = argon.ArgonDisplay()
    bus.open.assert_called_once_with(0, 0)
    assert bus.max_speed_hz == argon.SPI_HZ
    commands = [data[0] for kind, data in sent if kind == "cmd"]
    assert commands[:2] == [0xEF, 0xCF] and commands[-2:] == [0x11, 0x29]
    madctl = sent[[i for i, (k, d) in enumerate(sent) if d == b"\x36"][0] + 1]
    assert madctl == ("data", bytes([argon.MADCTL_MV | argon.MADCTL_BGR]))
    gpio.setup.assert_any_call(argon.DC, "out", initial=0)
    del sent[:]
    frame = Image.new("RGB", (320, 240), (245, 179, 1))
    display.show(frame)
    pixels = [d for k, d in sent if k == "data"][-1]
    assert len(pixels) == 320 * 240 * 2 and pixels[:2] == bytes([0xF5, 0x80])
    del sent[:]
    display.show(frame)
    assert sent == []
    frame.putpixel((5, 100), (0, 0, 0))
    frame.putpixel((5, 102), (0, 0, 0))
    display.show(frame)
    assert ("data", bytes([0, 100, 0, 102])) in sent
    assert len([d for k, d in sent if k == "data"][-1]) == 320 * 3 * 2
    with pytest.raises(ValueError):
        display.show(Image.new("RGB", (240, 320)))
    display.close()
    gpio.output.assert_called_with(argon.LIGHT, 0)


def test_flipping_the_screen_and_swapping_colours_change_only_the_scan_order(panel):
    _, _, sent = panel
    display = argon.ArgonDisplay()
    del sent[:]
    display.configure(True, True)
    assert sent == [("cmd", b"\x36"), ("data", bytes([argon.MADCTL_MV | argon.MADCTL_MY | argon.MADCTL_MX]))]
    del sent[:]
    display.configure(True, True)
    assert sent == []


def test_updates_come_from_the_argon_releases_only():
    releases = [
        {"tag_name": "v1.4.0", "assets": [{"name": "argons-quartermaster_1.4.0_all.deb"}]},
        {"tag_name": "v1.5.0", "prerelease": True, "assets": [{"name": "argons-quartermaster_1.5.0_all.deb"}]},
        {"tag_name": "pi-v2.0.0", "assets": [{"name": "quartermaster-pi_2.0.0_all.deb"}]},
    ]
    urls = []

    def opener(url, current):
        urls.append(url)
        return json.dumps(releases).encode()
    state, version, _ = updates_check.check_argon("1.3.0", opener)
    assert (state, version) == (updates_check.GITHUB, "1.4.0")
    assert urls == [updates_check.ARGON_RELEASES] and "ARGONs-Quartermaster" in urls[0]
    assert updates_check.check_argon("1.4.0", opener)[0] == updates_check.LATEST


ARGON_LACKS = re.compile(r"[Pp]ress K\d|K\d (?:back|actions|list)\b|[Jj]oystick|Waveshare|\bHAT\b|Pan details|DIY|"
                         r"[Cc]ardputer|CARDPUTER|[Aa]pp ?[Ss]tore|\b[Pp]ress [A-Z0-9]\b|\bSPACE\b|\b[Pp]ads?\b")


def test_no_screen_of_the_pictures_names_another_device_or_a_key_the_pod_does_not_have(tmp_path, drawn):
    from tools import render_argon, render_screens
    render_argon.shots(tmp_path / "pictures")
    root = tmp_path / "tour"
    render_screens.old_logs(root)
    app = render_screens.build(root, render_argon.Pod())

    def look(name):
        app.compose()
        if app.square.mode == "":
            drawn.extend(label for label, _ in app.square.options(app))
    render_screens.tour(app, root, look)
    app.shutdown()
    assert len(drawn) > 1000
    text = " ".join(drawn)
    wrong = [text[max(0, found.start() - 30):found.end() + 30] for found in ARGON_LACKS.finditer(text)]
    assert not wrong, wrong
