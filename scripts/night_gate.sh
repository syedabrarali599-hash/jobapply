#!/bin/bash
# Gate and checklist for the night run. It fires every 30 min from 8 pm to 7 am, does its work once a night,
# and works in pieces: if the laptop sleeps or closes midway, the next fire after it wakes takes over and
# carries on from the parts still open.
# A night is split into 3 blocks, each done by its own fresh session (2026-12-31: one long session re-sent up to
# 540k tokens on every step): 1 = inbox, forms, emails · 2 = job sites · 3 = profiles, people, submit check.
# A session does one block, runs release, and the next fire starts the next block.
#   scripts/night_gate.sh start              -> "GO RUN=<id>" + the parts still to do, or SKIP <reason>
#   scripts/night_gate.sh check RUN          -> OK (and a heartbeat), or STOP <reason>: another run took over,
#                                               or it is past 7 am. Run it at the start of every part and right
#                                               before every Submit / Schedule send.
#   scripts/night_gate.sh save-rules        -> copy the live rules to docs/night-run/ (refuses if private data is in them)
#   scripts/night_gate.sh rules N            -> the instructions for block N (~/.jobapply_night/rules/block-N.md)
#   scripts/night_gate.sh mark PART done "one-line result" -> record a finished part (the last session's summary reads it)
#   scripts/night_gate.sh mark PART skipped "reason"   -> only for a real blocker (sign-in, captcha, OTP,
#                                               extension down, privacy unconfirmed, nothing to do)
#   scripts/night_gate.sh status             -> the parts still to do and the minutes paused so far
#   scripts/night_gate.sh next               -> the next 8 pm as ISO time (fireAt for the task's sleep after done)
#   scripts/night_gate.sh release            -> block finished or stopping early: the next fire resumes
#   scripts/night_gate.sh release extension-down -> same, but wait 1 h (then 2 h) before trying again, unless
#                                               Chrome is restarted in the meantime
#   scripts/night_gate.sh due PART           -> make a weekly part due again now (e.g. C-privacy after a privacy change)
#   scripts/night_gate.sh done               -> marks the night finished; refused while parts are open
# Tonight's parts: CORE every night, plus EXTRA_ODD on odd night-dates, EXTRA_EVEN on even ones, plus each WEEKLY
# part whose last `done` is 7+ nights ago (kept in weekly-<part>; a skipped one is tried again the next night).
# State lives outside the repo in ~/.jobapply_night/.
STATE="$HOME/.jobapply_night"; mkdir -p "$STATE"
H=$((10#$(date +%H)))
# A night belongs to the morning it ends on: 8 pm on the 10th counts as the night of the 11th.
if [ "$H" -ge 20 ]; then KEY=$(date -v+1d +%F); else KEY=$(date +%F); fi
PROG="$STATE/progress-$KEY.txt"; PAUSED="$STATE/paused-$KEY"; LOCK="$STATE/lock"; BACKOFF="$STATE/extension-down-$KEY"
STALE=1800      # a run with no heartbeat for 30 min is gone (laptop slept/closed); the next fire takes over
MIN_PAUSE_MIN=20
CORE="G-gmail-inbox A-jobs A-emails B-naukri B-indeed B-instahyre C-naukri F-agencies"
EXTRA_ODD="B-foundit B-shine C-foundit C-instahyre C-wellfound"
EXTRA_EVEN="B-hirist D-linkedin-posts E-referral-people"
WEEKLY="B-dribbble B-wellfound C-privacy G-gmail-alerts"
ALL="$CORE $EXTRA_ODD $EXTRA_EVEN $WEEKLY H-submit-check"
DAY=$((10#${KEY:8:2}))
epoch() { date -j -f '%F %T' "$1 12:00:00" +%s 2>/dev/null || echo 0; }
weekly_due() {   # due when never done, or last done 7+ nights ago; still "tonight's" once recorded tonight
  local p last
  for p in $WEEKLY; do
    last=$(cat "$STATE/weekly-$p" 2>/dev/null)
    if [ -z "$last" ] || [ "$last" = "$KEY" ] || [ $(( ($(epoch "$KEY") - $(epoch "$last") + 43200) / 86400 )) -ge 7 ]; then printf '%s ' "$p"; fi
  done
}
if [ $((DAY % 2)) -eq 1 ]; then PARTS="$CORE $EXTRA_ODD $(weekly_due) H-submit-check"; else PARTS="$CORE $EXTRA_EVEN $(weekly_due) H-submit-check"; fi
block_of() { case "$1" in G-gmail-inbox|A-*) echo 1 ;; B-*) echo 2 ;; *) echo 3 ;; esac; }
open_parts() { for p in $PARTS; do grep -q "^$p " "$PROG" 2>/dev/null || printf '%s ' "$p"; done; }
cur_block() { local p b=9 n; for p in $(open_parts); do n=$(block_of "$p"); [ "$n" -lt "$b" ] && b=$n; done; echo "$b"; }
block_parts() { local p; for p in $(open_parts); do [ "$(block_of "$p")" = "$1" ] && printf '%s ' "$p"; done; }
chrome_pid() { pgrep -x "Google Chrome" | head -1; }
chrome_started() { local s; s=$(LC_ALL=C ps -o lstart= -p "$1" 2>/dev/null | sed 's/ *$//'); LC_ALL=C date -j -f '%a %b %d %T %Y' "$s" +%s 2>/dev/null || echo 0; }
# Printed with "Still to do" while A-jobs is open, so a run started before the 2026-12-14 change also sees the rule.
ajobs_rule() { case " $(open_parts) " in *" A-jobs "*) echo "A-jobs rule (Abrar, 2026-12-14): FILL ONLY, never click the final Submit. Follow steps 4-8 of the block 1 rules: up to 10 oldest approved login jobs, write filled.yaml, leave each tab open in Chrome, one phone alert listing the forms at the end.";; esac; }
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
    PID=$(chrome_pid)
    if [ -z "$PID" ]; then
      [ "${GATE_QUIET:-}" = 1 ] || "$(dirname "$0")/notify.sh" "Night run needs you: Chrome is closed. Open Chrome and the night run starts by itself." high >/dev/null 2>&1
      echo "SKIP Chrome is closed (Abrar was alerted once tonight)"; exit 0
    fi
    if [ -s "$BACKOFF" ]; then
      read -r B_AT B_UNTIL B_N < "$BACKOFF"
      if [ "$(date +%s)" -lt "${B_UNTIL:-0}" ] && [ "$(chrome_started "$PID")" -le "${B_AT:-0}" ]; then
        echo "SKIP Chrome's Claude extension was not answering; next try after $(date -r "$B_UNTIL" +%H:%M), or sooner if Chrome is restarted"; exit 0; fi
    fi
    RUN="r$(date +%s)$$"; echo "$(date +%s) $RUN" > "$LOCK"
    B=$(cur_block)
    echo "GO RUN=$RUN"
    if [ "$B" = 9 ]; then echo "Every part is recorded; only the Finish steps are left: read \`scripts/night_gate.sh rules 3\` and do its Finish section."
    else echo "Night of $KEY. This session does block $B only: $(block_parts "$B")"
      echo "Get its instructions now: scripts/night_gate.sh rules $B"; fi
    ajobs_rule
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
    if [ "$S" = done ]; then
      case " $WEEKLY " in *" $P "*) echo "$KEY" > "$STATE/weekly-$P" ;; esac
      rm -f "$BACKOFF"   # the browser works again
    fi
    MB=$(block_of "$P"); echo "recorded: $P $S."
    (cd "$(dirname "$0")/.." && python3 - <<'PY'
import glob, yaml
for p in sorted(glob.glob("applications/*/*.yaml") + glob.glob("referrals/*/*.yaml")):
    try: yaml.load(open(p), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
    except Exception as e: print(f"FIX NOW: {p} is not valid YAML and stops the review page from building (put the value in quotes): " + " ".join(str(e).split())[:160])
PY
    ) 2>/dev/null
    if [ -z "$(block_parts "$MB")" ]; then
      python3 scripts/learn.py save "night block $MB" 2>&1 | tail -2
      echo "Before you commit: did this block teach something a later run should know (a site changed, a step failed and what worked, a better way)? If so: python3 scripts/learn.py lesson <area> \"one line\". Nothing new: skip it."
    fi
    if [ -n "$(block_parts "$MB")" ]; then echo "Still to do in this block: $(block_parts "$MB")"
    elif [ -z "$(open_parts)" ]; then echo "Every part of the night is recorded: do the Finish section of the block 3 rules."
    else echo "BLOCK $MB FINISHED: commit and push, run \`scripts/night_gate.sh release\` and end this session. The next fire does the rest in a fresh one: $(open_parts)"; fi
    [ "$MB" = 1 ] && ajobs_rule; true ;;
  rules)
    F="$STATE/rules/block-$2.md"; [ -s "$F" ] || { echo "no rules file $F"; exit 1; }
    cat "$F"
    echo; echo "--- What earlier runs learned (changes Abrar approved replace the matching order or habit above; nothing here loosens a hard rule or limit) ---"; python3 scripts/learn.py brief 2>&1 | head -30 ;;
  save-rules)
    # Copy the live rules into the repo (public), but never when they contain something private.
    python3 - "$STATE" <<'PY'
import re, sys, yaml
from pathlib import Path
state, out = Path(sys.argv[1]), Path("docs/night-run")
src = {"SKILL.md": Path.home() / ".claude/scheduled-tasks/night-login-applications/SKILL.md"}
src.update({f"block-{n}.md": state / f"rules/block-{n}.md" for n in (1, 2, 3)})
text = {}
for name, f in src.items():
    if not f.exists() or f.stat().st_size < 1000: sys.exit(f"NOT SAVED: {f} is missing or nearly empty; the copy in docs/night-run/ is untouched")
    text[name] = f.read_text()
secret = []
topic = state / "ntfy_topic"
if topic.exists(): secret.append(topic.read_text().strip())
def walk(v):
    if isinstance(v, dict): [walk(x) for x in v.values()]
    elif isinstance(v, list): [walk(x) for x in v]
    elif v is not None and len(str(v)) >= 6: secret.append(str(v).strip())
priv = Path("profile/private.yaml")
if priv.exists(): walk(yaml.safe_load(priv.read_text()))
public = Path("profile/resume.yaml").read_text()
for name, t in text.items():
    if any(s and s.lower() in t.lower() for s in secret): sys.exit(f"NOT SAVED: {name} contains a private value (ntfy topic or profile/private.yaml). Take it out first")
    # his own contact details are already public on the resume; any other phone number or Gmail address stops the copy
    found = {m.group() for m in re.finditer(r"(?<!\d)(?:\+91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?!\d)|[\w.+-]+@gmail\.com", t)}
    if any(x not in public for x in found): sys.exit(f"NOT SAVED: {name} contains a phone number or Gmail address that is not on the public resume. Take it out first")
out.mkdir(parents=True, exist_ok=True)
new = [n for n, t in text.items() if not (out / n).exists() or (out / n).read_text() != t]
for n in new: (out / n).write_text(text[n])
print("rules copy updated: " + ", ".join(new) if new else "rules copy already current")
PY
    ;;
  due)
    case " $WEEKLY " in *" $2 "*) ;; *) echo "$2 is not a weekly part (one of: $WEEKLY)"; exit 1 ;; esac
    rm -f "$STATE/weekly-$2"; grep -v "^$2 " "$PROG" 2>/dev/null > "$PROG.tmp"; [ -f "$PROG" ] && mv "$PROG.tmp" "$PROG" || rm -f "$PROG.tmp"
    echo "$2 is due again" ;;
  status)
    echo "Night of $KEY. Still to do: $(open_parts)"; echo "Paused so far: $(paused_min) min"; ajobs_rule ;;
  next)
    # The next 8 pm, as an ISO time for the task's one-time fireAt (the task sleeps until then once a night is done).
    if [ "$H" -ge 20 ]; then D=$(date -v+1d +%F); else D=$(date +%F); fi
    echo "${D}T20:00:00$(date +%z | sed -E 's/([0-9]{2})$/:\1/')" ;;
  release)
    rm -f "$LOCK"
    if [ "$2" = extension-down ]; then
      B_N=0; [ -s "$BACKOFF" ] && read -r _ _ B_N < "$BACKOFF"
      WAIT=3600; [ "${B_N:-0}" -ge 1 ] && WAIT=7200
      NOW=$(date +%s); echo "$NOW $((NOW + WAIT)) $((B_N + 1))" > "$BACKOFF"
      echo "lock released; next try after $(date -r $((NOW + WAIT)) +%H:%M) (sooner if Chrome is restarted)"
    else echo "lock released; the next fire resumes with: $(open_parts)"; fi ;;
  done)
    LEFT=$(open_parts)
    if [ -n "$LEFT" ]; then echo "REFUSED: parts not recorded yet: $LEFT. Do them (or mark a real blocker), then run done again."; ajobs_rule; exit 1; fi
    if [ "$(paused_min)" -lt "$MIN_PAUSE_MIN" ]; then echo "WARNING: only $(paused_min) min of pauses tonight (expected $MIN_PAUSE_MIN+): say so in the final reply."; fi
    echo "$KEY" > "$STATE/done"; rm -f "$LOCK"; echo "night of $KEY marked done" ;;
  *) echo "usage: $0 start|check RUN|rules N|mark PART done|skipped [note]|status|next|due PART|save-rules|release [extension-down]|done"; exit 1 ;;
esac
