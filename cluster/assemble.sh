#!/usr/bin/env bash
# Join rendered frames, captions and sound into the film / 把帧、字幕、声音合成影片
#   bash cluster/assemble.sh 1080
#   bash cluster/assemble.sh 540 --scenes 05,06 --allow-missing
#   bash cluster/assemble.sh -h      all options / 全部选项
set -euo pipefail
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONUTF8=1
exec "${PYTHON:-python3}" "$D/lib/assemble.py" "$@"
