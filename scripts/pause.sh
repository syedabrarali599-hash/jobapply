#!/bin/bash
# Human-paced pause for the night run: waits a random number of seconds between MIN and MAX,
# never the same gap as the previous pause (state in ~/.jobapply_night/last_pause).
#   scripts/pause.sh 20 60      -> e.g. "paused 37s"
# Call Bash with a timeout above MAX (e.g. 600000 ms for a 4-8 min gap).
MIN=${1:?usage: pause.sh MIN MAX}; MAX=${2:?usage: pause.sh MIN MAX}
STATE="$HOME/.jobapply_night"; mkdir -p "$STATE"
LAST=$(cat "$STATE/last_pause" 2>/dev/null || echo 0)
N=$(( MIN + RANDOM % (MAX - MIN + 1) ))
# Never repeat the last gap, and keep at least 3 s away from it when the range allows.
if [ $((MAX - MIN)) -ge 8 ]; then
  while [ $(( N > LAST ? N - LAST : LAST - N )) -lt 3 ]; do N=$(( MIN + RANDOM % (MAX - MIN + 1) )); done
fi
echo "$N" > "$STATE/last_pause"
sleep "$N"
# Tally tonight's paused seconds for night_gate.sh (same night key: 8 pm counts as the next day),
# and refresh the run's heartbeat so the gate knows it is still alive.
H=$((10#$(date +%H))); if [ "$H" -ge 20 ]; then KEY=$(date -v+1d +%F); else KEY=$(date +%F); fi
echo $(( $(cat "$STATE/paused-$KEY" 2>/dev/null || echo 0) + N )) > "$STATE/paused-$KEY"
if [ -f "$STATE/lock" ]; then read -r EP ID < "$STATE/lock"; echo "$(date +%s) $ID" > "$STATE/lock"; fi
echo "paused ${N}s"
