#!/bin/bash
# 重建：b.sh [tex]   贴图在 $S/can（字体 OFL、材质 ambientCG 放在那里）
S=/tmp/claude-0/s/922453322876/scratchpad;H=/home/user/vrcg/cluster/props
cd $S/can; [ "$1" = tex ] && python3 $H/src_can/make_tex.py
$S/bl3.sh -b --factory-startup -P $H/src_can/build.py -- $S/can/gen $H/coffee_can.blend 2>&1 | grep -E "存好|Error|line "
