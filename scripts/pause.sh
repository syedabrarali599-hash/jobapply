#!/bin/bash
# Human-paced pause for the night run: waits a random, uneven number of seconds, roughly MIN..MAX.
#   scripts/pause.sh 20 60      -> e.g. "paused 37s"
# No fixed rhythm: each night gets its own speed (a "mood" between 0.8x and 1.3x), most gaps land
# inside MIN..MAX, about 1 in 8 is a quick one (down to half of MIN) and about 1 in 8 is a long,
# distracted one (up to ~2.5x MAX). A gap is never within 3 s of the previous one. Capped at 580 s,
# so always call Bash with timeout 600000 ms.
MIN=${1:?usage: pause.sh MIN MAX}; MAX=${2:?usage: pause.sh MIN MAX}
STATE="$HOME/.jobapply_night"; mkdir -p "$STATE"
H=$((10#$(date +%H))); if [ "$H" -ge 20 ]; then KEY=$(date -v+1d +%F); else KEY=$(date +%F); fi
MOOD_F="$STATE/mood-$KEY"
[ -s "$MOOD_F" ] || echo $(( 80 + RANDOM % 51 )) > "$MOOD_F"   # tonight's speed, percent
MOOD=$(cat "$MOOD_F")
LAST=$(cat "$STATE/last_pause" 2>/dev/null || echo 0)
pick() {
  local r=$(( RANDOM % 100 )) span=$(( MAX - MIN + 1 )) n
  if [ $r -lt 12 ]; then                      # quick glance
    local lo=$(( MIN / 2 )); [ $lo -lt 3 ] && lo=3
    n=$(( lo + RANDOM % (MIN - lo + 1) ))
  elif [ $r -ge 88 ]; then                    # distracted, longer gap
    n=$(( MAX + RANDOM % (MAX * 3 / 2 + 1) ))
  else                                        # normal, uneven inside the range
    n=$(( MIN + (RANDOM % span + RANDOM % span) / 2 ))
    [ $(( RANDOM % 3 )) -eq 0 ] && n=$(( MIN + RANDOM % span ))
  fi
  n=$(( n * MOOD / 100 ))
  [ $n -lt 3 ] && n=3; [ $n -gt 580 ] && n=580
  echo $n
}
N=$(pick); TRIES=0
while [ $(( N > LAST ? N - LAST : LAST - N )) -lt 3 ] && [ $TRIES -lt 20 ]; do N=$(pick); TRIES=$((TRIES+1)); done
echo "$N" > "$STATE/last_pause"
[ "${PAUSE_DRY:-}" = 1 ] && { echo "$N"; exit 0; }
sleep "$N"
# Tally tonight's paused seconds for night_gate.sh, and refresh the run's heartbeat.
echo $(( $(cat "$STATE/paused-$KEY" 2>/dev/null || echo 0) + N )) > "$STATE/paused-$KEY"
if [ -f "$STATE/lock" ]; then read -r EP ID < "$STATE/lock"; echo "$(date +%s) $ID" > "$STATE/lock"; fi
echo "paused ${N}s"
