"""Settings > Terminal: a command line on the POD's screen, for when something needs fixing by hand.

It starts `su -l` for the Pi's login user in a pseudo terminal, so it asks for that user's password first, exactly as
a login over SSH would. Type with the on-screen keys or a USB keyboard. K2 closes it and ends the shell.
"""

import fcntl
import os
import pwd
import signal
import struct
import subprocess
import termios

from quartermaster.system.language import message as ui_message
from quartermaster.ui.argon_pod import HEIGHT, WIDTH, ButtonKey
from quartermaster.ui.gfx import (AMBER, CYAN, FAINT, GOLD, GOLD_DIM, GOLD_INK, GREEN, LINE, MUTED, RED, SURFACE,
                                  SURFACE_2, TEXT, VIOLET, font)
from quartermaster.ui.screens.base import Screen

BAR = 18
CELL_W, CELL_H = 6, 12
COLS = WIDTH // CELL_W
KEY_H = 22
TOOLS = ("Esc", "Tab", "Ctrl", "←", "↑", "↓", "→", "|", "/", "-", "~")
LAYERS = {
    "abc": ("1234567890\b", "qwertyuiop'", "asdfghjkl.\n", "\x0ezxcvbnm _"),
    "ABC": ("!@#$%^&*()\b", "QWERTYUIOP\"", "ASDFGHJKL:\n", "\x0eZXCVBNM ="),
    "#+=": ("!@#$%^&*()\b", "`+=[]{}\\<>;", ",?'\"$&*()_\n", "\x0e#!%^@ +="),
}
NEXT_LAYER = {"abc": "ABC", "ABC": "#+=", "#+=": "abc"}
SEQUENCES = {"Esc": b"\x1b", "Tab": b"\t", "←": b"\x1b[D", "↑": b"\x1b[A", "↓": b"\x1b[B", "→": b"\x1b[C",
             "\b": b"\x7f", "\n": b"\r", "ENTER": b"\r", "BACKSPACE": b"\x7f", "TAB": b"\t", "ESC": b"\x1b",
             "UP": b"\x1b[A", "DOWN": b"\x1b[B", "RIGHT": b"\x1b[C", "LEFT": b"\x1b[D", "HOME": b"\x1b[H",
             "END": b"\x1b[F", "PAGEUP": b"\x1b[5~", "PAGEDOWN": b"\x1b[6~", "DELETE": b"\x1b[3~", "SPACE": b" "}
COLORS = {"red": RED, "green": GREEN, "yellow": AMBER, "blue": CYAN, "magenta": VIOLET, "cyan": CYAN,
          "white": TEXT, "black": MUTED, "brightred": RED, "brightgreen": GREEN, "brightyellow": AMBER,
          "brightblue": CYAN, "brightmagenta": VIOLET, "brightcyan": CYAN, "brightwhite": TEXT, "brightblack": FAINT}
READ_MOST = 1 << 16


def login_user(entries=None):
    """The Pi's first login user: the one Raspberry Pi Imager set, or pi."""
    for entry in sorted(entries if entries is not None else pwd.getpwall(), key=lambda e: e.pw_uid):
        if 1000 <= entry.pw_uid < 60000 and not entry.pw_shell.endswith(("nologin", "false")):
            return entry.pw_name
    return None


class Terminal(Screen):
    title = "TERMINAL"
    refresh = 0.12
    text_mode = True

    def __init__(self, spawn=subprocess.Popen):
        self.spawn = spawn
        self.process = None
        self.fd = None
        self.failed = ""
        self.keys = True
        self.layer, self.cell = "abc", 0
        self.ctrl = False
        self.screen = self.stream = None

    def rows(self):
        bottom = HEIGHT - 5 * KEY_H if self.keys else HEIGHT
        return max(4, (bottom - BAR) // CELL_H)

    def start(self):
        try:
            import pyte
        except ImportError:
            self.failed = ui_message("The terminal needs the python3-pyte package.")
            return
        user = login_user()
        if user is None:
            self.failed = ui_message("No login user was found on this Pi.")
            return
        self.screen = pyte.Screen(COLS, self.rows())
        self.stream = pyte.ByteStream(self.screen)
        master, slave = os.openpty()
        try:
            self.resize(master)
            env = {"TERM": "xterm", "LANG": "C.UTF-8", "PATH": "/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
                   "HOME": "/"}
            self.process = self.spawn(["setsid", "--ctty", "su", "-l", user], stdin=slave, stdout=slave,
                                      stderr=slave, env=env, close_fds=True, cwd="/")
        except OSError as exc:
            os.close(master)
            self.failed = ui_message("The terminal could not start: %s") % exc.strerror
            return
        finally:
            os.close(slave)
        os.set_blocking(master, False)
        self.fd = master

    def resize(self, fd=None):
        rows = self.rows()
        if self.screen is not None and self.screen.lines != rows:
            self.screen.resize(rows, COLS)
        fd = self.fd if fd is None else fd
        if fd is not None:
            try:
                fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, COLS, 0, 0))
            except OSError:
                pass

    def pump(self):
        if self.fd is None:
            return
        got = 0
        while got < READ_MOST:
            try:
                data = os.read(self.fd, 4096)
            except BlockingIOError:
                break
            except OSError:
                data = b""
            if not data:
                self.ended()
                break
            got += len(data)
            self.stream.feed(data)

    def ended(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
        if not self.failed:
            self.failed = ui_message("The shell has ended. K2 closes the terminal.")

    def send(self, data):
        if self.fd is None or not data:
            return
        try:
            os.write(self.fd, data)
        except OSError:
            self.ended()

    def typed(self, token):
        if token == "\x0e":
            self.layer = NEXT_LAYER[self.layer]
            return
        if token == "Ctrl":
            self.ctrl = not self.ctrl
            return
        data = SEQUENCES.get(token)
        if data is None:
            if self.ctrl and len(token) == 1 and token.isalpha():
                data = bytes([ord(token.lower()) - 96])
            else:
                data = token.encode("utf-8")
            self.ctrl = False
        self.send(data)
        if self.layer == "ABC" and len(token) == 1 and token.isalpha():
            self.layer = "abc"

    def tokens(self):
        return [TOOLS] + [tuple(row) for row in LAYERS[self.layer]]

    def key(self, key, ui, app):
        name = key.name
        if isinstance(key, ButtonKey):
            flat = [token for row in self.tokens() for token in row]
            if name == "ESC":
                self.close(app)
                app.pop()
            elif name == "TAB":
                self.keys = not self.keys
                self.resize()
            elif not self.keys:
                self.send(SEQUENCES.get(name, b""))
            elif name in ("UP", "DOWN"):
                self.cell = (self.cell + (1 if name == "DOWN" else -1)) % len(flat)
            elif name == "ENTER":
                self.typed(flat[self.cell])
            return True
        if key.char and (len(key.char) == 1 and (key.char.isprintable() or ord(key.char) < 32)):
            if name in SEQUENCES and name not in ("SPACE",):
                self.send(SEQUENCES[name])
            else:
                self.send(key.char.encode("utf-8"))
            return True
        if name in SEQUENCES:
            self.send(SEQUENCES[name])
        return True

    def close(self, app=None):
        process, self.process = self.process, None
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
        if process is not None and process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGHUP)
            except OSError:
                pass
            try:
                process.wait(timeout=2)
            except Exception:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except OSError:
                    pass

    def closed(self, app):
        self.close(app)

    def render(self, c, app):
        c.text((10, 30), ui_message("The terminal is on the Argon POD screen."), font("ui", 10), MUTED)

    def draw(self, ui, c, app):
        if self.process is None and self.fd is None and not self.failed:
            self.start()
        self.pump()
        if self.process is not None and self.fd is None:
            self.process = None
        c.rect((0, 0, WIDTH - 1, BAR - 1), fill=SURFACE)
        c.put((10, BAR // 2), "‹", font("bold", 18), GOLD, "mm")
        ui.hit((0, 0, 40, BAR + 6), lambda: (self.close(app), app.pop()))
        c.text((24, 1), ui_message("Terminal"), font("bold", 12), GOLD)
        c.put((WIDTH - 20, BAR // 2), "⌨", font("mono", 15), GOLD if self.keys else MUTED, "mm")
        ui.hit((WIDTH - 44, 0, WIDTH, BAR + 6), lambda: (setattr(self, "keys", not self.keys), self.resize()))
        if self.ctrl:
            c.text_right(WIDTH - 40, 2, "Ctrl", font("bold", 11), AMBER)
        face = font("mono", 10)
        if self.screen is not None:
            self.resize()
            for row in range(self.screen.lines):
                line = self.screen.buffer[row]
                y = BAR + row * CELL_H
                run, color, start = "", None, 0
                for col in range(COLS):
                    cell = line[col]
                    tint = COLORS.get(cell.fg, TEXT)
                    if tint != color and run:
                        c.text((2 + start * CELL_W, y), run, face, color)
                        run, start = "", col
                    if not run:
                        start = col
                    color = tint
                    run += cell.data or " "
                if run.strip():
                    c.text((2 + start * CELL_W, y), run, face, color)
            if self.fd is not None and not self.screen.cursor.hidden:
                x = 2 + self.screen.cursor.x * CELL_W
                y = BAR + self.screen.cursor.y * CELL_H
                c.rect((x, y + CELL_H - 2, x + CELL_W - 1, y + CELL_H - 1), fill=GOLD)
        if self.failed:
            lines = c.wrap(self.failed, WIDTH - 20, font("ui", 12))[:3]
            y = BAR + 4 if self.screen is None else (HEIGHT - 5 * KEY_H if self.keys else HEIGHT) - 16 * len(lines) - 4
            for line in lines:
                c.text((10, y), line, font("ui", 12), AMBER)
                y += 16
        if not self.keys:
            return
        top = HEIGHT - 5 * KEY_H
        c.line((0, top - 1, WIDTH - 1, top - 1), fill=LINE)
        index = 0
        for r, row in enumerate(self.tokens()):
            width = WIDTH // len(row)
            for col, token in enumerate(row):
                x, y = col * width + (WIDTH - width * len(row)) // 2, top + r * KEY_H
                active = index == self.cell
                special = token in TOOLS or token in "\b\n\x0e"
                lit = token == "Ctrl" and self.ctrl
                fill = GOLD if active else AMBER if lit else GOLD_DIM if token == "\n" else \
                    SURFACE_2 if special else SURFACE
                c.rect((x + 1, y + 1, x + width - 2, y + KEY_H - 2), fill=fill, outline=LINE, radius=4)
                label = {"\b": "⌫", "\n": "⏎", " ": "␣", "\x0e": NEXT_LAYER[self.layer]}.get(token, token)
                size = 10 if len(label) > 1 else 13
                c.put((x + width / 2, y + KEY_H / 2), label, font("bold", size), GOLD_INK if active or lit else TEXT,
                      "mm")
                ui.hit((x, y, x + width, y + KEY_H), lambda i=index, t=token: (setattr(self, "cell", i),
                                                                                  self.typed(t)))
                index += 1
