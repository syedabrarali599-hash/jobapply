#!/bin/bash
# Gate and checklist for the night run. It may fire every 30 min from 11 pm to 7 am, does its work once a
# night, and a run that stops early is picked up by the next fire from where it left off.
#   scripts/night_gate.sh start              -> GO + the parts still to do (takes a lock), or SKIP <reason>
#   scripts/night_gate.sh mark PART done     -> record a finished part
#   scripts/night_gate.sh mark PART skipped "reason"   -> only for a real blocker (sign-in, captcha, OTP,
#                                               extension down, privacy unconfirmed, nothing to do)
#   scripts/night_gate.sh status             -> the parts still to do and the minutes paused so far
#   scripts/night_gate.sh release            -> stop early WITHOUT finishing: frees the lock so the next fire resumes
#   scripts/night_gate.sh done               -> marks the night finished; refused while parts are open
#                                               (warns if the run paused less than MIN_PAUSE_MIN minutes in all)
# State lives outside the repo in ~/.jobapply_night/.
STATE="$HOME/.jobapply_night"; mkdir -p "$STATE"
H=$((10#$(date +%H)))
# A night belongs to the morning it ends on: 11 pm on the 10th counts as the night of the 11th.
if [ "$H" -ge 23 ]; then KEY=$(date -v+1d +%F); else KEY=$(date +%F); fi
PROG="$STATE/progress-$KEY.txt"; PAUSED="$STATE/paused-$KEY"
MIN_PAUSE_MIN=40
PARTS="A-jobs A-emails B-naukri B-indeed B-foundit B-instahyre B-wellfound B-cutshort C-naukri C-indeed C-foundit C-instahyre C-wellfound C-cutshort D-linkedin-posts E-referral-people"
open_parts() { for p in $PARTS; do grep -q "^$p " "$PROG" 2>/dev/null || printf '%s ' "$p"; done; }
paused_min() { echo $(( $(cat "$PAUSED" 2>/dev/null || echo 0) / 60 )); }
case "$1" in
  start)
    if [ "$H" -ge 7 ] && [ "$H" -lt 23 ]; then echo "SKIP outside 11 pm-7 am"; exit 0; fi
    if [ "$(cat "$STATE/done" 2>/dev/null)" = "$KEY" ]; then echo "SKIP already ran tonight"; exit 0; fi
    if [ -f "$STATE/lock" ] && [ $(( $(date +%s) - $(cat "$STATE/lock") )) -lt 10800 ]; then
      echo "SKIP another night run started less than 3 h ago (a paced run takes ~2 h)"; exit 0
    fi
    date +%s > "$STATE/lock"; echo GO
    echo "Night of $KEY. Parts still to do: $(open_parts)"
    [ -s "$PROG" ] && { echo "Already recorded tonight:"; cat "$PROG"; }
    echo "Paused so far: $(paused_min) min (need $MIN_PAUSE_MIN+)" ;;
  mark)
    P="$2"; S="$3"; R="${4:-}"
    echo " $PARTS " | grep -q " $P " || { echo "unknown part $P (one of: $PARTS)"; exit 1; }
    case "$S" in done) ;; skipped) [ -n "$R" ] || { echo "skipped needs a reason"; exit 1; } ;; *) echo "status must be done or skipped"; exit 1 ;; esac
    grep -v "^$P " "$PROG" 2>/dev/null > "$PROG.tmp"; mv "$PROG.tmp" "$PROG"
    echo "$P $S $(date +%H:%M) $R" >> "$PROG"; echo "recorded: $P $S. Still to do: $(open_parts)" ;;
  status)
    echo "Still to do: $(open_parts)"; echo "Paused so far: $(paused_min) min (need $MIN_PAUSE_MIN+)" ;;
  release)
    rm -f "$STATE/lock"; echo "lock released; the next fire resumes with: $(open_parts)" ;;
  done)
    LEFT=$(open_parts)
    if [ -n "$LEFT" ]; then echo "REFUSED: parts not recorded yet: $LEFT. Do them (or mark a real blocker), then run done again."; exit 1; fi
    if [ "$(paused_min)" -lt "$MIN_PAUSE_MIN" ]; then echo "WARNING: only $(paused_min) min of pauses tonight (expected $MIN_PAUSE_MIN+): say so in the final reply."; fi
    echo "$KEY" > "$STATE/done"; rm -f "$STATE/lock"; echo "night of $KEY marked done" ;;
  *) echo "usage: $0 start|mark PART done|skipped [reason]|status|release|done"; exit 1 ;;
esac
