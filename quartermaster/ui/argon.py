"""Quartermaster's screens made for the Argon POD: 320x240, a finger on the screen and four buttons.

Every screen of the DIY build is here, drawn by its square-HAT layout widened to the POD's screen. On top of that:
an icon menu, a header with a back arrow and a More button, lists and dialog buttons that answer a tap, swipes for
left and right, a full on-screen keyboard, touch calibration, a terminal and in-app updates.

Buttons: K1 up, K4 down, K3 OK (hold for More), K2 back (hold for the menu).
"""

from pathlib import Path
import time

from quartermaster import __version__
from quartermaster.system import argon_update
from quartermaster.system.language import message as ui_message
from quartermaster.ui import icons, recon_screens, screens
from quartermaster.ui.argon_pod import HEIGHT, TARGETS, WIDTH, ButtonKey, Touch, fit, load_touch, save_touch
from quartermaster.ui.gfx import (AMBER, BG, FAINT, GOLD, GOLD_DIM, GOLD_INK, GREEN, LINE, MUTED, RED,
                                  SURFACE, SURFACE_2, TEXT, Canvas, font)
from quartermaster.ui.keys import Key
from quartermaster.ui.square import SquareUI

TOP = 32
ROW = 32
SIDE = 44
SWIPE, SCROLL = 60, 36
LAYERS = {
    "abc": ("1234567890\b", "qwertyuiop-", "asdfghjkl._", "\x0ezxcvbnm@ \n"),
    "ABC": ("1234567890\b", "QWERTYUIOP-", "ASDFGHJKL._", "\x0eZXCVBNM@ \n"),
    "#+=": ("!@#$%^&*()\b", "~`+=[]{}\\|/", ";:'\"<>,?-._", "\x0e*&%$#!?@ \n"),
}
NEXT_LAYER = {"abc": "ABC", "ABC": "#+=", "#+=": "abc"}
KEY_W, KEY_H, KEYS_TOP = WIDTH // 11, 40, 78
SPECIAL = {"\b": "⌫", "\n": "OK", " ": "␣"}


class ArgonUI(SquareUI):
    """The DIY build's screens, widened to 320x240, with touch."""

    argon = True

    def __init__(self, app, root):
        super().__init__(240)
        self.app = app
        self.size, self.height = WIDTH, HEIGHT
        self.large = True
        self.top, self.bottom, self.row = TOP, HEIGHT - 2, ROW
        self.body = font("ui", 16)
        self.small = font("ui", 13)
        self.bold = font("bold", 17)
        self.touch_path = Path(root) / "touch.json"
        self.matrix = load_touch(self.touch_path)
        self.hits = []
        self.layer, self.key_cell = "abc", 0
        self.calibration = []
        self.calibrating = False
        self.title_x = 30
        self.mode = ""
        self.screen = None

    # Drawing helpers the square layouts call.

    def canvas(self):
        return Canvas((WIDTH, HEIGHT))

    @property
    def flipped(self):
        return bool(self.app.cfg.get("screen_flip"))

    def sync(self, screen):
        if screen is not self.screen and isinstance(screen, screens.TextInput):
            self.layer, self.key_cell = "abc", 0
        super().sync(screen)

    def apply_screen(self):
        configure = getattr(self.app.display, "configure", None)
        if configure:
            configure(self.flipped, bool(self.app.cfg.get("screen_swap_colours")))
        buttons = getattr(self.app.keyboard, "buttons", None)
        if buttons is not None and hasattr(buttons, "flipped"):
            buttons.flipped = self.flipped

    def hit(self, box, action):
        self.hits.append((box, action))

    def heading(self, c, title, battery=None):
        """Back arrow, title, and the More button when this screen has more to do."""
        c.rect((0, 0, WIDTH - 1, TOP - 1), fill=SURFACE)
        c.line((0, TOP - 1, WIDTH - 1, TOP - 1), fill=LINE)
        home = isinstance(self.screen, screens.Home) and not self.mode
        x = 10
        if not home:
            c.put((14, TOP // 2), "‹", font("bold", 26), GOLD, "mm")
            self.hit((0, 0, SIDE, TOP + 4), lambda: self.press("ESC"))
            x = 30
        right = WIDTH - 8
        if self.mode != "actions" and self.more_available():
            for i in (-7, 0, 7):
                c.draw.ellipse((WIDTH - 22 + i - 2, TOP // 2 - 2, WIDTH - 22 + i + 2, TOP // 2 + 2), fill=GOLD)
            self.hit((WIDTH - SIDE, 0, WIDTH, TOP + 4), lambda: self.press("TAB"))
            right = WIDTH - SIDE
        if battery:
            level = battery["percent"]
            color = GREEN if battery["charging"] else RED if level <= 10 else AMBER if level <= 20 else MUTED
            reading = "%d%%" % level
            c.text_right(right, (TOP - self.small.size) // 2 - 1, reading, self.small, color)
            right -= int(c.text_width(reading, self.small)) + 6
        fix = self.app.gps.snapshot() if hasattr(self.app.gps, "snapshot") else {}
        if fix.get("source", "none") != "none" or self.app.wardriving:
            dot = GREEN if fix.get("valid") else AMBER
            c.draw.ellipse((right - 9, TOP // 2 - 4, right - 1, TOP // 2 + 4), fill=dot)
            right -= 14
        c.text((x, (TOP - self.bold.size) // 2 - 1), title, self.bold, GOLD, width=right - x - 4)

    def footer(self, c, text):
        """No key hints: the POD's buttons are printed on it, and the header shows back and More."""

    def highlight(self, c, y, row):
        c.rect((3, y, WIDTH - 5, y + row - 3), fill=SURFACE_2, outline=GOLD_DIM, radius=6)
        c.rect((3, y + 4, 6, y + row - 7), fill=GOLD)

    def rows(self, c, entries, selected, start=None, bottom=None):
        y = self.top + 2 if start is None else start
        count = max(1, ((self.bottom if bottom is None else bottom) - y) // self.row)
        first = max(0, min(selected - count // 2, len(entries) - count))
        if len(entries) > count:
            track = count * self.row
            c.rect((WIDTH - 3, y + first * track // len(entries), WIDTH - 1,
                    y + (first + count) * track // len(entries)), fill=GOLD)
        for i in range(first, min(first + count, len(entries))):
            name, value, tint = (entries[i], "", MUTED) if isinstance(entries[i], str) else entries[i]
            if i == selected:
                self.highlight(c, y, self.row)
            room = WIDTH - 22
            if value:
                value = c.fit(value, room // 2, self.small)
                c.text_right(WIDTH - 12, y + (self.row - self.small.size) // 2 - 1, value, self.small,
                             GOLD if i == selected else tint)
                room -= int(c.text_width(value, self.small)) + 6
            c.text((14, y + (self.row - self.body.size) // 2 - 2), name, self.body,
                   TEXT if i == selected else MUTED, width=room)
            self.hit((0, y, WIDTH, y + self.row), lambda i=i, selected=selected: self.choose_row(i, selected))
            y += self.row

    def notice_box(self, c, lines, color, y):
        h = len(lines) * (self.small.size + 3) + 6
        c.rect((2, y, WIDTH - 3, y + h - 1), fill=SURFACE, outline=color, radius=6)
        for line in lines:
            c.text((10, y + 2), line, self.small, color)
            y += self.small.size + 3
        if self.app.banners():
            self.hit((0, y - h, WIDTH, y + 6), lambda: self.press("DELETE", banner=True))

    def confirm(self, c, screen):
        """The question, what it does, and a big button for each answer: side by side when they fit, else stacked."""
        labels = screen.labels
        gap = 8
        width = (WIDTH - 12 - gap * (len(labels) - 1)) // len(labels)
        stacked = any(c.text_width(label, self.bold) > width - 12 for label in labels)
        button = 34 if stacked else 44
        y1 = HEIGHT - (len(labels) * (button + 6) if stacked else button + 8)
        y = self.paragraph(c, screen.title, 8, GOLD, face=self.bold)
        face = self.body if len(c.wrap(screen.words, WIDTH - 10, self.body)) * (self.body.size + 3) <= y1 - y - 8 \
            else self.small
        lines = len(c.wrap(screen.words, WIDTH - 10, face))
        visible = max(1, (y1 - y - 8) // (face.size + 3))
        self.detail_line = max(0, min(self.detail_line, lines - visible))
        self.paragraph(c, screen.words, y + 4, MUTED, end=y1 - 4, face=face, offset=self.detail_line)
        for i, label in enumerate(labels):
            if stacked:
                box = (6, y1 + i * (button + 6), WIDTH - 7, y1 + i * (button + 6) + button)
            else:
                x = 6 + i * (width + gap)
                box = (x, y1, x + width, y1 + button)
            selected = i == screen.choice
            risky = i == 2 or screen.danger and i == 1
            fill = (RED if risky else GOLD) if selected else SURFACE_2
            c.rect(box, fill=fill, outline=LINE if not selected else fill, radius=8)
            c.put(((box[0] + box[2]) // 2, (box[1] + box[3]) // 2), c.fit(label, box[2] - box[0] - 12, self.bold),
                  self.bold, GOLD_INK if selected else TEXT, "mm")
            self.hit((box[0], box[1] - 3, box[2], box[3] + 3), lambda i=i: self.confirm_tap(screen, i))

    def recon_ready(self, c, app, screen):
        """What Recon will watch for, and a big Start button."""
        screen.chosen, screen.devices, screen.listed = None, [], False
        y = self.top + 8
        button = (8, HEIGHT - 52, WIDTH - 8, HEIGHT - 8)
        value_x = 96
        for label, value, color in screen.ready_rows(app, compact=True):
            if y + self.small.size > button[1] - 6:
                break
            c.text((10, y), label, self.small, MUTED)
            for line in c.wrap(value, WIDTH - value_x - 10, self.small)[:2]:
                c.text((value_x, y), line, self.small, color)
                y += self.small.size + 3
            y += 3
        c.rect(button, fill=GOLD, radius=10)
        c.put((WIDTH // 2, (button[1] + button[3]) // 2), ui_message("Start Recon"), self.bold, GOLD_INK, "mm")
        self.hit(button, lambda: self.press("ENTER"))

    def settings(self, c, app, screen):
        """Every setting under its section, each with its value; a tap picks one, a second tap changes it."""
        screen.skip_headers(1)
        key, _, _, detail = screen.items[screen.index]
        self.heading(c, ui_message("Settings"), app.hw.battery)
        color = MUTED
        if locked := screen.locked(app, key):
            detail, color = ui_message("Stop %s to change this.") % locked, AMBER
        elif helper := screen.helper_words(app, key):
            detail, color = ui_message("Helper: ") + helper, AMBER
        line = self.small.size + 3
        band = min(3, len(c.wrap(detail, WIDTH - 16, self.small))) * line + 6 if detail else 0
        y = self.top + 2
        row = ROW
        count = max(2, (self.bottom - band - y) // row)
        items = screen.items
        first = max(0, min(screen.index - count // 2, len(items) - count))
        if len(items) > count:
            track = count * row
            c.rect((WIDTH - 3, y + first * track // len(items), WIDTH - 1, y + (first + count) * track // len(items)),
                   fill=GOLD)
        for i in range(first, min(first + count, len(items))):
            item_key, item_label = items[i][0], items[i][1]
            if item_key is None:
                c.text((10, y + (row - self.small.size) // 2), item_label, self.small, GOLD)
                x = 16 + int(c.text_width(item_label, self.small))
                c.line((x, y + row // 2 + 1, WIDTH - 10, y + row // 2 + 1), fill=LINE)
                y += row
                continue
            selected = i == screen.index
            if selected:
                self.highlight(c, y, row)
            value = screen.value(app, item_key)
            room = WIDTH - 24
            if value:
                value = c.fit(value, int(room * 0.45), self.small)
                c.text_right(WIDTH - 12, y + (row - self.small.size) // 2 - 1, value, self.small,
                             GOLD if selected else MUTED)
                room -= int(c.text_width(value, self.small)) + 8
            elif items[i][2] is None:
                c.put((WIDTH - 14, y + row // 2 - 1), "›", self.bold, FAINT, "mm")
            tint = FAINT if screen.locked(app, item_key) else TEXT if selected else MUTED
            c.ui_text((14, y + (row - self.body.size) // 2 - 2), item_label, self.body, tint, width=room)
            self.hit((0, y, WIDTH, y + row), lambda i=i: self.choose_setting(screen, i))
            y += row
        if band:
            top = self.bottom - band + 2
            c.line((0, top - 2, WIDTH - 1, top - 2), fill=LINE)
            for text in c.wrap(detail, WIDTH - 16, self.small)[:3]:
                c.text((8, top + 1), text, self.small, color)
                top += line

    # Screens of the POD's own.

    def home(self, c, app, screen, banners=()):
        """Eight big tiles to tap: an icon, a name, and a status word only when there is something to know."""
        self.heading(c, "Quartermaster")
        columns, gap = 4, 6
        top = TOP + 6
        width = (WIDTH - gap * (columns + 1)) // columns
        rows = (len(screen.TILES) + columns - 1) // columns
        height = (HEIGHT - top - gap * rows) // rows
        screen.index = max(0, min(len(screen.TILES) - 1, screen.index))
        for i, (_, label, symbol) in enumerate(screen.TILES):
            x = gap + (i % columns) * (width + gap)
            y = top + (i // columns) * (height + gap)
            active = i == screen.index
            live = (label == "Wardrive" and app.wardriving) or (label == "Recon" and app.recon_running)
            word, color = screen.subtitle(label, app)
            c.rect((x, y, x + width, y + height), fill=GOLD if active else SURFACE,
                   outline=GOLD if active else LINE, radius=10)
            ink = GOLD_INK if active else TEXT
            size = 34 if symbol != "node" else 20
            icon_x = x + (width - icons.width(symbol, size)) // 2
            icons.draw(c, "record" if live and label == "Wardrive" else symbol, icon_x, y + 12, size,
                       ink if active else RED if live else GOLD)
            face = font("bold", 14)
            shown = label
            if c.text_width(shown, face) > width - 6:
                face = font("bold", 12)
            c.put((x + width // 2, y + 58), c.fit(shown, width - 6, face), face, ink, "mm")
            if word and color not in (MUTED, FAINT):
                tint = GOLD_INK if active else color
                c.put((x + width // 2, y + 78), c.fit(word, width - 6, font("ui", 11)), font("ui", 11), tint, "mm")
            self.hit((x - 3, y - 3, x + width + 3, y + height + 3), lambda i=i: self.open_tile(i))
        message, color, at_top = self.notice_text(app, banners)
        if message:
            lines = c.wrap(message, WIDTH - 20, self.small)[:3]
            h = len(lines) * (self.small.size + 3) + 6
            self.notice_box(c, lines, color, TOP + 2 if at_top else HEIGHT - h - 2)

    def updates(self, c, app, screen):
        """The version, what GitHub has, and a button that installs a newer one."""
        state, text = app.update_state()
        job = argon_update.status()
        y = self.paragraph(c, "ARGON's Quartermaster %s" % __version__, self.top + 8, GOLD, face=self.bold)
        if job is not None and job["state"] in argon_update.BUSY:
            y = self.paragraph(c, job["words"], y + 8)
            if job["progress"] is not None:
                c.progress((10, y + 6, WIDTH - 10, y + 18), job["progress"], GOLD, SURFACE_2)
            return
        if job is not None and job["state"] in ("done", "failed") and time.time() - self._job_seen < 3600:
            y = self.paragraph(c, job["words"], y + 8, GREEN if job["state"] == "done" else AMBER)
        if state in ("busy", ""):
            self.paragraph(c, ui_message("Checking…"), y + 8, MUTED)
            return
        color = GREEN if state == "latest" else GOLD if state == "github" else AMBER
        y = self.paragraph(c, text, y + 8, color)
        if state == "github":
            button = (10, HEIGHT - 58, WIDTH - 10, HEIGHT - 12)
            c.rect(button, fill=GOLD, radius=10)
            c.put((WIDTH // 2, (button[1] + button[3]) // 2), ui_message("Install update"), self.bold, GOLD_INK, "mm")
            self.hit(button, self.ask_install)
        else:
            button = (10, HEIGHT - 58, WIDTH - 10, HEIGHT - 12)
            c.rect(button, fill=SURFACE_2, outline=LINE, radius=10)
            c.put((WIDTH // 2, (button[1] + button[3]) // 2), ui_message("Check again"), self.bold, TEXT, "mm")
            self.hit(button, app.check_updates)

    def about(self, c, app):
        y = self.paragraph(c, "ARGON's Quartermaster", self.top + 8, GOLD, face=self.bold)
        y = self.paragraph(c, ui_message("Version %s") % __version__, y + 4)
        y = self.paragraph(c, ui_message("Quartermaster for the Argon POD on a Raspberry Pi"), y + 4, MUTED,
                           face=self.small)
        y = self.paragraph(c, "Valleytech Solutions · GPL-3.0", y + 10, MUTED, face=self.small)
        self.paragraph(c, "github.com/valleytechsolutions/ARGONs-Quartermaster", y + 4, FAINT, face=font("ui", 11))

    def keyboard_view(self, c, app, screen):
        c.rect((0, 0, WIDTH - 1, TOP - 1), fill=SURFACE)
        c.put((14, TOP // 2), "‹", font("bold", 26), GOLD, "mm")
        self.hit((0, 0, SIDE, TOP), lambda: screen.handle(Key("ESC"), app))
        c.text((30, (TOP - self.bold.size) // 2 - 1), screen.title, self.bold, GOLD, width=WIDTH - 40)
        c.rect((6, TOP + 4, WIDTH - 7, TOP + 30), fill=BG, outline=GOLD_DIM, radius=6)
        shown = screen.display_value()
        face = font("mono", 15)
        while shown and c.text_width(shown, face) > WIDTH - 30:
            shown = shown[1:]
        width = c.text((12, TOP + 9), shown, face, TEXT)
        if int(time.monotonic() * 2) % 2 == 0:
            c.rect((13 + width, TOP + 8, 14 + width, TOP + 26), fill=GOLD)
        if screen.hint:
            c.text((8, TOP + 31), screen.hint, font("ui", 11), MUTED, width=WIDTH - 16)
        rows = LAYERS[self.layer]
        for r, row in enumerate(rows):
            for col, char in enumerate(row):
                x, y = col * KEY_W + (WIDTH - 11 * KEY_W) // 2, KEYS_TOP + r * KEY_H
                i = r * 11 + col
                special = char in "\b\n\x0e"
                active = i == self.key_cell
                fill = GOLD if active else (GOLD_DIM if char == "\n" else SURFACE_2 if special else SURFACE)
                c.rect((x + 1, y + 2, x + KEY_W - 2, y + KEY_H - 2), fill=fill, outline=LINE, radius=5)
                label = NEXT_LAYER[self.layer] if char == "\x0e" else SPECIAL.get(char, char)
                face = font("bold", 11 if len(label) > 1 else 17)
                c.put((x + KEY_W / 2, y + KEY_H / 2), label, face, GOLD_INK if active else TEXT, "mm")
                self.hit((x, y, x + KEY_W, y + KEY_H), lambda i=i: self.type_cell(i, screen, app))

    def calibrate_view(self, c):
        step = len(self.calibration)
        c.text_center(WIDTH // 2, 92, ui_message("Calibrate touch"), font("bold", 18), GOLD)
        c.text_center(WIDTH // 2, 120, ui_message("Tap the center of each cross."), font("ui", 13), TEXT)
        c.text_center(WIDTH // 2, 140, "%d / %d" % (step + 1, len(TARGETS)), font("ui", 12), MUTED)
        x, y = TARGETS[min(step, len(TARGETS) - 1)]
        c.draw.ellipse((x - 14, y - 14, x + 14, y + 14), outline=GOLD, width=2)
        c.line((x - 22, y, x + 22, y), fill=GOLD, width=2)
        c.line((x, y - 22, x, y + 22), fill=GOLD, width=2)
        for done in TARGETS[:step]:
            c.draw.ellipse((done[0] - 4, done[1] - 4, done[0] + 4, done[1] + 4), fill=GREEN)

    def render(self, app, banners):
        from quartermaster.ui.argon_terminal import Terminal
        self.apply_screen()
        self.hits = []
        screen = app.screen
        self.sync(screen)
        if isinstance(screen, screens.Splash):
            source = Canvas(plain=True)
            screen.render(source, app)
            c = Canvas((WIDTH, HEIGHT), plain=True)
            c.paste(source.image, (0, (HEIGHT - source.image.height) // 2))
            return c.image
        c = self.canvas()
        if self.calibrating:
            self.calibrate_view(c)
            return c.image
        if isinstance(screen, screens.TextInput):
            self.keyboard_view(c, app, screen)
            return c.image
        if isinstance(screen, Terminal):
            screen.draw(self, c, app)
            return self.with_alerts(c, app)
        if isinstance(screen, screens.Home) and not self.mode:
            self.home(c, app, screen, banners)
            return c.image
        if isinstance(screen, screens.Updates) and not self.mode:
            self.heading(c, ui_message("Updates"), app.hw.battery)
            self.updates(c, app, screen)
            return self.with_alerts(c, app, banners)
        if isinstance(screen, recon_screens.Recon) and not self.mode:
            self.heading(c, screen.title, app.hw.battery)
            if app.recon_running:
                screen.handheld_live(self, c, app)
            else:
                self.recon_ready(c, app, screen)
            return self.with_alerts(c, app, banners)
        if isinstance(screen, screens.About) and not self.mode:
            self.heading(c, ui_message("About"), app.hw.battery)
            self.about(c, app)
            return self.with_alerts(c, app, banners)
        return super().render(app, banners)

    def with_alerts(self, c, app, banners=()):
        message, color, at_top = self.notice_text(app, banners)
        if message:
            lines = c.wrap(message, WIDTH - 20, self.small)[:3]
            h = len(lines) * (self.small.size + 3) + 6
            self.notice_box(c, lines, color, TOP + 2 if at_top else HEIGHT - h - 2)
        if app.recording_alerts.notice:
            app.recording_alerts.draw(c, self.top)
        return c.image

    def notice(self, text):
        c = self.canvas()
        c.rect((20, 80, WIDTH - 20, 160), fill=SURFACE, outline=GOLD, radius=10)
        lines = c.wrap(text, WIDTH - 60, font("bold", 15))[:3]
        for i, line in enumerate(lines):
            c.text_center(WIDTH // 2, 120 - 10 * len(lines) + i * 20, line, font("bold", 15), GOLD)
        return c.image

    # Input.

    def point(self, raw):
        m = self.matrix
        x = m[0] * raw[0] + m[1] * raw[1] + m[2]
        y = m[3] * raw[0] + m[4] * raw[1] + m[5]
        if self.flipped:
            x, y = WIDTH - 1 - x, HEIGHT - 1 - y
        return max(0, min(WIDTH - 1, int(round(x)))), max(0, min(HEIGHT - 1, int(round(y))))

    def press(self, name, *, banner=False, repeat=False):
        """Act as if a key was pressed: through More, the alert banners, then the screen."""
        app = self.app
        key = Key(name, " " if name == "SPACE" else "", repeat)
        if banner and app.banner_key(key):
            app.dirty = True
            return
        if not self.handle(key, app) and not app.banner_key(key):
            app.screen.handle(key, app)
        app.dirty = True

    def more_available(self):
        screen = self.app.screen
        if isinstance(screen, (screens.Splash, screens.TextInput, screens.Modal)):
            return False
        return bool(self.options(self.app))

    def options(self, app):
        screen = app.screen
        actions = [item for item in super().options(app) if item[1] not in ("controls", "pan")]
        if isinstance(screen, recon_screens.Recon) and app.recon_running:
            order = screen.SORTS[(screen.sort + 1) % len(screen.SORTS)]
            order = {"threat": ui_message("Threat"), "signal": ui_message("Signal"),
                     "recent": ui_message("Recent")}[order]
            actions = [({"SPACE": ui_message("Stop Recon"),
                         "A": ui_message("Show flagged only") if screen.show_all else ui_message("Show all devices"),
                         "S": ui_message("Sort by %s") % order.lower()}.get(name, label), name)
                       for label, name in actions]
        steps = [label for key, label in screen.hints(app) if key == "Z/C"]
        if steps:
            actions += [("‹ " + steps[0], "LEFT"), (steps[0] + " ›", "RIGHT")]
        if isinstance(screen, screens.Home):
            actions += [(ui_message("Settings"), "settings"), (ui_message("Calibrate touch"), "calibrate"),
                        (ui_message("Shut down or restart"), "power")]
        elif not isinstance(screen, (screens.Splash, screens.TextInput)) and actions and \
                type(screen).__name__ not in ("Terminal",):
            actions.append((ui_message("Pan details"), "pan"))
        return actions

    def choose_row(self, row, selected):
        if row == selected:
            self.press("ENTER")
            return
        step = "DOWN" if row > selected else "UP"
        for _ in range(abs(row - selected)):
            self.press(step)

    def choose_setting(self, screen, index):
        if index == screen.index:
            self.press("ENTER")
        else:
            screen.index = index

    def confirm_tap(self, screen, choice):
        screen.choice = choice
        self.press("ENTER")

    def open_tile(self, index):
        screen = self.app.screen
        screen.index = index
        self.app.open(screen.TILES[index][1])

    def type_cell(self, index, screen, app):
        self.key_cell = index
        self.type_char("".join(LAYERS[self.layer])[index], screen, app)

    def type_char(self, char, screen, app):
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

    def handle(self, key, app):
        from quartermaster.ui.argon_terminal import Terminal
        screen = app.screen
        self.sync(screen)
        name = key.name
        if self.calibrating:
            return self.calibrate_key(key, app)
        if isinstance(screen, screens.Splash):
            screen.handle(Key("ENTER"), app)
            return True
        if isinstance(key, Touch):
            return self.tap(key, app)
        if name == "HAT_HOME" and isinstance(screen, Terminal):
            screen.close(app)
        if isinstance(screen, Terminal) and self.mode != "actions" and name != "HAT_HOME":
            return screen.key(key, self, app)
        if isinstance(screen, screens.TextInput):
            return self.keyboard_key(key, screen, app)
        if self.mode == "actions" and name == "ENTER" and not key.repeat and self.actions:
            chosen = self.actions[self.index][1]
            if chosen in ("settings", "calibrate", "power", "terminal"):
                self.mode = ""
                self.setting({"calibrate": "touch_calibrate"}.get(chosen, chosen), app)
                return True
        if self.mode == "actions" and name in ("ESC", "TAB"):
            self.mode = ""
            return True
        if isinstance(screen, screens.Home) and not self.mode:
            return self.home_key(key, app)
        if isinstance(screen, screens.Updates) and not self.mode and name == "ENTER":
            if not key.repeat:
                if argon_update.busy():
                    app.toast(ui_message("The update is running"), GOLD)
                elif app.update_state()[0] == "github":
                    self.ask_install()
                else:
                    app.check_updates()
            return True
        if isinstance(screen, screens.Confirm) and name in ("UP", "DOWN"):
            if not key.repeat:
                screen.choice = (screen.choice + (1 if name == "DOWN" else -1)) % len(screen.labels)
            return True
        return super().handle(key, app)

    def home_key(self, key, app):
        screen = app.screen
        name = key.name
        count = len(screen.TILES)
        if name in ("UP", "LEFT", "DOWN", "RIGHT"):
            screen.index = (screen.index + (1 if name in ("DOWN", "RIGHT") else -1)) % count
            return True
        if name == "TAB":
            self.actions = self.options(app)
            self.index, self.mode = 0, "actions"
            return True
        if name in ("ESC", "BACKSPACE"):
            if not key.repeat:
                app.ask_quit()
            return True
        return name == "HAT_HOME"

    def keyboard_key(self, key, screen, app):
        name = key.name
        flat = "".join(LAYERS[self.layer])
        if name == "UP":
            self.key_cell = (self.key_cell - 1) % len(flat)
        elif name == "DOWN":
            self.key_cell = (self.key_cell + 1) % len(flat)
        elif name == "ENTER" and isinstance(key, ButtonKey):
            self.type_char(flat[self.key_cell], screen, app)
        elif name == "TAB":
            self.layer = NEXT_LAYER[self.layer]
        elif name == "HAT_HOME":
            screen.handle(Key("ESC"), app)
        else:
            return False
        return True

    def tap(self, key, app):
        x, y = self.point(key.raw)
        if key.held:
            if key.repeat:
                if isinstance(app.screen, screens.TextInput):
                    for box, action in self.hits:
                        if box[0] <= x < box[2] and box[1] <= y < box[3]:
                            action()
                            break
                return True
            if not isinstance(app.screen, (screens.TextInput, screens.Modal)) and self.mode != "actions":
                self.press("TAB")
            return True
        sx, sy = self.point(key.start)
        dx, dy = x - sx, y - sy
        if abs(dx) >= SWIPE and abs(dx) > 1.5 * abs(dy):
            if not isinstance(app.screen, (screens.TextInput, screens.Home)):
                self.press("RIGHT" if dx < 0 else "LEFT")
            return True
        if abs(dy) >= SCROLL and abs(dy) > 1.5 * abs(dx):
            for _ in range(max(1, min(12, round(abs(dy) / ROW)))):
                self.press("DOWN" if dy < 0 else "UP", repeat=True)
            return True
        for box, action in reversed(self.hits):
            if box[0] <= x < box[2] and box[1] <= y < box[3]:
                action()
                return True
        return True

    def calibrate_key(self, key, app):
        if key.name in ("ESC", "HAT_HOME"):
            self.calibrating = False
            app.toast(ui_message("Touch calibration cancelled"), MUTED, 2)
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
            app.toast(ui_message("Those taps did not line up. Try again."), AMBER, 3)
            return True
        self.matrix = matrix
        try:
            save_touch(self.touch_path, matrix)
        except OSError:
            app.toast(ui_message("Calibrated, but it could not be saved"), AMBER, 4)
        else:
            app.toast(ui_message("Touch calibrated"), GREEN, 3)
        self.calibrating = False
        return True

    # What the POD's own settings and actions do.

    def setting(self, name, app):
        if name == "touch_calibrate":
            self.calibrating, self.calibration = True, []
        elif name == "terminal":
            from quartermaster.ui.argon_terminal import Terminal
            app.push(Terminal())
        elif name == "power":
            app.ask_quit()
        elif name == "settings":
            app.open("Settings")

    def ask_power(self, detail, said=""):
        app = self.app
        words = ui_message("Wait for the screen to go dark before unplugging.")
        if app.wardriving or app.recon_running or app.fox_running:
            words = detail + " " + words
        app.push(screens.Confirm(ui_message("Shut down?"), words, ui_message("Shut down"),
                                 lambda: self.power_down("poweroff", said), danger=True,
                                 extra=(ui_message("Restart"), lambda: self.power_down("reboot", said),
                                        ui_message("Restarts the Pi. ") + words)))

    def power_down(self, kind, said=""):
        app = self.app
        app.power_off = kind
        app.leave(said)
        if app.running:
            app.power_off = None

    def ask_install(self):
        app = self.app
        if app.wardriving or app.recon_running:
            app.toast(ui_message("Stop the scan first"), AMBER)
            return
        app.push(screens.Confirm(ui_message("Install the update?"),
                                 ui_message("Keep the POD powered and online. Quartermaster restarts by itself "
                                            "when it is done."), ui_message("Install"), self.install))

    def install(self):
        self._job_seen = time.time()
        if not argon_update.start():
            self.app.toast(ui_message("The update could not start"), RED, 4)
        else:
            self.app.toast(ui_message("Updating…"), GOLD, 3)

    _job_seen = 0.0

