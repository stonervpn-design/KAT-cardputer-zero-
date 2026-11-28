# Building KAT on the CardputerZero

KAT is [.kara's project](https://github.com/KaraZajac/KAT); this page only
records the settings that make it build and run cleanly on the **M5Stack
CardputerZero** (Raspberry Pi CM0: quad Cortex-A53, 512 MB / ~352 MB usable,
Debian 13 "trixie", aarch64, glibc 2.41). The build is **native** — the device
has the exact `libhackrf` and glibc, so no cross-compilation is needed.

You can let the installer do all of this:

```sh
sudo ./install.sh --with-kat
```

…or run the build step on its own:

```sh
sudo ./docs/build-kat.sh "$USER" "$HOME"
```

## What the build does, and why

### 1. Toolchain / prerequisites

```sh
sudo apt-get install -y git build-essential pkg-config libhackrf-dev curl
# minimal rustup toolchain (KAT builds with a recent stable rustc)
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal
```

KAT links `libhackrf` via `pkg-config` and `#[link(name="hackrf")]`, so
`libhackrf-dev` must be present at build time.

### 2. Clone the pinned version

```sh
git clone --depth 1 --branch v1.32.0 https://github.com/KaraZajac/KAT.git ~/KAT
cd ~/KAT
```

### 3. Build lean

```sh
export CARGO_PROFILE_RELEASE_LTO=false        # keep peak memory down
export CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16 # ditto
cargo build --release --no-default-features --features gpl-tuners -j2
```

- `--no-default-features` drops KAT's default **`gpu`** feature (the `wgpu` stack
  is large and pointless on the Pi — KAT falls back to CPU for key recovery).
- `--features gpl-tuners` keeps **RTL-SDR** support.
- **`-j2`** and **LTO off** keep the build inside the CM0's ~352 MB of RAM. `-j1`
  also works but is much slower; higher `-j` risks the OOM killer. Freeing RAM
  first (e.g. not running the HDMI desktop) helps `-j2` finish comfortably.

The result is `~/KAT/target/release/kat`. `install.sh` symlinks it to
`/usr/local/bin/kat` so the launcher can find it on `PATH`.

## How it's hosted on the LCD

The CardputerZero's LCD is a bare framebuffer (`/dev/fb0`, RGB565, 320×170) with
the kernel console disabled (`fbcon=map:off`), so there is no TTY for a normal
framebuffer terminal to attach to. This add-on hosts KAT's `ratatui` TUI with a
small custom terminal, `kat-term/kat_term.py`, which:

- forks `kat` on a pty and models its output with `pyte`;
- renders the terminal grid straight to the framebuffer with a pixel-perfect
  bitmap font (Tamzen), diff-guarded and rate-limited for the synchronous SPI
  panel;
- reads the TCA8418 keyboard over `evdev` and translates key codes (incl. Shift
  and Ctrl) into terminal input.

APPLaunch runs `bin/run-kat` **blocking** and injects
`APPLAUNCH_LINUX_FBDEV_DEVICE` / `APPLAUNCH_LINUX_KEYBOARD_DEVICE`, which the
launcher passes through to `kat_term.py`.

## Offering changes upstream

If you improve the small-screen behaviour (key map, layout at 320×170), consider
opening a PR to [KaraZajac/KAT](https://github.com/KaraZajac/KAT) so other CM0
users benefit. This repo is intentionally kept as a thin, separable layer to make
that easy.
