#!/bin/bash
# Gate and checklist for the night run. It fires every 30 min from 8 pm to 7 am, does its work once a night,
# and works in pieces: if the laptop sleeps or closes midway, the next fire after it wakes takes over and
# carries on from the parts still open.
#   scripts/night_gate.sh start              -> "GO RUN=<id>" + the parts still to do, or SKIP <reason>
#   scripts/night_gate.sh check RUN          -> OK (and a heartbeat), or STOP <reason>: another run took over,
#                                               or it is past 7 am. Run it at the start of every part and right
#                                               before every Submit / Schedule send.
#   scripts/night_gate.sh mark PART done     -> record a finished part
#   scripts/night_gate.sh mark PART skipped "reason"   -> only for a real blocker (sign-in, captcha, OTP,
#                                               extension down, privacy unconfirmed, nothing to do)
#   scripts/night_gate.sh status             -> the parts still to do and the minutes paused so far
#   scripts/night_gate.sh next               -> the next 8 pm as ISO time (fireAt for the task's sleep after done)
#   scripts/night_gate.sh release            -> stop early WITHOUT finishing: the next fire resumes
#   scripts/night_gate.sh done               -> marks the night finished; refused while parts are open
# Tonight's parts: CORE every night, plus EXTRA_ODD on odd night-dates, EXTRA_EVEN on even ones.
# State lives outside the repo in ~/.jobapply_night/.
STATE="$HOME/.jobapply_night"; mkdir -p "$STATE"
H=$((10#$(date +%H)))
# A night belongs to the morning it ends on: 8 pm on the 10th counts as the night of the 11th.
if [ "$H" -ge 20 ]; then KEY=$(date -v+1d +%F); else KEY=$(date +%F); fi
PROG="$STATE/progress-$KEY.txt"; PAUSED="$STATE/paused-$KEY"; LOCK="$STATE/lock"
STALE=1800      # a run with no heartbeat for 30 min is gone (laptop slept/closed); the next fire takes over
MIN_PAUSE_MIN=20
CORE="G-gmail-inbox A-jobs A-emails B-naukri B-indeed B-instahyre C-naukri F-agencies G-gmail-alerts"
EXTRA_ODD="B-foundit B-wellfound B-shine C-indeed C-foundit C-instahyre C-wellfound C-cutshort"
EXTRA_EVEN="B-hirist B-dribbble D-linkedin-posts E-referral-people"
ALL="$CORE $EXTRA_ODD $EXTRA_EVEN H-submit-check"
DAY=$((10#${KEY:8:2}))
if [ $((DAY % 2)) -eq 1 ]; then PARTS="$CORE $EXTRA_ODD H-submit-check"; else PARTS="$CORE $EXTRA_EVEN H-submit-check"; fi
open_parts() { for p in $PARTS; do grep -q "^$p " "$PROG" 2>/dev/null || printf '%s ' "$p"; done; }
# Printed with "Still to do" while A-jobs is open, so a run started before the 2026-12-14 change also sees the rule.
ajobs_rule() { case " $(open_parts) " in *" A-jobs "*) echo "A-jobs rule (Abrar, 2026-12-14): FILL ONLY, never click the final Submit. Follow SKILL.md steps 4-8 and 25-26 (already in your prompt; do not re-read the file): up to 10 oldest approved login jobs, write filled.yaml, leave each tab open in Chrome, one phone alert listing the forms at the end.";; esac; }
paused_min() { echo $(( $(cat "$PAUSED" 2>/dev/null || echo 0) / 60 )); }
lock_read() { read -r L_EP L_ID < "$LOCK" 2>/dev/null; L_EP=${L_EP:-0}; }
in_window() { [ "$H" -ge 20 ] || [ "$H" -lt 7 ]; }
case "$1" in
  start)
    python3 "$(dirname "$0")/watch_careers.py" --snapshot >/dev/null 2>&1  # fresh copy for the daytime careers watcher (launchd)
    in_window || { echo "SKIP outside 8 pm-7 am"; exit 0; }
    if [ "$(cat "$STATE/done" 2>/dev/null)" = "$KEY" ]; then echo "SKIP already ran tonight"; exit 0; fi
    if [ -f "$LOCK" ]; then lock_read
      if [ $(( $(date +%s) - L_EP )) -lt $STALE ]; then echo "SKIP another night run is active (heartbeat $(( ($(date +%s) - L_EP) / 60 )) min ago)"; exit 0; fi
    fi
    RUN="r$(date +%s)$$"; echo "$(date +%s) $RUN" > "$LOCK"
    echo "GO RUN=$RUN"
    echo "Night of $KEY. Parts still to do: $(open_parts)"; ajobs_rule
    [ -s "$PROG" ] && { echo "Already recorded tonight (an earlier run did these; don't redo them):"; cat "$PROG"; }
    echo "Paused so far: $(paused_min) min" ;;
  check)
    in_window || { echo "STOP it is past 7 am: commit and push what you have, run release, and stop"; exit 0; }
    lock_read
    if [ -n "$2" ] && [ -n "$L_ID" ] && [ "$L_ID" != "$2" ]; then echo "STOP another run ($L_ID) took over after the laptop slept: commit and push what you have and stop (no release, no done)"; exit 0; fi
    echo "$(date +%s) ${L_ID:-$2}" > "$LOCK"; echo OK ;;
  mark)
    P="$2"; S="$3"; R="${4:-}"
    echo " $ALL " | grep -q " $P " || { echo "unknown part $P (one of: $ALL)"; exit 1; }
    case "$S" in done) ;; skipped) [ -n "$R" ] || { echo "skipped needs a reason"; exit 1; } ;; *) echo "status must be done or skipped"; exit 1 ;; esac
    grep -v "^$P " "$PROG" 2>/dev/null > "$PROG.tmp"; mv "$PROG.tmp" "$PROG"
    echo "$P $S $(date +%H:%M) $R" >> "$PROG"
    [ -f "$LOCK" ] && { lock_read; echo "$(date +%s) $L_ID" > "$LOCK"; }
    echo "recorded: $P $S. Still to do: $(open_parts)"; ajobs_rule ;;
  status)
    echo "Night of $KEY. Still to do: $(open_parts)"; echo "Paused so far: $(paused_min) min"; ajobs_rule ;;
  next)
    # The next 8 pm, as an ISO time for the task's one-time fireAt (the task sleeps until then once a night is done).
    if [ "$H" -ge 20 ]; then D=$(date -v+1d +%F); else D=$(date +%F); fi
    echo "${D}T20:00:00$(date +%z | sed -E 's/([0-9]{2})$/:\1/')" ;;
  release)
    rm -f "$LOCK"; echo "lock released; the next fire resumes with: $(open_parts)" ;;
  done)
    LEFT=$(open_parts)
    if [ -n "$LEFT" ]; then echo "REFUSED: parts not recorded yet: $LEFT. Do them (or mark a real blocker), then run done again."; ajobs_rule; exit 1; fi
    if [ "$(paused_min)" -lt "$MIN_PAUSE_MIN" ]; then echo "WARNING: only $(paused_min) min of pauses tonight (expected $MIN_PAUSE_MIN+): say so in the final reply."; fi
    echo "$KEY" > "$STATE/done"; rm -f "$LOCK"; echo "night of $KEY marked done" ;;
  *) echo "usage: $0 start|check RUN|mark PART done|skipped [reason]|status|next|release|done"; exit 1 ;;
esac
