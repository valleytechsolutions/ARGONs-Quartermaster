"""The Argon POD 2.8 inch display module: a 320x240 ILI9341 screen, ADS7846 resistive touch and four buttons.

The screen is driven from user space on SPI0 CE0 the way Argon's own tft9341 overlay sets it up (DC on GPIO 22,
reset on GPIO 27, rotate=270). Touch comes from the kernel's ads7846 driver on CE1 with its pen line on GPIO 17.
The buttons K1 to K4 sit on GPIO 16, 20, 21 and 26 and pull low when pressed.
"""

import json
import os
from pathlib import Path
import select
import socket
import time
from contextlib import ExitStack

from . import icons, recon_screens, screens
from .gfx import (AMBER, BG, FAINT, GOLD, GOLD_DIM, GOLD_INK, GREEN, H, LINE, MUTED, RED, STATUS_H, SURFACE,
                  SURFACE_2, TEXT, W, Canvas, font)
from .keys import EVENT, EV_KEY, EvdevInput, Key

PROFILE = "argon-pod"
WIDTH, HEIGHT = 320, 240
DC, RESET, LIGHT = 22, 27, 18
BUTTONS = (16, 20, 21, 26)
SPI_HZ = 32000000
EV_SYN, EV_ABS = 0, 3
ABS_X, ABS_Y = 0, 1
BTN_TOUCH = 330

INIT = (
    (0xEF, (0x03, 0x80, 0x02)), (0xCF, (0x00, 0xC1, 0x30)), (0xED, (0x64, 0x03, 0x12, 0x81)),
    (0xE8, (0x85, 0x00, 0x78)), (0xCB, (0x39, 0x2C, 0x00, 0x34, 0x02)), (0xF7, (0x20,)), (0xEA, (0x00, 0x00)),
    (0xC0, (0x23,)), (0xC1, (0x10,)), (0xC5, (0x3E, 0x28)), (0xC7, (0x86,)), (0x3A, (0x55,)),
    (0xB1, (0x00, 0x18)), (0xB6, (0x08, 0x82, 0x27)), (0xF2, (0x00,)), (0x26, (0x01,)),
    (0xE0, (0x0F, 0x31, 0x2B, 0x0C, 0x0E, 0x08, 0x4E, 0xF1, 0x37, 0x07, 0x10, 0x03, 0x0E, 0x09, 0x00)),
    (0xE1, (0x00, 0x0E, 0x14, 0x03, 0x11, 0x07, 0x31, 0xC1, 0x48, 0x08, 0x0F, 0x0C, 0x31, 0x36, 0x0F)),
)
MADCTL_MY, MADCTL_MX, MADCTL_MV, MADCTL_BGR = 0x80, 0x40, 0x20, 0x08

TAP_HOLD = 0.6
TOUCH_REPEAT = 0.15
BUTTON_REPEAT_AFTER, BUTTON_REPEAT = 0.45, 0.12
BACK_HOLD, DOUBLE_PRESS, OK_HOLD = 0.7, 0.4, 0.6

DEFAULT_TOUCH = (0.0, 319 / 3585, -115 * 319 / 3585, -239 / 3710, 0.0, 3865 * 239 / 3710)
TARGETS = ((32, 32), (288, 32), (288, 208), (32, 208))

DOCK_TOP = 155
DOCK = ("back", "up", "down", "ok", "more")
PAD_W = WIDTH // len(DOCK)

LAYERS = {
    "abc": ("1234567890\b", "qwertyuiop-", "asdfghjkl._", "\x0ezxcvbnm@ \n"),
    "ABC": ("1234567890\b", "QWERTYUIOP-", "ASDFGHJKL._", "\x0eZXCVBNM@ \n"),
    "#+=": ("!@#$%^&*()\b", "~`+=[]{}\\|/", ";:'\"<>,?-._", "\x0e*&%$#!?@ \n"),
}
NEXT_LAYER = {"abc": "ABC", "ABC": "#+=", "#+=": "abc"}
KEY_W, KEY_H, KEYS_TOP = WIDTH // 11, 42, 70


def rgb565(img):
    import numpy as np
    a = np.asarray(img.convert("RGB"), dtype=np.uint16)
    value = ((a[..., 0] >> 3) << 11) | ((a[..., 1] >> 2) << 5) | (a[..., 2] >> 3)
    return value.astype(">u2")


class ArgonDisplay:
    profile = PROFILE
    width, height = WIDTH, HEIGHT

    def __init__(self, flipped=False, swap_colours=False, speed=SPI_HZ):
        self.flipped, self.swap_colours = flipped, swap_colours
        self._last = None
        try:
            import RPi.GPIO as gpio
            from spidev import SpiDev

            with ExitStack() as opened:
                self._resources = opened
                self.gpio = gpio
                gpio.setwarnings(False)
                gpio.setmode(gpio.BCM)
                opened.callback(gpio.cleanup, [DC, RESET, LIGHT])
                gpio.setup(DC, gpio.OUT, initial=gpio.LOW)
                gpio.setup(RESET, gpio.OUT, initial=gpio.HIGH)
                gpio.setup(LIGHT, gpio.OUT, initial=gpio.HIGH)
                self.spi = SpiDev()
                self.spi.open(0, 0)
                opened.callback(self.spi.close)
                self.spi.mode = 0
                self.spi.max_speed_hz = speed
                self.reset()
                self.start()
                opened.callback(self.sleep)
                self._resources = opened.pop_all()
        except Exception as exc:
            raise OSError("Cannot open the Argon POD screen on SPI0 CE0: %s" % exc) from exc

    def command(self, code, data=()):
        self.gpio.output(DC, self.gpio.LOW)
        self.spi.writebytes([code])
        if data:
            self.gpio.output(DC, self.gpio.HIGH)
            self.spi.writebytes2(bytes(data))

    def reset(self):
        for level, pause in ((self.gpio.HIGH, 0.005), (self.gpio.LOW, 0.02), (self.gpio.HIGH, 0.15)):
            self.gpio.output(RESET, level)
            time.sleep(pause)

    def start(self):
        for code, data in INIT:
            self.command(code, data)
        self.orient()
        self.command(0x11)
        time.sleep(0.12)
        self.command(0x29)

    def orient(self):
        mode = MADCTL_MV | MADCTL_MY | MADCTL_MX if self.flipped else MADCTL_MV
        self.command(0x36, (mode | (MADCTL_BGR if self.swap_colours else 0),))
        self._last = None

    def configure(self, flipped, swap_colours):
        if (flipped, swap_colours) != (self.flipped, self.swap_colours):
            self.flipped, self.swap_colours = flipped, swap_colours
            self.orient()

    def show(self, img):
        if img.size != (self.width, self.height):
            raise ValueError("Expected a native %dx%d frame" % (self.width, self.height))
        pixels = rgb565(img)
        if self._last is None:
            top, bottom = 0, self.height - 1
        else:
            changed = (pixels != self._last).any(axis=1).nonzero()[0]
            if not len(changed):
                return
            top, bottom = int(changed[0]), int(changed[-1])
        self._last = pixels
        self.command(0x2A, (0, 0, (self.width - 1) >> 8, (self.width - 1) & 0xFF))
        self.command(0x2B, (top >> 8, top & 0xFF, bottom >> 8, bottom & 0xFF))
        self.command(0x2C)
        self.gpio.output(DC, self.gpio.HIGH)
        self.spi.writebytes2(pixels[top:bottom + 1].tobytes())

    def sleep(self):
        try:
            self.command(0x28)
            self.command(0x10)
        finally:
            self.gpio.output(LIGHT, self.gpio.LOW)

    def close(self):
        self._resources.close()


class Touch(Key):
    """A tap on the screen at raw touch panel readings, or a finger held there (hold, then repeat)."""

    __slots__ = ("raw", "held")

    def __init__(self, name, raw, held=False, repeat=False):
        super().__init__(name, "", repeat)
        self.raw, self.held = raw, held

    def __repr__(self):
        return "Touch(%r, %r)" % (self.name, self.raw)


def find_touchscreen(devices="/proc/bus/input/devices"):
    try:
        blocks = Path(devices).read_text(errors="replace").split("\n\n")
    except OSError:
        return None
    for block in blocks:
        lines = block.splitlines()
        name = next((line for line in lines if line.startswith("N: Name=")), "")
        handlers = next((line for line in lines if line.startswith("H: Handlers=")), "")
        events = [h for h in handlers.split("=", 1)[-1].split() if h.startswith("event")]
        if "ads7846" in name.lower() and events:
            return "/dev/input/" + events[0]
    return None


class Touchscreen:
    """Reads the ADS7846: one Touch for a tap when the finger lifts, TOUCH_HOLD while it stays down."""

    def __init__(self, path=None, clock=time.monotonic):
        self.clock = clock
        self.fd = None
        path = path or find_touchscreen()
        if path:
            try:
                self.fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
            except OSError:
                self.fd = None
        self.x = self.y = None
        self.down_at = None
        self.samples = []
        self.held_at = None

    def position(self):
        if not self.samples:
            return None
        usable = self.samples[2:-1] if len(self.samples) > 5 else self.samples
        xs = sorted(x for x, _ in usable)
        ys = sorted(y for _, y in usable)
        return xs[len(xs) // 2], ys[len(ys) // 2]

    def feed(self, kind, code, value, now):
        keys = []
        if kind == EV_ABS and code == ABS_X:
            self.x = value
        elif kind == EV_ABS and code == ABS_Y:
            self.y = value
        elif kind == EV_KEY and code == BTN_TOUCH:
            if value:
                self.down_at, self.samples, self.held_at = now, [], None
            elif self.down_at is not None:
                spot = self.position()
                if spot is not None and self.held_at is None:
                    keys.append(Touch("TAP", spot))
                self.down_at, self.held_at = None, None
        elif kind == EV_SYN and code == 0 and self.down_at is not None and self.x is not None and self.y is not None:
            self.samples.append((self.x, self.y))
            del self.samples[:-24]
        return keys

    def timers(self, now):
        if self.down_at is None or not self.samples:
            return []
        if self.held_at is None and now - self.down_at >= TAP_HOLD:
            self.held_at = now
            return [Touch("TAP", self.position(), held=True)]
        if self.held_at is not None and now - self.held_at >= TOUCH_REPEAT:
            self.held_at = now
            return [Touch("TAP", self.position(), held=True, repeat=True)]
        return []

    def deadline(self):
        if self.down_at is None:
            return None
        return (self.down_at + TAP_HOLD) if self.held_at is None else self.held_at + TOUCH_REPEAT

    def read(self):
        if self.fd is None:
            return []
        try:
            data = os.read(self.fd, EVENT.size * 64)
        except BlockingIOError:
            return []
        except OSError:
            data = b""
        if not data:
            self.close()
            return []
        now, keys = self.clock(), []
        for offset in range(0, len(data) - EVENT.size + 1, EVENT.size):
            _, _, kind, code, value = EVENT.unpack_from(data, offset)
            keys.extend(self.feed(kind, code, value, now))
        return keys

    def flush(self):
        while self.read():
            pass
        self.down_at, self.held_at, self.samples = None, None, []

    def close(self):
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError:
                pass
            self.fd = None


class Buttons:
    """K1 left, K2 back (hold or press twice for the menu), K3 OK (hold for actions), K4 right."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.flipped = False
        self.down = {}
        self.fired = set()
        self.next_repeat = {}
        self.last_back = None

    def role(self, pin):
        index = BUTTONS.index(pin)
        return ("prev", "back", "ok", "next")[3 - index if self.flipped else index]

    def edge(self, pin, pressed, now):
        role = self.role(pin)
        if pressed:
            if pin in self.down:
                return []
            self.down[pin] = now
            self.fired.discard(pin)
            if role in ("prev", "next"):
                self.next_repeat[pin] = now + BUTTON_REPEAT_AFTER
                return [Key("ARGON_PREV" if role == "prev" else "ARGON_NEXT")]
            if role == "back":
                twice = self.last_back is not None and now - self.last_back < DOUBLE_PRESS
                self.last_back = None if twice else now
                if twice:
                    self.fired.add(pin)
                return [Key("ARGON_HOME" if twice else "ARGON_BACK")]
            return []
        started = self.down.pop(pin, None)
        self.next_repeat.pop(pin, None)
        if started is None:
            return []
        if role == "ok" and pin not in self.fired:
            return [Key("ARGON_OK")]
        return []

    def timers(self, now):
        keys = []
        for pin, started in list(self.down.items()):
            role = self.role(pin)
            if role in ("prev", "next") and now >= self.next_repeat.get(pin, now + 1):
                self.next_repeat[pin] = now + BUTTON_REPEAT
                keys.append(Key("ARGON_PREV" if role == "prev" else "ARGON_NEXT", repeat=True))
            elif role == "back" and pin not in self.fired and now - started >= BACK_HOLD:
                self.fired.add(pin)
                self.last_back = None
                keys.append(Key("ARGON_HOME"))
            elif role == "ok" and pin not in self.fired and now - started >= OK_HOLD:
                self.fired.add(pin)
                keys.append(Key("ARGON_MORE"))
        return keys

    def deadline(self):
        times = []
        for pin, started in self.down.items():
            role = self.role(pin)
            if role in ("prev", "next"):
                times.append(self.next_repeat.get(pin, started))
            elif pin not in self.fired:
                times.append(started + (BACK_HOLD if role == "back" else OK_HOLD))
        return min(times) if times else None


class ArgonInput:
    """The four buttons, the touch screen and any USB keyboard, in the order they happened."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        try:
            from gpiozero import Button

            with ExitStack() as opened:
                self.keyboard = EvdevInput()
                opened.callback(self.keyboard.close)
                self.touch = Touchscreen(clock=clock)
                opened.callback(self.touch.close)
                self.buttons = Buttons(clock)
                self._read, self._write = socket.socketpair()
                opened.callback(self._read.close)
                opened.callback(self._write.close)
                self._read.setblocking(False)
                self._write.setblocking(False)
                for index, pin in enumerate(BUTTONS):
                    button = Button(pin, pull_up=True, bounce_time=0.02)
                    opened.callback(button.close)
                    button.when_pressed = lambda _=None, i=index: self._edge(i, True)
                    button.when_released = lambda _=None, i=index: self._edge(i, False)
                self._resources = opened.pop_all()
        except Exception as exc:
            raise OSError("Cannot open the Argon POD buttons: %s" % exc) from exc

    def _edge(self, index, pressed):
        try:
            self._write.send(bytes([index * 2 + bool(pressed)]))
        except OSError:
            pass

    def _edges(self):
        try:
            return self._read.recv(4096)
        except BlockingIOError:
            return b""

    def poll(self, timeout):
        now = self.clock()
        for deadline in (self.buttons.deadline(), self.touch.deadline()):
            if deadline is not None:
                timeout = max(0.0, min(timeout, deadline - now))
        sources = [self._read, *self.keyboard.devices]
        if self.touch.fd is not None:
            sources.append(self.touch.fd)
        ready, _, _ = select.select(sources, [], [], timeout)
        now, keys = self.clock(), []
        if self._read in ready:
            for byte in self._edges():
                keys.extend(self.buttons.edge(BUTTONS[byte // 2], bool(byte & 1), now))
        keys.extend(self.buttons.timers(now))
        if self.touch.fd is not None and self.touch.fd in ready:
            keys.extend(self.touch.read())
        keys.extend(self.touch.timers(now))
        if any(fd in ready for fd in self.keyboard.devices):
            keys.extend(self.keyboard.poll(0))
        return keys

    def flush(self):
        while self._edges():
            pass
        self.buttons.down.clear()
        self.touch.flush()
        self.keyboard.flush()

    def close(self):
        self._resources.close()


def load_touch(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        matrix = tuple(float(v) for v in data["matrix"])
    except (OSError, ValueError, KeyError, TypeError):
        return DEFAULT_TOUCH
    return matrix if len(matrix) == 6 and all(abs(v) < 1e6 for v in matrix) else DEFAULT_TOUCH


def save_touch(path, matrix):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_name("." + path.name)
    tmp.write_text(json.dumps({"matrix": list(matrix)}) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def fit(raws, spots):
    """The raw-to-screen matrix through the four calibration taps, or None when the taps cannot be right."""
    import numpy as np
    a = np.array([[x, y, 1.0] for x, y in raws])
    sx, *_ = np.linalg.lstsq(a, np.array([float(x) for x, _ in spots]), rcond=None)
    sy, *_ = np.linalg.lstsq(a, np.array([float(y) for _, y in spots]), rcond=None)
    matrix = tuple(float(v) for v in (*sx, *sy))
    if abs(matrix[0] * matrix[4] - matrix[1] * matrix[3]) < 1e-6:
        return None
    for (rx, ry), (x, y) in zip(raws, spots):
        if abs(matrix[0] * rx + matrix[1] * ry + matrix[2] - x) > 24 or \
                abs(matrix[3] * rx + matrix[4] * ry + matrix[5] - y) > 24:
            return None
    return matrix


def pad_at(x):
    return DOCK[max(0, min(len(DOCK) - 1, int(x) // PAD_W))]


def arrow(c, cx, cy, size, up, color):
    h = size * 0.6
    points = [(cx - size / 2, cy + h / 2), (cx + size / 2, cy + h / 2), (cx, cy - h / 2)] if up else \
        [(cx - size / 2, cy - h / 2), (cx + size / 2, cy - h / 2), (cx, cy + h / 2)]
    c.draw.polygon(points, fill=color)


def chevron(c, cx, cy, size, color, width=4):
    c.draw.line([(cx + size / 3, cy - size / 2), (cx - size / 3, cy), (cx + size / 3, cy + size / 2)], fill=color,
                width=width, joint="curve")


def dots(c, cx, cy, color):
    for dx in (-10, 0, 10):
        c.draw.ellipse((cx + dx - 3, cy - 3, cx + dx + 3, cy + 3), fill=color)


class ArgonUI:
    """Quartermaster's menus made for the Argon POD: an icon menu to tap, every screen at full size above a row of
    thumb-sized pads (Back, up, down, OK, more), the four buttons, and an on-screen keyboard."""

    argon = True
    size = WIDTH

    def __init__(self, app):
        self.app = app
        self.touch_path = Path(app.root) / "touch.json"
        self.matrix = load_touch(self.touch_path)
        self.mode = ""
        self.screen = None
        self.actions, self.index, self.first = [], 0, 0
        self.layer, self.cell = "abc", 0
        self.calibration = []
        self.pressed, self.pressed_at = None, 0.0
        self.content = None

    @property
    def flipped(self):
        return bool(self.app.cfg.get("screen_flip"))

    def sync(self, screen):
        if screen is not self.screen:
            self.screen = screen
            if self.mode == "actions":
                self.mode = ""
            if isinstance(screen, screens.TextInput):
                self.layer, self.cell = "abc", 0

    def apply_screen(self):
        display = self.app.display
        configure = getattr(display, "configure", None)
        if configure:
            configure(self.flipped, bool(self.app.cfg.get("screen_swap_colours")))
        buttons = getattr(getattr(self.app.keyboard, "buttons", None), "flipped", None)
        if buttons is not None:
            self.app.keyboard.buttons.flipped = self.flipped

    def point(self, raw):
        m = self.matrix
        x = m[0] * raw[0] + m[1] * raw[1] + m[2]
        y = m[3] * raw[0] + m[4] * raw[1] + m[5]
        if self.flipped:
            x, y = WIDTH - 1 - x, HEIGHT - 1 - y
        return max(0, min(WIDTH - 1, int(round(x)))), max(0, min(HEIGHT - 1, int(round(y))))

    def calibrate(self):
        self.mode, self.calibration = "calibrate", []

    def send(self, name, app, repeat=False):
        key = Key(name, " " if name == "SPACE" else "", repeat)
        if not app.banner_key(key):
            app.screen.handle(key, app)

    def go_home(self, app):
        if isinstance(app.screen, screens.Splash):
            return
        if self.mode in ("actions", "calibrate"):
            self.mode = ""
        app.home()

    def options(self, app):
        screen = app.screen
        actions = []
        for key, label in screen.hints(app):
            if key in ("Esc", "OK", "Letter") or "/" in key:
                continue
            name = {"Space": "SPACE", "Tab": "TAB", "Del": "BACKSPACE"}.get(key, key.upper())
            if isinstance(screen, screens.Wardrive) and name == "TAB":
                label = "Filter: " + label
            actions.append((label, name))
        if app.banners():
            actions.append(("Dismiss alert", "DELETE"))
            if "drive" in app.banners() and not any(key == "Q" for _, key in actions):
                actions.append(("Quiet 10 min", "Q"))
        if isinstance(screen, screens.Home):
            actions.append(("Calibrate touch", "calibrate"))
            actions.append(("Shut down", "shutdown"))
        return actions

    def open_actions(self, app):
        self.actions = self.options(app)
        if self.actions:
            self.mode, self.index, self.first = "actions", 0, 0
        else:
            app.toast("Nothing more on this screen", MUTED, 2)

    def run_action(self, app, index):
        _, chosen = self.actions[index]
        self.mode = ""
        if chosen == "calibrate":
            self.calibrate()
        elif chosen == "shutdown":
            app.ask_quit()
        else:
            self.send(chosen, app)

    def mark(self, pad):
        self.pressed, self.pressed_at = pad, time.monotonic()

    def handle(self, key, app):
        screen = app.screen
        self.sync(screen)
        name = key.name
        if not (name.startswith("ARGON_") or isinstance(key, Touch)):
            if self.mode == "calibrate":
                if name == "ESC":
                    self.mode = ""
                return True
            if self.mode == "actions":
                return self.actions_key(name, key, app)
            if isinstance(screen, screens.Home) and name in ("ESC", "BACKSPACE", "Q"):
                return True
            return False
        if self.mode == "calibrate":
            return self.calibrate_key(key, app)
        if name == "ARGON_HOME":
            self.go_home(app)
            return True
        if isinstance(screen, screens.Splash):
            screen.handle(Key("ENTER"), app)
            return True
        if self.mode == "actions":
            return self.actions_key(name, key, app)
        if isinstance(screen, screens.TextInput):
            return self.keyboard_key(key, screen, app)
        if isinstance(key, Touch):
            return self.tap(key, app)
        if isinstance(screen, screens.Home):
            return self.home_key(name, key, app)
        translated = {"ARGON_PREV": "UP", "ARGON_NEXT": "DOWN", "ARGON_BACK": "ESC", "ARGON_OK": "ENTER"}.get(name)
        if translated:
            self.send(translated, app, key.repeat)
        elif name == "ARGON_MORE":
            self.open_actions(app)
        return True

    def home_key(self, name, key, app):
        screen = app.screen
        count = len(screen.TILES)
        if name in ("ARGON_PREV", "ARGON_NEXT"):
            screen.index = (screen.index + (1 if name == "ARGON_NEXT" else -1)) % count
        elif name == "ARGON_OK":
            app.open(screen.TILES[screen.index][1])
        elif name == "ARGON_MORE":
            self.open_actions(app)
        return True

    def actions_key(self, name, key, app):
        count = len(self.actions)
        if isinstance(key, Touch):
            x, y = self.point(key.raw)
            if y >= DOCK_TOP:
                pad = pad_at(x)
                self.mark(pad)
                if key.held and key.repeat and pad not in ("up", "down"):
                    return True
                if pad == "back":
                    self.mode = ""
                elif pad in ("up", "down"):
                    self.index = (self.index + (1 if pad == "down" else -1)) % count
                elif pad == "ok" and not key.held:
                    self.run_action(app, self.index)
                return True
            if key.held:
                return True
            row = (y - 24) // 40
            if 0 <= row < 3 and self.first + row < count:
                self.run_action(app, self.first + row)
            return True
        if name in ("ARGON_PREV", "UP"):
            self.index = (self.index - 1) % count
        elif name in ("ARGON_NEXT", "DOWN"):
            self.index = (self.index + 1) % count
        elif name in ("ARGON_OK", "ENTER"):
            if not key.repeat:
                self.run_action(app, self.index)
        elif name in ("ARGON_BACK", "ESC", "TAB", "ARGON_MORE"):
            self.mode = ""
        return True

    def tap(self, key, app):
        x, y = self.point(key.raw)
        screen = app.screen
        if isinstance(screen, screens.Home) and y < HEIGHT and not isinstance(app.stack[-1], screens.Modal):
            if key.held:
                if not key.repeat:
                    self.open_actions(app)
                return True
            tile = self.tile_at(x, y)
            if tile is not None:
                screen.index = tile
                app.open(screen.TILES[tile][1])
            return True
        if y >= DOCK_TOP:
            pad = pad_at(x)
            self.mark(pad)
            if pad in ("up", "down"):
                self.send("UP" if pad == "up" else "DOWN", app, key.repeat)
            elif key.repeat:
                pass
            elif pad == "back":
                if key.held:
                    self.go_home(app)
                else:
                    self.send("ESC", app)
            elif pad == "ok":
                if key.held:
                    self.open_actions(app)
                else:
                    self.send("ENTER", app)
            elif pad == "more" and not key.held:
                self.open_actions(app)
            return True
        if key.held:
            return True
        banner = self.banner_box(app)
        if banner and banner[0] <= y <= banner[1]:
            self.send("DELETE", app)
            return True
        if isinstance(screen, screens.Confirm):
            choice = self.confirm_choice(screen, x, y)
            if choice is not None:
                if choice == screen.choice:
                    self.send("ENTER", app)
                else:
                    screen.choice = choice
            return True
        if self.content is not None and self.content[0] - 4 <= y <= self.content[1] + 4:
            self.send("ENTER", app)
        return True

    @staticmethod
    def banner_box(app):
        modal = isinstance(app.stack[-1], screens.Modal)
        under = next(s for s in reversed(app.stack) if not isinstance(s, screens.Modal))
        if modal or not app.banners(under, modal):
            return None
        y = recon_screens.banner_y(app, under)
        return y - 2, y + recon_screens.BANNER_H + 2

    @staticmethod
    def confirm_choice(screen, x, y):
        labels = screen.labels
        x0, y0, x1, y1 = (36, 32, W - 36, 136) if len(labels) == 2 else (8, 32, W - 8, 136)
        if not y1 - 32 <= y <= y1:
            return None
        width = (x1 - x0 - 24 - 6 * (len(labels) - 1)) // len(labels)
        for i in range(len(labels)):
            left = x0 + 12 + i * (width + 6)
            if left - 3 <= x <= left + width + 3:
                return i
        return None

    def keyboard_key(self, key, screen, app):
        rows = LAYERS[self.layer]
        flat = "".join(rows)
        if isinstance(key, Touch):
            x, y = self.point(key.raw)
            if key.held and not key.repeat:
                return True
            if y < KEYS_TOP:
                return True
            row, column = min(3, (y - KEYS_TOP) // KEY_H), min(10, x // KEY_W)
            if key.repeat and rows[row][column] != "\b":
                return True
            self.cell = row * 11 + column
            self.press_key(flat[self.cell], screen, app)
            return True
        name = key.name
        if name == "ARGON_PREV":
            self.cell = (self.cell - 1) % len(flat)
        elif name == "ARGON_NEXT":
            self.cell = (self.cell + 1) % len(flat)
        elif name == "ARGON_OK":
            self.press_key(flat[self.cell], screen, app)
        elif name == "ARGON_MORE":
            self.layer = NEXT_LAYER[self.layer]
        elif name == "ARGON_BACK":
            screen.handle(Key("ESC"), app)
        return True

    def press_key(self, char, screen, app):
        if char == "\b":
            screen.handle(Key("BACKSPACE"), app)
        elif char == "\n":
            screen.handle(Key("ENTER"), app)
        elif char == "\x0e":
            self.layer = NEXT_LAYER[self.layer]
        else:
            screen.insert(char)
            if self.layer == "ABC":
                self.layer = "abc"

    def calibrate_key(self, key, app):
        if key.name in ("ARGON_BACK", "ARGON_HOME"):
            self.mode = ""
            app.toast("Touch calibration cancelled", MUTED, 2)
            return True
        if not isinstance(key, Touch) or key.held:
            return True
        if self.calibration and max(abs(key.raw[0] - self.calibration[-1][0]),
                                    abs(key.raw[1] - self.calibration[-1][1])) < 150:
            return True
        self.calibration.append(key.raw)
        if len(self.calibration) < len(TARGETS):
            return True
        spots = [((WIDTH - 1 - x, HEIGHT - 1 - y) if self.flipped else (x, y)) for x, y in TARGETS]
        matrix = fit(self.calibration, spots)
        if matrix is None:
            self.calibration = []
            app.toast("Those taps did not line up. Try again.", AMBER, 3)
            return True
        self.matrix = matrix
        try:
            save_touch(self.touch_path, matrix)
        except OSError:
            app.toast("Calibrated, but it could not be saved", AMBER, 4)
        else:
            app.toast("Touch calibrated", GREEN, 3)
        self.mode = ""
        return True

    def notice(self, text):
        c = Canvas((WIDTH, HEIGHT))
        c.rect((20, 90, WIDTH - 20, 150), fill=SURFACE, outline=GOLD, radius=10)
        lines = c.wrap(text, WIDTH - 60, font("bold", 14))[:2]
        for i, line in enumerate(lines):
            c.text_center(WIDTH // 2, 120 - 10 * len(lines) + i * 20, line, font("bold", 14), GOLD)
        return c.image

    def tiles(self):
        columns, rows, gap, top = 4, 2, 6, STATUS_H + 5
        width = (WIDTH - gap * (columns + 1)) // columns
        height = (HEIGHT - top - gap * rows) // rows
        left = (WIDTH - columns * width - (columns - 1) * gap) // 2
        return [(left + (i % columns) * (width + gap), top + (i // columns) * (height + gap), width, height)
                for i in range(columns * rows)]

    def tile_at(self, x, y):
        for i, (tx, ty, tw, th) in enumerate(self.tiles()):
            if tx - 3 <= x <= tx + tw + 3 and ty - 3 <= y <= ty + th + 3:
                return i
        return None

    def status(self, app, title):
        bar = Canvas()

        class Titled:
            pass
        shown = Titled()
        shown.title = title
        app.status_bar(bar, shown)
        return bar.image.crop((0, 0, W, STATUS_H + 1))

    def home(self, c, app, screen):
        _, label, _ = screen.TILES[screen.index]
        detail, _ = screen.subtitle(label, app)
        c.paste(self.status(app, "%s · %s" % (label.upper(), detail)), (0, 0))
        for i, ((_, name, icon), (x, y, w, h)) in enumerate(zip(screen.TILES, self.tiles())):
            selected = i == screen.index
            text, color = screen.subtitle(name, app)
            live = (name == "Wardrive" and app.wardriving) or (name == "Recon" and app.recon_running)
            c.rect((x, y, x + w, y + h), fill=SURFACE_2 if selected else SURFACE, outline=GOLD if selected else LINE,
                   radius=10, width=2 if selected else 1)
            size = 46
            icons.draw(c, "record" if live and name == "Wardrive" else icon, x + (w - size) // 2,
                       y + (h - size) // 2, size, color if live else (GOLD if selected else TEXT))
            if color in (RED, AMBER, GREEN) and (live or color != GREEN):
                c.draw.ellipse((x + w - 14, y + 7, x + w - 7, y + 14), fill=color)

    def classic(self, app, shown, under_image=None):
        """The full Quartermaster screen, 320x170, as the CardputerZero draws it, with its key line left out."""
        top = app.stack[-1]
        modal = isinstance(top, screens.Modal)
        under = next(s for s in reversed(app.stack) if not isinstance(s, screens.Modal))
        c = Canvas()
        if under_image is not None:
            c.image.paste(under_image.crop((0, 0, W, H)), (0, 0))
        else:
            if under.chrome:
                app.status_bar(c, under)
            under.render(c, app)
        self.content = None if modal else c.selected_row
        if "recon" in shown:
            recon_screens.alert_banner(c, app, under)
        if "drive" in shown:
            recon_screens.drive_alert_banner(c, app, under)
        if modal:
            c.image.paste(app._shade, (0, 0), app._shade)
            top.render(c, app)
        if app.toast_text and time.monotonic() < app.toast_until:
            f = font("bold", 10)
            width = min(W - 16, int(c.text_width(app.toast_text, f)) + 24)
            x, y = (W - width) // 2, DOCK_TOP - 24
            c.rect((x, y, x + width, y + 18), fill=SURFACE, outline=app.toast_color, radius=9)
            c.text_center(W // 2, y + 3, c.fit(app.toast_text, width - 16, f), f, app.toast_color)
        return c.image.crop((0, 0, W, DOCK_TOP))

    def hint(self, app, wanted, fallback):
        for key, label in app.screen.hints(app):
            if key == wanted:
                return label
        return fallback

    def dock(self, c, app, labels=None, more=True):
        y0 = DOCK_TOP
        c.rect((0, y0, WIDTH - 1, HEIGHT - 1), fill=BG)
        c.line((0, y0, WIDTH, y0), fill=LINE)
        labels = labels or {}
        lit = self.pressed if time.monotonic() - self.pressed_at < 0.18 else None
        small = font("ui", 9)
        for i, pad in enumerate(DOCK):
            x = i * PAD_W
            enabled = more or pad != "more"
            fill = GOLD_DIM if lit == pad else SURFACE_2 if pad in ("back", "ok") else SURFACE
            c.rect((x + 3, y0 + 4, x + PAD_W - 4, HEIGHT - 4), fill=fill, outline=GOLD if pad == "ok" else LINE,
                   radius=10)
            cx, cy = x + PAD_W // 2, y0 + 34
            color = (GOLD if pad in ("back", "ok") else TEXT) if enabled else FAINT
            if pad == "back":
                chevron(c, cx, cy, 22, color)
            elif pad in ("up", "down"):
                arrow(c, cx, cy, 24, pad == "up", color)
            elif pad == "ok":
                c.text_center(cx, cy - 11, "OK", font("bold", 18), color)
            else:
                dots(c, cx, cy, color)
            word = labels.get(pad, "")
            if word:
                c.text_center(cx, HEIGHT - 26, c.fit(word, PAD_W - 10, small), small, MUTED if enabled else FAINT)

    def actions_view(self, c, app):
        c.paste(self.status(app, "MORE"), (0, 0))
        count = len(self.actions)
        self.first = max(0, min(self.index - 1, count - 3))
        f = font("bold", 14)
        for row, (label, _) in enumerate(self.actions[self.first:self.first + 3]):
            i = self.first + row
            y = 24 + row * 40
            selected = i == self.index
            c.rect((6, y, WIDTH - 7, y + 36), fill=SURFACE_2 if selected else SURFACE,
                   outline=GOLD if selected else LINE, radius=8)
            c.text((18, y + 9), label, f, GOLD if selected else TEXT, width=WIDTH - 40)
        if count > 3:
            c.text_right(WIDTH - 10, DOCK_TOP - 14, "%d / %d" % (self.index + 1, count), font("mono", 9), MUTED)
        self.dock(c, app, {"back": "Close", "ok": "Choose"}, more=False)

    def keyboard_view(self, c, app, screen):
        c.rect((0, 0, WIDTH, STATUS_H), fill=SURFACE)
        c.line((0, STATUS_H, WIDTH, STATUS_H), fill=LINE)
        c.text((6, 2), screen.title, font("bold", 11), GOLD, width=WIDTH - 70)
        c.text_right(WIDTH - 6, 3, "%d typed" % len(screen.value), font("mono", 9), FAINT)
        c.rect((6, 24, WIDTH - 7, 50), fill=BG, outline=GOLD_DIM, radius=5)
        shown = screen.display_value()
        face = font("mono", 13)
        while shown and c.text_width(shown, face) > WIDTH - 30:
            shown = shown[1:]
        width = c.text((12, 30), shown, face, TEXT)
        if int(time.monotonic() * 2) % 2 == 0:
            c.rect((13 + width, 29, 14 + width, 45), fill=GOLD)
        if screen.hint:
            c.text((8, 54), screen.hint, font("ui", 9), MUTED, width=WIDTH - 16)
        rows = LAYERS[self.layer]
        for r, row in enumerate(rows):
            for col, char in enumerate(row):
                x, y = col * KEY_W, KEYS_TOP + r * KEY_H
                i = r * 11 + col
                special = char in "\b\n\x0e"
                active = i == self.cell
                fill = GOLD if active else (GOLD_DIM if char == "\n" else SURFACE_2 if special else SURFACE)
                c.rect((x + 1, y + 2, x + KEY_W - 2, y + KEY_H - 2), fill=fill, outline=LINE, radius=5)
                label = {"\b": "⌫", "\n": "OK", "\x0e": NEXT_LAYER[self.layer], " ": "␣"}.get(char, char)
                face = font("bold", 11 if len(label) > 1 else 16)
                c.put((x + KEY_W / 2, y + KEY_H / 2), label, face, GOLD_INK if active else TEXT, "mm")

    def calibrate_view(self, c):
        step = len(self.calibration)
        c.text_center(WIDTH // 2, 96, "Calibrate touch", font("bold", 16), GOLD)
        c.text_center(WIDTH // 2, 120, "Tap the centre of each cross with a fingernail.", font("ui", 10), TEXT)
        c.text_center(WIDTH // 2, 136, "Target %d of %d · Back button cancels" % (step + 1, len(TARGETS)),
                      font("ui", 10), MUTED)
        x, y = TARGETS[min(step, len(TARGETS) - 1)]
        c.draw.ellipse((x - 14, y - 14, x + 14, y + 14), outline=GOLD, width=2)
        c.line((x - 22, y, x + 22, y), fill=GOLD, width=2)
        c.line((x, y - 22, x, y + 22), fill=GOLD, width=2)
        for done in TARGETS[:step]:
            c.draw.ellipse((done[0] - 4, done[1] - 4, done[0] + 4, done[1] + 4), fill=GREEN)

    def render(self, app, banners):
        self.apply_screen()
        screen = app.screen
        self.sync(screen)
        c = Canvas((WIDTH, HEIGHT))
        if isinstance(screen, screens.Splash):
            source = Canvas()
            screen.render(source, app)
            c.paste(source.image, (0, (HEIGHT - H) // 2))
            return c.image
        if self.mode == "calibrate":
            self.calibrate_view(c)
            return c.image
        if self.mode == "actions":
            self.actions_view(c, app)
            return c.image
        if isinstance(screen, screens.TextInput):
            self.keyboard_view(c, app, screen)
            return c.image
        under = next(s for s in reversed(app.stack) if not isinstance(s, screens.Modal))
        if isinstance(under, screens.Home):
            self.home(c, app, under)
            if under is screen:
                self.content = None
                return self.with_toast(c, app)
            c.image.paste(self.classic(app, banners, c.image), (0, 0))
        else:
            c.image.paste(self.classic(app, banners), (0, 0))
        labels = {"back": self.hint(app, "Esc", "Back"), "ok": self.hint(app, "OK", ""), "more": "More"}
        self.dock(c, app, labels, more=bool(self.options(app)))
        return c.image

    def with_toast(self, c, app):
        if app.toast_text and time.monotonic() < app.toast_until:
            f = font("bold", 11)
            width = min(WIDTH - 16, int(c.text_width(app.toast_text, f)) + 28)
            x, y = (WIDTH - width) // 2, HEIGHT - 34
            c.rect((x, y, x + width, y + 22), fill=SURFACE, outline=app.toast_color, radius=11)
            c.text_center(WIDTH // 2, y + 4, c.fit(app.toast_text, width - 18, f), f, app.toast_color)
        return c.image
