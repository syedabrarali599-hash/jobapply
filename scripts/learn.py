#!/usr/bin/env python3
"""The learning step: what the results say, what the market asks for, what is stuck, and what to change.
No web, no tokens: reads the job, outreach and application files. Runs after every morning and night run.

  python3 scripts/learn.py                 full report (weekly review reads this)
  python3 scripts/learn.py brief           what earlier runs learned, under 25 lines (every run reads it first)
  python3 scripts/learn.py save "<run>"    after a run: store today's numbers in data/learning_log.json, print what changed
  python3 scripts/learn.py lesson <area> "<what happened and what to do next time>"   remember one lesson
  python3 scripts/learn.py decide <sug-id> approved|skipped|kept|undone    record Abrar's tap (never without one)
  python3 scripts/learn.py check           validate data/suggestions.yaml

Honest numbers: an application counts towards a rate only once it is 10+ days old (JUDGE_DAYS), answered or
not (counting quick answers early would flatter the numbers), and jobs Abrar applied to himself before this system (meta.yaml `own_application: true`) never count. A pattern is
"clear" only when chance would rarely produce it, "early sign" when it might, and otherwise "too early to say".

Suggestions live in data/suggestions.yaml. This script and the runs only PROPOSE. A change is made after Abrar taps
Approve on the Insights page (decision doc `sug-<slug>`), see docs/runbook/learning.md.
"""
import collections, csv, json, re, sys
from datetime import date, datetime, timedelta, timezone
from math import comb
from pathlib import Path
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from followups import applied_on, meta, queue, ymd
from jobtext import skip_reason, src_name, title_kind

ROOT = Path(__file__).resolve().parent.parent
IST = timezone(timedelta(hours=5, minutes=30))
LOG, SUG, LES = ROOT / "data/learning_log.json", ROOT / "data/suggestions.yaml", ROOT / "data/lessons.csv"
JUDGE_DAYS = 10
OUT = {"applied", "interview", "rejected", "offer"}
GOOD = {"interview", "offer"}
STATES = {"proposed", "active", "declined", "kept", "undone"}
AREAS = {"applying", "outreach", "sources", "profile", "site", "email", "pipeline"}
INBOX = re.compile(r"^(hr|careers?|jobs?|hello|info|contact|hiring|recruit\w*|talent\w*|resumes?|cv|work|team|apply|people|enquir\w*)\b", re.I)
# word asked for in postings -> (label, words on his resume that cover it)
SKILLS = {r"figma": ("Figma", "figma"), r"design systems?": ("Design systems", "design systems"), r"prototyp": ("Prototyping", "prototyp"),
          r"user research|ux research": ("User research", "ux research"), r"user interviews?": ("User interviews", "user interview"),
          r"usability test": ("Usability testing", "usability testing"), r"wirefram": ("Wireframes", "wirefram"), r"accessib|wcag": ("Accessibility", "accessib"),
          r"\bhtml|\bcss": ("HTML / CSS", "html"), r"\breact\b": ("React", "react"), r"\bframer\b": ("Framer", "framer"), r"\bwebflow\b": ("Webflow", "webflow"),
          r"\bai\b|artificial intelligence|\bllm": ("AI tools or AI products", "claude"), r"motion|micro-?interactions?|after effects": ("Motion / micro-interactions", "lottie"),
          r"illustrator|photoshop|adobe": ("Adobe tools", "photoshop"), r"\bsketch\b": ("Sketch", "sketch"), r"\baxure\b": ("Axure", "axure"), r"\badobe xd\b|\bxd\b": ("Adobe XD", "adobe xd"),
          r"b2b|enterprise": ("B2B / enterprise work", "dashboard"), r"\bmobile\b|\bios\b|\bandroid\b": ("Mobile apps", "ios app"),
          r"\banalytics\b|a/b test|\bmetrics\b": ("Analytics / A/B testing", "a/b"), r"\bagile\b|\bscrum\b|\bjira\b": ("Agile / Jira", "agile")}


def rows(name):
    return list(csv.DictReader(open(ROOT / f"data/{name}.csv", newline="")))


def min_years(s):
    m = re.search(r"\d+", str(s or "").split("(")[0])
    return int(m.group()) if m else None


def by_chance(a, n, b, m):
    """How often luck alone gives the first group a or more of its n, when the rest got b of m (Fisher, one-sided)."""
    k, total = a + b, n + m
    return sum(comb(n, i) * comb(m, k - i) for i in range(a, min(k, n) + 1) if k - i <= m) / comb(total, k) if total and k else 1.0


def verdict(hit, n, rest_hit, rest_n):
    if n >= 8 and rest_n >= 8 and hit + rest_hit >= 3:
        for a, b, c, d, word in ((hit, n, rest_hit, rest_n, "better"), (rest_hit, rest_n, hit, n, "worse")):
            p = by_chance(a, b, c, d)
            if p < .02: return "clear", word
            if p < .12: return "early sign", word
    return "too early to say", ""


def facts(today):
    """One record for each application that really went out."""
    refs = rows("referrals")
    wrote = {r["company"].strip().lower() for r in refs if r["status"] in ("emailed", "sent", "accepted", "nudged", "replied", "referred", "no_reply") and r["name"] and not generic(r)}
    out = []
    for r in rows("jobs"):
        if r["status"] not in OUT: continue
        d = ROOT / "applications" / r["id"]; m = meta(d / "meta.yaml") if (d / "meta.yaml").exists() else {}
        a = applied_on(r); posted, heard = ymd(m.get("posted")), ymd(m.get("heard_on"))
        yrs, age = min_years(r["experience"]), (a - posted).days if posted and a >= posted else None
        lead = ((yaml.safe_load((d / "tailoring.yaml").read_text()) or {}).get("project_order") or ["default order"])[0] if (d / "tailoring.yaml").exists() else "unknown"
        answered = r["status"] != "applied" or bool(m.get("reply"))
        out.append(dict(id=r["id"], company=r["company"], title=r["title"], status=r["status"], applied=a, heard=heard, days=(heard - a).days if heard else None,
                        own=bool(m.get("own_application")), answered=answered, good=r["status"] in GOOD, ready=(today - a).days >= JUDGE_DAYS,
                        gaps=[g if isinstance(g, str) else "; ".join(f"{k}: {v}" for k, v in g.items()) for g in m.get("gaps") or []],
                        said=str(m.get("stated_reason") or ""), stage=str(m.get("stage") or ""), wrote=ymd(m.get("last_sent")), replied=ymd(m.get("reply")), years=yrs, age=age, waiting=(today - a).days,
                        by={"Where the job was found": src_name(r["source"]), "Title": title_kind(r["title"]),
                            "Level in the title": "Senior in the title" if re.search(r"\b(senior|sr)\b", r["title"], re.I) else "No senior in the title",
                            "Years they ask for": "Not stated" if yrs is None else "0 to 2" if yrs < 3 else "3 to 4" if yrs < 5 else "5 or more",
                            "How fresh the post was": "Unknown" if age is None else "0 to 3 days" if age <= 3 else "4 to 14 days" if age <= 14 else "Over 14 days",
                            "Match score": (lambda s: "85 and up" if s >= 85 else "70 to 84" if s >= 70 else "Under 70")(int(r["score"]) if r["score"].isdigit() else 0),
                            "Project shown first": lead, "Also wrote to a named person": "Yes" if r["company"].strip().lower() in wrote else "No"}))
    return out


def generic(r):
    return r["id"].endswith("-desk") or bool(INBOX.match(r["email"].split("@")[0])) if r["email"] else r["id"].endswith("-desk")


def patterns(F):
    ready = [f for f in F if f["ready"] and not f["own"]]
    tables = []
    for name in (F[0]["by"] if F else []):
        g = collections.defaultdict(list)
        for f in ready: g[f["by"][name]].append(f)
        out = []
        for k, xs in g.items():
            rest = [f for f in ready if f["by"][name] != k]
            s, way = verdict(sum(f["answered"] for f in xs), len(xs), sum(f["answered"] for f in rest), len(rest))
            si, wi = verdict(sum(f["good"] for f in xs), len(xs), sum(f["good"] for f in rest), len(rest))
            out.append(dict(k=k, n=len(xs), answered=sum(f["answered"] for f in xs), good=sum(f["good"] for f in xs), sure=s, way=way, sure_iv=si, way_iv=wi,
                            rest_n=len(rest), rest_answered=sum(f["answered"] for f in rest), rest_good=sum(f["good"] for f in rest)))
        tables.append(dict(name=name, rows=sorted(out, key=lambda x: -x["n"])))
    return ready, tables


def why_rejected(f):
    """Possible reasons, surest first. Companies rarely say why, so everything but `said` is a reading of the facts."""
    out = [("They said", f["said"])] if f["said"] else []
    for g in f["gaps"]:
        if re.search(r"degree|b\.?des|master'?s", g, re.I) and re.search(r"must|requires?\b|required", g, re.I) and not re.search(r"not required|preferred", g, re.I):
            out.append(("Likely", "They required a design degree, and yours is in engineering. The pipeline had flagged this before applying.")); break
    if (f["years"] or 0) >= 5: out.append(("Likely", f"They asked for {f['years']}+ years and your resume shows 3. A first filter can stop on that number alone."))
    if (f["age"] or 0) > 14: out.append(("Possible", f"The post was already {f['age']} days old when you applied, so they may have been far along with others."))
    for g in f["gaps"]:
        m = re.search(r"\b(Axure|Sketch|HTML5?|React|hands-on coding|agency)\b", g)
        if m: out.append(("Possible", {"agency": "They wanted product-company experience; yours is at an agency."}.get(m.group(1), f"They asked for {m.group(1)}, which is not on your resume."))); break
    if f["days"] is not None and 0 <= f["days"] <= 3: out.append(("Clue", f"The answer came in {f['days'] or 'under 1'} day{'s' if f['days'] != 1 else ''}. That is usually a first filter, not a close look at your portfolio."))
    return out or [("Unknown", "Nothing in the posting explains it.")]


def ask_text(i):
    """Only what the company asks for: the saved posting, or job.md's requirements section."""
    d = ROOT / "applications" / i
    if (d / "jd.txt").exists(): return (d / "jd.txt").read_text().lower()
    if (d / "job.md").exists():
        m = re.search(r"(?ms)^## (?:Key requirements|Post summary)[^\n]*\n(.*?)(?=^## |\Z)", (d / "job.md").read_text())
        if m: return m.group(1).lower()
    return ""


def market(today):
    J = [dict(r, d=ymd(r["found_on"])) for r in rows("jobs")]
    J = [r for r in J if r["d"]]
    now, before = [[r for r in J if lo <= (today - r["d"]).days < hi] for lo, hi in ((0, 7), (7, 14))]
    def mix(rs, key): return collections.Counter(key(r) for r in rs)
    def years(r):
        y = min_years(r["experience"]); return "Not stated" if y is None else "0 to 2" if y < 3 else "3 to 4" if y < 5 else "5 to 7" if y < 8 else "8 or more"
    groups = [dict(name=n, rows=[[k, mix(now, f)[k], mix(before, f)[k]] for k, _ in (mix(now, f) + mix(before, f)).most_common(7)])
              for n, f in (("Titles", lambda r: title_kind(r["title"])), ("Years asked", years), ("Where found", lambda r: src_name(r["source"])))]
    skipped = collections.Counter(re.sub(r"^Needs \d+(-\d+)?\+? yrs.*", "Asks for too many years", skip_reason(r["notes"], r["score"])) for r in J if r["status"] == "skipped" and (today - r["d"]).days < 14)
    texts = [t for t in (ask_text(r["id"]) for r in J if (today - r["d"]).days < 30) if len(t) > 80]
    resume = (ROOT / "profile/resume.yaml").read_text().lower()
    skills = sorted(([lab, sum(bool(re.search(p, t)) for t in texts), have in resume] for p, (lab, have) in SKILLS.items()), key=lambda x: -x[1])
    pay = []
    for r in J:
        m = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|to|–)\s*(\d+(?:\.\d+)?)\s*(?:lpa|lakh)", r["salary"], re.I)
        if m and (today - r["d"]).days < 30: pay.append((float(m[1]), float(m[2])))
    mid = lambda xs: sorted(xs)[len(xs) // 2] if xs else None
    return dict(now=len(now), before=len(before), groups=groups, skipped=skipped.most_common(6), read=len(texts), skills=[s for s in skills if s[1]],
                pay=dict(n=len(pay), low=mid([p[0] for p in pay]), high=mid([p[1] for p in pay])))


def outreach(today):
    out = {}
    for r in rows("referrals"):
        if r["status"] in ("emailed", "sent", "accepted", "nudged", "replied", "referred", "no_reply", "bounced"):
            k = "LinkedIn message" if r["channel"] == "linkedin" else "Shared inbox (hr@, careers@)" if generic(r) else "Email to a named person"
            a = out.setdefault(k, [k, 0, 0, 0]); a[1] += 1; a[2] += r["status"] in ("replied", "referred"); a[3] += r["status"] == "bounced"
    for r in rows("jobs"):
        if r["source"].startswith("post:") and r["status"] in OUT:
            a = out.setdefault("Email to a hiring post", ["Email to a hiring post", 0, 0, 0]); a[1] += 1
            a[2] += r["status"] in GOOD or bool(meta(ROOT / "applications" / r["id"] / "meta.yaml").get("reply"))
    return sorted(out.values(), key=lambda x: -x[1])


def attention(F, today):
    """Things that went quiet or wait on Abrar: chances lost by nobody noticing."""
    out = []
    for f in F:
        if f["status"] not in GOOD: continue
        log = [ymd(x) for x in re.findall(r"(?m)^- (\d{4}-\d{2}-\d{2})", (ROOT / "applications" / f["id"] / "job.md").read_text())] if (ROOT / "applications" / f["id"] / "job.md").exists() else []
        quiet = (today - max([x for x in log if x and x <= today] or [f["heard"] or f["applied"]])).days
        if f["wrote"] and f["wrote"] >= (f["replied"] or f["heard"] or f["applied"]):  # the ball is with them: say so, never ask Abrar what he did
            wait = (today - f["wrote"]).days
            if wait >= 7: out.append(dict(id=f["id"], text=f"{f['company']}: you last wrote to them on {f['wrote'].day} {f['wrote']:%b} and they have not answered for {wait} days."))
        elif quiet >= 7: out.append(dict(id=f["id"], text=f"{f['company']}: they shortlisted you{' (' + f['stage'] + ')' if f['stage'] else ''}, and nothing has been noted for {quiet} days. Where does it stand?"))
    refs = [r for r in rows("referrals") if r["channel"] == "linkedin" and r["status"] == "prepared"]
    if len(refs) >= 3:
        old = (today - min(ymd(r["last_update"]) or today for r in refs)).days
        out.append(dict(id="linkedin", text=f"{len(refs)} LinkedIn messages are written and waiting for you to send. The oldest has waited {old} days."))
    find = sum(q["step"] == "find" for q in queue(today))
    if find >= 10: out.append(dict(id="people", text=f"{find} companies you applied to have no contact person yet."))
    return out


def suggestions():
    S = (yaml.safe_load(SUG.read_text()) or []) if SUG.exists() else []
    seen = set()
    for s in S:
        bad = [k for k in ("id", "title", "why", "change", "undo", "area", "strength", "status", "created") if not s.get(k)]
        if bad or not re.fullmatch(r"sug-[a-z0-9-]+", s["id"]) or s["status"] not in STATES or s["id"] in seen:
            raise SystemExit(f"data/suggestions.yaml: {s.get('id', '?')} is wrong (missing {bad}, status {s.get('status')}, or a repeated id)")
        if s["status"] == "active" and not (s.get("active_since") and s.get("check_on") and s.get("baseline")):
            raise SystemExit(f"data/suggestions.yaml: {s['id']} is active, so it needs active_since, check_on and baseline")
        seen.add(s["id"])
    return S


def progress(s, F, reach):
    """Before and after an approved change, in one line, and whether there is enough to judge it."""
    since = ymd(s["active_since"])
    if s["area"] == "outreach":
        return f"Now: {reach}. Before: {s['baseline']}.", True
    xs = [f for f in F if not f["own"] and f["applied"] >= since]; r = [f for f in xs if f["ready"]]
    return (f"Since {since}: {len(xs)} sent, {len(r)} old enough to judge, {sum(f['answered'] for f in r)} answered, {sum(f['good'] for f in r)} interviews. Before: {s['baseline']}."), len(r) >= 8


def reach_line(rows_):
    return ", ".join(f"{k.lower()} {b} of {a} replied" for k, a, b, _ in rows_)


def decide(sid, tap):
    """Record what Abrar tapped. The change itself is in force once the suggestion is active: every run reads it in `brief`."""
    S = suggestions(); s = next((x for x in S if x["id"] == sid), None)
    if not s: sys.exit(f"no suggestion {sid}")
    today = datetime.now(IST).date(); st = s["status"]
    if (tap, st) in (("approved", "active"), ("skipped", "declined"), ("kept", "kept"), ("undone", "undone"), ("approved", "kept"), ("approved", "undone")):
        print(f"{sid} is already {st}: nothing to do"); return
    if tap in ("approved", "skipped") and st in ("proposed", "declined"):
        if tap == "skipped": s.update(status="declined", decided=today)
        else:
            d = build(today)
            base = reach_line(d["outreach"]) if s["area"] == "outreach" else f"{d['answered']} of {d['ready']} answered, {d['good']} interviews"
            s.update(status="active", decided=today, active_since=today, check_on=today + timedelta(days=21), baseline=base)
    elif tap in ("kept", "undone") and st == "active": s.update(status=tap, closed=today)
    else: sys.exit(f"{sid} is {st}; {tap} does not fit")
    SUG.write_text(yaml.safe_dump(S, sort_keys=False, allow_unicode=True, width=1000)); suggestions()
    print(f"{sid}: {st} -> {s['status']}" + (f". Do this from now on: {s['change']} First check on {s['check_on']}" if s["status"] == "active" else "")
          + (f". Go back to: {s['undo']}" if tap == "undone" else ". Write it into the runbook as a normal rule" if tap == "kept" else ""))


def lessons():
    return list(csv.DictReader(open(LES, newline=""))) if LES.exists() else []


SAY = {"Where the job was found": "Jobs found on {}", "Title": "{} titles", "Level in the title": "Jobs with {}", "Years they ask for": "Jobs asking for {} years",
       "How fresh the post was": "Posts {} old when you applied", "Match score": "Jobs scored {}", "Project shown first": "Resumes that show {} first",
       "Also wrote to a named person": "Applications where you also wrote to a person ({})"}
PROJECT = {"bmi": "the BMI project", "nike": "the Nike project", "encore": "the Encore project", "website": "the Enspirit website"}


def findings(tables):
    out = []
    for t in tables:
        for r in t["rows"]:
            if r["k"] in ("Unknown", "unknown", "Not stated", "Other sites", "Other titles") : continue
            k = r["k"][0].lower() + r["k"][1:] if t["name"] in ("Level in the title", "How fresh the post was", "Match score", "Also wrote to a named person") else r["k"]
            what = SAY[t["name"]].format(PROJECT.get(k, k)); key = f"{t['name']}: {r['k']}"
            if r["way"]: out.append(dict(text=f"{what} get {'more' if r['way'] == 'better' else 'fewer'} answers: {r['answered']} of {r['n']}, against {r['rest_answered']} of {r['rest_n']} for the rest.", key=key, sure=r["sure"], way=r["way"]))
            elif r["way_iv"]: out.append(dict(text=f"{what} get {'more' if r['way_iv'] == 'better' else 'fewer'} interviews: {r['good']} of {r['n']}, against {r['rest_good']} of {r['rest_n']} for the rest.", key=key, sure=r["sure_iv"], way=r["way_iv"]))
    return sorted(out, key=lambda x: x["sure"] != "clear")


def build(today=None):
    today = today or datetime.now(IST).date()
    F = facts(today); ready, tables = patterns(F)
    rej = [dict(id=f["id"], company=f["company"], title=f["title"], own=f["own"], on=str(f["heard"] or ""), why=why_rejected(f)) for f in sorted(F, key=lambda f: str(f["heard"] or ""), reverse=True) if f["status"] == "rejected"]
    quick = [f for f in F if f["status"] == "rejected" and not f["own"] and f["days"] is not None]
    S = suggestions(); reach = outreach(today)
    for s in S:
        for k in ("created", "decided", "active_since", "check_on", "closed"):
            if s.get(k): s[k] = str(s[k])
        if s["status"] == "active":
            s["progress"], enough = progress(s, F, reach_line(reach)); s["due"] = enough and ymd(s["check_on"]) <= today
    return dict(date=str(today), sent=len(F), ready=len(ready), young=sum(not f["ready"] for f in F), heard=sum(f["answered"] for f in F), interviews=sum(f["good"] for f in F), answered=sum(f["answered"] for f in ready), good=sum(f["good"] for f in ready),
                findings=findings(tables), tables=tables, rejections=rej, quick=[sum(f["days"] <= 3 for f in quick), len(quick)], market=market(today),
                outreach=reach, attention=attention(F, today), suggestions=S, lessons=lessons()[-12:],
                checks=[s["id"] for s in S if s.get("due")])


def show(d, brief=False):
    p = print
    p(f"# Learned so far ({d['date']}): {d['sent']} sent, {d['ready']} old enough to judge, {d['answered']} answered, {d['good']} interviews")
    for f in d["findings"][:4 if brief else 20]: p(f"- [{f['sure']}] {f['text']}")
    act = [s for s in d["suggestions"] if s["status"] == "active"]
    if act: p("Changes Abrar approved (follow them; they never loosen a hard rule):"); [p(f"- {s['id']}: {s['change']}") for s in act]
    if d["checks"]: p("Due for a before/after check (docs/runbook/learning.md): " + ", ".join(d["checks"]))
    if d["lessons"]: p("Lessons from earlier runs:"); [p(f"- ({x['area']}) {x['lesson']}") for x in d["lessons"][-8 if brief else -12:]]
    if d["attention"]: p("Gone quiet or waiting on Abrar:"); [p(f"- {a['text']}") for a in d["attention"]]
    if brief: return
    for t in d["tables"]: p(f"\n{t['name']}: " + " · ".join(f"{r['k']} {r['answered']}/{r['n']}" + (f" ({r['good']} iv)" if r["good"] else "") for r in t["rows"]))
    p(f"\nRejections ({d['quick'][0]} of {d['quick'][1]} came within 3 days):")
    for r in d["rejections"]: p(f"- {r['company']} · {r['title'][:50]}{' · his own earlier application' if r['own'] else ''}: " + " | ".join(f"{a}: {b}" for a, b in r["why"]))
    m = d["market"]; p(f"\nMarket: {m['now']} jobs found in the last 7 days, {m['before']} the week before")
    for g in m["groups"]: p(f"  {g['name']}: " + " · ".join(f"{k} {a} (was {b})" for k, a, b in g["rows"]))
    p("  Skipped because: " + " · ".join(f"{k} {v}" for k, v in m["skipped"]))
    p(f"  Skills in {m['read']} postings read (30 days): " + " · ".join(f"{k} {v}{'' if h else ' [NOT ON RESUME]'}" for k, v, h in m["skills"]))
    if m["pay"]["n"]: p(f"  Pay stated by {m['pay']['n']}: middle range {m['pay']['low']}-{m['pay']['high']} LPA")
    p("Outreach (sent, replied, bounced): " + " · ".join(f"{k} {a}, {b}, {c}" for k, a, b, c in d["outreach"]))
    p("Suggestions: " + (" · ".join(f"{s['id']} [{s['status']}]" for s in d["suggestions"]) or "none"))


def save(d, run):
    log = json.loads(LOG.read_text()) if LOG.exists() else []
    snap = dict(t=datetime.now(IST).strftime("%Y-%m-%d %H:%M"), run=run, sent=d["sent"], ready=d["ready"], heard=d["heard"], interviews=d["interviews"],
                findings=[f"{f['key']} [{f['sure']}, {f['way']}]" for f in d["findings"]],
                emails=sum(x[1] for x in d["outreach"]), replies=sum(x[2] for x in d["outreach"]))
    old = log[-1] if log else None
    if not old: print("first snapshot saved")
    else:
        diff = [f"{k} {old[k]} -> {snap[k]}" for k in ("sent", "heard", "interviews", "emails", "replies") if old.get(k) != snap[k]]
        new, gone = [x for x in snap["findings"] if x not in old["findings"]], [x for x in old["findings"] if x not in snap["findings"]]
        print("changed since last run: " + ("; ".join(diff + ["new pattern: " + x for x in new] + ["no longer holds: " + x for x in gone]) or "nothing"))
    LOG.write_text(json.dumps((log + [snap])[-200:], indent=1, ensure_ascii=False) + "\n")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    if cmd == "lesson":
        if len(sys.argv) != 4 or sys.argv[2] not in AREAS: sys.exit(f"usage: learn.py lesson <{'|'.join(sorted(AREAS))}> \"one line\"")
        text = " ".join(sys.argv[3].split())
        if not 15 <= len(text) <= 240: sys.exit("a lesson is one line of 15 to 240 characters: what happened and what to do next time")
        L = lessons()
        if any(x["lesson"].lower() == text.lower() for x in L): print("already known"); return
        with open(LES, "a", newline="") as f:
            w = csv.writer(f)
            if not L and f.tell() == 0: w.writerow(["date", "area", "lesson"])
            w.writerow([datetime.now(IST).date(), sys.argv[2], text])
        print("lesson saved"); return
    if cmd == "check": print(f"{len(suggestions())} suggestions, all valid"); return
    if cmd == "decide":
        if len(sys.argv) != 4 or sys.argv[3] not in ("approved", "skipped", "kept", "undone"): sys.exit("usage: learn.py decide <sug-id> approved|skipped|kept|undone")
        decide(sys.argv[2], sys.argv[3]); return
    if cmd not in ("report", "brief", "save"): sys.exit(__doc__)
    d = build()
    save(d, sys.argv[2] if len(sys.argv) > 2 else "run") if cmd == "save" else show(d, cmd == "brief")


if __name__ == "__main__":
    main()
