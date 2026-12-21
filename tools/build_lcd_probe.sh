#!/usr/bin/env bash
set -euo pipefail
dest=${1:?supply a private build directory}
rev=4b01295838ea89e3f1355bbe4cb5cf98aa6108cd
mkdir -p "$dest"
dest=$(cd "$dest" && pwd)
git init -q "$dest/core"
git -C "$dest/core" fetch --quiet --depth=1 https://github.com/libretro/beetle-wswan-libretro.git "$rev"
git -C "$dest/core" checkout -q --detach "$rev"
make -C "$dest/core" -j2 > "$dest/build.log"
cc -O2 -I"$dest/core/libretro-common/include" "$(dirname "$0")/lcd_probe.c" \
  -L"$dest/core" -Wl,-rpath,'$ORIGIN/core' -l:mednafen_wswan_libretro.so -o "$dest/lcd-probe"
