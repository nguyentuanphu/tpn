#!/bin/bash
# Records all the footage for both Reels (about 25 minutes here; two queues side by side).
# Needs the game built and served: node tools/build.mts && python3 -m http.server 8765 (from the repo root).
# usage: ./record.sh <framesdir>      (frames go to <framesdir>/a-world, a-<lang>, b-<lang>)
cd "$(dirname "$0")"
D=${1:?frames dir}; export CHROMIUM=${CHROMIUM:-/opt/pw-browsers/chromium}
( node rec-a.mts world $D/a-world && node rec-a.mts table vi $D/a-vi && node rec-a.mts table en $D/a-en ) > $D/rec-a.log 2>&1 &
( node rec-b.mts vi $D/b-vi && node rec-b.mts en $D/b-en ) > $D/rec-b.log 2>&1 &
wait
