#!/bin/bash
# Phone alert for Abrar through the free ntfy app (https://ntfy.sh). A scheduled night run can't reach his
# phone any other way (PushNotification needs Remote Control, which unattended sessions can't turn on).
#   scripts/notify.sh "message"        -> normal alert (night summary)
#   scripts/notify.sh "message" high   -> loud alert (something needs him: captcha, sign-in, stuck job...)
# Prints "sent", "already sent tonight" (the same message was sent earlier tonight), or "FAILED <reason>".
# The topic is private and lives OUTSIDE the repo (the repo is public): ~/.jobapply_night/ntfy_topic.
# Alerts pass through ntfy.sh's server: never put passwords, OTPs, phone, email, salary or links in one.
STATE="$HOME/.jobapply_night"; TOPIC_FILE="$STATE/ntfy_topic"
MSG="$1"; [ -n "$MSG" ] || { echo "usage: $0 \"message\" [high]"; exit 1; }
[ -s "$TOPIC_FILE" ] || { echo "FAILED no topic file at $TOPIC_FILE"; exit 1; }
TOPIC=$(tr -d '[:space:]' < "$TOPIC_FILE")
H=$((10#$(date +%H)))
if [ "$H" -ge 20 ]; then KEY=$(date -v+1d +%F); else KEY=$(date +%F); fi
LOG="$STATE/alerts-$KEY.log"
if grep -qxF "$MSG" "$LOG" 2>/dev/null; then echo "already sent tonight"; exit 0; fi
PRIO=default; TAGS=briefcase
[ "$2" = "high" ] && { PRIO=high; TAGS=warning; }
CODE=$(curl -s -m 20 -o /dev/null -w "%{http_code}" -H "Title: Job search" -H "Priority: $PRIO" -H "Tags: $TAGS" \
  --data-binary "$MSG" "https://ntfy.sh/$TOPIC")
if [ "$CODE" = "200" ]; then echo "$MSG" >> "$LOG"; echo sent; else echo "FAILED http $CODE"; exit 1; fi
