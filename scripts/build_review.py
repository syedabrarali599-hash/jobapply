#!/usr/bin/env python3
"""Build the job search dashboard (out/review/index.html) from applications/*/, referrals/ and data/*.csv.

The page: counts, "Needs you" (cards waiting for a decision, opened in a side panel), "Coming up" (approved
jobs, scheduled emails, follow-ups), "What happened" (run commits, kept in data/run_log.json), stats, All jobs.

  python3 scripts/build_review.py [data/review_assets.json]

Shows only jobs with status `prepared` in data/jobs.csv (plus `found` ones under "Also found").
Each applications/<id>/meta.yaml needs a short `why` line (under ~80 characters).
assets json maps "<job id>/resume.pdf" and "<job id>/cover_letter.pdf" to /_blob/ urls.
Decisions are stored in the artifact's db collection "decisions", one doc per job id:
  {decision: "approved" | "skipped" | "prepare", note: str, at: ISO time}
  "approved" on a job that is not prepared (found / shortlisted / unverified / skipped, from the Applications
  page's "Jobs found" panel or its side panel) = Abrar approved it as is: the next run prepares it and submits it
  without a second review.
Email jobs (meta.yaml platform: email, from LinkedIn hiring posts) show as Email cards built from
applications/<id>/email.md (To:/Subject:/Post: lines, then the text under "## Body"). An applied email
job with a followup.md and no followup_sent/reply in meta.yaml shows a follow-up card, doc id "<id>--followup".
Referrals (data/referrals.csv + referrals/<id>/meta.yaml) show in a Referrals section:
  channel email    -> a "Referral email" card ("Studio email" for ref-studio-*, "Agency email" for ref-agency-*) from referrals/<id>/email.md (status prepared; follow-up as above)
  channel linkedin -> profile link, the messages in referrals/<id>/linkedin.md ("## Connection note",
                      "## No note", "## After accept", "## Referral blurb", "## Nudge") with Copy buttons, and
                      Sent connect / Accepted / Replied / Skip (+ Nudge sent) buttons; a request not accepted in
                      7 days is flagged "switch to email". Outreach has a "LinkedIn requests" tab listing them all. Shown while status is prepared,
                      sent, accepted or nudged. Their decision doc keeps <decision>_at times, e.g. accepted_at.
  A company's referral cards sit together under a header; with 2+ undecided emails it offers "Approve all".
  referrals/<id>/meta.yaml `label:` (e.g. "Recruiter email") overrides the card label.
"""
import csv, json, re, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out/review/index.html"

assets = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else {}
rows = list(csv.DictReader(open(ROOT / "data/jobs.csv")))
status = {r["id"]: r["status"] for r in rows}

def read_email(path):
    """email.md -> {to, subject, post, body}; header lines before '## Body', the text after it."""
    text = path.read_text()
    head, _, body = text.partition("## Body")
    e = {"body": body.strip()}
    for line in head.splitlines():
        k, sep, v = line.partition(":")
        if sep and k.strip().lower() in ("to", "subject", "post"):
            e[k.strip().lower()] = v.strip()
    return e

def short(v, n=26):
    """First part of a meta value, for a chip: 'Remote (LinkedIn filter; ...)' -> 'Remote'."""
    v = str(v or "").split(" (")[0].split(";")[0].strip()
    return "" if v.lower() in ("", "unknown", "not listed", "not stated", "none", "n/a") else (v if len(v) <= n else v[:n - 1] + "…")

def co_slug(company):
    return company.split(" (")[0].split()[0]

def load_answers(d):
    f = d / "answers.yaml"
    return (yaml.safe_load(f.read_text()) or {}) if f.exists() else {}

jobs = []
for d in sorted((ROOT / "applications").glob("*/meta.yaml")):
    m = yaml.safe_load(d.read_text())
    st = status.get(m["id"], "prepared")
    if m.get("platform") == "email" and st == "applied" and (d.parent / "followup.md").exists() \
            and not m.get("followup_sent") and not m.get("followup_scheduled") and not m.get("reply") and not m.get("last_sent"):
        e = read_email(d.parent / "followup.md")
        e.setdefault("to", m.get("to", "")); e.setdefault("post", m.get("url", ""))
        jobs.append(dict(id=m["id"] + "--followup", company=m["company"], title=m["title"], score=m.get("score", ""),
                         url=m.get("url", ""), why=f"Follow-up: no reply since {m.get('sent', 'the first email')}",
                         kind="email", followup=True, email=e, fit=[], gaps=[], answers=[], resume="", cover=""))
        continue
    if st != "prepared":
        continue
    ans = load_answers(d.parent)
    m["answers"] = [[k.replace("_", " "), str(v)] for k, v in ans.items()
                    if k not in ("email", "resume_file", "cover_letter_file", "platform", "apply_url")]
    m["resume"] = assets.get(f"{m['id']}/resume.pdf", "")
    m["cover"] = assets.get(f"{m['id']}/cover_letter.pdf", "")
    m["co"] = co_slug(m["company"])
    m["auto"] = (d.parent / "submit_plan.json").exists()
    m["chips"] = [c for c in (short(m.get("location")), short(m.get("mode")), short(m.get("experience"))) if c]
    m.setdefault("why", m["fit"][0] if m.get("fit") else "")
    m.setdefault("fit", []); m.setdefault("gaps", [])
    if m.get("platform") == "email":
        m["kind"] = "email"
        e = read_email(d.parent / "email.md") if (d.parent / "email.md").exists() else {"body": ""}
        e.setdefault("to", m.get("to", "")); e.setdefault("subject", m.get("subject", "")); e.setdefault("post", m.get("url", ""))
        m["email"] = e
    jobs.append(m)
jobs.sort(key=lambda j: -(float(j["score"]) if str(j["score"]).replace(".", "", 1).isdigit() else 0))

others = [dict(id=r["id"], company=r["company"], title=r["title"], score=r["score"], url=r["url"], why=r["notes"])
          for r in rows if r["status"] == "found"]
def steps(m, ans):
    keep = ["current_ctc", "expected_ctc", "notice_period", "willing_to_relocate", "authorized_to_work_in_india",
            "requires_sponsorship", "gender", "total_experience", "current_employer", "current_title",
            "current_location", "portfolio", "linkedin", "ai_tools_used"]
    lines = [f"- {k.replace('_', ' ')}: {ans[k]}" for k in keep if k in ans]
    co = m["company"].split(" (")[0].split()[0]
    return (f"Fill in my job application for {m['company']} - {m['title']}: {m['url']}\n"
            f"I'm already logged in. Click Apply and fill every field using my details below and my profile.\n"
            f"Name: Syed Abrar Ali. Phone: {ans.get('phone', '')}. Email: the one already on my account.\n"
            + "\n".join(lines) +
            f"\nAttach my resume Syed_Abrar_Ali_Resume_{co}.pdf and cover letter Syed_Abrar_Ali_Cover_Letter_{co}.pdf "
            "from my Downloads folder (if you can't attach files, stop and tell me so I attach them).\n"
            "For any question not covered here, ask me. Do NOT click the final Submit: stop and show me the filled form first.")

approved = []
for r in rows:
    if r["status"] != "approved":
        continue
    d = ROOT / "applications" / r["id"]
    if (d / "meta.yaml").exists():
        m = yaml.safe_load((d / "meta.yaml").read_text()); a = load_answers(d)
        co = m["company"].split(" (")[0].split()[0]
        if m.get("platform") == "email":
            approved.append(dict(id=r["id"], name=f'{m["company"]} · {m["title"]}', url=m["url"], co=co, email=True,
                                 to=m.get("to", ""), resume="", cover="", steps="", auto=False, asks=[]))
            continue
        plan = d / "submit_plan.json"
        auto = plan.exists()
        asks = [f.get("q", f["sel"]) for f in json.loads(plan.read_text())["fields"] if "ASK" in str(f.get("fill", ""))] if auto else []
        approved.append(dict(id=r["id"], name=f'{m["company"]} · {m["title"]}', url=m["url"], co=co,
                             resume=assets.get(f"{r['id']}/resume.pdf", ""), cover=assets.get(f"{r['id']}/cover_letter.pdf", ""),
                             steps=steps(m, a), auto=auto, asks=asks))
    else:
        approved.append(dict(id=r["id"], name=f'{r["company"]} · {r["title"]}', url=r["url"], co="", resume="", cover="", steps=""))
def read_sections(path):
    """'## Title' sections of a markdown file -> {title lowercased: text}."""
    out, key = {}, None
    for line in path.read_text().splitlines():
        if line.startswith("## "):
            key = line[3:].strip().lower(); out[key] = []
        elif key:
            out[key].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}

LI_KEYS = {"connection note": "note", "no note": "nonote", "after accept": "followup",
           "referral blurb": "blurb", "nudge": "nudge"}
refs = []
ref_csv = ROOT / "data/referrals.csv"
job_by_id = {r["id"]: r for r in rows}
for r in (csv.DictReader(open(ref_csv)) if ref_csv.exists() else []):
    d = ROOT / "referrals" / r["id"]
    if not (d / "meta.yaml").exists():
        continue
    m = yaml.safe_load((d / "meta.yaml").read_text()) or {}
    job = job_by_id.get(r["job_id"], {})
    base = dict(id=r["id"], company=r["company"], person=r["name"], title=r["title"], profile=r["linkedin_url"],
                job=job.get("title", ""), job_url=job.get("url", ""), job_id=r["job_id"], why=m.get("why", ""), channel=r["channel"],
                status=r["status"], since=r["last_update"])
    if r["channel"] == "email":
        follow = (r["status"] == "emailed" and (d / "followup.md").exists()
                  and not m.get("followup_sent") and not m.get("followup_scheduled") and not m.get("reply") and not m.get("last_sent"))
        if r["status"] != "prepared" and not follow:
            continue
        e = read_email(d / ("followup.md" if follow else "email.md"))
        e.setdefault("to", r["email"]); e.setdefault("post", r["linkedin_url"])
        refs.append(dict(base, id=r["id"] + ("--followup" if follow else ""), kind="email", followup=follow,
                         label=(m.get("label") or ("Studio" if r["id"].startswith("ref-studio-") else "Agency" if r["id"].startswith("ref-agency-")
                                else "Referral") + " email").replace(" email", " follow-up") if follow else
                               (m.get("label") or ("Studio" if r["id"].startswith("ref-studio-") else "Agency" if r["id"].startswith("ref-agency-")
                                else "Referral") + " email"), email=e,
                         ptitle=r["title"], co=co_slug(r["company"]), score="@", linklabel="Their LinkedIn",
                         resume="" if follow else assets.get(f'{r["id"]}/resume.pdf', "")))
    elif r["channel"] == "linkedin" and r["status"] in ("prepared", "sent", "accepted", "nudged"):
        sec = read_sections(d / "linkedin.md") if (d / "linkedin.md").exists() else {}
        refs.append(dict(base, msgs={v: sec.get(k, "") for k, v in LI_KEYS.items()}))

refs.sort(key=lambda x: (x["company"].lower(), x["job"]))
date = max((r["found_on"] for r in rows), default="")

# ---- Dashboard data: every job, every outreach row, what is scheduled, what the runs did ----
import re, os, subprocess
from datetime import datetime, timezone, timedelta
IST = timezone(timedelta(hours=5, minutes=30))

from jobtext import skip_reason, src_name, title_kind

def load_entered(i):
    """applications/<id>/submitted.yaml: what was typed on the submitted form (shown as "What I entered")."""
    f = ROOT / "applications" / i / "submitted.yaml"
    if not f.exists():  # night run filled it in Chrome and left Submit to Abrar
        f = ROOT / "applications" / i / "filled.yaml"
        if not f.exists():
            return None
    e = yaml.safe_load(f.read_text()) or {}
    return dict(when=str(e.get("submitted") or f'filled {e.get("filled", "")}, waiting for your Submit'), how=str(e.get("how", "")), exact=bool(e.get("exact", True)),
                note=str(e.get("note", "")), confirm=str(e.get("confirmation", "")),
                answers=[[str(a.get("q", "")), str(a.get("a", ""))] for a in e.get("answers") or []])

all_jobs = [dict(id=r["id"], company=r["company"], title=r["title"], score=r["score"], status=r["status"],
                 source=src_name(r["source"]), src=r["source"], url=r["url"], found=r["found_on"],
                 loc=short(r["location"]), exp=short(r["experience"]), pay=short(r["salary"]), notes=r["notes"],
                 resume=assets.get(f'{r["id"]}/resume.pdf', ""), cover=assets.get(f'{r["id"]}/cover_letter.pdf', ""),
                 entered=load_entered(r["id"]),
                 skip=skip_reason(r["notes"], r["score"]) if r["status"] == "skipped" else "")
            for r in rows]

def ref_kind(i):
    return "studio" if i.startswith("ref-studio-") else "agency" if i.startswith("ref-agency-") else "referral"
people = [dict(id=r["id"], company=r["company"], name=r["name"], title=r["title"], status=r["status"],
               channel=r["channel"], kind=ref_kind(r["id"]), job=r["job_id"])
          for r in (csv.DictReader(open(ref_csv)) if ref_csv.exists() else [])]

# Scheduled sends, follow-ups and replies, from applications/*/meta.yaml and referrals/*/meta.yaml
events, replies, sent = [], 0, 0
for folder in ("applications", "referrals"):
    for f in sorted((ROOT / folder).glob("*/meta.yaml")):
        m = yaml.safe_load(f.read_text()) or {}
        who = m.get("name") or m.get("company", "")
        label = f'{who} · {m.get("company", "")}' if m.get("name") else f'{m.get("company", "")} · {m.get("title", "")}'
        jt = job_by_id.get(m.get("job_id", ""), {}).get("title", "")
        if m.get("name") and jt:
            label += f" · for {jt}"
        if m.get("reply"):
            replies += 1
            events.append(dict(date=str(m.get("reply_on") or m.get("sent") or ""), kind="reply", text=label, id=m.get("id", f.parent.name)))
        if m.get("sent"):
            sent += 1
            events.append(dict(date=str(m["sent"]), kind="send", text=label, id=m.get("id", f.parent.name)))
        elif m.get("scheduled_for"):
            events.append(dict(date=str(m["scheduled_for"])[:10], kind="sched", text=label, id=m.get("id", f.parent.name)))
        if m.get("followup_due") and not m.get("reply") and not m.get("last_sent") and not m.get("followup_sent") and not m.get("followup_scheduled"):
            events.append(dict(date=str(m["followup_due"]), kind="follow", text=label, id=m.get("id", f.parent.name)))
events.sort(key=lambda e: e["date"])

# Run history: every "Daily/Morning/Night run YYYY-MM-DD" commit, kept in data/run_log.json so it
# survives shallow clones in the cloud. No tokens: the commits the runs already make are the log.
LOG = ROOT / "data/run_log.json"
log = {e["h"]: e for e in (json.loads(LOG.read_text()) if LOG.exists() else [])}
try:
    out = subprocess.run(["git", "-C", str(ROOT), "log", "-300", "--format=%h%x1f%ad%x1f%s%x1f%b%x1e", "--date=format-local:%Y-%m-%d %H:%M"],
                         capture_output=True, text=True, env={**os.environ, "TZ": "Asia/Kolkata"}).stdout
except Exception:
    out = ""
for rec in out.split("\x1e"):
    h, t, s, body = (rec.strip("\n").split("\x1f", 3) + ["", "", "", ""])[:4]
    # the run's full commit message (minus attribution lines) is what the "What happened" panel shows
    body = "\n".join(l for l in body.strip().splitlines() if not re.match(r"(Co-Authored-By|Claude-Session):", l)).strip()
    if h in log and body and not log[h].get("body"):
        log[h]["body"] = body
    mm = re.match(r"(Daily|Morning|Night) run (\d{4}-\d{2}-\d{2})\s*(\(?[Pp]art [\w ]+?\)?)?\s*(?:\(([^)]*)\))?:\s*(.*)", s)
    if mm and h not in log:
        part = (mm.group(3) or "").strip("() ").replace("part", "Part")
        log[h] = dict(h=h, t=t, kind="night" if mm.group(1) == "Night" else "morning", run=mm.group(2),
                      part=part, text=((mm.group(4) + ": ") if mm.group(4) else "") + mm.group(5), body=body)
runs = sorted(log.values(), key=lambda e: e["t"], reverse=True)[:120]
LOG.write_text(json.dumps(runs, indent=1, ensure_ascii=False) + "\n")

# ---- What's working: for every job that really went out, did we hear back? Split by source,
# role title, company size, match score, and whether we also wrote to a person there.
SENT_ST = {"applied", "interview", "rejected", "offer"}
replied_ids = {e["id"] for e in events if e["kind"] == "reply"}
reached = {r["company"].strip().lower() for r in people if r["status"] in ("emailed", "sent", "replied")}
def size_kind(i):
    f = ROOT / "applications" / i / "answers.yaml"
    m = re.search(r"expected_ctc:\s*['\"]?([\d.]+)", f.read_text()) if f.exists() else None
    if not m:
        return "Unknown size"
    v = float(m.group(1))
    return "Startup (asked 7)" if v < 7.6 else "Mid-size (asked 8)" if v < 8.4 else "MNC / big (asked 8.5+)"
def score_kind(s):
    s = int(s) if str(s).isdigit() else 0
    return "85 and up" if s >= 85 else "70 to 84" if s >= 70 else "Under 70"
funnel_groups = [("Where found", lambda r: src_name(r["source"])), ("Role title", lambda r: title_kind(r["title"])),
                 ("Company size", lambda r: size_kind(r["id"])), ("Match score", lambda r: score_kind(r["score"])),
                 ("Also wrote to a person", lambda r: "Yes" if r["company"].strip().lower() in reached else "No, form only")]
sent_rows = [r for r in rows if r["status"] in SENT_ST]
def heard(r):
    return r["status"] in ("interview", "rejected", "offer") or r["id"] in replied_ids
funnel = dict(sent=len(sent_rows), heard=sum(heard(r) for r in sent_rows),
              interviews=sum(r["status"] in ("interview", "offer") for r in sent_rows), groups=[])
for name, key in funnel_groups:
    g = {}
    for r in sent_rows:
        k = key(r)
        a = g.setdefault(k, [k, 0, 0, 0])
        a[1] += 1; a[2] += heard(r); a[3] += r["status"] in ("interview", "offer")
    funnel["groups"].append(dict(name=name, rows=sorted(g.values(), key=lambda x: -x[1])))

import learn as learning  # what the results say, the market, suggestions waiting for Abrar's yes
try:
    learned = learning.build()
except (SystemExit, Exception) as e:  # a mistake in the learning files must never stop the page
    learned = None
    print(f"WARNING: Insights left out, fix this: {e}")
from followups import queue as fu_queue  # follow-up engine: next step to reach a person for every sent job
follow = [x for x in fu_queue() if x["step"] != "done"]

pause = (ROOT / "data/email_pause.txt").read_text().strip() if (ROOT / "data/email_pause.txt").exists() else ""
inbox_new = 0
if (ROOT / "data/inbox.csv").exists():
    inbox_new = sum(1 for r in csv.DictReader(open(ROOT / "data/inbox.csv")) if r.get("status") == "new")

data = json.dumps(dict(jobs=jobs, others=others, approved=approved, refs=refs, total=len(rows), date=date,
                       all=all_jobs, people=people, events=events, runs=runs, replies=replies, sent=sent, funnel=funnel, follow=follow, learn=learned,
                       pause=pause, inbox=inbox_new, built=datetime.now(IST).strftime("%Y-%m-%d %H:%M")),
                  ensure_ascii=False).replace("<", "\\u003c")

HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Job search dashboard</title>
<meta name="claude:search" content="A multi-page job search dashboard with a dark top navigation bar. Home sums everything up with big numbers on a mint band, a short list of what needs attention and one card per page; Applications, Outreach, All jobs, Insights and Activity each have their own stats and actions. Any item opens a side panel with the full application, email or LinkedIn message and Approve or Skip, like a CRM or applicant-tracking inbox.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">
<style>
/* Pages behind a dark top bar. Mint band for the headline numbers, orange only for what waits on Abrar,
   green for done. One job per page; every item opens the same side panel. */
:root{color-scheme:light dark;--bg:light-dark(#f5f6f7,#0e0f11);--card:light-dark(#fff,#17191c);--soft:light-dark(#f0f1f3,#22252a);--ink:light-dark(#0e0f11,#eceef0);--mute:light-dark(#5f656e,#9aa0a8);--faint:light-dark(#a0a5ad,#5d636b);--line:light-dark(#e3e5e8,#2a2d32);--acc:#ff4f00;--accs:light-dark(#fff1e8,#3a2414);--acci:light-dark(#b83800,#ff8a50);--ok:light-dark(#0b7a3b,#4cc38a);--oks:light-dark(#e7f5ec,#14261c);--warn:light-dark(#8a5300,#f0b44c);--warns:light-dark(#fff4dc,#2e2410);--blue:light-dark(#2257d6,#7aa2ff);--red:light-dark(#b42318,#f97066);--mint:#b8f5d0;--band:light-dark(#b8f5d0,#11291f);--bandi:light-dark(#08231a,#c6f7da);--nav:#0e0f11;--hd:'Space Grotesk',Inter,system-ui,sans-serif}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 Inter,system-ui,sans-serif;overflow-x:clip}
.wrap{max-width:1280px;margin:0 auto;padding:24px max(3vw,16px) 72px}
svg.i{width:16px;height:16px;flex:none;fill:none;stroke:currentColor;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.note{background:var(--card);border:1px solid var(--acc);border-radius:10px;padding:10px 14px;margin:0 0 14px;font-size:14px}
.alert{display:flex;align-items:center;gap:8px;background:var(--warns);color:var(--warn);border-radius:10px;padding:10px 14px;margin:0 0 14px;font-size:14px;font-weight:500}
/* tooltips */
[data-tip]{position:relative}
[data-tip]:hover::after,[data-tip]:focus-visible::after{content:attr(data-tip);position:absolute;bottom:calc(100% + 8px);left:50%;transform:translateX(-50%);background:var(--ink);color:var(--card);font:500 13px/1.35 Geist,system-ui,sans-serif;letter-spacing:0;text-transform:none;white-space:normal;width:max-content;max-width:240px;text-align:left;padding:6px 9px;border-radius:7px;z-index:60;pointer-events:none;box-shadow:0 4px 14px rgba(0,0,0,.18)}
[data-tip].tl:hover::after,[data-tip].tl:focus-visible::after{left:0;transform:none}
[data-tip].tr:hover::after,[data-tip].tr:focus-visible::after{left:auto;right:0;transform:none}
[data-tip].tb:hover::after,[data-tip].tb:focus-visible::after{bottom:auto;top:calc(100% + 8px)}
.ic{display:inline-grid;place-items:center;width:30px;height:30px;border-radius:8px;color:var(--mute);background:transparent;border:0;cursor:default;flex:none;transition:background .15s,color .15s}
.ic:hover{background:var(--soft);color:var(--ink)}
button.ic{cursor:pointer}
/* KPI strip */
.kpis{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px;margin-bottom:14px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;display:flex;flex-direction:column;gap:6px;transition:border-color .15s,box-shadow .15s;font:inherit;color:inherit;text-align:left;cursor:pointer;width:100%}
.kpi .kinfo{margin-left:auto;width:22px;height:22px;border-radius:6px;color:var(--faint)}
.kpi .kinfo svg{width:14px;height:14px}
.kpi:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
.kpi:hover{border-color:var(--faint);box-shadow:0 2px 10px rgba(0,0,0,.05)}
.kpi .l{display:flex;align-items:center;gap:7px;color:var(--mute);font-size:13px;font-weight:500;width:100%}
.kpi .n{font-size:28px;font-weight:650;line-height:1;letter-spacing:-.01em}
.kpi.hot .n{color:var(--acc)}
.kpi .s{color:var(--faint);font-size:13px;line-height:1.2;min-height:16px}
/* panels */
.grid{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:14px;margin-bottom:14px}
.panel{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:6px 0 8px;display:flex;flex-direction:column}
.ph{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:10px 16px 8px}
h2{font-size:15px;font-weight:600;margin:0;display:flex;align-items:center;gap:8px}
h2 .c{color:var(--mute);font-weight:500}
.list{display:flex;flex-direction:column}
.row{display:flex;align-items:center;gap:10px;padding:9px 16px;border:0;border-top:1px solid var(--line);background:none;color:inherit;font:inherit;text-align:left;width:100%;cursor:pointer;transition:background .12s}
.row:first-child{border-top:0}
.row:hover{background:var(--soft)}
.row .tx{flex:1;display:flex;flex-direction:column;line-height:1.3}
.row .a{font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row .b2{color:var(--mute);font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row .d{color:var(--mute);font-size:13px;white-space:nowrap}
.row.done{opacity:.5}
.row .chev{color:var(--faint)}
.prow{display:flex;align-items:center;border-top:1px solid var(--line)}.prow .row{border-top:0;flex:1;min-width:0}.prow .b2{white-space:normal}.prow>.b{flex:none;margin-right:12px;min-height:36px;padding:0 14px;font-size:14px}
button.scard{font:inherit;color:inherit;text-align:left;width:100%;cursor:pointer}
.row:hover .chev{color:var(--ink)}
.sub{display:flex;align-items:center;gap:8px;padding:14px 16px 6px;color:var(--mute);font-size:13px;font-weight:600;border-top:1px solid var(--line)}
.sub:first-child{border-top:0;padding-top:4px}
.sub b{font-weight:600;color:var(--acc)}
.sub + .row{border-top:0}
.none{padding:2px 16px 12px;color:var(--faint);font-size:14px}
.dl{margin:-8px -20px 0}
.ctx{display:flex;align-items:center;gap:8px;flex-wrap:wrap;background:var(--soft);border-radius:10px;padding:10px 12px;margin:0 0 16px;font-size:14px;color:var(--mute)}
.ctx a,.ctx b{color:var(--ink);font-weight:600}
.ic[hidden]{display:none}
.fbtn{grid-column:1/-1;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px;align-items:center;background:none;border:0;font:inherit;color:inherit;padding:2px 0;cursor:pointer;text-align:left;border-radius:6px}
.bars .fbtn{grid-template-columns:96px minmax(0,1fr) 28px;gap:8px}
.fbtn:hover span{color:var(--ink)}
.fbtn:hover{background:var(--soft)}
.empty{padding:18px 16px;color:var(--mute);font-size:14px;display:flex;align-items:center;gap:8px}
.pill{flex:none;font-size:13px;font-weight:600;line-height:1;padding:5px 7px;border-radius:6px;background:var(--soft);color:var(--ink);min-width:34px;text-align:center}
.pill.hi{background:var(--acc);color:#fff}.pill.mid{background:var(--accs);color:var(--acci)}
.dot{width:8px;height:8px;border-radius:50%;flex:none;background:var(--faint)}
.t-acc{color:var(--acc)}.t-ok{color:var(--ok)}.t-warn{color:var(--warn)}.t-blue{color:var(--blue)}
.more{margin:6px 16px 0;align-self:flex-start;font:inherit;font-size:14px;color:var(--mute);background:none;border:0;padding:6px 0;cursor:pointer}
.more:hover{color:var(--ink)}
/* runs timeline */
.day{padding:12px 16px 2px;color:var(--mute);font-size:13px;font-weight:600}
.run{display:grid;grid-template-columns:30px 62px minmax(0,1fr);gap:4px;align-items:start;padding:4px 16px}
.run .tm{color:var(--faint);font-size:13px;padding-top:6px;white-space:nowrap}
.run .rt{font-size:14px;padding-top:5px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.run .rt b{font-weight:600}
.run[data-open]{cursor:pointer;border-radius:8px;margin:0 8px;padding:4px 8px}
.run[data-open]:hover{background:var(--soft)}
.run[data-open]:focus-visible{outline:3px solid var(--acc);outline-offset:-3px}
.rbody{white-space:pre-wrap;font-size:14px;margin:8px 0 0;color:var(--ink)}
.rgrp{margin:16px 0 6px;font-size:13px;font-weight:600;color:var(--mute)}
/* stats */
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin-bottom:14px}
.st{padding:14px 16px}
.st h2{margin-bottom:12px}
.stack{display:flex;height:12px;border-radius:6px;overflow:hidden;background:var(--soft);margin-bottom:12px}
.stack i{display:block;height:100%}
.leg{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 10px;font-size:14px}
.leg span{display:flex;align-items:center;gap:8px;color:var(--mute)}
.leg b{font-weight:600;text-align:right}
.bars{display:flex;flex-direction:column;gap:8px;font-size:14px}
.bar{display:grid;grid-template-columns:96px minmax(0,1fr) 28px;align-items:center;gap:8px}
.bar span{color:var(--mute);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bar .tr{height:8px;border-radius:4px;background:var(--soft);overflow:hidden}
.bar .tr i{display:block;height:100%;border-radius:4px;background:var(--ink)}
.bar b{text-align:right;font-weight:600}
.cols{display:flex;align-items:flex-end;gap:6px;height:118px;padding-top:6px}
.col{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:4px;height:100%}
.col i{display:block;width:100%;max-width:26px;border-radius:4px 4px 0 0;background:var(--ink);min-height:2px;transition:opacity .15s}
.col:hover i{opacity:.7}
.col b{font-size:13px;font-weight:600}
.col span{font-size:13px;color:var(--faint)}
/* table */
.tools{display:flex;gap:8px;flex-wrap:wrap;align-items:center;padding:4px 16px 10px}
.search{flex:1 1 220px;display:flex;align-items:center;gap:8px;border:1px solid var(--line);border-radius:9px;padding:0 10px;min-height:40px;color:var(--mute)}
.search input{flex:1;border:0;outline:0;background:none;font:inherit;font-size:16px;color:var(--ink);min-height:38px}
.search:focus-within{border-color:var(--ink)}
select{font:inherit;font-size:15px;min-height:40px;border:1px solid var(--line);border-radius:9px;background:var(--card);color:var(--ink);padding:0 10px;cursor:pointer}
.tw{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:14px}
th{text-align:left;font-weight:500;color:var(--mute);font-size:13px;padding:8px 10px;border-bottom:1px solid var(--line);white-space:nowrap}
th button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer;display:inline-flex;align-items:center;gap:4px}
th button:hover{color:var(--ink)}
td{padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:middle}
th:first-child,td:first-child{padding-left:16px}th:last-child,td:last-child{padding-right:16px}
tbody tr{cursor:pointer;transition:background .12s}tbody tr:hover{background:var(--soft)}
td.co2{font-weight:600}
td.ro{color:var(--mute);max-width:340px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
td.n{white-space:nowrap;color:var(--mute)}
.stat{display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
.tfoot{padding:10px 16px 4px;color:var(--faint);font-size:13px}
/* drawer */
.scrim{position:fixed;inset:0;background:rgba(10,11,12,.28);z-index:30}
.scrim[hidden],.drawer[hidden]{display:none}
.drawer{position:fixed;top:0;right:0;bottom:0;width:min(580px,100%);background:var(--card);z-index:31;display:flex;flex-direction:column;box-shadow:-8px 0 30px rgba(0,0,0,.14)}
.dh{display:flex;align-items:center;gap:8px;padding:10px 10px 10px 20px;border-bottom:1px solid var(--line)}
.dh .t{flex:1;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.db{flex:1;overflow:auto;padding:18px 20px 40px}
@media(prefers-reduced-motion:no-preference){.drawer:not([hidden]){animation:slide .18s ease-out}@keyframes slide{from{transform:translateX(24px);opacity:.6}}}
/* cards inside the drawer (from the review page) */
.card{padding:0 0 18px;margin-bottom:18px;border-bottom:1px solid var(--line)}
.card:last-child{border-bottom:0;margin-bottom:0}
.card.skipped{opacity:.55}
.top{display:flex;gap:12px;align-items:flex-start;justify-content:space-between}
.co{font-weight:650;font-size:20px;line-height:1.25}
.role{font-size:15px;color:var(--mute);line-height:1.35;margin-top:2px}
.score{flex:none;min-width:46px;text-align:center;font-weight:700;font-size:16px;line-height:1;padding:8px 8px 7px;border-radius:9px;background:var(--accs);color:var(--acci)}
.score.hi{background:var(--acc);color:#fff}
.score.icon{background:var(--soft);color:var(--ink);font-size:15px}
.why{color:var(--mute);font-size:14px;margin:8px 0 0}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}
.chip{font-size:13px;line-height:1;padding:6px 8px;border-radius:6px;background:var(--soft);color:var(--ink);white-space:nowrap}
.chip.auto{background:var(--oks);color:var(--ok);font-weight:600}
.chip.br{background:var(--warns);color:var(--warn);font-weight:600}
.chip.em{background:var(--accs);color:var(--acci);font-weight:600}
.files{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.fb,.fl{display:inline-flex;align-items:center;gap:6px;font:inherit;font-size:14px;font-weight:500;min-height:38px;padding:0 12px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink);text-decoration:none;cursor:pointer;transition:background .12s,border-color .12s}
.fb:hover,.fl:hover{background:var(--soft);border-color:var(--faint)}
.fb svg,.fl svg{width:16px;height:16px;flex:none}
.fl.ghost{border-color:transparent;padding:0 6px;color:var(--mute)}
.acts{display:flex;gap:8px;margin-top:16px;flex-wrap:wrap;align-items:center}
button.b{font:inherit;font-size:15px;font-weight:500;min-height:42px;min-width:44px;padding:0 18px;border-radius:9px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;transition:background .12s,opacity .12s}
button.b:hover{background:var(--soft)}
button.ok{background:var(--ink);color:var(--card);border-color:var(--ink)}
button.ok:hover{background:var(--ink);opacity:.85}
button.on{background:var(--oks);border-color:var(--ok);color:var(--ok)}
.state{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:16px;padding:8px 8px 8px 12px;border-radius:10px;background:var(--oks);color:var(--ok);font-weight:600;font-size:15px}
.state.sk{background:var(--soft);color:var(--mute)}
.state button{min-height:34px;padding:0 12px;font-size:14px}
button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible,.row:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
.det{border-top:1px dashed var(--line);margin-top:14px;padding-top:6px;font-size:14px}
.det h3{font-size:13px;margin:12px 0 4px;color:var(--mute);font-weight:600}.det ul{margin:0;padding-left:18px}.det li{margin:0 0 4px}
.det table{font-size:14px}.det td{padding:5px 0;cursor:auto}.det td:first-child{color:var(--mute);width:38%;padding-right:8px;padding-left:0}
.entered{margin-top:12px}.entered h3{font-size:15px;margin:0}.entered .meta{color:var(--mute);font-size:13px;margin:2px 0 8px}
.entered table{font-size:14px;width:100%;border-collapse:collapse}.entered td{padding:7px 0;vertical-align:top;border-top:1px solid var(--line);cursor:auto;white-space:pre-wrap;overflow-wrap:anywhere}
.entered td:first-child{color:var(--mute);width:40%;padding-right:12px}.entered tr:hover{background:none}.entered .conf{font-size:14px;margin:10px 0 0}
.det tr:hover{background:none}.det tr.ask td{background:var(--accs)}
input.in{width:100%;font:inherit;font-size:16px;min-height:44px;padding:0 12px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink);margin-top:12px}
.mail{margin-top:14px;border:1px solid var(--line);border-radius:10px;overflow:hidden}
.mail .h{display:grid;grid-template-columns:72px minmax(0,1fr);gap:2px 8px;padding:10px 12px;font-size:14px;background:var(--soft)}
.mail .h span:nth-child(odd){color:var(--mute)}.mail .h span{overflow-wrap:anywhere}
.body{white-space:pre-wrap;padding:12px;font-size:15px;line-height:1.55}
.msg{margin-top:12px;border:1px solid var(--line);border-radius:10px;overflow:hidden}
.msg .h{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:6px 6px 6px 12px;background:var(--soft);font-size:13px;color:var(--mute)}
.msg .h b{color:var(--ink);font-weight:600}
.msg .h button{min-height:34px;padding:0 12px;font-size:14px}
.steps{color:var(--mute);font-size:14px;margin:10px 0 0}
.grp{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:0 0 16px;color:var(--mute);font-size:14px}
.grp .b{margin-left:auto}
.kv{display:grid;grid-template-columns:110px minmax(0,1fr);gap:6px 10px;font-size:14px;margin-top:14px}
.kv span:nth-child(odd){color:var(--mute)}
/* PDF viewer */
.viewer{position:fixed;inset:0;z-index:50;background:rgba(10,11,12,.6);display:flex;align-items:stretch;justify-content:center;padding:max(2vh,8px) max(2vw,8px)}
.viewer[hidden]{display:none}
.sheet{background:var(--card);border-radius:14px;width:min(920px,100%);display:flex;flex-direction:column;overflow:hidden}
.vh{display:flex;align-items:center;gap:8px;padding:8px 8px 8px 16px;border-bottom:1px solid var(--line)}
.vh .t{flex:1;font-weight:600;font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.vh button{min-height:40px;padding:0 14px;font-size:15px}
.pages{flex:1;overflow:auto;background:var(--soft);padding:12px;display:flex;flex-direction:column;align-items:center;gap:12px}
.pages canvas{background:#fff;box-shadow:0 1px 6px rgba(0,0,0,.18);border-radius:2px;max-width:100%}
.pages iframe{width:100%;height:100%;border:0;background:#fff}
.vmsg{color:var(--mute);margin:24px 0}
/* ---------- top navigation ---------- */
[data-tip]:hover::after,[data-tip]:focus-visible::after{font-family:Inter,system-ui,sans-serif}
.nav{position:sticky;top:0;z-index:25;background:var(--nav);color:#fff}
.nav .in{max-width:1280px;margin:0 auto;display:flex;align-items:center;gap:8px 20px;padding:0 max(3vw,16px);min-height:62px}
.brand{flex:none;font:700 18px/1 var(--hd);color:#fff;text-decoration:none;display:inline-flex;align-items:center;gap:9px;white-space:nowrap;letter-spacing:-.01em}
.brand i{width:12px;height:12px;border-radius:4px;background:var(--mint)}
.tabs{display:flex;gap:2px;overflow-x:auto;scrollbar-width:none;flex:1;padding:9px 0}
.tabs::-webkit-scrollbar{display:none}
.tabs a{flex:none;display:inline-flex;align-items:center;gap:8px;color:#b4b9c1;text-decoration:none;font-weight:500;font-size:14px;padding:0 13px;min-height:44px;border-radius:10px;white-space:nowrap;transition:background .15s,color .15s}
.tabs a:hover{color:#fff;background:#ffffff14}
.tabs a[aria-current=page]{color:#0e0f11;background:var(--mint);font-weight:600}
.bdg{font:700 12px/1 Inter,system-ui,sans-serif;background:var(--acc);color:#fff;border-radius:999px;padding:4px 7px}
.bdg.q{background:#ffffff1f;color:#d5d9de}
.tabs a[aria-current=page] .bdg.q{background:#0e0f1114;color:#0e0f11}
.nav .meta{display:flex;gap:4px 14px;color:#9aa0a8;font-size:13px;white-space:nowrap}
.nav .meta span{display:inline-flex;align-items:center;gap:6px}
.nav .meta .bad{color:#f0b44c}
/* ---------- page heads and tiles ---------- */
.page[hidden]{display:none}
.phead{margin:4px 0 18px}
.phead h1{font:700 clamp(28px,3.4vw,40px)/1.05 var(--hd);margin:0;letter-spacing:-.02em}
.phead p{color:var(--mute);margin:8px 0 0;max-width:68ch;font-size:15px}
.kpis{grid-template-columns:repeat(auto-fit,minmax(min(100%,160px),1fr));margin-bottom:16px}
a.kpi{text-decoration:none}
.kpi .n{font-family:var(--hd);font-size:32px;font-weight:700;letter-spacing:-.02em}
.kpi.hot{border-color:var(--acc)}
.panel h2,.needbox h2{font-family:var(--hd);font-size:16px}
/* ---------- home ---------- */
.hero{background:var(--band);color:var(--bandi);border-radius:20px;padding:clamp(20px,3.2vw,36px);display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:clamp(18px,3vw,36px);margin-bottom:16px;align-items:start}
.hero h1{font:700 clamp(34px,4.6vw,54px)/1.02 var(--hd);margin:0;letter-spacing:-.03em}
.hero .lead{margin:12px 0 0;font-size:16px;opacity:.85;max-width:52ch}
.big{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:26px}
.big button{font:inherit;color:inherit;text-align:left;border:0;cursor:pointer;display:flex;flex-direction:column;gap:4px;padding:12px 14px;border-radius:14px;background:light-dark(#ffffff8c,#ffffff0d);transition:background .15s}
.big button:hover{background:light-dark(#fff,#ffffff1a)}
.big button:focus-visible{outline:3px solid var(--bandi);outline-offset:2px}
.big .n{font:700 clamp(30px,3.6vw,44px)/1 var(--hd);letter-spacing:-.02em}
.big .l{font-size:13px;font-weight:600;opacity:.85}
.big .s{font-size:12px;opacity:.7;min-height:16px}
.needbox{background:var(--card);color:var(--ink);border-radius:16px;padding:6px 0 8px;box-shadow:0 10px 30px light-dark(#0b3d2424,#0007)}
.go{display:flex;align-items:center;gap:10px;padding:12px 16px;border-top:1px solid var(--line);color:inherit;text-decoration:none;font-weight:500}
.go:first-child{border-top:0}
.go:hover{background:var(--soft)}
.go .n2{margin-left:auto;font:700 20px/1 var(--hd)}
.go.hot .n2{color:var(--acc)}
.go svg.i{color:var(--mute)}
.sum{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:14px}
.scard{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 18px 14px;display:flex;flex-direction:column;gap:14px;color:inherit;text-decoration:none;transition:border-color .15s,box-shadow .15s}
.scard:hover{border-color:var(--faint);box-shadow:0 6px 24px light-dark(#0000000f,#0005)}
.scard:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
.sh{display:flex;align-items:center;gap:10px}
.sh .ico{display:grid;place-items:center;width:36px;height:36px;border-radius:10px;background:var(--soft)}
.sh b{font:600 17px var(--hd)}
.sh .arr{margin-left:auto;color:var(--faint);font-size:13px;display:flex;align-items:center;gap:2px}
.scard:hover .arr{color:var(--ink)}
.nums{display:flex;gap:24px;flex-wrap:wrap}
.nums div{display:flex;flex-direction:column}
.nums .n{font:700 30px/1 var(--hd);letter-spacing:-.02em}
.nums .n.hot{color:var(--acc)}
.nums .l{font-size:13px;color:var(--mute);margin-top:5px}
.scard .foot{font-size:14px;color:var(--mute);border-top:1px solid var(--line);padding-top:12px;margin-top:auto}
.scard .foot b{color:var(--ink);font-weight:600}
.scard .stack{margin:0}
/* ---------- page layouts ---------- */
.two{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:14px;margin-bottom:14px;align-items:start}
.mb{margin-bottom:14px}
.seg{display:flex;gap:4px;background:var(--soft);border-radius:12px;padding:4px;margin:0 0 14px;overflow-x:auto;scrollbar-width:none}
.seg button{flex:none;font:inherit;font-size:14px;font-weight:500;border:0;background:none;color:var(--mute);padding:0 14px;min-height:40px;border-radius:9px;cursor:pointer;white-space:nowrap;display:inline-flex;align-items:center;gap:8px}
.seg button:hover{color:var(--ink)}
.seg button[aria-pressed=true]{background:var(--card);color:var(--ink);box-shadow:0 1px 3px #0000001f}
.seg .bdg{font-size:11px;padding:3px 6px}
.seg .bdg.q{background:var(--line);color:var(--mute)}
.lede{color:var(--mute);font-size:14px;margin:0;padding:0 16px 10px}
.stats{grid-template-columns:repeat(auto-fit,minmax(min(100%,270px),1fr))}
.find{font:600 clamp(18px,2vw,22px)/1.35 var(--hd);margin:10px 0 0;color:var(--ink);max-width:70ch}
.find b{color:var(--ink);font-weight:700;box-shadow:inset 0 -.38em 0 light-dark(#b8f5d0,#1d4a35)}
.leg.row2{display:flex;flex-wrap:wrap;gap:8px}
.leg.row2 .fbtn{grid-column:auto;display:inline-flex;gap:10px;border:1px solid var(--line);border-radius:999px;padding:0 14px;min-height:38px}
.fu tbody tr:hover{background:var(--soft)}
@media(max-width:1040px){.hero,.two{grid-template-columns:minmax(0,1fr)}.nav .meta{display:none}}
@media(max-width:820px){td.ro{max-width:180px}}
@media(max-width:560px){.big{grid-template-columns:repeat(2,minmax(0,1fr))}th.hm,td.hm{display:none}.brand span{display:none}.nav .in{gap:10px}.tabs a{padding:0 10px}.tabs a svg.i{display:none}}
@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
.fun{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;padding:4px 16px 16px}
.fun h3{font-size:12px;font-weight:600;color:var(--faint);margin:0 0 6px;text-transform:uppercase;letter-spacing:.04em}
.fun table{width:100%;border-collapse:collapse;font-size:13px}.fun td,.fun th{padding:3px 4px;text-align:right}.fun td:first-child,.fun th:first-child{text-align:left}
.sugs{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:14px;padding:4px 16px 16px}.sug{border:1px solid var(--line);border-radius:12px;padding:14px 16px;display:flex;flex-direction:column;gap:8px;font-size:14px}.sug h3{font-size:15px;margin:0}.sug p{margin:0}.sug .acts{margin-top:auto;padding-top:6px}.sug .m{color:var(--mute)}
.alert a{color:inherit}
.lrn{padding:0 16px 12px;font-size:14px}.lrn>div{padding:10px 0;border-top:1px solid var(--line)}.lrn>div:first-child{border-top:0}.lrn p{margin:4px 0 0;color:var(--mute)}.lrn .chip,.sug .chip{align-self:flex-start;display:inline-block}
.fun th{font-weight:500;color:var(--faint);font-size:11px}.fun .hi{color:var(--ok);font-weight:600}.fun .lo{color:var(--faint)}
.fu{padding:4px 16px 16px}.fu .chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 10px}.fu .chip{border:1px solid var(--line,#ddd);border-radius:999px;padding:3px 10px;font-size:12px}
.fu table{width:100%;border-collapse:collapse;font-size:13px}.fu td{padding:5px 4px;border-top:1px solid var(--line,#eee);vertical-align:top}.fu .y{color:var(--acc);font-weight:600}.fu .lo{color:var(--faint)}
</style></head><body>
<nav class="nav" aria-label="Pages"><div class="in"><a class="brand" href="#home"><i></i><span>Job search</span></a><div class="tabs" id="tabs"></div><div class="meta" id="meta"></div></div></nav>
<div class="wrap">
<div class="note" id="dbnote" hidden></div>
<div id="alerts"></div>
<main>
<section class="page" id="p-home" aria-label="Home">
  <div class="hero">
    <div><h1 id="h-head">Job search</h1><p class="lead" id="h-lead"></p><div class="big" id="h-big"></div></div>
    <section class="needbox" aria-labelledby="h-nb"><div class="ph"><h2 id="h-nb">Needs you <span class="c" id="c-need2"></span></h2></div><div id="h-need"></div></section>
  </div>
  <div class="sum" id="h-sum"></div>
</section>

<section class="page" id="p-approve" aria-labelledby="t-approve" hidden>
  <div class="phead"><h1 id="t-approve">Applications</h1><p>Prepared applications wait here for your Approve or Skip. Approve means Claude submits it for you; forms that need a login go through the night run in your Chrome browser.</p></div>
  <section class="kpis" id="a-kpis" aria-label="Application numbers"></section>
  <div class="two">
    <section class="panel"><div class="ph"><h2>To approve <span class="c" id="c-a1"></span></h2></div><div class="list" id="a-need"></div></section>
    <section class="panel"><div class="ph"><h2>Being submitted <span class="c" id="c-a2"></span></h2></div><p class="lede">Approved. Claude sends these on the next run; nothing to do.</p><div class="list" id="a-up"></div></section>
  </div>
  <section class="panel mb"><div class="ph"><h2>Jobs found <span class="c" id="c-a4"></span></h2><button class="b" id="a-skt" aria-pressed="false"></button></div><p class="lede">Every job found and not approved yet, best match first, whatever its score. Open one to Approve it (Claude prepares and submits it on the next run) or Prepare first (you review it before it goes).</p><div class="list" id="a-found"></div></section>
  <section class="panel"><div class="ph"><h2>Applied <span class="c" id="c-a3"></span></h2></div><p class="lede">Only applications with proof they reached the company: a confirmation page or email, or an email in your Gmail Sent.</p><div class="list" id="a-done"></div></section>
</section>

<section class="page" id="p-outreach" aria-labelledby="t-outreach" hidden>
  <div class="phead"><h1 id="t-outreach">Outreach</h1><p>Messages to real people at the companies: recruiters, design leads, studios and agencies. Approve emails here (the night run sends up to 5 a night from your Gmail). LinkedIn messages you send yourself, then tap what happened.</p></div>
  <section class="kpis" id="o-kpis" aria-label="Outreach numbers"></section>
  <div class="seg" id="o-seg" role="group" aria-label="Outreach views"></div>
  <section class="panel" id="o-body"></section>
</section>

<section class="page" id="p-jobs" aria-labelledby="t-jobs" hidden>
  <div class="phead"><h1 id="t-jobs">All jobs</h1><p>Every job ever found, from every source. Click a status or tile to filter; click a row to see everything about that job.</p></div>
  <section class="kpis" id="j-kpis" aria-label="Job numbers"></section>
  <section class="panel st mb" aria-labelledby="h-stand"><div class="ph" style="padding:0 0 8px"><h2 id="h-stand">Where jobs stand</h2></div><div class="stack" id="stackbar"></div><div class="leg row2" id="legend"></div></section>
  <section class="panel" aria-labelledby="h-all" id="jt">
    <div class="ph"><h2 id="h-all">Jobs <span class="c" id="c-all"></span></h2></div>
    <div class="tools">
      <label class="search" for="q"><span id="i-q"></span><input id="q" type="search" placeholder="Search company, role, notes" autocomplete="off"></label>
      <select id="fs" aria-label="Status"></select>
      <select id="fsrc" aria-label="Source"></select>
    </div>
    <div class="tw"><table><thead><tr id="thead"></tr></thead><tbody id="tbody"></tbody></table></div>
    <div class="tfoot" id="tfoot"></div>
  </section>
</section>

<section class="page" id="p-insights" aria-labelledby="t-insights" hidden>
  <div class="phead"><h1 id="t-insights">Insights</h1><p class="find" id="i-find"></p></div>
  <section class="panel mb" aria-labelledby="h-sug"><div class="ph"><h2 id="h-sug">Suggested changes <span class="c" id="c-sug"></span></h2></div><p class="lede">What your results point to. Nothing changes until you approve it, and each change is checked after 3 weeks.</p><div class="sugs" id="sugs"></div></section>
  <div class="two">
    <section class="panel" aria-labelledby="h-lrn"><div class="ph"><h2 id="h-lrn">What it has learned</h2></div><div class="lrn" id="lrn"></div></section>
    <section class="panel" aria-labelledby="h-rej"><div class="ph"><h2 id="h-rej">Why companies said no</h2></div><div class="lrn" id="rej"></div></section>
  </div>
  <section class="panel mb" aria-labelledby="h-mkt"><div class="ph"><h2 id="h-mkt">What jobs are asking for <span class="c" id="c-mkt"></span></h2></div><div class="fun" id="mkt"></div></section>
  <section class="panel mb" aria-labelledby="h-work"><div class="ph"><h2 id="h-work">What's working <span class="c" id="c-work"></span></h2></div><p class="lede">Only jobs that really went out. Heard back = any answer: interview, rejection or a reply. Green marks what gets answers well above the average.</p><div class="fun" id="work"></div></section>
  <div class="stats">
    <section class="panel st" aria-labelledby="h-week"><div class="ph" style="padding:0 0 8px"><h2 id="h-week">Jobs found per day</h2></div><div class="cols" id="perday"></div></section>
    <section class="panel st" aria-labelledby="h-src"><div class="ph" style="padding:0 0 8px"><h2 id="h-src">Sources</h2></div><div class="bars" id="sources"></div></section>
    <section class="panel st" aria-labelledby="h-score"><div class="ph" style="padding:0 0 8px"><h2 id="h-score">Match scores</h2></div><div class="bars" id="scores"></div></section>
    <section class="panel st" aria-labelledby="h-sub"><div class="ph" style="padding:0 0 8px"><h2 id="h-sub">How they get sent</h2></div><div class="bars" id="routes"></div></section>
  </div>
</section>

<section class="page" id="p-activity" aria-labelledby="t-activity" hidden>
  <div class="phead"><h1 id="t-activity">Activity</h1><p>What the morning run (cloud, 7:45 am) and the night run (your laptop, 8 pm to 7 am) did, and what goes out next. Click a run to see every job it found.</p></div>
  <div class="two">
    <section class="panel" aria-labelledby="h-runs"><div class="ph"><h2 id="h-runs">What happened</h2></div><div id="runs"></div></section>
    <section class="panel" aria-labelledby="h-up"><div class="ph"><h2 id="h-up">Coming up <span class="c" id="c-up"></span></h2></div><div class="list" id="up"></div></section>
  </div>
</section>
</main>
</div>
<div class="scrim" id="scrim" hidden></div>
<aside class="drawer" id="drawer" hidden role="dialog" aria-modal="true" aria-labelledby="dt">
  <div class="dh"><button class="ic tl tb" id="dback" hidden aria-label="Back"></button><div class="t" id="dt"></div><button class="ic tr tb" id="dclose" data-tip="Close (Esc)" aria-label="Close"></button></div>
  <div class="db" id="dbody" tabindex="-1" style="outline:0"></div>
</aside>
<div class="viewer" id="viewer" hidden role="dialog" aria-modal="true" aria-labelledby="vt">
  <div class="sheet"><div class="vh"><div class="t" id="vt"></div><button class="b" id="vsave" hidden>Save</button><button class="b ok" id="vclose">Close</button></div>
  <div class="pages" id="pages"></div></div>
</div>
<script id="data" type="application/json">__DATA__</script>
<script>
{
const D = JSON.parse(document.getElementById('data').textContent);
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const okUrl = u => /^https:\/\//.test(u || '') || /^\/_blob\//.test(u || '');
const P = {
  inbox: '<path d="M2 9.5h3.5l1 2h3l1-2H14"/><path d="M3.8 3h8.4L14 9.5V13H2V9.5z"/>',
  check: '<circle cx="8" cy="8" r="6.2"/><path d="m5.4 8.2 1.8 1.8 3.4-3.6"/>',
  send: '<path d="M14 2 7 9"/><path d="M14 2 9.5 14 7 9 2 6.5z"/>',
  mail: '<rect x="1.8" y="3.2" width="12.4" height="9.6" rx="1.5"/><path d="m2.3 4.2 5.7 4.3 5.7-4.3"/>',
  reply: '<path d="M6 4 2 8l4 4"/><path d="M2 8h7.5A4.5 4.5 0 0 1 14 12.5"/>',
  talk: '<path d="M2.5 3h11v7.5H7.5L4.5 13v-2.5h-2z"/>',
  user: '<circle cx="8" cy="5.5" r="2.7"/><path d="M2.8 13.5a5.2 5.2 0 0 1 10.4 0"/>',
  in: '<rect x="2" y="2" width="12" height="12" rx="2"/><path d="M5 7v4M5 5v.01M8 11V7M8 8.8A1.8 1.8 0 0 1 11 9.5V11"/>',
  form: '<rect x="3" y="1.8" width="10" height="12.4" rx="1.5"/><path d="M5.5 5h5M5.5 8h5M5.5 11h3"/>',
  q: '<circle cx="8" cy="8" r="6.2"/><path d="M6.3 6.2a1.8 1.8 0 1 1 2.4 1.7c-.5.2-.7.6-.7 1.1M8 11v.01"/>',
  sun: '<circle cx="8" cy="8" r="2.8"/><path d="M8 1.5v1.3M8 13.2v1.3M1.5 8h1.3M13.2 8h1.3M3.4 3.4l.9.9M11.7 11.7l.9.9M3.4 12.6l.9-.9M11.7 4.3l.9-.9"/>',
  moon: '<path d="M13.5 9.6A5.8 5.8 0 0 1 6.4 2.5 5.8 5.8 0 1 0 13.5 9.6z"/>',
  clock: '<circle cx="8" cy="8" r="6.2"/><path d="M8 4.8V8l2.2 1.4"/>',
  cal: '<rect x="2" y="3" width="12" height="11" rx="1.5"/><path d="M2 6.5h12M5.2 1.8v2.4M10.8 1.8v2.4"/>',
  alert: '<path d="M8 2 14.5 13.5h-13z"/><path d="M8 6.5v3M8 11.5v.01"/>',
  search: '<circle cx="7" cy="7" r="4.6"/><path d="m10.5 10.5 3.5 3.5"/>',
  chev: '<path d="m6 3.5 4.5 4.5L6 12.5"/>',
  x: '<path d="m4 4 8 8M12 4l-8 8"/>',
  info: '<circle cx="8" cy="8" r="6.2"/><path d="M8 7.3V11M8 5v.01"/>',
  sort: '<path d="m5 6 3-3 3 3M5 10l3 3 3-3"/>',
  globe: '<circle cx="8" cy="8" r="6.2"/><path d="M1.8 8h12.4M8 1.8c1.7 1.8 2.5 3.8 2.5 6.2S9.7 12.4 8 14.2C6.3 12.4 5.5 10.4 5.5 8S6.3 3.6 8 1.8z"/>',
  bolt: '<path d="M9 1.5 3.5 9H8l-1 5.5L12.5 7H8z"/>',
  pause: '<rect x="4" y="3" width="2.6" height="10" rx=".6"/><rect x="9.4" y="3" width="2.6" height="10" rx=".6"/>',
  studio: '<path d="M2.5 13.5V6L8 2.5 13.5 6v7.5z"/><path d="M6.3 13.5V9.5h3.4v4"/>'
};
const I = n => `<svg class="i" viewBox="0 0 16 16" aria-hidden="true">${P[n] || ''}</svg>`;
const tipIc = (n, tip, cls = '') => `<span class="ic ${cls}" data-tip="${esc(tip)}" tabindex="0" aria-label="${esc(tip)}">${I(n)}</span>`;
const ICON = {doc: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M4 1.75h5.5L12.25 4.5v9.75H4z"/><path d="M9.25 1.75V4.75h3"/></svg>',
  out: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M9 2.75h4.25V7M13 3 7.5 8.5M11.5 9.5v3.75h-8.75V4.5H6.5"/></svg>'};
const link = (u, t) => okUrl(u) ? `<a class="fl" href="${esc(u)}" target="_blank" rel="noopener">${esc(t)} ${ICON.out}</a>` : '';
let decisions = {}, db = null, dl = null, busy = {}, open = {}, copied = '', PDFS = [], drafts = {}, cur2 = null;
let runsShown = 8, sortK = 'found', sortDir = -1, showAll = {}, showSkipped = false, justApproved = new Set(), poolTab = null;
const mailJobs = D.jobs.filter(j => j.kind === 'email'), formJobs = D.jobs.filter(j => j.kind !== 'email');
const ALL = new Map(D.all.map(r => [r.id, r]));

/* dates (local, never toISOString) */
const pad = n => String(n).padStart(2, '0');
const ymd = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const TODAY = ymd(new Date());
const pday = s => new Date(String(s).slice(0, 10) + 'T00:00:00');
const fday = s => pday(s).toLocaleDateString('en-GB', {weekday: 'short', day: 'numeric', month: 'short'});
const fshort = s => pday(s).toLocaleDateString('en-GB', {day: 'numeric', month: 'short'});
const ftime = s => { const [h, m] = String(s).slice(11, 16).split(':').map(Number); return `${(h % 12) || 12}:${pad(m)} ${h < 12 ? 'am' : 'pm'}`; };
const rel = s => { const d = Math.round((pday(s) - pday(TODAY)) / 864e5); return d === 0 ? 'Today' : d === 1 ? 'Tomorrow' : d === -1 ? 'Yesterday' : d < 0 ? `${-d} days ago` : fday(s); };
const dow = new Date().getDay(), WEEKEND = dow === 0 || dow === 6;

/* ---------- cards (same behaviour as the old review page) ---------- */
function pdf(url, label, name, title) {
  if (!okUrl(url)) return '';
  PDFS.push({url, name, title});
  return `<button class="fb" data-pdf="${PDFS.length - 1}" data-tip="Open inside the page" >${ICON.doc}${esc(label)}</button>`;
}
function score(v) {
  const n = +v;
  if (v === '@') return '<div class="score icon" data-tip="Sent by email" >@</div>';
  if (v === 'in') return '<div class="score icon" data-tip="You send this on LinkedIn">in</div>';
  if (v === '✓') return '<div class="score icon" data-tip="Approved">✓</div>';
  return `<div class="score${n >= 85 ? ' hi' : ''} tr" data-tip="Match score out of 100">${esc(v)}</div>`;
}
const noteVal = (id, d) => esc(drafts[id] ?? d.note ?? '');
function actions(id, d, labels) {
  if (d.decision === 'approved') return `<div class="state"><span>Approved ✓ Claude takes it from here</span><button class="b" data-id="${esc(id)}" data-d="">Undo</button></div>`;
  if (d.decision === 'skipped') return `<div class="state sk"><span>Skipped</span><button class="b" data-id="${esc(id)}" data-d="">Undo</button></div>`;
  if (d.decision === 'prepare') return `<div class="state"><span>Will prepare on the next run</span><button class="b" data-id="${esc(id)}" data-d="">Undo</button></div>`;
  if (d.decision === 'scheduled') return `<div class="state"><span>Scheduled in your Gmail, not sent yet</span></div>`;
  if (d.decision === 'applied') return `<div class="state"><span>Submitted ✓</span><button class="b" data-id="${esc(id)}" data-d="approved">Undo</button></div>`;
  return `<div class="acts"><button class="b ok" data-id="${esc(id)}" data-d="${labels[1]}">${labels[0]}</button><button class="b" data-id="${esc(id)}" data-d="skipped">Skip</button></div>`;
}
const FOUND_ST = ['found', 'shortlisted', 'unverified', 'skipped'];
function foundActs(id, d, st) {
  if (d.decision === 'approved') return `<div class="state"><span>Approved ✓ Claude prepares and submits it on the next run</span><button class="b" data-id="${esc(id)}" data-d="">Undo</button></div>`;
  if (d.decision === 'prepare') return `<div class="state"><span>Will prepare on the next run, then you approve it</span><button class="b" data-id="${esc(id)}" data-d="">Undo</button></div>`;
  if (d.decision === 'skipped') return `<div class="state sk"><span>Skipped</span><button class="b" data-id="${esc(id)}" data-d="">Undo</button></div>`;
  return `<p class="why">Approve: Claude tailors your resume and submits it on the next run, no second review. Prepare first: you see the application before it goes.</p>
    <div class="acts"><button class="b ok" data-id="${esc(id)}" data-d="approved">Approve</button><button class="b" data-id="${esc(id)}" data-d="prepare">Prepare first</button>${st === 'skipped' ? '' : `<button class="b" data-id="${esc(id)}" data-d="skipped">Skip</button>`}</div>`;
}
function head(company, role, sc) {
  return `<div class="top"><div><div class="co">${esc(company)}</div><div class="role">${esc(role)}</div></div>${score(sc)}</div>`;
}
function jobCard(j) {
  const d = decisions[j.id] || {};
  const tag = j.auto ? '<span class="chip auto" data-tip="Claude fills and submits the form itself">Auto-submit</span>' : '<span class="chip br" data-tip="Needs a login; the night run submits it in your Chrome browser">Needs your browser</span>';
  const more = open[j.id] ? `<div class="det">
    <h3>Why you fit</h3><ul>${(j.fit || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
    <h3>Things to know</h3><ul>${(j.gaps || []).map(x => `<li>${esc(x)}</li>`).join('') || '<li>Nothing major.</li>'}</ul>
    ${(j.answers || []).length ? `<h3>Form answers</h3><table>${j.answers.map(([k, v]) => `<tr class="${/^ASK/.test(v) ? 'ask' : ''}"><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join('')}</table>` : ''}</div>` : '';
  return `<article class="card ${esc(d.decision || '')}">${head(j.company, j.title, j.score)}
    <p class="why">${esc(j.why)}</p>
    <div class="chips">${(j.chips || []).map(c => `<span class="chip">${esc(c)}</span>`).join('')}${tag}</div>
    <div class="files">${pdf(j.resume, 'Resume', `Syed_Abrar_Ali_Resume_${j.co}.pdf`, `Resume · ${j.company}`)}${pdf(j.cover, 'Cover letter', `Syed_Abrar_Ali_Cover_Letter_${j.co}.pdf`, `Cover letter · ${j.company}`)}${link(j.url, 'Job post')}<button class="fl ghost" data-more="${esc(j.id)}" aria-expanded="${!!open[j.id]}">${open[j.id] ? 'Hide details' : 'Details'}</button></div>
    ${more}<input class="in" id="n-${esc(j.id)}" data-draft="${esc(j.id)}" placeholder="Anything to change before applying? (optional)" value="${noteVal(j.id, d)}" aria-label="Note">
    ${actions(j.id, d, ['Approve', 'approved'])}</article>`;
}
function emailCard(j) {
  const d = decisions[j.id] || {}, e = j.email || {};
  const label = j.label || (j.followup ? 'Follow-up email' : 'Email');
  const role = j.person ? `${j.person}${j.ptitle ? ' · ' + j.ptitle : ''}` : j.title;
  return `<article class="card ${esc(d.decision || '')}">${head(j.company, role, j.score)}
    <p class="why">${esc(j.why)}</p>
    <div class="chips"><span class="chip em">${esc(label)}</span>${(j.chips || []).map(c => `<span class="chip">${esc(c)}</span>`).join('')}</div>
    <div class="mail"><div class="h"><span>To</span><span>${esc(e.to)}</span><span>Subject</span><span>${esc(e.subject || (j.followup ? 'Reply in the same thread' : ''))}</span></div><div class="body">${esc(e.body)}</div></div>
    <div class="files">${pdf(j.resume, 'Resume attached', `Syed_Abrar_Ali_Resume_${j.co || 'Abrar'}.pdf`, `Resume · ${j.company}`)}${link(e.post, j.linklabel || 'LinkedIn post')}${link(j.job_url, 'Job post')}</div>
    <input class="in" id="n-${esc(j.id)}" data-draft="${esc(j.id)}" placeholder="Change anything in this email? (optional)" value="${noteVal(j.id, d)}" aria-label="Edit to the email">
    ${actions(j.id, d, [j.followup ? 'Approve follow-up' : 'Approve email', 'approved'])}</article>`;
}
const MSG = {note: 'Connection note', nonote: 'If you connect without a note: first message after they accept', followup: 'After they accept', blurb: 'Blurb for their referral form', nudge: 'Nudge (no reply after 4 days)'};
const CONNECT_DAYS = 7;
const liState = r => { const d = decisions[r.id] || {}, st = d.decision || r.status || 'prepared';
  const days = d.accepted_at ? (Date.now() - Date.parse(d.accepted_at)) / 864e5 : 0;
  const sentOn = d.sent_at || (r.status === 'sent' && r.since ? r.since + 'T12:00:00+05:30' : '');
  const sentDays = sentOn ? Math.floor((Date.now() - Date.parse(sentOn)) / 864e5) : 0;
  return {d, st, nudge: st === 'accepted' && days >= 4, sentOn, sentDays, stale: st === 'sent' && sentOn && sentDays >= CONNECT_DAYS}; };
const agoTxt = n => n <= 0 ? 'today' : n === 1 ? 'yesterday' : n + ' days ago';
function liCard(r) {
  const {d, st, nudge, sentOn, sentDays, stale} = liState(r);
  const show = st === 'prepared' ? ['note', 'nonote'] : st === 'accepted' ? ['followup', 'blurb'].concat(nudge ? ['nudge'] : []) : [];
  const state = {prepared: 'Send a connection request with this note (or without one), then tap Sent connect so you never lose track of it.',
    sent: stale ? `Connect sent ${agoTxt(sentDays)} and not accepted. Claude switches this job to email (a public address) or another person. Tap Accepted if they did accept.`
      : `Connect sent ${sentOn ? agoTxt(sentDays) : ''}. Waiting for them to accept; tap Accepted when they do. After ${CONNECT_DAYS} days with no accept, Claude switches to email.`,
    accepted: nudge ? 'No reply after 4 days: send the nudge once, then tap Nudge sent.' : 'They accepted: send the message with the blurb, then wait for a reply.',
    nudged: 'Nudge sent. Tap Replied if they answer.', replied: 'They replied ✓ Add a note if they referred you.', skipped: 'Skipped.'}[st] || '';
  const msgs = show.filter(k => r.msgs[k]).map(k => `<div class="msg"><div class="h"><span><b>${MSG[k]}</b> · ${r.msgs[k].length} chars</span><button class="b" data-rcopy="${esc(r.id)}" data-k="${k}">${copied === r.id + k ? 'Copied ✓' : 'Copy'}</button></div><div class="body">${esc(r.msgs[k])}</div></div>`).join('');
  const b = (dec, label) => `<button class="b${st === dec ? ' on' : ''}" data-rid="${esc(r.id)}" data-d="${dec}">${st === dec ? label + ' ✓' : label}</button>`;
  return `<article class="card ${st === 'skipped' ? 'skipped' : ''}">${head(r.company, `${r.person} · ${r.title}`, 'in')}
    <p class="why">${esc(r.why)}</p>
    <div class="files">${link(r.profile, 'Their profile')}${link(r.job_url, 'Job post')}</div>
    <p class="steps">${state}</p>${msgs}
    <div class="acts">${b('sent', 'Sent connect')}${b('accepted', 'Accepted')}${nudge || st === 'nudged' ? b('nudged', 'Nudge sent') : ''}${b('replied', 'Replied')}${b('skipped', 'Skip')}</div>
    <input class="in" id="n-${esc(r.id)}" data-draft="${esc(r.id)}" placeholder="Note for Claude, e.g. 'referred me'" value="${noteVal(r.id, d)}" aria-label="Note"></article>`;
}
const refCard = r => r.kind === 'email' ? emailCard(r) : liCard(r);
const openMail = xs => xs.filter(r => r.kind === 'email' && !(decisions[r.id] || {}).decision);
function groupCard(co) {
  const xs = (D.refs || []).filter(r => r.company === co), left = openMail(xs);
  const jobs = [...new Set(xs.map(r => r.job).filter(Boolean))];
  return `<div class="grp"><span>${jobs.length ? 'For ' + esc(jobs.join(', ')) + ' · ' : ''}${xs.length} ${xs.length > 1 ? 'people' : 'person'}</span>${left.length > 1 ? `<button class="b ok" data-all="${esc(co)}">Approve all ${left.length} emails</button>` : ''}</div>` + xs.map(refCard).join('');
}
async function approveAll(co) { for (const r of openMail((D.refs || []).filter(r => r.company === co))) await decide(r.id, 'approved'); }
function approvedCard(a, i) {
  const dd = decisions[a.id] || {}, sent = dd.decision === 'applied';
  const [co, ...rest] = String(a.name).split(' · ');
  if (a.email) return `<article class="card">${head(co, rest.join(' · '), '@')}
    <p class="why">${sent ? 'Scheduled from your Gmail ✓' : `Claude schedules this to ${esc(a.to)} from your Gmail on the next night run. Nothing to do.`}</p>
    <div class="files">${link(a.url, 'LinkedIn post')}</div></article>`;
  if (a.auto) {
    const ask = !sent && a.asks.length ? `<p class="steps">Claude submits this after you answer ${a.asks.length > 1 ? 'these' : 'this'} (one or two real sentences):</p>${a.asks.map(q => `<p class="why"><b>${esc(q)}</b></p>`).join('')}
      <input class="in" id="n-${esc(a.id)}" data-draft="${esc(a.id)}" placeholder="Your answer" value="${noteVal(a.id, dd)}" aria-label="Your answer">
      <div class="acts"><button class="b ok" data-id="${esc(a.id)}" data-d="approved">${dd.note ? 'Saved ✓' : 'Save answer'}</button></div>` : '';
    const state = sent ? 'Submitted by Claude ✓' : a.asks.length && !dd.note ? 'Waiting for your answer' : `Claude submits this on the ${WEEKEND ? 'Monday' : 'next'} morning run. Nothing to do.`;
    return `<article class="card">${head(co, rest.join(' · '), '✓')}<div class="chips"><span class="chip auto">Auto-submit</span></div>
      <p class="why">${state}</p>${ask}<div class="files">${link(a.url, 'Job post')}</div></article>`;
  }
  const rn = `Syed_Abrar_Ali_Resume_${a.co}.pdf`, cn = `Syed_Abrar_Ali_Cover_Letter_${a.co}.pdf`;
  const self = open['self' + a.id];
  return `<article class="card">${head(co, rest.join(' · '), '✓')}<div class="chips"><span class="chip br">Night run · your Chrome browser</span></div>
    <p class="why">${sent ? 'Submitted ✓' : 'Claude submits this in your Chrome browser on the next night run (weekdays and Sunday night). Nothing to do. If it needs you (captcha, sign-in), you get a phone alert.'}</p>
    <div class="files">${pdf(a.resume, 'Resume', rn, `Resume · ${co}`)}${pdf(a.cover, 'Cover letter', cn, `Cover letter · ${co}`)}${link(a.url, 'Job post')}${sent ? '' : `<button class="fl ghost" data-more="self${esc(a.id)}" aria-expanded="${!!self}">${self ? 'Hide' : 'Do it yourself'}</button>`}</div>
    ${self && !sent ? `<p class="steps">Only if you'd rather apply yourself: copy the steps, paste them into Claude in Chrome, check and submit, then tap Submitted so the night run skips it.</p>` : ''}
    <div class="acts">${self && a.steps && !sent ? `<button class="b ok" data-copy="${i}">${copied === 'steps' + i ? 'Copied ✓' : 'Copy steps'}</button>` : ''}${sent ? `<button class="b on" data-id="${esc(a.id)}" data-d="approved">Submitted ✓ · Undo</button>` : `<button class="b" data-id="${esc(a.id)}" data-d="applied">I submitted it myself</button>`}</div></article>`;
}
const ST = {unverified: ['To check', 'var(--faint)'], found: ['Found', 'var(--faint)'], shortlisted: ['Shortlisted', 'var(--faint)'],
  prepared: ['To review', 'var(--acc)'], approved: ['Approved', 'var(--ok)'], scheduled: ['Scheduled', 'var(--ok)'], applied: ['Applied', 'var(--blue)'],
  interview: ['Interview', 'var(--warn)'], offer: ['Offer', 'var(--warn)'], rejected: ['Rejected', 'var(--red)'],
  skipped: ['Skipped', 'var(--line)'], closed: ['Closed', 'var(--line)']};
const liveStatus = r => { const d = (decisions[r.id] || {}).decision;
  if (r.status === 'prepared' && (d === 'approved' || d === 'skipped')) return d;
  if (r.status === 'approved' && (d === 'applied' || d === 'scheduled')) return d;
  if (FOUND_ST.includes(r.status) && d === 'approved') return d;
  return r.status; };
const statTag = s => `<span class="stat"><span class="dot" style="background:${(ST[s] || ST.found)[1]}"></span>${esc((ST[s] || [s])[0])}</span>`;
function rowCard(r) {
  const d = decisions[r.id] || {}, s = liveStatus(r);
  const kv = [['Status', statTag(s)], ['Found', esc(fday(r.found))], ['Source', esc(r.src)], ['Location', esc(r.loc)], ['Experience', esc(r.exp)], ['Pay', esc(r.pay)]]
    .filter(([, v]) => v).map(([k, v]) => `<span>${k}</span><span>${v}</span>`).join('');
  return `<article class="card">${head(r.company, r.title, r.score)}<div class="kv">${kv}</div>
    ${r.skip ? `<p class="why"><b>Why skipped:</b> ${esc(r.skip)}</p>` : ''}${r.notes ? `<p class="why">${esc(r.notes)}</p>` : ''}
    <div class="files">${pdf(r.resume, 'Resume', 'Syed_Abrar_Ali_Resume.pdf', `Resume · ${r.company}`)}${pdf(r.cover, 'Cover letter', 'Syed_Abrar_Ali_Cover_Letter.pdf', `Cover letter · ${r.company}`)}${link(r.url, 'Job post')}</div>
    ${FOUND_ST.includes(r.status) ? foundActs(r.id, d, r.status) : ''}</article>${enteredCard(r.entered)}`;
}
function enteredCard(e) {
  if (!e || !(e.answers || []).length) return '';
  return `<article class="card entered"><h3>What I entered</h3>
    <p class="meta">${esc([e.when, e.how].filter(Boolean).join(' · '))}</p>
    ${e.exact ? '' : `<p class="why">${esc(e.note || 'A summary from the run notes, not every question word for word.')}</p>`}
    <table>${e.answers.map(([q, a]) => `<tr><td>${esc(q)}</td><td>${esc(a)}</td></tr>`).join('')}</table>
    ${e.confirm ? `<p class="conf"><b>${/^none/i.test(e.confirm) ? 'No confirmation' : 'Confirmation'}:</b> ${esc(e.confirm.replace(/^none seen \(not confirmed\)\.?\s*/i, ''))}</p>` : ''}</article>`;
}

/* ---------- a run's details: its notes plus every job it found (any status) ---------- */
const NIGHT_SRC = s => /^(night|gmail|post):/i.test(s || '');
function runJobs(r) {
  const prev = new Date(new Date(r.run + 'T00:00:00Z') - 864e5).toISOString().slice(0, 10);
  return D.all.filter(j => r.kind === 'night' ? NIGHT_SRC(j.src) && (j.found === r.run || j.found === prev) : !NIGHT_SRC(j.src) && j.found === r.run);
}
const RUN_GROUPS = [['Waiting for you', ['prepared']], ['Approved / applied', ['approved', 'scheduled', 'applied', 'interview', 'offer']],
  ['Found, not prepared (score under 70)', ['found', 'shortlisted']], ['Not checked yet', ['unverified']],
  ['Skipped (failed a filter)', ['skipped']], ['Closed / rejected', ['closed', 'rejected']]];
function runCard(r) {
  const js = runJobs(r);
  let h = `<article class="card"><p class="meta">${esc(ftime(r.t))}${r.part ? ' · ' + esc(r.part) : ''}</p><p class="why"><b>${esc(r.text)}</b></p>${r.body ? `<p class="rbody">${esc(r.body)}</p>` : ''}</article>`;
  h += `<div class="rgrp">Jobs ${r.kind === 'night' ? 'this night run found' : 'found on ' + esc(fday(r.run))}: ${js.length}</div>`;
  if (!js.length) return h + `<div class="empty">${I('info')}No jobs are recorded for this run${r.part ? ' part' : ''}.</div>`;
  for (const [label, ss] of RUN_GROUPS) {
    const xs = js.filter(j => ss.includes(liveStatus(j))).sort((a, b) => (+b.score || 0) - (+a.score || 0));
    if (!xs.length) continue;
    h += `<div class="rgrp">${esc(label)} · ${xs.length}</div><div class="list dl">` + xs.map(j => rowHtml({k: 'row', id: j.id, icon: '', a: `${j.company} · ${j.title}`,
      b: [(ST[liveStatus(j)] || [liveStatus(j)])[0], j.source, (j.notes || '').split('; ').slice(-1)[0]].filter(Boolean).join(' · ').slice(0, 160), sc: j.score || '–'})).join('') + '</div>';
  }
  return h + `<p class="why" style="margin-top:12px">Tap any job to see everything about it. Found, skipped or unchecked ones have Approve (prepared and submitted on the next run) and Prepare first (you review it before it goes).</p>`;
}

/* ---------- what goes in each list ---------- */
const isEmailRef = r => r.kind === 'email';
const refKindLabel = r => r.label || (r.id.startsWith('ref-studio-') ? 'Studio email' : r.id.startsWith('ref-agency-') ? 'Agency email' : 'Referral email');
const forLine = r => r.job ? `for ${r.job}` : r.id.startsWith('ref-studio-') ? 'studio pitch, no job post' : r.id.startsWith('ref-agency-') ? 'agency, any design role' : 'general referral ask';
const LI_STEP = {prepared: 'Send connection request', accepted: 'They accepted: send message'};
function needItems() {
  const out = [], dec = id => !!(decisions[id] || {}).decision;
  for (const j of formJobs) out.push({g: 'app', k: 'job', id: j.id, icon: j.auto ? 'form' : 'globe', tip: j.auto ? 'Job application · Claude submits the form itself' : 'Job application · needs a login, the night run submits it in your browser', a: j.company, b: j.title, sc: j.score, done: dec(j.id)});
  for (const j of mailJobs) out.push({g: 'mail', k: 'mail', id: j.id, icon: j.followup ? 'reply' : 'mail', tip: j.followup ? 'Follow-up to a hiring manager you emailed' : 'Email to a hiring manager who posted the job on LinkedIn', a: j.company, b: `${j.followup ? 'Follow-up' : 'Hiring post'} · for ${j.title}`, sc: j.score, done: dec(j.id)});
  for (const r of D.refs || []) {
    if (isEmailRef(r)) out.push({g: 'mail', k: 'ref', id: r.id, icon: r.followup ? 'reply' : r.id.startsWith('ref-studio-') ? 'studio' : 'user', tip: `${refKindLabel(r)} to ${r.person || r.company}`,
      a: `${r.person ? r.person + ' · ' : ''}${r.company}`, b: `${refKindLabel(r)} · ${forLine(r)}`, sc: '', done: dec(r.id)});
    else { const st = liState(r); if (st.st === 'prepared' || st.st === 'accepted')
      out.push({g: 'li', k: 'ref', id: r.id, icon: 'in', tip: 'LinkedIn: you send this yourself, then tap what happened', a: `${r.person} · ${r.company}`, b: `${st.nudge ? 'Send the nudge' : LI_STEP[st.st]} · ${forLine(r)}`, sc: '', done: false}); }
  }
  for (const a of D.approved || []) if (a.auto && a.asks && a.asks.length && !(decisions[a.id] || {}).note && (decisions[a.id] || {}).decision !== 'applied')
    out.push({g: 'ask', k: 'appr', id: a.id, icon: 'q', tip: 'Approved, but the form asks something only you can answer', a: a.name.split(' · ')[0], b: `${a.name.split(' · ').slice(1).join(' · ')} · ${a.asks.length} question${a.asks.length > 1 ? 's' : ''}`, sc: '', done: false});
  return out.sort((x, y) => x.done - y.done);
}
const NEED_GROUPS = [['app', 'Applications to approve', 'None right now. New ones arrive after the morning run.'], ['mail', 'Emails to approve', 'None right now.'], ['li', 'LinkedIn to send', 'None right now.'], ['ask', 'Answers needed', '']];
function upItems() {
  const out = [];
  for (const a of D.approved || []) {
    const d = decisions[a.id] || {};
    if (d.decision === 'applied' || (a.auto && a.asks && a.asks.length && !d.note)) continue;
    const [co, ...rest] = a.name.split(' · ');
    const when = a.email ? 'Tonight' : a.auto ? (WEEKEND ? 'Monday' : 'Next morning') : (dow === 6 ? 'Sunday night' : 'Tonight');
    out.push({k: 'appr', id: a.id, icon: a.email ? 'mail' : a.auto ? 'bolt' : 'moon', tip: a.email ? 'Approved email · the night run schedules it from your Gmail' : a.auto ? 'Approved · Claude submits the form on the morning run' : 'Approved · the night run submits it in your Chrome browser', a: co, b: rest.join(' · '), d: when});
  }
  for (const r of D.all) if (FOUND_ST.includes(r.status) && (decisions[r.id] || {}).decision === 'approved')
    out.push({k: 'row', id: r.id, icon: 'check', tip: 'Approved from Jobs found · Claude prepares and submits it on the next run', a: r.company, b: r.title, d: 'Next run'});
  for (const j of D.jobs) if ((decisions[j.id] || {}).decision === 'approved')
    out.push({k: j.kind === 'email' ? 'mail' : 'job', id: j.id, icon: 'check', tip: 'Approved just now · goes out on the next run', a: j.company, b: j.title, d: 'Next run'});
  for (const r of D.refs || []) if (isEmailRef(r) && (decisions[r.id] || {}).decision === 'approved')
    out.push({k: 'ref', id: r.id, icon: 'check', tip: 'Approved email · the night run sends it from your Gmail (5 a night)', a: `${r.person ? r.person + ' · ' : ''}${r.company}`, b: `${refKindLabel(r)} · ${forLine(r)}`, d: 'Tonight'});
  for (const e of D.events) if (e.kind === 'sched' || (e.kind === 'follow' && e.date >= TODAY))
    out.push({k: 'ev', id: e.id, icon: e.kind === 'sched' ? 'send' : 'reply', tip: e.kind === 'sched' ? 'Scheduled in your Gmail, not sent yet. Counts as applied once the night run sees it in Sent.' : 'Follow-up due if they have not replied', a: e.text.split(' · ')[0], b: (e.kind === 'sched' ? 'Email scheduled · ' : 'Follow-up · ') + e.text.split(' · ').slice(1).join(' · '), d: e.date >= TODAY ? rel(e.date) : 'Checking', sort: e.date});
  for (const r of D.refs || []) if (!isEmailRef(r) && ['sent', 'nudged'].includes(liState(r).st)) { const L = liState(r);
    out.push({k: 'ref', id: r.id, icon: 'clock', tip: L.stale ? `Not accepted in ${CONNECT_DAYS} days · switching to email` : 'Waiting on LinkedIn · open it and tap Accepted when they accept', a: `${r.person} · ${r.company}`, b: `${L.st === 'nudged' ? 'Nudge sent' : L.stale ? 'Not accepted · switching to email' : 'Waiting to accept'} · ${forLine(r)}`, d: L.st === 'sent' && L.sentOn ? 'Sent ' + agoTxt(L.sentDays) : ''}); }
  return out;
}
function rowHtml(x) {
  const sc = x.sc !== undefined && x.sc !== '' ? `<span class="pill ${+x.sc >= 85 ? 'hi' : +x.sc >= 75 ? 'mid' : ''}" data-tip="Match score out of 100" >${esc(x.sc)}</span>` : '';
  return `<div class="row${x.done ? ' done' : ''}" role="button" tabindex="0" data-open="${esc(x.k)}" data-oid="${esc(x.id)}">
    ${x.icon ? `<span class="ic tl"${x.tip ? ` data-tip="${esc(x.done ? 'Decided · goes out on the next run' : x.tip)}"` : ''}>${I(x.done ? 'check' : x.icon)}</span>` : ''}
    <span class="tx"><span class="a">${esc(x.a)}</span><span class="b2">${esc(x.b)}</span></span>
    ${x.d ? `<span class="d">${esc(x.d)}</span>` : ''}${sc}<span class="chev">${I('chev')}</span></div>`;
}


/* ---------- pages and navigation (plain #name in the URL) ---------- */
const PAGES = [['home', 'Home', 'inbox'], ['approve', 'Applications', 'form'], ['outreach', 'Outreach', 'mail'], ['jobs', 'All jobs', 'search'], ['insights', 'Insights', 'bolt'], ['activity', 'Activity', 'clock']];
let page = 'home', oTab = 'todo';
const cntG = (need, g) => need.filter(x => x.g === g && !x.done).length;
function route() {
  const h = location.hash.slice(1), p = PAGES.some(x => x[0] === h) ? h : 'home';
  if (p !== page) window.scrollTo(0, 0);
  page = p;
  for (const [k] of PAGES) $('p-' + k).hidden = k !== p;
  renderNav(needItems());
  const a = $('tabs').querySelector('[aria-current]'); if (a) $('tabs').scrollLeft = a.offsetLeft - $('tabs').offsetLeft - 16;
}
function renderNav(need) {
  const b = {approve: cntG(need, 'app') + cntG(need, 'ask'), outreach: cntG(need, 'mail') + cntG(need, 'li'), jobs: D.all.length, insights: sugOpen().length};
  $('tabs').innerHTML = PAGES.map(([k, l, ic]) => `<a href="#${k}"${page === k ? ' aria-current="page"' : ''}>${I(ic)}${l}${b[k] ? `<span class="bdg${k === 'jobs' ? ' q' : ''}">${b[k]}</span>` : ''}</a>`).join('');
}
function renderTop() {
  const nights = D.runs.filter(r => r.kind === 'night'), morns = D.runs.filter(r => r.kind === 'morning');
  const ln = nights[0], lm = morns[0];
  const hrs = ln ? (Date.now() - new Date(ln.t.replace(' ', 'T') + ':00')) / 36e5 : 99;
  $('meta').innerHTML = (lm ? `<span data-tip="Last morning run: finds, scores and prepares jobs, submits approved forms. Page updated ${esc(fshort(D.built))}, ${esc(ftime(D.built))}." class="tb tr">${I('sun')}${esc(rel(lm.t))}, ${esc(ftime(lm.t))}</span>` : '')
    + (ln ? `<span data-tip="${hrs > 30 ? 'No night run saved in the last 30 hours. Is the laptop on at night?' : 'Last night run: job sites, emails, browser applications'}" class="tb tr ${hrs > 30 ? 'bad' : ''}">${I(hrs > 30 ? 'alert' : 'moon')}${esc(rel(ln.t))}, ${esc(ftime(ln.t))}</span>` : '');
  const al = [];
  if (D.pause) al.push(`${I('pause')}Emails paused · ${esc(D.pause)}`);
  if (D.inbox) al.push(`${I('talk')}${D.inbox} new recruiter message${D.inbox > 1 ? 's' : ''} (Naukri + Gmail)`);
  if (sugOpen().length) al.push(`${I('bolt')}<a href="#insights">${sugOpen().length} suggested change${sugOpen().length > 1 ? 's' : ''} to look at</a>`);
  if (hrs > 30 && ln) al.push(`${I('alert')}No night run in the last 30 hours. Is the laptop on at night?`);
  $('alerts').innerHTML = al.map(a => `<div class="alert">${a}</div>`).join('');
}
const cap = (key, xs, n) => (showAll[key] ? xs : xs.slice(0, n)).map(rowHtml).join('') + (xs.length > n ? `<button class="more" data-all-list="${key}">${showAll[key] ? 'Show less' : `Show all ${xs.length}`}</button>` : '');
const none = t => `<div class="empty">${I('check')}${esc(t)}</div>`;
function tile(t) {
  const inner = `<span class="l">${I(t.ic)}${esc(t.l)}${t.tip ? `<span class="ic kinfo tr" data-tip="${esc(t.tip)}">${I('info')}</span>` : ''}</span><span class="n">${t.n}</span><span class="s">${esc(t.s || '')}</span>`;
  const cls = `kpi${t.hot && t.n ? ' hot' : ''}`, al = `aria-label="${esc(t.l)}: ${t.n}"`;
  if (t.key) return `<button class="${cls}" data-open="list" data-oid="${t.key}" ${al}>${inner}</button>`;
  if (t.otab) return `<button class="${cls}" data-otab="${t.otab}" ${al}>${inner}</button>`;
  if (t.fstat) return `<button class="${cls}" data-fstat="${t.fstat}" data-fl="${esc(t.l)}" ${al}>${inner}</button>`;
  return `<a class="${cls}" href="#${t.go}" ${al}>${inner}</a>`;
}
const STAND = [['To review', ['prepared'], 'var(--acc)'], ['Approved', ['approved'], 'var(--ok)'], ['Scheduled', ['scheduled'], 'light-dark(#7cc49a,#3f8a5e)'], ['Applied', ['applied'], 'var(--blue)'],
  ['Interview / offer', ['interview', 'offer'], 'var(--warn)'], ['Rejected', ['rejected'], 'var(--red)'], ['Still checking', ['unverified', 'found', 'shortlisted'], 'var(--faint)'],
  ['Skipped', ['skipped'], 'light-dark(#d5d8dc,#3a3e44)'], ['Closed', ['closed'], 'light-dark(#e8eaed,#2a2d32)']];
function standCounts() { return STAND.map(([l, ss, c]) => [l, D.all.filter(r => ss.includes(liveStatus(r))).length, c, ss.join(',')]); }
const stackHtml = cnt => { const n = D.all.length || 1; return cnt.filter(x => x[1]).map(([l, v, c]) => `<i style="width:${v / n * 100}%;background:${c}" title="${esc(l)}: ${v}"></i>`).join(''); };
function metrics(need) {
  const left = need.filter(x => !x.done);
  const appr = D.all.filter(r => ['approved', 'scheduled'].includes(liveStatus(r))).length;
  const applied = D.all.filter(r => ['applied', 'interview', 'offer', 'rejected'].includes(liveStatus(r))).length;
  const emailed = listItems('emails').filter(x => !x.sched).length, replies = listItems('replies').length;
  const sch = D.events.filter(e => e.kind === 'sched'), next = sch.map(e => e.date).sort()[0];
  const iv = D.all.filter(r => ['interview', 'offer'].includes(r.status)).length;
  const F = D.funnel || {groups: [], sent: 0, heard: 0, interviews: 0}, FU = D.follow || [];
  return {left, appr, applied, emailed, replies, sch, next, iv, F, FU, rate: emailed ? Math.round(replies / emailed * 100) + '% reply rate' : ''};
}
function finding() {
  const F = D.funnel; if (!F || !F.sent) return '';
  const avg = F.heard / F.sent, skip = ['Unknown size', 'Other sites', 'Other titles'];
  let best = null, worst = null;
  for (const g of F.groups) for (const [l, n, h] of g.rows) {
    if (skip.includes(l)) continue;
    if (n >= 5 && (!best || h / n > best.r)) best = {l, n, h, r: h / n};
    if (n >= 8 && h === 0 && (!worst || n > worst.n)) worst = {l, n};
  }
  return [best && best.r > avg ? `${esc(best.l)} gets answers most often: <b>${best.h} of ${best.n}</b>.` : '', worst ? `${esc(worst.l)}: <b>${worst.n} sent, no answer yet</b>.` : ''].filter(Boolean).join(' ');
}

/* ---------- home: the summary of every page ---------- */
function renderHome(need, M) {
  const n = M.left.length;
  $('h-head').textContent = n ? `${n} thing${n > 1 ? 's' : ''} need${n > 1 ? '' : 's'} you` : 'All clear for now';
  $('h-lead').textContent = `${M.applied} applications reached companies; ${M.F.heard} heard back and ${M.iv} turned into an interview.` + (M.appr ? ` ${M.appr} approved and on their way.` : '');
  const B = [['applied', 'Applied', M.applied, `of ${D.all.length} jobs checked`], ['emails', 'Emails sent', M.emailed, M.sch.length ? `${M.sch.length} scheduled` : 'from your Gmail'],
    ['replies', 'Replies', M.replies, M.rate], ['interviews', 'Interviews', M.iv, M.iv ? '' : 'none yet']];
  $('h-big').innerHTML = B.map(([k, l, v, s]) => `<button data-open="list" data-oid="${k}" aria-label="${l}: ${v}. Show the list"><span class="l">${l}</span><span class="n">${v}</span><span class="s">${esc(s)}</span></button>`).join('');
  const G = [['app', 'Applications to approve', 'approve', 'form'], ['ask', 'Answers needed', 'approve', 'q'], ['mail', 'Emails to approve', 'outreach', 'mail'], ['li', 'LinkedIn to send', 'outreach', 'in']];
  const go = G.map(([g, l, p, ic]) => { const c = cntG(need, g); return c ? `<a class="go hot" href="#${p}">${I(ic)}${l}<span class="n2">${c}</span>${I('chev')}</a>` : ''; }).join('');
  $('c-need2').textContent = n || '';
  $('h-need').innerHTML = go ? go + `<div class="sub">First up</div>` + M.left.slice(0, 3).map(rowHtml).join('') : none('Nothing waiting on you. New items arrive after the morning run.');
  const up = upItems(), active = D.all.filter(r => !['skipped', 'closed'].includes(liveStatus(r))).length;
  const findN = M.FU.filter(x => x.step === 'find' || x.step === 'next').length;
  const runsToday = D.runs.filter(r => r.t.slice(0, 10) === TODAY).length, lr = D.runs[0];
  const sc = (href, ic, title, nums, foot) => `<a class="scard" href="#${href}"><div class="sh"><span class="ico">${I(ic)}</span><b>${title}</b><span class="arr">Open${I('chev')}</span></div><div class="nums">${nums.map(([v, l, hot]) => `<div><span class="n${hot && v ? ' hot' : ''}">${v}</span><span class="l">${esc(l)}</span></div>`).join('')}</div>${foot ? `<div class="foot">${foot}</div>` : ''}</a>`;
  const PG = poolGroups();
  const pod = `<button class="scard" data-open="list" data-oid="pool" aria-label="Jobs found: open the list to approve any job"><div class="sh"><span class="ico">${I('search')}</span><b>Jobs found</b><span class="arr">Open${I('chev')}</span></div><div class="nums">${PG.map(([l, , xs], i) => `<div><span class="n${i === 0 && xs.length ? ' hot' : ''}">${xs.length}</span><span class="l">${esc(['ready to approve', 'not prepared', 'skipped'][i])}</span></div>`).join('')}</div><div class="foot">Approve any of them, whatever the score.</div></button>`;
  $('h-sum').innerHTML = [pod,
    sc('approve', 'form', 'Applications', [[cntG(need, 'app'), 'to approve', 1], [M.appr, 'being submitted'], [M.applied, 'applied']],
      up.length ? `Next: <b>${esc(up[0].a)}</b> · ${esc(up[0].d || up[0].b)}` : 'Nothing queued to go out.'),
    sc('outreach', 'mail', 'Outreach', [[cntG(need, 'mail'), 'emails to approve', 1], [cntG(need, 'li'), 'LinkedIn to send', 1], [M.replies, 'replies']],
      findN ? `<b>${findN} applied jobs</b> still need a person to write to; Claude finds 4 each morning.` : 'Every applied job has someone to write to.'),
    sc('jobs', 'search', 'All jobs', [[D.all.length, 'checked'], [active, 'active'], [standCounts()[6][1], 'still checking']], `<div class="stack">${stackHtml(standCounts())}</div>`),
    sc('insights', 'bolt', 'Insights', [[M.F.sent, 'sent'], [M.F.heard, 'heard back'], [M.F.interviews, 'interviews']], finding() || 'Fills in as answers come back.'),
    sc('activity', 'clock', 'Activity', [[runsToday, 'runs today'], [up.length, 'coming up']], lr ? `<b>${esc(lr.kind === 'night' ? 'Night' : 'Morning')} run, ${esc(rel(lr.t).toLowerCase())} ${esc(ftime(lr.t))}:</b> ${esc(lr.text.slice(0, 110))}` : '')
  ].join('');
}

/* ---------- applications ---------- */
function renderApprove(need, M) {
  const apps = need.filter(x => x.g === 'app' || x.g === 'ask');
  $('a-kpis').innerHTML = [
    {key: 'review', ic: 'inbox', l: 'To approve', n: cntG(need, 'app'), s: cntG(need, 'app') ? 'waiting on you' : 'all clear', hot: 1},
    {go: 'approve', ic: 'q', l: 'Answers needed', n: cntG(need, 'ask'), s: 'questions only you can answer', hot: 1},
    {key: 'found', ic: 'search', l: 'Jobs found', n: listItems('found').length, s: 'not approved yet, any score'},
    {key: 'approved', ic: 'check', l: 'Being submitted', n: M.appr, s: WEEKEND ? 'submits Monday' : 'next run'},
    {key: 'applied', ic: 'send', l: 'Applied', n: M.applied, s: `of ${D.all.length} checked`, tip: 'Only applications that really reached the company: a confirmation page or email, or an email that left your Gmail. Scheduled emails are not counted.'},
    {key: 'interviews', ic: 'talk', l: 'Interviews', n: M.iv, s: ''}].map(tile).join('');
  $('c-a1').textContent = apps.filter(x => !x.done).length || '';
  $('a-need').innerHTML = apps.length ? cap('app', apps, 10) : none('Nothing to approve right now. New ones arrive after the morning run.');
  const subm = upItems().filter(x => ['appr', 'job', 'mail'].includes(x.k));
  $('c-a2').textContent = subm.length || '';
  $('a-up').innerHTML = subm.length ? cap('aup', subm, 8) : none('Nothing being submitted right now.');
  const fnd = listItems(showSkipped ? 'found+' : 'found');
  $('c-a4').textContent = listItems('found').length || '';
  $('a-skt').textContent = showSkipped ? 'Hide skipped' : `Show skipped (${D.all.filter(r => r.status === 'skipped').length})`;
  $('a-skt').setAttribute('aria-pressed', showSkipped);
  $('a-found').innerHTML = fnd.length ? cap('afound', fnd, 12) : none('No found jobs waiting. New ones arrive after each run.');
  const done = listItems('applied').sort((a, b) => String((ALL.get(b.id) || {}).found).localeCompare(String((ALL.get(a.id) || {}).found)));
  $('c-a3').textContent = done.length || '';
  $('a-done').innerHTML = done.length ? cap('adone', done, 8) : none('No confirmed applications yet.');
}

/* ---------- outreach ---------- */
const OTABS = [['todo', 'To do'], ['follow', 'Follow-ups'], ['li', 'LinkedIn requests'], ['waiting', 'Scheduled & waiting'], ['sent', 'Sent'], ['replies', 'Replies'], ['pipe', 'Pipeline']];
function fuHtml(FU) {
  const FL = {you: 'Waiting on you', prepare: 'Claude drafts next', find: 'Claude finds a person', next: 'Find the next person', waiting: 'Sent, waiting'};
  const fc = {}; for (const x of FU) fc[x.step] = (fc[x.step] || 0) + 1;
  return `<p class="lede">Every job you applied to (day 2 to 30) and the next step to reach a person there. Claude finds people for 4 jobs each morning, newest first.</p><div class="fu"><div class="chips">${Object.keys(FL).filter(k => fc[k]).map(k => `<span class="chip">${FL[k]}: <b>${fc[k]}</b></span>`).join('')}</div><table><tbody>${FU.filter(x => x.step !== 'find' || x.today).map(x => `<tr data-open="row" data-oid="${esc(x.id)}" tabindex="0"><td>${esc(x.company)}<div class="lo">${esc(x.title)} · day ${x.days}</div></td><td class="${x.step === 'you' ? 'y' : ''}">${esc(x.step === 'find' ? 'Claude finds a person this morning' : x.why)}${x.who ? `<div class="lo">${esc(x.who)}</div>` : ''}</td></tr>`).join('')}</tbody></table>${fc.find > FU.filter(x => x.step === 'find' && x.today).length ? `<p class="lede" style="padding:10px 0 0">${fc.find - FU.filter(x => x.step === 'find' && x.today).length} more applied jobs wait their turn for a person.</p>` : ''}</div>`;
}
function liGroups() {
  const xs = (D.refs || []).filter(r => !isEmailRef(r)).map(r => ({r, L: liState(r)}));
  const it = ({r, L}, d) => ({k: 'ref', id: r.id, icon: 'in', a: `${r.person} · ${r.company}`, b: forLine(r), d});
  return [
    ['Waiting to accept', 'You sent these. Tap Accepted on the card when they accept.', xs.filter(x => x.L.st === 'sent' && !x.L.stale).sort((a, b) => b.L.sentDays - a.L.sentDays).map(x => it(x, x.L.sentOn ? 'Sent ' + agoTxt(x.L.sentDays) : 'Sent'))],
    ['Accepted: send the message', 'They are contacts now. Open the card, copy the message and send it.', xs.filter(x => x.L.st === 'accepted').map(x => it(x, x.L.nudge ? 'Nudge due' : 'Accepted'))],
    ['To send', 'Not sent yet. Send the connect, then tap Sent connect.', xs.filter(x => x.L.st === 'prepared').map(x => it(x, ''))],
    [`Not accepted in ${CONNECT_DAYS} days`, 'Claude moves these jobs to email or another person on the next morning run.', xs.filter(x => x.L.stale).map(x => it(x, 'Sent ' + agoTxt(x.L.sentDays)))]];
}
function liHtml() {
  const G = liGroups();
  return `<p class="lede">Every LinkedIn connect: who it went to, for which job and when. Email comes first now; LinkedIn is only for people with no public email.</p>` +
    G.map(([l, hint, xs], i) => `<div class="sub">${esc(l)}<b>${xs.length || ''}</b></div>` + (xs.length ? `<p class="lede" style="padding:0 0 6px">${esc(hint)}</p><div class="list">${cap('oli' + i, xs, 10)}</div>` : `<div class="none">None.</div>`)).join('');
}
function pipeHtml() {
  const P2 = D.people, named = P2.filter(p => p.name);
  const pairs = [['Companies', P2.filter(p => !p.name && p.status === 'target').length], ['People found', named.filter(p => p.status === 'found').length],
    ['Ready to send', named.filter(p => ['prepared', 'scheduled'].includes(p.status)).length + (D.refs || []).filter(r => (decisions[r.id] || {}).decision === 'approved').length],
    ['Sent', named.filter(p => ['emailed', 'sent', 'accepted', 'nudged', 'no_reply'].includes(p.status)).length], ['Replied', named.filter(p => ['replied', 'referred'].includes(p.status)).length]];
  const mx = Math.max(1, ...pairs.map(p => p[1]));
  return `<p class="lede">People and studios Claude found and wrote to, from first find to reply.</p><div class="st" style="padding-top:0"><div class="bars">${pairs.map(([l, v]) => `<div class="bar"><span>${esc(l)}</span><span class="tr"><i style="width:${v / mx * 100}%"></i></span><b>${v}</b></div>`).join('')}</div></div>`;
}
function renderOutreach(need, M) {
  const todo = need.filter(x => x.g === 'mail' || x.g === 'li'), waiting = upItems().filter(x => ['ev', 'ref'].includes(x.k));
  const sent = listItems('emails').filter(x => !x.sched), reps = listItems('replies');
  const fuYou = M.FU.filter(x => x.step === 'you').length;
  $('o-kpis').innerHTML = [
    {otab: 'todo', ic: 'mail', l: 'Emails to approve', n: cntG(need, 'mail'), s: 'up to 5 go out a night', hot: 1},
    {otab: 'todo', ic: 'in', l: 'LinkedIn to send', n: cntG(need, 'li'), s: 'you send these yourself', hot: 1},
    {otab: 'follow', ic: 'reply', l: 'Follow-ups', n: M.FU.length, s: fuYou ? `${fuYou} waiting on you` : 'applied jobs, day 2 to 30'},
    {key: 'emails', ic: 'send', l: 'Emails sent', n: M.emailed, s: M.sch.length ? `${M.sch.length} scheduled` : 'from your Gmail'},
    {key: 'replies', ic: 'talk', l: 'Replies', n: M.replies, s: M.rate}].map(tile).join('');
  const c = {todo: todo.filter(x => !x.done).length, follow: M.FU.length, li: liGroups()[0][2].length + liGroups()[1][2].length, waiting: waiting.length, sent: sent.length, replies: reps.length};
  $('o-seg').innerHTML = OTABS.map(([k, l]) => `<button data-otab="${k}" aria-pressed="${oTab === k}">${l}${c[k] ? `<span class="bdg${k === 'todo' ? '' : ' q'}">${c[k]}</span>` : ''}</button>`).join('');
  const title = OTABS.find(x => x[0] === oTab)[1];
  let body = '';
  if (oTab === 'todo') body = [['mail', 'Emails to approve', 'Approve or edit each one; the night run sends it from your Gmail.'], ['li', 'LinkedIn connects to send', 'Copy the note, send the connect on LinkedIn, then tap Sent connect.']].map(([g, l, hint]) => {
    const xs = todo.filter(x => x.g === g), n = xs.filter(x => !x.done).length;
    return `<div class="sub">${esc(l)}<b>${n || ''}</b></div>` + (xs.length ? cap('o' + g, xs, 8) : `<div class="none">None right now.</div>`); }).join('');
  else if (oTab === 'follow') body = fuHtml(M.FU);
  else if (oTab === 'li') body = liHtml();
  else if (oTab === 'waiting') body = waiting.length ? `<p class="lede">Scheduled in your Gmail, follow-ups coming due, and LinkedIn requests waiting to be accepted.</p><div class="list">${cap('owait', waiting, 15)}</div>` : none('Nothing scheduled or waiting.');
  else if (oTab === 'sent') body = sent.length ? `<div class="list">${cap('osent', sent, 15)}</div>` : none('No emails sent yet.');
  else if (oTab === 'replies') body = reps.length ? `<div class="list">${cap('orep', reps, 15)}</div>` : none('No replies yet. Follow-ups go out after 6 days.');
  else body = pipeHtml();
  $('o-body').innerHTML = `<div class="ph"><h2>${esc(title)}</h2></div>${body}`;
}

/* ---------- all jobs ---------- */
function renderJobs() {
  const cnt = standCounts(), active = D.all.filter(r => !['skipped', 'closed'].includes(liveStatus(r))).length;
  $('j-kpis').innerHTML = [
    {fstat: 'all', ic: 'search', l: 'All checked', n: D.all.length, s: 'every job ever found'},
    {fstat: 'active', ic: 'bolt', l: 'Active', n: active, s: 'skipped and closed hidden'},
    {fstat: 'unverified,found,shortlisted', ic: 'clock', l: 'Still checking', n: cnt[6][1], s: 'not scored or prepared yet'},
    {fstat: 'skipped', ic: 'x', l: 'Skipped', n: cnt[7][1], s: 'low score or a filter'},
    {fstat: 'closed', ic: 'pause', l: 'Closed', n: cnt[8][1], s: 'posting gone'}].map(tile).join('');
  $('stackbar').innerHTML = stackHtml(cnt);
  $('legend').innerHTML = cnt.filter(x => x[1]).map(([l, v, c, ss]) => `<button class="fbtn" data-fstat="${ss}" data-fl="${esc(l)}"><span><span class="dot" style="background:${c}"></span>${esc(l)}</span><b>${v}</b></button>`).join('');
}

/* ---------- insights ---------- */
const SUGS = () => (D.learn || {}).suggestions || [];
const sugOpen = () => SUGS().filter(s => { const d = (decisions[s.id] || {}).decision; return (s.status === 'proposed' && !d) || (s.due && !['kept', 'undone'].includes(d)); });
const SURE = {clear: ['Clear pattern', 'auto'], 'early sign': ['Early sign', 'br'], 'a test': ['Worth testing', 'em']};
const sureChip = s => { const [l, c] = SURE[s] || [s, '']; return `<span class="chip ${c}">${esc(l)}</span>`; };
function sugHtml(s) {
  const d = (decisions[s.id] || {}).decision, b = (v, l, c) => `<button class="b ${c || ''}" data-id="${esc(s.id)}" data-d="${v}">${l}</button>`;
  let foot;
  if (s.status === 'active') foot = ['kept', 'undone'].includes(d) ? `<div class="state"><span>${d === 'kept' ? 'Keeping it ✓' : 'Will be undone'}</span></div>` : `<p class="m">${esc(s.progress || '')}</p>` + (s.due ? `<div class="acts">${b('kept', 'Keep it', 'ok')}${b('undone', 'Undo it')}</div>` : `<p class="m">Running since ${esc(fday(s.active_since))}. First check ${esc(fday(s.check_on))}.</p>`);
  else if (d === 'approved' || d === 'skipped') foot = `<div class="state"><span>${d === 'approved' ? 'Approved ✓ Starts with the next run' : 'Not doing this'}</span>${b('', 'Change my mind')}</div>`;
  else foot = `<div class="acts">${b('approved', 'Approve', 'ok')}${b('skipped', 'Not now')}</div>`;
  return `<article class="sug">${sureChip(s.strength)}<h3>${esc(s.title)}</h3><p class="m">${esc(s.why)}</p><p><b>What changes:</b> ${esc(s.change)}</p>${foot}</article>`;
}
function renderLearned() {
  const L = D.learn; if (!L) return;
  const show = SUGS().filter(s => ['proposed', 'active'].includes(s.status)), open = sugOpen().length;
  $('c-sug').textContent = open ? `${open} waiting for you` : '';
  $('sugs').innerHTML = show.map(sugHtml).join('') || none('No suggestions right now. New ones appear when the results point to something.');
  $('lrn').innerHTML = `<div>${L.ready} of ${L.sent} applications are old enough to judge (10 days). ${L.answered} of those got an answer.</div>`
    + L.findings.map(f => `<div>${sureChip(f.sure)}<p>${esc(f.text)}</p></div>`).join('') + L.attention.map(a => `<div><span class="chip br">Needs a look</span><p>${esc(a.text)}</p></div>`).join('')
    + (L.lessons.length ? `<div><b>Lessons from the runs</b>${L.lessons.slice().reverse().slice(0, 6).map(x => `<p>${esc(x.lesson)}</p>`).join('')}</div>` : '');
  $('rej').innerHTML = (L.quick[1] ? `<div>${L.quick[0]} of ${L.quick[1]} rejections came within 3 days. That usually means a first filter, not a close look at your work. Companies rarely say why, so these are possible reasons.</div>` : '')
    + (L.rejections.map(r => `<div><b>${esc(r.company)}</b> · ${esc(r.title)}${r.own ? ' <span class="chip">You applied yourself</span>' : ''}${r.why.filter(w => w[0] !== 'Clue').map(w => `<p>${esc(w[0])}: ${esc(w[1])}</p>`).join('') || '<p>No clear reason in the posting.</p>'}</div>`).join('') || none('No rejections recorded.'));
  const m = L.market, tb = (h, hd, rs) => `<div><h3>${esc(h)}</h3><table><tr>${hd.map(x => `<th>${esc(x)}</th>`).join('')}</tr>${rs}</table></div>`;
  $('c-mkt').textContent = `${m.now} jobs found in the last 7 days, ${m.before} the week before`;
  $('mkt').innerHTML = m.groups.map(g => tb(g.name, ['', 'This week', 'Week before'], g.rows.map(([k, a, b]) => `<tr><td>${esc(k)}</td><td>${a}</td><td class="lo">${b}</td></tr>`).join(''))).join('')
    + tb(`Skills in ${m.read} postings (30 days)`, ['', 'Asked', 'On your resume'], m.skills.slice(0, 14).map(([k, n, h]) => `<tr><td>${esc(k)}</td><td>${n}</td><td class="${h ? 'hi' : 'lo'}">${h ? 'Yes' : 'No'}</td></tr>`).join(''))
    + tb('Outreach', ['', 'Sent', 'Replied'], L.outreach.map(([k, a, b]) => `<tr><td>${esc(k)}</td><td>${a}</td><td class="${b ? 'hi' : 'lo'}">${b}</td></tr>`).join(''));
}
function renderInsights() {
  renderLearned();
  $('i-find').innerHTML = finding() || 'The numbers fill in as applications get answers.';
  const bars = (el, pairs, color, attr) => { const mx = Math.max(1, ...pairs.map(p => p[1]));
    $(el).innerHTML = pairs.map(([l, v]) => `<${attr ? `button class="bar fbtn" ${attr}="${esc(l)}"` : 'div class="bar"'}><span>${esc(l)}</span><span class="tr"><i style="width:${v / mx * 100}%${color ? ';background:' + color : ''}"></i></span><b>${v}</b></${attr ? 'button' : 'div'}>`).join(''); };
  const F = D.funnel || {groups: []}, pct = (a, b) => b ? Math.round(a / b * 100) + '%' : '';
  $('c-work').textContent = F.sent ? `${F.sent} sent · ${F.heard} heard back · ${F.interviews} interview${F.interviews === 1 ? '' : 's'}` : '';
  $('work').innerHTML = F.groups.map(g => `<div><h3>${esc(g.name)}</h3><table><tr><th></th><th>Sent</th><th>Heard back</th><th>Interview</th></tr>${g.rows.map(([l, n, h, iv]) => `<tr><td>${esc(l)}</td><td>${n}</td><td class="${h && n >= 3 && h / n >= F.heard / Math.max(F.sent, 1) * 1.5 ? 'hi' : h ? '' : 'lo'}">${h} <span class="lo">${pct(h, n)}</span></td><td>${iv || ''}</td></tr>`).join('')}</table></div>`).join('');
  const src = {}; for (const r of D.all) src[r.source] = (src[r.source] || 0) + 1;
  bars('sources', Object.entries(src).sort((a, b) => b[1] - a[1]).slice(0, 8), '', 'data-fsrc');
  const sc = D.all.map(r => +r.score).filter(x => x > 0);
  bars('scores', [['85 and up', sc.filter(x => x >= 85).length], ['70 to 84', sc.filter(x => x >= 70 && x < 85).length], ['60 to 69', sc.filter(x => x >= 60 && x < 70).length], ['Under 60', sc.filter(x => x < 60).length]]);
  const live = D.all.filter(r => ['prepared', 'approved', 'scheduled', 'applied', 'interview', 'offer'].includes(liveStatus(r)));
  const autoIds = new Set([...formJobs.filter(j => j.auto).map(j => j.id), ...(D.approved || []).filter(a => a.auto).map(a => a.id)]);
  const emailN = live.filter(r => r.src === 'post:linkedin').length, autoN = live.filter(r => autoIds.has(r.id)).length;
  bars('routes', [['Auto-submit', autoN], ['Your browser', live.length - autoN - emailN], ['By email', emailN]]);
  const first = D.all.map(r => r.found).filter(Boolean).sort()[0] || TODAY, span = Math.min(13, Math.max(6, Math.round((pday(TODAY) - pday(first)) / 864e5)));
  const days = []; for (let i = span; i >= 0; i--) { const d = new Date(); d.setDate(d.getDate() - i); days.push(ymd(d)); }
  const per = days.map(d => [d, D.all.filter(r => r.found === d).length]), mx = Math.max(1, ...per.map(p => p[1]));
  $('perday').innerHTML = per.map(([d, v]) => `<div class="col" title="${esc(fday(d))}: ${v}"><b>${v || ''}</b><i style="height:${v / mx * 78}%"></i><span>${pday(d).getDate()}</span></div>`).join('');
}

/* ---------- activity ---------- */
function renderRuns() {
  const xs = D.runs.slice(0, runsShown);
  let last = '', h = '';
  for (const r of xs) {
    const day = r.t.slice(0, 10);
    if (day !== last) { h += `<div class="day">${esc(rel(day) === fday(day) ? fday(day) : rel(day) + ' · ' + fday(day))}</div>`; last = day; }
    h += `<div class="run" role="button" tabindex="0" data-open="run" data-oid="${esc(r.h)}">${tipIc(r.kind === 'night' ? 'moon' : 'sun', r.kind === 'night' ? 'Night run (your laptop, Chrome browser)' : 'Morning run (cloud)', 'tl')}<span class="tm">${esc(ftime(r.t))}</span><span class="rt" title="${esc(r.text)}">${r.part ? `<b>${esc(r.part)}</b> · ` : ''}${esc(r.text)}</span></div>`;
  }
  $('runs').innerHTML = (h || `<div class="empty">${I('info')}Runs show up here after the next morning run.</div>`)
    + (D.runs.length > runsShown ? `<button class="more" id="morer">Show older</button>` : '');
}
function renderUp() {
  const up = upItems();
  $('c-up').textContent = up.length || '';
  $('up').innerHTML = up.length ? cap('up', up, 12) : `<div class="empty">${I('clock')}Nothing scheduled yet.</div>`;
}
const COLS = [['company', 'Company'], ['title', 'Role'], ['score', 'Score'], ['status', 'Status'], ['source', 'Source', 'hm'], ['found', 'Found', 'hm']];
function renderTable() {
  const q = $('q').value.trim().toLowerCase(), fs = $('fs').value, fsrc = $('fsrc').value;
  let xs = D.all.filter(r => {
    const s = liveStatus(r);
    if (fs === 'active' && ['skipped', 'closed'].includes(s)) return false;
    if (fs !== 'active' && fs !== 'all' && !fs.split(',').includes(s)) return false;
    if (fsrc && r.source !== fsrc) return false;
    return !q || `${r.company} ${r.title} ${r.notes} ${r.src}`.toLowerCase().includes(q);
  });
  const val = (r, k) => k === 'score' ? (+r.score || 0) : k === 'status' ? Object.keys(ST).indexOf(liveStatus(r)) : String(r[k] || '').toLowerCase();
  xs.sort((a, b) => (val(a, sortK) > val(b, sortK) ? 1 : val(a, sortK) < val(b, sortK) ? -1 : 0) * sortDir || (+b.score || 0) - (+a.score || 0));
  $('thead').innerHTML = COLS.map(([k, l, c]) => `<th class="${c || ''}" aria-sort="${sortK === k ? (sortDir > 0 ? 'ascending' : 'descending') : 'none'}"><button data-sort="${k}" data-tip="Sort by ${l.toLowerCase()}" class="tb ${k === 'company' ? 'tl' : ''}">${l}${sortK === k ? I('sort') : ''}</button></th>`).join('');
  $('tbody').innerHTML = xs.map(r => `<tr data-open="row" data-oid="${esc(r.id)}" tabindex="0"><td class="co2">${esc(r.company)}</td><td class="ro">${esc(r.title)}</td><td><span class="pill ${+r.score >= 85 ? 'hi' : +r.score >= 75 ? 'mid' : ''}">${esc(r.score || '–')}</span></td><td>${statTag(liveStatus(r))}</td><td class="n hm">${esc(r.source)}</td><td class="n hm">${esc(fshort(r.found))}</td></tr>`).join('')
    || `<tr><td colspan="6" class="n">No jobs match.</td></tr>`;
  $('c-all').textContent = D.all.length;
  $('tfoot').textContent = `${xs.length} shown` + (fs === 'active' ? ' · skipped and closed hidden' : '');
}
function fillFilters() {
  const ss = Object.keys(ST).filter(s => D.all.some(r => r.status === s));
  $('fs').innerHTML = `<option value="active">Active jobs</option><option value="all">All statuses</option>` + ss.map(s => `<option value="${s}">${ST[s][0]}</option>`).join('');
  const srcs = [...new Set(D.all.map(r => r.source))].sort();
  $('fsrc').innerHTML = `<option value="">All sources</option>` + srcs.map(s => `<option>${esc(s)}</option>`).join('');
  $('i-q').innerHTML = I('search');
  $('dclose').innerHTML = I('x'); $('dback').innerHTML = '<svg class="i" viewBox="0 0 16 16" aria-hidden="true"><path d="M10 3.5 5.5 8l4.5 4.5"/></svg>';
}

/* ---------- jobs found pool (Home pod): approve any job from one drawer ---------- */
function poolGroups() {
  const dec = id => { const d = (decisions[id] || {}).decision; return d === 'approved' && justApproved.has(id) ? '' : d; }, byScore = (a, b) => (+b.score || 0) - (+a.score || 0);
  const ready = D.all.filter(r => r.status === 'prepared' && !['skipped', 'approved'].includes(dec(r.id))).sort(byScore);
  const found = D.all.filter(r => ['found', 'shortlisted', 'unverified'].includes(r.status) && !['skipped', 'approved'].includes(dec(r.id))).sort(byScore);
  const skipped = D.all.filter(r => (r.status === 'skipped' && dec(r.id) !== 'approved') || (FOUND_ST.includes(r.status) && dec(r.id) === 'skipped')).sort(byScore);
  return [['Ready for your Approve', 'Prepared: resume and answers done. Approve and Claude submits it.', ready],
    ['Found, not prepared yet', 'Any score. Approve and Claude prepares and submits it on the next run, no second review.', found],
    ['Skipped', 'Left out by a filter or by you. Approve one to send it anyway.', skipped]];
}
function poolRow(r) {
  const d = (decisions[r.id] || {}).decision, prep = r.status === 'prepared', mail = prep && mailJobs.some(j => j.id === r.id);
  const x = {k: prep ? (mail ? 'mail' : 'job') : 'row', id: r.id, icon: '', a: r.company,
    b: r.skip ? `${r.title} · ${r.skip}` : `${r.title}${r.source ? ' · ' + r.source : ''}`, sc: r.score || '–', done: d === 'approved'};
  const btn = d === 'approved' ? `<button class="b on" data-id="${esc(r.id)}" data-d="" aria-label="Undo approve for ${esc(r.company)}">Approved ✓ · Undo</button>`
    : `<button class="b ok" data-id="${esc(r.id)}" data-d="approved" aria-label="Approve ${esc(r.company)}, ${esc(r.title)}">Approve</button>`;
  return `<div class="prow">${rowHtml(x)}${btn}</div>`;
}
function poolHtml() {
  const G = poolGroups(), tabs = ['Ready to approve', 'Not prepared', 'Skipped'];
  if (poolTab === null) poolTab = G[0][2].length ? 0 : 1;
  const [, sub, xs] = G[poolTab], key = 'pool' + poolTab;
  return `<div class="seg" role="group" aria-label="Jobs found views">${tabs.map((l, i) => `<button data-ptab="${i}" aria-pressed="${poolTab === i}">${l}<span class="bdg${i === 0 && G[0][2].length ? '' : ' q'}">${G[i][2].length}</span></button>`).join('')}</div>`
    + `<p class="lede" style="padding:0 0 8px">${esc(sub)}</p>`
    + (xs.length ? `<div class="list dl">${(showAll[key] ? xs : xs.slice(0, 25)).map(poolRow).join('')}</div>${xs.length > 25 ? `<button class="more" data-all-list="${key}">${showAll[key] ? 'Show less' : `Show all ${xs.length}`}</button>` : ''}`
      : `<div class="empty">${I('info')}None right now.</div>`)
    + `<p class="why" style="margin-top:12px">Tap a job to see everything about it, or Prepare first if you want to see the application before it goes.</p>`;
}

/* ---------- tile lists ---------- */
const LIST_TITLE = {found: 'Jobs found, not approved yet', review: 'To review', approved: 'Approved, being submitted', applied: 'Applied', emails: 'Emails: scheduled and sent', replies: 'Replies', interviews: 'Interviews'};
function listItems(key) {
  const jobRow = (r, d) => ({k: 'row', id: r.id, icon: '', a: r.company, b: r.title, sc: r.score, d});
  if (key === 'review') return needItems().filter(x => !x.done);
  if (key === 'found' || key === 'found+') {
    const sts = key === 'found+' ? FOUND_ST : FOUND_ST.filter(s => s !== 'skipped');
    const dl = {approved: 'Approved', prepare: 'Will prepare', skipped: 'Skipped'};
    return D.all.filter(r => sts.includes(r.status) && (decisions[r.id] || {}).decision !== 'approved')
      .sort((a, b) => (+b.score || 0) - (+a.score || 0) || String(b.found).localeCompare(String(a.found)))
      .map(r => ({k: 'row', id: r.id, icon: '', a: r.company, b: r.skip ? `${r.title} · Skipped: ${r.skip}` : [r.title, (ST[r.status] || [r.status])[0], r.source].filter(Boolean).join(' · '), sc: r.score || '–', d: dl[(decisions[r.id] || {}).decision] || fshort(r.found)}));
  }
  if (key === 'approved') return D.all.filter(r => ['approved', 'scheduled'].includes(liveStatus(r))).map(r => { if (liveStatus(r) === 'scheduled') return jobRow(r, 'Email scheduled'); const a = (D.approved || []).find(x => x.id === r.id);
    return jobRow(r, !a ? 'Next run' : a.email ? 'Tonight' : a.auto ? (WEEKEND ? 'Monday' : 'Next morning') : (dow === 6 ? 'Sunday night' : 'Tonight')); });
  if (key === 'applied') return D.all.filter(r => ['applied', 'interview', 'offer', 'rejected'].includes(liveStatus(r))).map(r => jobRow(r, (ST[liveStatus(r)] || [''])[0]));
  if (key === 'interviews') return D.all.filter(r => ['interview', 'offer'].includes(r.status)).map(r => jobRow(r, ST[r.status][0]));
  if (key === 'emails' || key === 'replies') {
    const kind = key === 'emails' ? 'send' : 'reply', seen = new Set();
    const xs = D.events.filter(e => e.kind === kind).map(e => { seen.add(e.id);
      return {k: 'ev', id: e.id, icon: kind, a: e.text.split(' · ')[0], b: e.text.split(' · ').slice(1).join(' · '), d: !e.date ? '' : kind === 'send' && e.date > TODAY ? 'Goes ' + rel(e.date).replace(/^T/, 't') : fshort(e.date)}; });
    const st = key === 'emails' ? ['emailed', 'replied', 'referred', 'no_reply'] : ['replied', 'referred'];
    for (const p of D.people) if (p.name && (key === 'replies' || p.channel === 'email') && st.includes(p.status) && !seen.has(p.id))
      xs.push({k: 'ev', id: p.id, icon: kind, a: `${p.name} · ${p.company}`, b: p.title, d: ''});
    if (key === 'emails') for (const e of D.events) if (e.kind === 'sched')
      xs.unshift({k: 'ev', id: e.id, icon: 'clock', sched: true, tip: 'Scheduled in your Gmail, not sent yet', a: e.text.split(' · ')[0], b: 'Scheduled · ' + e.text.split(' · ').slice(1).join(' · '), d: e.date >= TODAY ? rel(e.date) : 'Checking'});
    return xs;
  }
  return [];
}

/* ---------- drawer ---------- */
function jobCtx(jobId, title, url) {
  const r = ALL.get(jobId); if (!r && !title) return '';
  const u = url || (r && r.url), t = title || r.title;
  return `<div class="ctx">${I('form')}<span>For ${okUrl(u) ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)}</a>` : `<b>${esc(t)}</b>`}</span>${r ? statTag(liveStatus(r)) : ''}</div>`;
}
function refHtml(r) {
  const left = openMail((D.refs || []).filter(x => x.company === r.company));
  const ctx = r.job ? jobCtx(r.job_id, r.job, r.job_url) : `<div class="ctx">${I(r.id.startsWith('ref-studio-') ? 'studio' : 'user')}<span>${esc(forLine(r).replace(/^./, c => c.toUpperCase()))}</span></div>`;
  return ctx + refCard(r) + (left.length > 1 && left.some(x => x.id === r.id) ? `<div class="acts"><button class="b" data-all="${esc(r.company)}">Approve all ${left.length} emails at ${esc(r.company)}</button></div>` : '');
}
function drawerHtml(k, id) {
  if (k === 'list' && id === 'pool') return ['Jobs found', poolHtml()];
  if (k === 'list') { const xs = listItems(id); return [LIST_TITLE[id] || '', `<div class="list dl">${xs.map(rowHtml).join('') || `<div class="empty">${I('info')}Nothing here yet.</div>`}</div>`]; }
  if (k === 'ref') { const r = (D.refs || []).find(x => x.id === id); return r && [r.company, refHtml(r)]; }
  if (k === 'job') { const j = formJobs.find(x => x.id === id); return j && [j.company, jobCard(j)]; }
  if (k === 'mail') { const j = mailJobs.find(x => x.id === id); return j && [j.company, `<div class="ctx">${I('mail')}<span>${j.followup ? 'Follow-up' : 'Applying by email'} for <b>${esc(j.title)}</b> · from a LinkedIn hiring post</span></div>` + emailCard(j)]; }
  if (k === 'group') return [id, groupCard(id)];
  if (k === 'run') { const r = D.runs.find(x => x.h === id); return r && [`${r.kind === 'night' ? 'Night' : 'Morning'} run · ${fday(r.run)}`, runCard(r)]; }
  if (k === 'appr') { const i = (D.approved || []).findIndex(x => x.id === id); return i >= 0 && [D.approved[i].name.split(' · ')[0], approvedCard(D.approved[i], i)]; }
  if (k === 'ev') { const r = ALL.get(id); if (r) return drawerHtml('row', id); const g = (D.refs || []).find(x => x.id === id || x.id === id + '--followup');
    if (g) return drawerHtml('ref', g.id); const p = D.people.find(x => x.id === id);
    return p && [p.company, `<article class="card">${head(p.company, `${p.name} · ${p.title}`, '@')}<p class="why">Email sent. Claude records the reply here if they answer.</p></article>`]; }
  if (k === 'row') { const r = ALL.get(id); if (!r) return null;
    const s = r.status, fj = formJobs.find(x => x.id === id), mj = mailJobs.find(x => x.id === id), ai = (D.approved || []).findIndex(x => x.id === id);
    if (s === 'prepared' && fj) return [r.company, jobCard(fj)];
    if (s === 'prepared' && mj) return drawerHtml('mail', id);
    if (s === 'approved' && ai >= 0) return [r.company, approvedCard(D.approved[ai], ai)];
    return [r.company, rowCard(r)]; }
  return null;
}
let lastFocus2 = null, stack = [];
function openDrawer(k, id, push) {
  if (!$('drawer').hidden && cur2 && cur2.k === k && cur2.id === id) return;
  if ($('drawer').hidden) { lastFocus2 = document.activeElement; stack = []; }
  else if (push && cur2) stack.push(cur2); else stack = [];
  cur2 = {k, id}; open = {}; renderDrawer(); $('dbody').scrollTop = 0;
  $('drawer').hidden = false; $('scrim').hidden = false; $('dbody').focus({preventScroll: true});
}
function renderDrawer() {
  if (!cur2) return;
  const r = drawerHtml(cur2.k, cur2.id);
  if (!r) { closeDrawer(); return; }
  const y = $('dbody').scrollTop;
  $('dt').textContent = r[0]; $('dbody').innerHTML = r[1]; $('dbody').scrollTop = y;
  $('dback').hidden = !stack.length; if (stack.length) $('dback').dataset.tip = 'Back to ' + (drawerHtml(stack.at(-1).k, stack.at(-1).id) || ['list'])[0];
}
function closeDrawer() { cur2 = null; $('drawer').hidden = true; $('scrim').hidden = true; if (lastFocus2 && lastFocus2.focus) lastFocus2.focus(); }

function render() {
  PDFS = [];
  const need = needItems();
  const M = metrics(need);
  renderTop(); renderNav(need); renderHome(need, M); renderApprove(need, M); renderOutreach(need, M); renderJobs(); renderInsights(); renderRuns(); renderUp(); renderTable(); renderDrawer();
}
function showNote(t) { const n = $('dbnote'); n.textContent = t; n.hidden = !t; }

async function decide(id, decision) {
  if (busy[id]) return;
  if (!db) { showNote('Saving is not available in this view. Open this page on claude.ai while signed in.'); return; }
  busy[id] = true;
  const note = drafts[id] ?? (decisions[id] || {}).note ?? '';
  const prev = decisions[id], at = new Date().toISOString();
  decisions[id] = decision ? {decision, note, at} : {};
  if (decision === 'approved') justApproved.add(id);
  render();
  try {
    if (decision) await db.doc('decisions/' + id).set({decision, note, at});
    else await db.doc('decisions/' + id).delete();
    delete drafts[id];
  } catch (e) { decisions[id] = prev; render(); showNote('Could not save that. Please try again.'); }
  finally { busy[id] = false; }
}
async function refDecide(id, decision) {
  if (busy[id]) return;
  if (!db) { showNote('Saving is not available in this view. Open this page on claude.ai while signed in.'); return; }
  busy[id] = true;
  const prev = decisions[id] || {}, at = new Date().toISOString();
  const note = drafts[id] ?? prev.note ?? '';
  const next = {...prev, decision, note, at, [decision + '_at']: at};
  decisions[id] = next; render();
  try { await db.doc('decisions/' + id).set(next); delete drafts[id]; }
  catch (e) { decisions[id] = prev; render(); showNote('Could not save that. Please try again.'); }
  finally { busy[id] = false; }
}

/* PDF sheet: fetch the blob, draw each page with pdf.js; fall back to an embedded blob URL. */
const V = {box: $('viewer'), t: $('vt'), pages: $('pages'), save: $('vsave')};
let cur = null, lastFocus = null, objUrl = '';
async function openPdf(p) {
  cur = {...p, buf: null}; lastFocus = document.activeElement;
  V.t.textContent = p.title; V.save.hidden = !dl; V.save.textContent = 'Save';
  V.pages.innerHTML = '<p class="vmsg">Opening…</p>'; V.box.hidden = false; document.body.style.overflow = 'hidden';
  $('vclose').focus();
  const mine = cur;
  try {
    const r = await fetch(p.url); if (!r.ok) throw new Error('fetch');
    const buf = await r.arrayBuffer(); if (cur !== mine) return; cur.buf = buf;
    if (!window.pdfjsLib) throw new Error('nolib');
    const doc = await pdfjsLib.getDocument({data: new Uint8Array(buf.slice(0)), isEvalSupported: false}).promise;
    if (cur !== mine) return;
    V.pages.innerHTML = '';
    const W = Math.min(V.pages.clientWidth - 24, 860), dpr = Math.min(window.devicePixelRatio || 1, 2.5);
    for (let n = 1; n <= doc.numPages; n++) {
      const pg = await doc.getPage(n), base = pg.getViewport({scale: 1});
      const vp = pg.getViewport({scale: W / base.width * dpr});
      const c = document.createElement('canvas'); c.width = vp.width; c.height = vp.height; c.style.width = W + 'px';
      c.setAttribute('aria-label', `${p.title}, page ${n}`); V.pages.appendChild(c);
      await pg.render({canvasContext: c.getContext('2d'), viewport: vp}).promise;
      if (cur !== mine) return;
    }
  } catch (e) {
    if (cur !== mine) return;
    if (cur.buf) {
      if (objUrl) URL.revokeObjectURL(objUrl);
      objUrl = URL.createObjectURL(new Blob([cur.buf], {type: 'application/pdf'}));
      V.pages.innerHTML = `<iframe title="${esc(p.title)}" src="${objUrl}"></iframe>`;
    } else V.pages.innerHTML = `<p class="vmsg">Could not open this file here. ${dl ? 'Try Save.' : 'Open the page on claude.ai and try again.'}</p>`;
  }
}
function closePdf() { cur = null; V.box.hidden = true; V.pages.innerHTML = ''; document.body.style.overflow = ''; if (lastFocus) lastFocus.focus(); }
$('vclose').addEventListener('click', closePdf);
V.box.addEventListener('click', e => { if (e.target === V.box) closePdf(); });
V.save.addEventListener('click', async () => {
  if (!dl || !cur) return;
  try {
    const data = cur.buf ? new Blob([cur.buf], {type: 'application/pdf'}) : await fetch(cur.url).then(r => { if (!r.ok) throw 0; return r.blob(); });
    await dl.save({filename: cur.name, data}); V.save.textContent = 'Saved ✓';
  } catch (e) { V.save.textContent = 'Not saved, try again'; }
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') { if (!V.box.hidden) closePdf(); else if (!$('drawer').hidden) closeDrawer(); return; }
  if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('[data-open]') && e.target.tagName !== 'BUTTON') { e.preventDefault(); openDrawer(e.target.dataset.open, e.target.dataset.oid, !!e.target.closest('#drawer')); }
});
document.addEventListener('input', e => { const t = e.target.closest('[data-draft]'); if (t) drafts[t.dataset.draft] = t.value; });
$('q').addEventListener('input', renderTable); $('fs').addEventListener('change', renderTable); $('fsrc').addEventListener('change', renderTable);
$('scrim').addEventListener('click', closeDrawer); $('dclose').addEventListener('click', closeDrawer);
$('dback').addEventListener('click', () => { if (!stack.length) return; cur2 = stack.pop(); open = {}; renderDrawer(); $('dbody').scrollTop = 0; });
document.addEventListener('click', e => {
  const pd = e.target.closest('[data-pdf]');
  if (pd) { openPdf(PDFS[+pd.dataset.pdf]); return; }
  if (e.target.closest('#morer')) { runsShown += 12; renderRuns(); return; }
  const fb = e.target.closest('[data-fstat],[data-fsrc]');
  if (fb) { if (fb.dataset.fstat) { const sel = $('fs'); if (![...sel.options].some(o => o.value === fb.dataset.fstat)) sel.add(new Option(fb.dataset.fl, fb.dataset.fstat)); sel.value = fb.dataset.fstat; $('fsrc').value = ''; }
    else { $('fsrc').value = fb.dataset.fsrc; $('fs').value = 'all'; }
    $('q').value = ''; renderTable(); if (page !== 'jobs') location.hash = 'jobs'; else $('jt').scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'}); return; }
  const ot = e.target.closest('[data-otab]');
  if (ot) { oTab = ot.dataset.otab; render(); if (page !== 'outreach') location.hash = 'outreach'; return; }
  const al = e.target.closest('[data-all-list]');
  if (al) { showAll[al.dataset.allList] = !showAll[al.dataset.allList]; render(); return; }
  const so = e.target.closest('[data-sort]');
  if (so) { const k = so.dataset.sort; sortDir = sortK === k ? -sortDir : (k === 'company' || k === 'title' || k === 'source' ? 1 : -1); sortK = k; renderTable(); return; }
  const c = e.target.closest('[data-copy]');
  if (c) { const t = D.approved[+c.dataset.copy].steps;
    navigator.clipboard.writeText(t).then(() => { copied = 'steps' + c.dataset.copy; render(); }, () => showNote('Copy was blocked here. Open the page on claude.ai and try again.'));
    return; }
  const rc = e.target.closest('[data-rcopy]');
  if (rc) { const r = (D.refs || []).find(x => x.id === rc.dataset.rcopy), k = rc.dataset.k;
    navigator.clipboard.writeText(r.msgs[k]).then(() => { copied = r.id + k; render(); }, () => showNote('Copy was blocked here. Open the page on claude.ai and try again.'));
    return; }
  const m = e.target.closest('[data-more]');
  if (m) { open[m.dataset.more] = !open[m.dataset.more]; renderDrawer(); return; }
  const pt = e.target.closest('[data-ptab]');
  if (pt) { poolTab = +pt.dataset.ptab; renderDrawer(); return; }
  if (e.target.closest('#a-skt')) { showSkipped = !showSkipped; render(); return; }
  const ab = e.target.closest('button[data-all]');
  if (ab) { approveAll(ab.dataset.all); return; }
  const rb = e.target.closest('button[data-rid]');
  if (rb) { refDecide(rb.dataset.rid, rb.dataset.d); return; }
  const b = e.target.closest('button[data-id]');
  if (b) { decide(b.dataset.id, b.dataset.d); return; }
  const o = e.target.closest('[data-open]');
  if (o) openDrawer(o.dataset.open, o.dataset.oid, !!o.closest('#drawer'));
});

fillFilters();
render();
route();
addEventListener('hashchange', route);

(async () => {
  const timer = setTimeout(() => { if (!db) showNote('Connecting… If this stays, open the page on claude.ai while signed in.'); }, 10000);
  try { dl = await claude.use('downloads'); } catch (e) { dl = null; }
  try { db = await claude.use('db'); } catch (e) { db = null; }
  if (!db) { clearTimeout(timer); showNote('Saving is not available in this view. Open this page on claude.ai while signed in.'); return; }
  db.collection('decisions').onSnapshot(snap => {
    clearTimeout(timer); showNote('');
    const next = {}; snap.docs.forEach(d => { next[d.id] = d.data(); });
    decisions = next; render();
  }, () => { clearTimeout(timer); showNote('Could not load saved choices. Reload to try again.'); });
})();
}
</script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js"></script>
</body></html>
"""

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(HTML.replace("__DATA__", data))
print(f"wrote {OUT} ({len(jobs)} to approve, {len(others)} others, {len(runs)} run notes, {len(events)} scheduled)")
