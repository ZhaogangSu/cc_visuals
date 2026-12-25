#!/bin/bash
# 改成排队了：bash pv.sh 24-16 [帧,帧] → 等于 q 24-16 [帧,帧]，马上返回，不等图。
exec /opt/t01/rq/q "$@"
