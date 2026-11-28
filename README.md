# KAT on the M5Stack CardputerZero

Run [**KAT** — the Keyfob Analysis Toolkit](https://github.com/KaraZajac/KAT) by
**.kara** as a first-class menu app on the **M5Stack CardputerZero**, on its
built-in 320×170 LCD and TCA8418 keyboard.

> **This repository is _not_ KAT.** It is a small, self-contained **add-on** that
> packages and hosts KAT on the CardputerZero. All of the radio capture, decoding
> and key-fob analysis is KAT's own work. **KAT is created and owned by
> [.kara / KaraZajac](https://github.com/KaraZajac/KAT)** and is used here under
> its BSD-3-Clause license. Please star and support the upstream project.
> See [CREDITS.md](CREDITS.md).

![KAT](share/images/kat.png)

---

## Why this exists

The CardputerZero is the odd one out in the Cardputer family: it is a **Raspberry
Pi Compute Module 0** (quad-core Cortex-A53, Linux), **not** an ESP32. That makes
it powerful enough to build and run KAT natively (aarch64), driving a HackRF,
RTL-SDR or Flipper Zero over USB.

The catch is the screen. KAT is a `ratatui` **terminal** TUI, but the
CardputerZero's LCD is a bare framebuffer (`/dev/fb0`, RGB565 320×170) with the
kernel console disabled (`fbcon=map:off`), so an ordinary framebuffer terminal
(e.g. `fbterm`) has nothing to attach to. This add-on bridges that gap with a
tiny purpose-built framebuffer terminal, **`kat_term.py`**, that:

```
  kat  ──(pty)──▶  pyte (ANSI screen model)  ──(render)──▶  /dev/fb0
  TCA8418 keyboard ──(evdev → key map)──▶ pty stdin
```

It renders KAT's TUI straight to the panel with a crisp pixel font and feeds it
the hardware keyboard via `evdev`. Rendering is diff-guarded and rate-limited so
the synchronous SPI panel flush never stalls.

## What's in here

| Path | Purpose |
|------|---------|
| `bin/run-kat` | APPLaunch entry point — sets up the framebuffer/keyboard and launches the terminal host. |
| `kat-term/kat_term.py` | The framebuffer terminal that hosts KAT's TUI on the LCD. |
| `kat-term/Tamzen5x9r.ttf` | Pixel-perfect bitmap font used for the tiny panel (see [font license](kat-term/FONT-LICENSE-Tamzen.txt)). |
| `kat-term/requirements.txt` | Python dependencies for `kat_term.py`. |
| `applications/kat.desktop` | APPLaunch menu entry. |
| `share/images/kat.png` | Menu icon (KAT artwork © .kara). |
| `install.sh` / `uninstall.sh` | Install/remove the menu app. |
| `docs/BUILD.md` | How to build KAT itself natively on the CardputerZero. |

## Requirements

- An **M5Stack CardputerZero** (Raspberry Pi CM0) running its Linux image
  (tested on Debian 13 "trixie", kernel 6.18, aarch64, Python 3.13, glibc 2.41)
  with the **APPLaunch** launcher.
- The **`kat`** binary built for the device — see [docs/BUILD.md](docs/BUILD.md).
- A supported radio on USB (HackRF, RTL-SDR, or Flipper Zero), per KAT's own docs.

## Install

```sh
git clone https://github.com/stonervpn-design/KAT-cardputer-zero-.git
cd KAT-cardputer-zero-
sudo ./install.sh            # installs the menu app (run-kat, kat_term.py, icon, .desktop)
```

To also clone and build KAT itself in the same step:

```sh
sudo ./install.sh --with-kat     # build takes a while (~minutes) on the CM0
```

Then open **KAT** from the APPLaunch menu. (The app must be launched *from the
menu* — APPLaunch grabs the framebuffer and keyboard exclusively, so it cannot be
driven over SSH.)

To remove it: `sudo ./uninstall.sh`.

## Tuning via environment variables

`kat_term.py` reads a few overrides (useful if your panel or keyboard node
differs):

| Variable | Default | Meaning |
|----------|---------|---------|
| `KAT_FBDEV` | `/dev/fb_lcd` → `/dev/fb0` | Framebuffer device. |
| `KAT_KBD` | `/dev/input/by-path/platform-3f804000.i2c-event` | TCA8418 keyboard evdev node. |
| `KAT_FONT_PATH` | bundled Tamzen, else DejaVu Sans Mono Bold | Terminal font. |
| `KAT_FONT` | `9` | Font size (auto-shrinks to fit ≥ 60×16 cells). |

Unmapped key codes are logged to `/tmp/kat_keys.log` so the key map can be
finished from a real on-device test.

## Status

The build and packaging are done and installed on-device. The on-LCD input/layout
is best confirmed with eyes on the panel — it cannot be verified over SSH because
APPLaunch owns the framebuffer and keyboard. Treat the last mile (key mapping and
TUI layout at 320×170) as **needs on-device confirmation**.

## License

The CardputerZero integration code in this repository (`bin/run-kat`,
`kat-term/kat_term.py`, `install.sh`, `uninstall.sh`, docs) is released under the
**BSD-3-Clause** license — see [LICENSE](LICENSE) — the same license as upstream
KAT, so these changes can be offered back upstream easily.

Bundled third-party assets keep their own licenses: **KAT** and the **`kat.png`**
icon are © .kara (BSD-3-Clause); the **Tamzen** font is © Suraj N. Kurapati /
Scott Fial (free font license). See [CREDITS.md](CREDITS.md) and
[kat-term/FONT-LICENSE-Tamzen.txt](kat-term/FONT-LICENSE-Tamzen.txt).

## Credit

**All credit for KAT goes to [.kara](https://github.com/KaraZajac/KAT).** This
repo only teaches KAT how to live on one small screen.
