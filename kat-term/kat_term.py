#!/usr/bin/env python3
"""
kat_term.py -- a minimal framebuffer terminal that hosts KAT's ratatui TUI on
the CardputerZero's LCD. The LCD (/dev/fb0, RGB565 320x170) has NO console
(fbcon=map:off), so a normal terminal emulator (fbterm) can't run on it. This
draws the terminal grid straight to the framebuffer (like the native apps) and
feeds it the TCA8418 keyboard via evdev:

    kat  --(pty)-->  pyte (ANSI screen model)  --(render)-->  /dev/fb0
    TCA8418 evdev  --(key map)-->  pty stdin

Gentle rendering: the panel flushes over SPI synchronously, so we diff-guard and
rate-limit writes (hammering full frames can stall the driver).
"""
from __future__ import annotations
import fcntl, os, pty, select, signal, struct, termios, time

import numpy as np
import pyte
from PIL import Image, ImageDraw, ImageFont
import evdev
from evdev import ecodes as E

FB_DEV = os.environ.get("KAT_FBDEV", "/dev/fb0")
KBD = os.environ.get("KAT_KBD", "/dev/input/by-path/platform-3f804000.i2c-event")
W, H = 320, 170
# Tamzen5x9 is a crisp PIXEL font (bitmap TTF) -- at its native size 9 it renders
# a pixel-perfect 5x9 cell = 64x18 on this panel, far more legible than a vector
# font blurred down to the ~5px that 60 cols forces. Falls back to DejaVu Bold.
_TAMZEN = "/opt/kat-term/Tamzen5x9r.ttf"
FONT_PATH = os.environ.get("KAT_FONT_PATH",
                           _TAMZEN if os.path.exists(_TAMZEN)
                           else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf")
FONT_SIZE = int(os.environ.get("KAT_FONT", "9"))
MIN_INTERVAL = 0.12                       # s between fb writes (SPI-safe)
KEYLOG = "/tmp/kat_keys.log"              # unmapped keycodes -> finalise the map

# ---- 16-colour palette (xterm-ish) ----
PAL = {
    "black": (0, 0, 0), "red": (205, 49, 49), "green": (13, 188, 121),
    "yellow": (229, 229, 16), "blue": (36, 114, 200), "magenta": (188, 63, 188),
    "cyan": (17, 168, 205), "white": (229, 229, 229),
    "brightblack": (102, 102, 102), "brightred": (241, 76, 76),
    "brightgreen": (35, 209, 139), "brightyellow": (245, 245, 67),
    "brightblue": (59, 142, 234), "brightmagenta": (214, 112, 214),
    "brightcyan": (41, 184, 219), "brightwhite": (255, 255, 255),
    "default": (255, 255, 255),      # max contrast for the tiny panel
}
BG_DEFAULT = (0, 0, 0)


def color(name: str, fg: bool) -> tuple[int, int, int]:
    if name in PAL:
        return PAL[name]
    if isinstance(name, str) and len(name) == 6:
        try:
            return (int(name[0:2], 16), int(name[2:4], 16), int(name[4:6], 16))
        except ValueError:
            pass
    return PAL["default"] if fg else BG_DEFAULT


# ---- framebuffer ----
class FB:
    def __init__(self):
        self.fd = os.open(FB_DEV, os.O_RDWR)
        self.last = None
        self.t = 0.0

    def push(self, img: Image.Image, force=False):
        a = np.asarray(img.convert("RGB"), dtype=np.uint16)
        r = (a[:, :, 0] >> 3) << 11
        g = (a[:, :, 1] >> 2) << 5
        b = (a[:, :, 2] >> 3)
        buf = (r | g | b).astype("<u2").tobytes()
        if buf == self.last:
            return
        now = time.monotonic()
        if not force and now - self.t < MIN_INTERVAL:
            return
        os.lseek(self.fd, 0, os.SEEK_SET)
        os.write(self.fd, buf)
        self.last = buf
        self.t = now

    def close(self):
        try:
            os.close(self.fd)
        except OSError:
            pass


# ---- keyboard: evdev keycode (+shift) -> terminal bytes ----
BASE = {getattr(E, f"KEY_{c.upper()}"): c for c in "abcdefghijklmnopqrstuvwxyz"}
BASE.update({E.KEY_1: "1", E.KEY_2: "2", E.KEY_3: "3", E.KEY_4: "4", E.KEY_5: "5",
             E.KEY_6: "6", E.KEY_7: "7", E.KEY_8: "8", E.KEY_9: "9", E.KEY_0: "0",
             E.KEY_SPACE: " ", E.KEY_MINUS: "-", E.KEY_EQUAL: "=", E.KEY_LEFTBRACE: "[",
             E.KEY_RIGHTBRACE: "]", E.KEY_SEMICOLON: ";", E.KEY_APOSTROPHE: "'",
             E.KEY_GRAVE: "`", E.KEY_BACKSLASH: "\\", E.KEY_COMMA: ",", E.KEY_DOT: ".",
             E.KEY_SLASH: "/"})
SHIFT = {E.KEY_1: "!", E.KEY_2: "@", E.KEY_3: "#", E.KEY_4: "$", E.KEY_5: "%",
         E.KEY_6: "^", E.KEY_7: "&", E.KEY_8: "*", E.KEY_9: "(", E.KEY_0: ")",
         E.KEY_MINUS: "_", E.KEY_EQUAL: "+", E.KEY_LEFTBRACE: "{", E.KEY_RIGHTBRACE: "}",
         E.KEY_SEMICOLON: ":", E.KEY_APOSTROPHE: '"', E.KEY_GRAVE: "~",
         E.KEY_BACKSLASH: "|", E.KEY_COMMA: "<", E.KEY_DOT: ">", E.KEY_SLASH: "?"}
SPECIAL = {E.KEY_ENTER: b"\r", E.KEY_KPENTER: b"\r", E.KEY_BACKSPACE: b"\x7f",
           E.KEY_ESC: b"\x1b", E.KEY_TAB: b"\t",
           E.KEY_UP: b"\x1b[A", E.KEY_DOWN: b"\x1b[B", E.KEY_RIGHT: b"\x1b[C",
           E.KEY_LEFT: b"\x1b[D", E.KEY_HOME: b"\x1b[H", E.KEY_END: b"\x1b[F",
           E.KEY_PAGEUP: b"\x1b[5~", E.KEY_PAGEDOWN: b"\x1b[6~"}
SHIFT_CODES = {E.KEY_LEFTSHIFT, E.KEY_RIGHTSHIFT}
CTRL_CODES = {E.KEY_LEFTCTRL, E.KEY_RIGHTCTRL}


def keybytes(code, shift, ctrl, logf):
    if code in SPECIAL:
        return SPECIAL[code]
    if ctrl and code in BASE and BASE[code].isalpha():
        return bytes([ord(BASE[code].upper()) & 0x1F])     # Ctrl-letter
    if shift and code in SHIFT:
        return SHIFT[code].encode()
    if code in BASE:
        ch = BASE[code]
        return (ch.upper() if shift else ch).encode()
    # unmapped: log the keycode so the map can be finalised from a real test
    try:
        logf.write(f"{int(time.time())} unmapped code={code} name={E.KEY.get(code)}\n")
        logf.flush()
    except Exception:
        pass
    return b""


def main():
    # KAT's TUI needs at least 60x16 cells. Pick the largest DejaVuSansMono that
    # yields >= that on this 320x170 panel (tight line height = ascent+descent).
    MIN_COLS, MIN_ROWS = 60, 16

    def metrics(size):
        f = ImageFont.truetype(FONT_PATH, size)
        cw = max(1, round(f.getlength("M")))
        a, d = f.getmetrics()
        return f, cw, a + d, a

    font, cw, ch, asc = metrics(FONT_SIZE)
    for size in range(min(FONT_SIZE, 13), 5, -1):
        f, w, h, a = metrics(size)
        if W // w >= MIN_COLS and H // h >= MIN_ROWS:
            font, cw, ch, asc = f, w, h, a
            break
    cols = max(MIN_COLS, W // cw)
    rows = max(MIN_ROWS, H // ch)

    screen = pyte.Screen(cols, rows)
    stream = pyte.ByteStream(screen)

    pid, master = pty.fork()
    if pid == 0:  # child -> run kat
        os.environ["TERM"] = "xterm-256color"
        os.environ["COLORTERM"] = "truecolor"
        os.execvp("kat", ["kat"])
        os._exit(127)
    # parent
    winsz = struct.pack("HHHH", rows, cols, W, H)
    fcntl.ioctl(master, termios.TIOCSWINSZ, winsz)

    fb = FB()
    kbd = evdev.InputDevice(KBD)
    try:
        kbd.grab()
    except OSError:
        pass
    logf = open(KEYLOG, "a")
    shift = ctrl = False

    img = Image.new("RGB", (W, H), BG_DEFAULT)
    draw = ImageDraw.Draw(img)
    dirty = True
    alive = True

    def render():
        draw.rectangle([0, 0, W, H], fill=BG_DEFAULT)
        buf = screen.buffer
        for y in range(rows):
            row = buf.get(y, {})
            yy = y * ch
            for x in range(cols):
                c = row.get(x)
                if not c or (c.data == " " and c.bg == "default"):
                    cell = None if not c else c
                    if cell and cell.bg != "default":
                        draw.rectangle([x * cw, yy, x * cw + cw, yy + ch], fill=color(cell.bg, False))
                    continue
                if c.bg != "default":
                    draw.rectangle([x * cw, yy, x * cw + cw, yy + ch], fill=color(c.bg, False))
                if c.data and c.data != " ":
                    fgc = color(c.fg, True)
                    if c.reverse:
                        draw.rectangle([x * cw, yy, x * cw + cw, yy + ch], fill=fgc)
                        fgc = color(c.bg if c.bg != "default" else "black", False)
                    draw.text((x * cw, yy), c.data, font=font, fill=fgc)
        # cursor
        cx, cy = screen.cursor.x, screen.cursor.y
        if 0 <= cx < cols and 0 <= cy < rows:
            draw.rectangle([cx * cw, cy * ch + ch - 2, cx * cw + cw, cy * ch + ch], fill=(255, 150, 10))
        fb.push(img)

    render()
    fb.push(img, force=True)
    last_render = 0.0

    while alive:
        r, _, _ = select.select([master, kbd.fd], [], [], 0.08)
        if master in r:
            try:
                data = os.read(master, 8192)
            except OSError:
                data = b""
            if not data:
                break
            stream.feed(data)
            dirty = True
        if kbd.fd in r:
            try:
                for ev in kbd.read():
                    if ev.type != E.EV_KEY:
                        continue
                    if ev.code in SHIFT_CODES:
                        shift = ev.value != 0
                        continue
                    if ev.code in CTRL_CODES:
                        ctrl = ev.value != 0
                        continue
                    if ev.value == 1 or ev.value == 2:       # down / autorepeat
                        b = keybytes(ev.code, shift, ctrl, logf)
                        if b:
                            os.write(master, b)
            except (BlockingIOError, OSError):
                pass
        now = time.monotonic()
        if dirty and now - last_render >= MIN_INTERVAL:
            render()
            last_render = now
            dirty = False
        # child exited?
        try:
            wpid, _ = os.waitpid(pid, os.WNOHANG)
            if wpid == pid:
                alive = False
        except ChildProcessError:
            alive = False

    try:
        kbd.ungrab()
    except OSError:
        pass
    fb.close()
    logf.close()


if __name__ == "__main__":
    main()
