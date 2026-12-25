#!/usr/bin/env bash
# Downloads the official Blender 5.3.1 (Linux x64) into cluster/.tools
set -euo pipefail; cd "$(dirname "$0")"; mkdir -p .tools; cd .tools; n=blender-5.3.1-linux-x64; [ -x $n/blender ] && { echo "already here: $PWD/$n/blender"; exit 0; }
for u in https://download.blender.org/release/Blender5.3 https://mirror.clarkson.edu/blender/release/Blender5.3; do
  curl -fL --retry 3 -o $n.tar.xz $u/$n.tar.xz && curl -fL -o $n.sha https://download.blender.org/release/Blender5.3/blender-5.3.1.sha256 && break; done
grep " $n.tar.xz" $n.sha | sha256sum -c - ; tar xf $n.tar.xz; unlink $n.tar.xz; "$PWD/$n/blender" --version | head -1
