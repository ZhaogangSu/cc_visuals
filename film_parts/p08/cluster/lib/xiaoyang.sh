#!/bin/bash
# 本机小样，走唯一的渲染队列，不等：xiaoyang.sh 13-02 帧,帧 → $C/queue/out/13-02_帧.jpg
C=/tmp/claude-0/s/162020286981/scratchpad/c13; R=$(cd "$(dirname "$0")/../.." && pwd); S=$(python3 -c "import json;print(json.load(open('$R/cluster/takes/$1/take.json'))['set'])"); F=$2; [ "$F" = auto ] && F=1,100,200
python3 $C/q.py $1 $S $R/cluster/takes/$1/take.py $F
