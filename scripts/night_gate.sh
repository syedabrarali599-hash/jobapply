#!/bin/bash
# Gate for the night run: it may fire every 30 min from 11 pm to 7 am, but does its work once a night.
#   scripts/night_gate.sh start  -> prints GO (and takes a lock) or SKIP <reason>
#   scripts/night_gate.sh done   -> marks tonight's run finished
# State lives outside the repo in ~/.jobapply_night/.
STATE="$HOME/.jobapply_night"; mkdir -p "$STATE"
H=$((10#$(date +%H)))
# A night belongs to the morning it ends on: 11 pm on the 10th counts as the night of the 11th.
if [ "$H" -ge 23 ]; then KEY=$(date -v+1d +%F); else KEY=$(date +%F); fi
case "$1" in
  start)
    if [ "$H" -ge 7 ] && [ "$H" -lt 23 ]; then echo "SKIP outside 11 pm-7 am"; exit 0; fi
    if [ "$(cat "$STATE/done" 2>/dev/null)" = "$KEY" ]; then echo "SKIP already ran tonight"; exit 0; fi
    if [ -f "$STATE/lock" ] && [ $(( $(date +%s) - $(cat "$STATE/lock") )) -lt 10800 ]; then
      echo "SKIP another night run started less than 3 h ago (a paced run takes ~2 h)"; exit 0
    fi
    date +%s > "$STATE/lock"; echo GO ;;
  done)
    echo "$KEY" > "$STATE/done"; rm -f "$STATE/lock"; echo "night of $KEY marked done" ;;
  *) echo "usage: $0 start|done"; exit 1 ;;
esac
