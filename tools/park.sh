#!/bin/bash
# park.sh build [game] [blend] | import | test <what> ... | check      (Git Bash on Windows; set BLENDER or GODOT to use other installs)
cd "$(dirname "$0")/.." || exit 1
B=${BLENDER:-$(ls -d "/c/Program Files/Blender Foundation/Blender 5"*/blender.exe 2>/dev/null | tail -1)}
G=${GODOT:-$(ls "$LOCALAPPDATA"/Microsoft/WinGet/Packages/GodotEngine*/Godot*console.exe 2>/dev/null | tail -1)}
S=blender/minoru-park.blend; c=$1; shift
[[ $c = test || $c = check ]] && [ ! -d game/.godot/imported ] && bash tools/park.sh import      # first run after cloning
clean() { grep -E "SCRIPT ERROR|Traceback|Error:|FAIL|FLOAT|RESULT|note" | awk '!s[$0]++'; }
game() { local t; t=$(timeout "${T:-110}" "$G" --path game --disable-vsync $HEADLESS -- --test "$@" </dev/null 2>&1); [ $? = 124 ] && t+=$'\nRESULT '"$1: FAIL timed out"; clean <<<"$t"; }
scene() { "$B" -b $S -P "$@" </dev/null 2>&1 | clean; }
case $c in
 build) "$B" -b -P blender/build.py -- "$@" </dev/null 2>&1 | grep -vE "CUEW|^$|Warning|^Blender|INFO|^Info";;
 import) python tools/godot_setup.py && "$G" --headless --path game --import </dev/null 2>&1 | grep -iE "error" | awk '!s[$0]++';;
 test) game "$@";;
 check) # everything that needs no window, side by side; fails if any part fails or stays silent
  O=$(mktemp -d); export HEADLESS=--headless
  for i in 0 1 2 3 4; do game walk $i 5 >"$O/walk$i" & done; wait
  for i in 0 1 2 3; do game roam $i >"$O/roam$i" & done; game geese >"$O/geese" & game edges >"$O/edges" & game centre >"$O/centre" & wait
  if [ -f $S ]; then for i in 0 1 2 3; do scene blender/test_walk.py -- $i 4 >"$O/blender_walk$i" & done; scene blender/test_geese.py >"$O/blender_geese" & scene blender/test_floating.py >"$O/floating" & wait; else echo "skipped the Blender checks: run 'park.sh build blend' first"; fi
  bad=0; for f in "$O"/*; do grep -E "FAIL|FLOAT|ERROR|Traceback|RESULT" "$f"; grep -q "RESULT.*PASS" "$f" && ! grep -qE "FAIL|ERROR|Traceback" "$f" || { bad=1; echo "FAILED: $(basename "$f")"; }; done; [ $bad = 0 ] && echo "ALL PASS"; exit $bad;;
 *) sed -n 2p "$0";;
esac
