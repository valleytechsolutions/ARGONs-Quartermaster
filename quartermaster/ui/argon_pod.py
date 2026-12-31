"""The Argon POD 2.8 inch display module: a 320x240 ILI9341 screen, ADS7846 resistive touch and four buttons.

The screen is driven from user space on SPI0 CE0 the way Argon's own tft9341 overlay sets it up (DC on GPIO 22,
reset on GPIO 27, rotate=270). Touch comes from the kernel's ads7846 driver on CE1 with its pen line on GPIO 17.
The buttons K1 to K4 sit on GPIO 16, 20, 21 and 26 and pull low when pressed.

This module only talks to the hardware and loads nothing of the app, so the boot animation can start at once.
"""

import json
import os
from pathlib import Path
import select
import socket
import subprocess
import time
from contextlib import ExitStack

from quartermaster.ui.keys import EVENT, EV_KEY, EvdevInput, Key, find_keyboards

PROFILE = "argon-pod"
WIDTH, HEIGHT = 320, 240
DC, RESET, LIGHT = 22, 27, 18
BUTTONS = (16, 20, 21, 26)
SPI_HZ = 32000000
EV_SYN, EV_ABS = 0, 3
ABS_X, ABS_Y = 0, 1
BTN_TOUCH = 330
CTRL_KEYS = (29, 97)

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
MOVE_RAW = 260
BUTTON_REPEAT_AFTER, BUTTON_REPEAT = 0.45, 0.11
BACK_HOLD, OK_HOLD = 0.7, 0.6
KEYBOARD_LOOK = 3.0

DEFAULT_TOUCH = (0.0, 319 / 3585, -115 * 319 / 3585, -239 / 3710, 0.0, 3865 * 239 / 3710)
TARGETS = ((32, 32), (288, 32), (288, 208), (32, 208))


def rgb565(img):
    import numpy as np
    a = np.asarray(img.convert("RGB"), dtype=np.uint16)
    value = ((a[..., 0] >> 3) << 11) | ((a[..., 1] >> 2) << 5) | (a[..., 2] >> 3)
    return value.astype(">u2")


def framed(img, width=WIDTH, height=HEIGHT):
    """Any picture as a full frame: centered, with black around it or its edges cut off."""
    if img.size == (width, height):
        return img
    from PIL import Image
    frame = Image.new("RGB", (width, height), (0, 0, 0))
    frame.paste(img.convert("RGB"), ((width - img.width) // 2, (height - img.height) // 2))
    return frame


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
        self.command(0x36, (mode | (0 if self.swap_colours else MADCTL_BGR),))
        self._last = None

    def configure(self, flipped, swap_colours):
        if (flipped, swap_colours) != (self.flipped, self.swap_colours):
            self.flipped, self.swap_colours = flipped, swap_colours
            self.orient()

    def show(self, img):
        pixels = rgb565(framed(img, self.width, self.height))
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


class ButtonKey(Key):
    """A press of one of the POD's own buttons, told apart from the same key on a USB keyboard."""

    __slots__ = ()


class Touch(Key):
    """A finger on the screen, in raw touch panel readings: a tap when it lifts (with where it started, for a swipe),
    or a finger held still (hold, then repeat)."""

    __slots__ = ("raw", "held", "start")

    def __init__(self, name, raw, held=False, repeat=False, start=None):
        super().__init__(name, "", repeat)
        self.raw, self.held = raw, held
        self.start = raw if start is None else start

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


def middle(samples):
    xs = sorted(x for x, _ in samples)
    ys = sorted(y for _, y in samples)
    return xs[len(xs) // 2], ys[len(ys) // 2]


class Touchscreen:
    """Reads the ADS7846: one Touch when the finger lifts, and Touch(held=True) while it stays down without moving."""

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
        self.early = []
        self.held_at = None
        self.moved = False

    def position(self):
        if not self.samples:
            return None
        usable = self.samples[2:-1] if len(self.samples) > 5 else self.samples
        return middle(usable)

    def start(self):
        return middle(self.early[1:] if len(self.early) > 2 else self.early)

    def end(self):
        return middle(self.samples[-4:-1] if len(self.samples) > 4 else self.samples[-1:])

    def feed(self, kind, code, value, now):
        keys = []
        if kind == EV_ABS and code == ABS_X:
            self.x = value
        elif kind == EV_ABS and code == ABS_Y:
            self.y = value
        elif kind == EV_KEY and code == BTN_TOUCH:
            if value:
                self.down_at, self.samples, self.early, self.held_at, self.moved = now, [], [], None, False
            elif self.down_at is not None:
                if self.samples and self.held_at is None:
                    start = self.start()
                    keys.append(Touch("TAP", self.end() if self.moved else self.position(), start=start))
                self.down_at, self.held_at = None, None
        elif kind == EV_SYN and code == 0 and self.down_at is not None and self.x is not None and self.y is not None:
            self.samples.append((self.x, self.y))
            if len(self.early) < 4:
                self.early.append((self.x, self.y))
            elif not self.moved:
                sx, sy = self.start()
                self.moved = max(abs(self.x - sx), abs(self.y - sy)) > MOVE_RAW
            del self.samples[:-48]
        return keys

    def timers(self, now):
        if self.down_at is None or not self.samples or self.moved:
            return []
        if self.held_at is None and now - self.down_at >= TAP_HOLD:
            self.held_at = now
            return [Touch("TAP", self.position(), held=True)]
        if self.held_at is not None and now - self.held_at >= TOUCH_REPEAT:
            self.held_at = now
            return [Touch("TAP", self.position(), held=True, repeat=True)]
        return []

    def deadline(self):
        if self.down_at is None or self.moved:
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
        self.down_at, self.held_at, self.samples, self.early = None, None, [], []

    def close(self):
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError:
                pass
            self.fd = None


class Buttons:
    """K1 up, K2 back (hold for the menu), K3 OK (hold for More), K4 down. Up and down repeat while held."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.flipped = False
        self.down = {}
        self.fired = set()
        self.next_repeat = {}

    def role(self, pin):
        index = BUTTONS.index(pin)
        return ("up", "back", "ok", "down")[3 - index if self.flipped else index]

    def edge(self, pin, pressed, now):
        role = self.role(pin)
        if pressed:
            if pin in self.down:
                return []
            self.down[pin] = now
            self.fired.discard(pin)
            if role in ("up", "down"):
                self.next_repeat[pin] = now + BUTTON_REPEAT_AFTER
                return [ButtonKey(role.upper())]
            return []
        started = self.down.pop(pin, None)
        self.next_repeat.pop(pin, None)
        if started is None or pin in self.fired:
            return []
        if role == "ok":
            return [ButtonKey("ENTER")]
        if role == "back":
            return [ButtonKey("ESC")]
        return []

    def timers(self, now):
        keys = []
        for pin, started in list(self.down.items()):
            role = self.role(pin)
            if role in ("up", "down") and now >= self.next_repeat.get(pin, now + 1):
                self.next_repeat[pin] = now + BUTTON_REPEAT
                keys.append(ButtonKey(role.upper(), repeat=True))
            elif role == "back" and pin not in self.fired and now - started >= BACK_HOLD:
                self.fired.add(pin)
                keys.append(ButtonKey("HAT_HOME"))
            elif role == "ok" and pin not in self.fired and now - started >= OK_HOLD:
                self.fired.add(pin)
                keys.append(ButtonKey("TAB"))
        return keys

    def deadline(self):
        times = []
        for pin, started in self.down.items():
            role = self.role(pin)
            if role in ("up", "down"):
                times.append(self.next_repeat.get(pin, started))
            elif pin not in self.fired:
                times.append(started + (BACK_HOLD if role == "back" else OK_HOLD))
        return min(times) if times else None


class Keyboard(EvdevInput):
    """USB keyboards, also ones plugged in later, with Ctrl for the terminal."""

    def __init__(self, paths=None, clock=time.monotonic):
        self.ctrl = False
        self.clock = clock
        super().__init__(paths)
        self.paths = {}
        self.looked = clock()

    def plugged(self):
        """Open keyboards plugged in since the last look. Cheap: one read of /proc."""
        now = self.clock()
        if now - self.looked < KEYBOARD_LOOK:
            return
        self.looked = now
        opened = {os.path.realpath(path) for path in self.paths if self.paths[path] in self.devices}
        for path in find_keyboards():
            real = os.path.realpath(path)
            if real in opened or any(self._same(fd, real) for fd in self.devices):
                continue
            try:
                fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
            except OSError:
                continue
            self.devices[fd] = False
            self.paths[real] = fd
        self.look()

    @staticmethod
    def _same(fd, real):
        try:
            return os.path.realpath("/proc/self/fd/%d" % fd) == real
        except OSError:
            return False

    def translate(self, code, value, built_in=False):
        if code in CTRL_KEYS:
            self.ctrl = value != 0
            return None
        key = super().translate(code, value, built_in)
        if key is not None and self.ctrl and len(key.char) == 1 and key.char.isalpha():
            return Key("CTRL+" + key.char.upper(), chr(ord(key.char.lower()) - 96), key.repeat)
        return key


class ArgonInput:
    """The four buttons, the touch screen and any USB keyboard, in the order they happened."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        try:
            from gpiozero import Button

            with ExitStack() as opened:
                self.keyboard = Keyboard(clock=clock)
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
        self.keyboard.plugged()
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


def power(kind, run=subprocess.run):
    """Switch the Pi off ("poweroff") or start it again ("reboot"). A polkit rule lets the app's user do this."""
    if kind not in ("poweroff", "reboot"):
        return False
    try:
        return run(["systemctl", kind], check=False, timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False
