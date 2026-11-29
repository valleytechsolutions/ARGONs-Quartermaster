#!/usr/bin/env python3
"""Draw the pictures of ARGON's Quartermaster for the README and the guide, with sample data:

    python3 tools/render_argon.py --out docs/screens

Every picture is the 320x240 screen exactly as the Argon POD shows it, drawn at twice its size, plus pod.png, the
menu inside a drawing of the POD with its four buttons named. Dates are drawn in UTC so every computer draws the same.
"""

import argparse
import os
from pathlib import Path
import sys
import tempfile
import time

os.environ["QUARTERMASTER_DISPLAY"] = "argon-pod"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from render_screens import (Display, build, flagged, flock, heard, old_logs, plug_in_stick, press,  # noqa: E402
                            steady)
from quartermaster import tones  # noqa: E402
from quartermaster.ui import argon, gfx  # noqa: E402
from quartermaster.ui.argon import Touch  # noqa: E402

ZOOM = 2
NAMES = ("menu", "wardrive", "more", "stop", "alert", "hardware", "settings", "settings-screen", "logs", "keys",
         "phone-setup", "keyboard", "recon", "about", "calibrate")


class Pod(Display):
    profile = argon.PROFILE

    def __init__(self):
        super().__init__()
        self.width, self.height = argon.WIDTH, argon.HEIGHT


def raw_for(x, y, matrix=argon.DEFAULT_TOUCH):
    a, b, c, d, e, f = matrix
    det = a * e - b * d
    x0, y0 = x - c, y - f
    return (e * x0 - b * y0) / det, (a * y0 - d * x0) / det


def tap(app, x, y, held=False):
    app.square.handle(Touch("TAP", raw_for(x, y), held=held), app)
    app.step(0)


def shots(root):
    old_logs(root)
    app = build(root, Pod())
    app.hw.battery = None
    pictures = {}

    def shot(name):
        pictures[name] = steady(app).resize((argon.WIDTH * ZOOM, argon.HEIGHT * ZOOM), 0)

    shot("menu")
    tap(app, 45, 70)
    heard(app)
    shot("wardrive")
    press(app, "ARGON_MORE")
    shot("more")
    press(app, "ARGON_BACK", "ARGON_OK")
    shot("stop")
    press(app, "ARGON_BACK")
    flock(app)
    shot("alert")
    app.stop_wardrive()
    app.open("Hardware")
    app.screen.top = next(i for i, card in enumerate(app.screen.cards(app)) if card["tag"] == "GPS")
    shot("hardware")
    app.open("Settings")
    shot("settings")
    screen = app.screen
    screen.index = next(i for i, item in enumerate(screen.items) if item[0] == "screen_flip")
    screen.clamp(len(screen.items), screen.VISIBLE)
    shot("settings-screen")
    app.open("Logs")
    shot("logs")
    app.open("Keys")
    shot("keys")
    press(app, "ARGON_OK")
    shot("phone-setup")
    press(app, "ARGON_BACK", "ARGON_NEXT", "ARGON_OK")
    for char in "AID0f1e2d3c":
        app.screen.insert(char)
    app.square.cell = 15
    shot("keyboard")
    app.open("Recon")
    press(app, "SPACE")
    flagged(app)
    press(app)
    shot("recon")
    app.stop_recon()
    plug_in_stick(app)
    app.open("About")
    shot("about")
    app.home()
    app.square.calibrate()
    app.square.calibration = [raw_for(32, 32)]
    shot("calibrate")
    app.shutdown()
    return pictures


def pod(menu):
    """The menu inside a drawing of the Argon POD, its four buttons above the screen named left to right."""
    width, height = menu.width + 120, menu.height + 230
    c = gfx.Canvas((width, height))
    c.rect((0, 0, width, height), fill=(232, 234, 236))
    c.rect((20, 20, width - 21, height - 21), fill=(32, 34, 38), radius=36)
    c.rect((50, 150, width - 51, height - 51), fill=(12, 12, 14), radius=10)
    c.paste(menu, (60, 160))
    labels = (("K1", "Left"), ("K2", "Back"), ("K3", "OK"), ("K4", "Right"))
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
