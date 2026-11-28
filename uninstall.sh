#!/bin/bash
# Remove the KAT CardputerZero menu app. Does NOT remove the KAT source/binary
# in ~/KAT (delete that yourself if you want it gone).
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
    echo "Please run as root:  sudo ./uninstall.sh"
    exit 1
fi

APPLAUNCH=/usr/share/APPLaunch
rm -f  "$APPLAUNCH/bin/run-kat"
rm -f  "$APPLAUNCH/applications/kat.desktop"
rm -f  "$APPLAUNCH/share/images/kat.png"
rm -rf /opt/kat-term
# only remove the symlink, never a real binary
[ -L /usr/local/bin/kat ] && rm -f /usr/local/bin/kat

echo "Removed the KAT menu app. (~/KAT source/binary left untouched.)"
