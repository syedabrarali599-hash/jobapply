#!/usr/bin/env python3
"""Follow-up engine: for every job that really went out, the next step to reach a person there.
No web, no tokens: reads data/jobs.csv, data/referrals.csv and the meta/submitted files.

  python3 scripts/followups.py            the queue, grouped by next step (morning run works it top down)
  python3 scripts/followups.py --json     same as JSON (build_review.py uses queue())

Steps, in the order a job moves through them (window: day 2 to day 30 after applying):
  find      no named person at the company yet   -> morning run researches (Outreach for every job), max 4 a day
  prepare   a person is found but nothing drafted -> morning run drafts the email / LinkedIn card
  you       a draft waits on Abrar: approve the email, or send the LinkedIn message himself
  waiting   email scheduled/sent or LinkedIn sent; the one follow-up comes 6 days after (existing machinery)
  next      the person never answered (no_reply / follow-up + 7 days) and no one else is open -> next person
            (a LinkedIn connect not accepted in 7 days counts as no answer: switch to email)
Email first (Abrar 2026-12-25): LinkedIn only messages contacts, so requests sit unaccepted and lose context.
For find / prepare / next, look for a public email (recruiter, hiring manager, careers@/hr@ on the company's
own pages) first; a LinkedIn card only when no email exists.
  done      `no-outreach` in the job's notes (company asks not to be contacted), someone replied, interview/rejected/offer, or past day 30
"""
import csv, json, re, sys
from datetime import date
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
OPEN = {"prepared", "approved", "scheduled", "emailed", "sent", "accepted", "nudged"}
WAIT = {"scheduled", "emailed", "sent", "accepted", "nudged"}
SENT = {"applied", "interview", "rejected", "offer"}
FIND_PER_DAY = 4
CONNECT_DAYS = 7   # LinkedIn request not accepted after this many days -> email instead


def co(s):
    return re.sub(r"\W+", "", re.sub(r"\(.*?\)", "", s).lower())


def ymd(s):
    m = re.search(r"\d{4}-\d{2}-\d{2}", str(s or ""))
    return date.fromisoformat(m.group()) if m else None


def meta(path):
    try:
        return yaml.safe_load(path.read_text()) or {}
    except Exception:
        return {}


def applied_on(j):
    d = ROOT / "applications" / j["id"]
    for f, k in (("submitted.yaml", "submitted"), ("meta.yaml", "sent")):
        v = ymd(meta(d / f).get(k)) if (d / f).exists() else None
        if v:
            return v
    dates = [ymd(x) for x in re.findall(r"\d{4}-\d{2}-\d{2}[^;]{0,40}appl", j["notes"], re.I)]
    return max([x for x in dates if x] or [ymd(j["found_on"]) or date.today()])


def queue(today=None):
    today = today or date.today()
    jobs = [r for r in csv.DictReader(open(ROOT / "data/jobs.csv")) if r["status"] in SENT]
    people = [r for r in csv.DictReader(open(ROOT / "data/referrals.csv")) if r["name"]]
    out = []
    for j in jobs:
        a = applied_on(j)
        days = (today - a).days
        mine = [p for p in people if p["job_id"] == j["id"] or co(p["company"]) == co(j["company"])]
        jm = meta(ROOT / "applications" / j["id"] / "meta.yaml")
        replied = jm.get("reply") or any(p["status"] in ("replied", "referred") for p in mine)
        stale = [p for p in mine if p["channel"] == "linkedin" and p["status"] == "sent"
                 and (today - (ymd(p["last_update"]) or today)).days >= CONNECT_DAYS]
        open_ = [p for p in mine if p["status"] in OPEN and p not in stale]
        who = ", ".join(f'{p["name"]} ({p["channel"] or "?"}, {p["status"]})' for p in (open_ or mine)[:3])
        if "no-outreach" in j["notes"]:
            step, why = "done", "company asks not to contact employees"
        elif j["status"] != "applied" or replied:
            step, why = "done", "replied" if replied else j["status"]
        elif days > 30:
            step, why = "done", "past day 30"
        elif days < 2:
            step, why = "done", "applied under 2 days ago"
        elif any(p["status"] in ("prepared", "approved") for p in open_):
            p = next(p for p in open_ if p["status"] in ("prepared", "approved"))
            step = "you"
            why = ("send the LinkedIn connect, then tap Sent connect" if p["channel"] == "linkedin" else
                   "approve this email" if p["status"] == "prepared" else "approved; the night run schedules it")
            if p["status"] == "approved":
                step = "waiting"
        elif any(p["status"] == "sent" and p["channel"] == "linkedin" for p in open_):
            p = next(p for p in open_ if p["status"] == "sent" and p["channel"] == "linkedin")
            d = (today - (ymd(p["last_update"]) or today)).days
            step, why = "waiting", f"LinkedIn connect sent {d} day{'s' * (d != 1)} ago; email instead if not accepted by day {CONNECT_DAYS}"
        elif any(p["status"] in WAIT for p in open_):
            step, why = "waiting", "sent or scheduled; one follow-up after 6 days"
        elif any(p["status"] == "found" for p in mine):
            step, why = "prepare", "person found, nothing drafted yet; email if they have a public address"
        elif stale:
            step, why = "next", f"LinkedIn connect not accepted in {CONNECT_DAYS} days; find a public email instead"
        elif mine:
            step, why = "next", "no one answered; find the next person (email first)"
        else:
            step, why = "find", "no person yet; look for a public email first, LinkedIn only if none"
        out.append(dict(id=j["id"], company=j["company"], title=j["title"], applied=a.isoformat(), days=days,
                        step=step, why=why, who=who))
    # find: newest applications first (a fresh application is when a nudge helps most); cap per day
    order = {"you": 0, "prepare": 1, "find": 2, "next": 3, "waiting": 4, "done": 5}
    out.sort(key=lambda x: (order[x["step"]], x["days"]))
    n = 0
    for x in out:
        if x["step"] in ("find", "next"):
            n += 1
            x["today"] = n <= FIND_PER_DAY
    return out


if __name__ == "__main__":
    q = queue()
    if "--json" in sys.argv:
        print(json.dumps(q, indent=1))
        sys.exit()
    last = None
    for x in q:
        if x["step"] == "done":
            continue
        if x["step"] != last:
            last = x["step"]
            print(f"\n## {last}")
        flag = "  <- today" if x.get("today") else ""
        print(f'{x["id"]} | day {x["days"]} | {x["why"]}{" | " + x["who"] if x["who"] else ""}{flag}')
    c = {}
    for x in q:
        c[x["step"]] = c.get(x["step"], 0) + 1
    print("\n" + ", ".join(f"{k}: {v}" for k, v in c.items()))
