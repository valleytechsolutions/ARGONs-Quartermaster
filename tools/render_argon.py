#!/usr/bin/env python3
"""Draw the pictures of ARGON's Quartermaster for the README and the guide, with sample data:

    python3 tools/render_argon.py --out docs/screens

Every picture is the 320x240 screen exactly as the Argon POD shows it, drawn at twice its size, reached by taps the
way a finger would. pod.png is the home screen inside a drawing of the POD with its four buttons named. Dates are
drawn in UTC so every computer draws the same.
"""

import argparse
import os
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from render_screens import Display, build, flagged, flock, heard, old_logs, press, steady  # noqa: E402
from quartermaster import __version__  # noqa: E402
from quartermaster.alerts import tones  # noqa: E402
from quartermaster.online import updates_check  # noqa: E402
from quartermaster.ui import gfx  # noqa: E402
from quartermaster.ui.argon_pod import DEFAULT_TOUCH, HEIGHT, WIDTH, Touch  # noqa: E402

ZOOM = 2


class Pod(Display):
    profile = "argon-pod"

    def __init__(self):
        super().__init__()
        self.width, self.height = WIDTH, HEIGHT


def raw_for(x, y, matrix=DEFAULT_TOUCH):
    a, b, c, d, e, f = matrix
    det = a * e - b * d
    x0, y0 = x - c, y - f
    return (e * x0 - b * y0) / det, (a * y0 - d * x0) / det


def tap(app, x, y, held=False):
    steady(app)
    app.square.handle(Touch("TAP", raw_for(x, y), held=held), app)
    app.step(0)


def swipe(app, start, end):
    app.square.handle(Touch("TAP", raw_for(*end), start=raw_for(*start)), app)
    app.step(0)


def tile(index):
    return 40 + 78 * (index % 4), 80 + 100 * (index // 4)


def shots(root):
    old_logs(root)
    app = build(root, Pod())
    app.hw.battery = None
    app.updates = lambda: (updates_check.LATEST, __version__, "You have the latest version (%s)." % __version__)
    pictures = {}

    def shot(name):
        pictures[name] = steady(app).resize((WIDTH * ZOOM, HEIGHT * ZOOM), 0)

    shot("menu")
    tap(app, *tile(0))
    heard(app)
    shot("wardrive")
    tap(app, 300, 16)
    shot("more")
    press(app, "ESC", "ENTER")
    shot("stop")
    press(app, "ESC")
    flock(app)
    shot("alert")
    app.stop_wardrive()
    app.home()
    tap(app, *tile(4))
    shot("hardware")
    app.home()
    tap(app, *tile(5))
    shot("settings")
    screen = app.screen
    screen.index = next(i for i, item in enumerate(screen.items) if item[0] == "screen_flip")
    shot("settings-pod")
    app.home()
    tap(app, *tile(2))
    shot("logs")
    app.home()
    tap(app, *tile(1))
    shot("recon-ready")
    press(app, "SPACE")
    flagged(app)
    press(app)
    shot("recon")
    app.stop_recon()
    app.home()
    app.open("Keys")
    press(app, "DOWN", "ENTER")
    for char in "AID0f1e2d3c":
        app.screen.insert(char)
    shot("keyboard")
    app.home()
    tap(app, *tile(5))
    screen = app.screen
    screen.index = next(i for i, item in enumerate(screen.items) if item[0] == "check_updates")
    press(app, "ENTER")
    for _ in range(100):
        if app.update_state()[0] != "busy":
            break
        time.sleep(0.02)
    press(app)
    shot("updates")
    app.home()
    app.square.setting("touch_calibrate", app)
    app.square.calibration = [raw_for(32, 32)]
    shot("calibrate")
    app.square.calibrating = False
    app.home()
    app.shutdown()
    return pictures


def pod(menu):
    """The home screen inside a drawing of the Argon POD, its four buttons above the screen named left to right."""
    width, height = menu.width + 120, menu.height + 230
    c = gfx.Canvas((width, height), plain=True)
    c.rect((0, 0, width, height), fill=(232, 234, 236))
    c.rect((20, 20, width - 21, height - 21), fill=(32, 34, 38), radius=36)
    c.rect((50, 150, width - 51, height - 51), fill=(12, 12, 14), radius=10)
    c.paste(menu, (60, 160))
    labels = (("K1", "Up"), ("K2", "Back"), ("K3", "OK"), ("K4", "Down"))
    gap = (width - 120) // 4
    for i, (name, role) in enumerate(labels):
        cx = 60 + gap * i + gap // 2
        c.rect((cx - 44, 46, cx + 44, 96), fill=(70, 74, 80), outline=(110, 116, 124), radius=12, width=3)
        c.text_center(cx, 56, name, gfx.font("bold", 24), (230, 232, 235))
        c.text_center(cx, 106, role, gfx.font("bold", 22), gfx.GOLD)
    return c.image


def main():
    tones.find_player = lambda: None
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "docs" / "screens"))
    args = parser.parse_args()
    os.environ["TZ"] = "UTC"
    time.tzset()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    pictures = shots(Path(tempfile.mkdtemp(prefix="argon-shots-")))
    for name, picture in pictures.items():
        picture.save(out / (name + ".png"))
    pod(pictures["menu"]).save(out / "pod.png")
    print("%d pictures in %s" % (len(pictures) + 1, out))


if __name__ == "__main__":
    main()
