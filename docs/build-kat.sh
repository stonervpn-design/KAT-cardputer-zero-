#!/bin/bash
# Build KAT (https://github.com/KaraZajac/KAT) natively on the CardputerZero
# (Raspberry Pi CM0, aarch64). Called by install.sh --with-kat, but also usable
# standalone:   sudo ./docs/build-kat.sh <user> <user-home>
#
# Lean build rationale (see docs/BUILD.md):
#   --no-default-features --features gpl-tuners  -> drop the wgpu 'gpu' feature
#       (huge, pointless on a Pi; KAT falls back to CPU), keep RTL-SDR tuners.
#   LTO off + 16 codegen units + -j2             -> fit the CM0's ~352MB RAM.
set -euo pipefail

KAT_VERSION="${KAT_VERSION:-v1.32.0}"
RUN_USER="${1:-${SUDO_USER:-$(logname)}}"
RUN_HOME="${2:-$(getent passwd "$RUN_USER" | cut -d: -f6)}"

echo "==> apt build prerequisites (libhackrf, pkg-config, git, cc)"
apt-get update -y
apt-get install -y git build-essential pkg-config libhackrf-dev curl

echo "==> rustup (minimal) for $RUN_USER, if missing"
sudo -u "$RUN_USER" bash -lc '
  set -e
  if ! command -v cargo >/dev/null 2>&1 && [ ! -x "$HOME/.cargo/bin/cargo" ]; then
    curl --proto "=https" --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal
  fi
'

echo "==> clone + build KAT $KAT_VERSION"
sudo -u "$RUN_USER" bash -lc "
  set -e
  export PATH=\"\$HOME/.cargo/bin:\$PATH\"
  cd \"$RUN_HOME\"
  if [ ! -d KAT/.git ]; then
    git clone --depth 1 --branch '$KAT_VERSION' https://github.com/KaraZajac/KAT.git KAT
  fi
  cd KAT
  export CARGO_PROFILE_RELEASE_LTO=false
  export CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16
  cargo build --release --no-default-features --features gpl-tuners -j2
"

echo "==> built: $RUN_HOME/KAT/target/release/kat"
