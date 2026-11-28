#!/bin/bash
# Install KAT as an APPLaunch menu app on the M5Stack CardputerZero.
#
#   sudo ./install.sh            # install the menu app only (needs ~/KAT/target/release/kat)
#   sudo ./install.sh --with-kat # also clone + build KAT itself (takes several minutes)
#
# See docs/BUILD.md for how KAT is built natively on the CardputerZero.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
WITH_KAT=0
[ "${1:-}" = "--with-kat" ] && WITH_KAT=1

if [ "$(id -u)" -ne 0 ]; then
    echo "Please run as root:  sudo ./install.sh"
    exit 1
fi

# The non-root user we build KAT for and whose PATH ends up with `kat`.
RUN_USER="${SUDO_USER:-$(logname 2>/dev/null || echo root)}"
RUN_HOME="$(getent passwd "$RUN_USER" | cut -d: -f6)"
APPLAUNCH=/usr/share/APPLaunch

echo "==> Installing Python runtime for the framebuffer terminal"
if command -v apt-get >/dev/null 2>&1; then
    apt-get update -y
    apt-get install -y python3 python3-numpy python3-pil python3-evdev python3-pip fbset || true
    # pyte is not always packaged; fall back to pip (PEP 668: allow system install)
    python3 -c 'import pyte' 2>/dev/null || pip3 install --break-system-packages pyte
fi

echo "==> Installing menu app files"
install -d "$APPLAUNCH/bin" "$APPLAUNCH/applications" "$APPLAUNCH/share/images" /opt/kat-term
install -m 0755 "$HERE/bin/run-kat"              "$APPLAUNCH/bin/run-kat"
install -m 0755 "$HERE/kat-term/kat_term.py"     /opt/kat-term/kat_term.py
install -m 0644 "$HERE/kat-term/Tamzen5x9r.ttf"  /opt/kat-term/Tamzen5x9r.ttf
install -m 0644 "$HERE/applications/kat.desktop" "$APPLAUNCH/applications/kat.desktop"
install -m 0644 "$HERE/share/images/kat.png"     "$APPLAUNCH/share/images/kat.png"

if [ "$WITH_KAT" -eq 1 ]; then
    echo "==> Building KAT itself for user '$RUN_USER' (this can take several minutes)"
    "$HERE/docs/build-kat.sh" "$RUN_USER" "$RUN_HOME"
fi

echo
if [ -x "$RUN_HOME/KAT/target/release/kat" ] && [ ! -x /usr/local/bin/kat ]; then
    ln -sf "$RUN_HOME/KAT/target/release/kat" /usr/local/bin/kat
    echo "    linked /usr/local/bin/kat -> $RUN_HOME/KAT/target/release/kat"
fi

if ! command -v kat >/dev/null 2>&1; then
    echo "NOTE: the 'kat' binary isn't on PATH yet."
    echo "      Build it (see docs/BUILD.md or run with --with-kat) and make sure it is"
    echo "      reachable as 'kat', e.g.  ln -s ~/KAT/target/release/kat /usr/local/bin/kat"
fi

echo "Done. Open 'KAT' from the APPLaunch menu on the device."
