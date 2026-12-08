#!/bin/bash
# Puts all four Reels together from the footage ./record.sh made: ./make-all.sh <framesdir>
# (the game must still be served on :8765 for the fonts and the logo)
cd "$(dirname "$0")"
D=${1:?frames dir}; O=..; export CHROMIUM=${CHROMIUM:-/opt/pw-browsers/chromium}
for L in vi en; do
  # video A: the world shots (one recording) and this language's table shots in one folder
  mkdir -p $D/a-$L-all; for s in A1 A2 A3 A5; do ln -sfn $D/a-world/$s $D/a-$L-all/$s; done; for s in A4a A4b; do ln -sfn $D/a-$L/$s $D/a-$L-all/$s; done
  node make.mts a $L $D/a-$L-all $O/video-a-christmas-$L.mp4
  node make.mts b $L $D/b-$L $O/video-b-two-languages-$L.mp4
done
