#!/usr/bin/env bash
# One command, start to finish:  bash cluster/run.sh [--test | --half] [--res 1080] [scenes...]     --help for all options
# Finds or downloads Blender 5.3.1, uses every graphics card (or the CPU), skips frames that are done, makes the videos.
set -euo pipefail; C="$(cd "$(dirname "$0")" && pwd)"; cd "$C/.."
command -v python3 >/dev/null || { echo "python3 is needed / 需要 python3"; exit 1; }
ok(){ [ -x "$1" ] && [[ "$("$1" --version 2>/dev/null)" == "Blender 5.3"* ]]; }
B="${BLENDER:-}"; [ -n "$B" ] && ! ok "$B" && { echo "BLENDER=$B is not Blender 5.3 / 不是 5.3，另找"; B=""; }
if [ -z "$B" ]; then for b in "$C/.tools/blender-5.3.1-linux-x64/blender" "$(command -v blender || true)"; do ok "$b" && { B="$b"; break; }; done; fi
if [ -z "$B" ]; then bash "$C/get_blender.sh"; B="$C/.tools/blender-5.3.1-linux-x64/blender"
  ok "$B" || { echo "Blender does not start. Missing system libraries? / Blender 起不来，多半是缺系统库："; ldd "$B" | grep "not found" || "$B" --version; exit 1; }; fi
export BLENDER="$B"; exec python3 "$C/lib/film.py" "$@"
