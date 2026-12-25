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
# two takes need scipy inside Blender's Python
[ -d "$C/.tools/py/scipy" ] || T="$C/.tools/py" "$B" -b --factory-startup --python-expr "import os,sys,subprocess,glob;p=(glob.glob(os.path.join(sys.prefix,'bin','python3.*'))+[sys.executable])[0];subprocess.run([p,'-m','pip','install','-q','--no-deps','--target',os.environ['T'],'scipy'])" >/dev/null 2>&1 || true
[ -d "$C/.tools/py/scipy" ] || echo "scipy could not be installed: takes 19-05 and 19-07 will fail / 没装上 scipy，19-05、19-07 渲不了"
export BLENDER="$B"; exec python3 "$C/lib/film.py" "$@"
