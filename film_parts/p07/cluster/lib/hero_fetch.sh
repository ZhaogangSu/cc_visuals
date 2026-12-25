#!/bin/bash
# Fetch the film-wide hero props used by scene 22 into cluster/hero/. Safe to re-run.
cd "$(git rev-parse --show-toplevel)" && mkdir -p cluster/hero
for x in "claude/film-s07 blackphone" "claude/film-s08 cupphone"; do set -- $x
 git fetch -q origin "$1" || { echo "fetch failed $1"; continue; }
 for e in blend md; do p=cluster/hero/$2.$e; git cat-file -e "origin/$1:$p" 2>/dev/null && git show "origin/$1:$p" > "$p" && ls -la "$p" || echo "not there yet: $1 $p"; done; done
