#!/usr/bin/env python3
"""Build the review page (out/review/index.html) from applications/*/ and data/jobs.csv.

  python3 scripts/build_review.py [data/review_assets.json]

Shows only jobs with status `prepared` in data/jobs.csv (plus `found` ones under "Also found").
Each applications/<id>/meta.yaml needs a short `why` line (under ~80 characters).
assets json maps "<job id>/resume.pdf" and "<job id>/cover_letter.pdf" to /_blob/ urls.
Decisions are stored in the artifact's db collection "decisions", one doc per job id:
  {decision: "approved" | "skipped" | "prepare", note: str, at: ISO time}
Email jobs (meta.yaml platform: email, from LinkedIn hiring posts) show as Email cards built from
applications/<id>/email.md (To:/Subject:/Post: lines, then the text under "## Body"). An applied email
job with a followup.md and no followup_sent/reply in meta.yaml shows a follow-up card, doc id "<id>--followup".
Referrals (data/referrals.csv + referrals/<id>/meta.yaml) show in a Referrals section:
  channel email    -> a "Referral email" card ("Studio email" for ref-studio-*, "Agency email" for ref-agency-*) from referrals/<id>/email.md (status prepared; follow-up as above)
  channel linkedin -> profile link, the messages in referrals/<id>/linkedin.md ("## Connection note",
                      "## No note", "## After accept", "## Referral blurb", "## Nudge") with Copy buttons, and
                      Sent / Accepted / Replied / Skip (+ Nudge sent) buttons. Shown while status is prepared,
                      sent, accepted or nudged. Their decision doc keeps <decision>_at times, e.g. accepted_at.
  A company's referral cards sit together under a header; with 2+ undecided emails it offers "Approve all".
  referrals/<id>/meta.yaml `label:` (e.g. "Recruiter email") overrides the card label.
"""
import csv, json, sys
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
            and not m.get("followup_sent") and not m.get("reply"):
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
                job=job.get("title", ""), job_url=job.get("url", ""), why=m.get("why", ""), channel=r["channel"],
                status=r["status"])
    if r["channel"] == "email":
        follow = (r["status"] == "emailed" and (d / "followup.md").exists()
                  and not m.get("followup_sent") and not m.get("reply"))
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
data = json.dumps(dict(jobs=jobs, others=others, approved=approved, refs=refs, total=len(rows), date=date), ensure_ascii=False).replace("<", "\\u003c")

HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Approve job applications</title>
<meta name="claude:search" content="An approval inbox for prepared job applications, hiring-manager emails and referral messages. Each card shows the company and role, a match score badge, a one-line reason, chips for location, years and how it gets submitted, and Approve or Skip. Resumes and cover letters open inside the page; sections for emails, referrals, approved and other finds sit under a sticky bar.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
/* VOICE: an inbox you clear on a phone in a minute; calm, exact, one decision per card.
   IDEA: an approval slip: who, how strong, why, sign or skip.
   PICTURE: the stack of cards itself, each led by company + role with a compact score badge.
   COLOUR and TYPE: aluminium ground, white cards, black ink, orange for score and focus, green for approved; Geist.
   LAYOUT: sticky section bar with counts; one column of cards; actions full width on phones; PDFs open in a sheet. */
:root{color-scheme:light dark;--bg:light-dark(#e9eaec,#111214);--card:light-dark(#fff,#1b1d20);--soft:light-dark(#f3f4f6,#24272b);--ink:light-dark(#111214,#eceef0);--mute:light-dark(#5b6068,#9aa0a8);--line:light-dark(#d9dbdf,#2e3136);--acc:#ff4f00;--accs:light-dark(#fff1e8,#3a2414);--acci:light-dark(#b83800,#ff8a50);--ok:light-dark(#0b7a3b,#4cc38a);--oks:light-dark(#e7f5ec,#14261c);--warn:light-dark(#8a5300,#f0b44c);--warns:light-dark(#fff4dc,#2e2410)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Geist,system-ui,sans-serif;overflow-x:clip}
.wrap{max-width:760px;margin:0 auto;padding:clamp(18px,4vw,36px) max(4vw,12px) 64px}
h1{font-size:clamp(28px,6vw,38px);line-height:1.05;font-weight:700;margin:0 0 6px;text-wrap:balance}
.sub{color:var(--mute);margin:0;font-size:15px}
.note{background:var(--card);border:1px solid var(--acc);border-radius:10px;padding:10px 14px;margin:14px 0 0;font-size:14px}
.nav{position:sticky;top:0;z-index:5;display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;padding:12px 0;margin:8px 0 4px;background:var(--bg)}
.nav::-webkit-scrollbar{display:none}
.nav button{flex:none;font:inherit;font-size:14px;font-weight:500;min-height:38px;padding:0 12px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
.nav button b{display:inline-block;min-width:20px;margin-left:6px;padding:0 6px;border-radius:999px;background:var(--soft);font-weight:600;font-size:13px}
.nav button.hot b{background:var(--acc);color:#fff}
section{scroll-margin-top:68px;margin-top:22px}
h2{font-size:18px;font-weight:600;margin:0 0 4px;display:flex;gap:8px;align-items:baseline}
h2 span{color:var(--mute);font-weight:500;font-size:15px}
.hint{color:var(--mute);font-size:14px;margin:0 0 10px}
.stack{display:grid;gap:10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.card.approved,.card.applied{border-color:var(--ok);box-shadow:inset 4px 0 0 var(--ok)}
.card.skipped{opacity:.55}
.top{display:flex;gap:12px;align-items:flex-start;justify-content:space-between}
.co{font-weight:600;font-size:18px;line-height:1.25}
.role{font-size:15px;color:var(--ink);opacity:.85;line-height:1.35;margin-top:1px}
.score{flex:none;min-width:48px;text-align:center;font-weight:700;font-size:17px;line-height:1;padding:8px 8px 7px;border-radius:10px;background:var(--accs);color:var(--acci)}
.score.hi{background:var(--acc);color:#fff}
.score.icon{background:var(--soft);color:var(--ink);font-size:15px}
.why{color:var(--mute);font-size:14px;margin:6px 0 0}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.chip{font-size:13px;line-height:1;padding:6px 8px;border-radius:6px;background:var(--soft);color:var(--ink);white-space:nowrap}
.chip.auto{background:var(--oks);color:var(--ok);font-weight:600}
.chip.br{background:var(--warns);color:var(--warn);font-weight:600}
.chip.em{background:var(--accs);color:var(--acci);font-weight:600}
.files{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.fb,.fl{display:inline-flex;align-items:center;gap:6px;font:inherit;font-size:14px;font-weight:500;min-height:40px;padding:0 12px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink);text-decoration:none;cursor:pointer}
.fb svg,.fl svg{width:16px;height:16px;flex:none}
.fl.ghost{border-color:transparent;padding:0 6px;color:var(--mute)}
.acts{display:flex;gap:8px;margin-top:14px;flex-wrap:wrap;align-items:center}
button.b{font:inherit;font-size:16px;font-weight:500;min-height:44px;min-width:44px;padding:0 18px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
button.ok{background:var(--ink);color:var(--card);border-color:var(--ink)}
button.on{background:var(--oks);border-color:var(--ok);color:var(--ok)}
.state{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:14px;padding:8px 8px 8px 12px;border-radius:10px;background:var(--oks);color:var(--ok);font-weight:600;font-size:15px}
.state.sk{background:var(--soft);color:var(--mute)}
.state button{min-height:36px;padding:0 12px;font-size:14px}
button:focus-visible,a:focus-visible,input:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
.more{border-top:1px dashed var(--line);margin-top:12px;padding-top:10px;font-size:14px}
.more h3{font-size:13px;margin:10px 0 4px;color:var(--mute);font-weight:600}.more ul{margin:0;padding-left:18px}.more li{margin:0 0 4px}
.more table{width:100%;border-collapse:collapse}.more td{padding:5px 0;border-bottom:1px solid var(--line);vertical-align:top}.more td:first-child{color:var(--mute);width:38%;padding-right:8px}
.more tr.ask td{background:var(--accs)}
input.in{width:100%;font:inherit;font-size:16px;min-height:44px;padding:0 12px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink);margin-top:10px}
.mail{margin-top:12px;border:1px solid var(--line);border-radius:10px;overflow:hidden}
.mail .h{display:grid;grid-template-columns:72px minmax(0,1fr);gap:2px 8px;padding:10px 12px;font-size:14px;background:var(--soft)}
.mail .h span:nth-child(odd){color:var(--mute)}.mail .h span{overflow-wrap:anywhere}
.body{white-space:pre-wrap;padding:12px;font-size:15px;line-height:1.55}
.msg{margin-top:12px;border:1px solid var(--line);border-radius:10px;overflow:hidden}
.msg .h{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:6px 6px 6px 12px;background:var(--soft);font-size:13px;color:var(--mute)}
.msg .h b{color:var(--ink);font-weight:600}
.msg .h button{min-height:36px;padding:0 12px;font-size:14px}
.steps{color:var(--mute);font-size:14px;margin:8px 0 0}
.grp{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:10px 0 -2px;color:var(--mute);font-size:14px}
.grp b{color:var(--ink,inherit);font-size:15px}.grp .b{margin-left:auto}
.empty{background:var(--card);border:1px dashed var(--line);border-radius:14px;padding:18px 16px;color:var(--mute)}
.foot{color:var(--mute);font-size:13px;margin-top:24px}
.viewer{position:fixed;inset:0;z-index:20;background:rgba(10,11,12,.6);display:flex;align-items:stretch;justify-content:center;padding:max(2vh,8px) max(2vw,8px)}
.viewer[hidden]{display:none}
.sheet{background:var(--card);border-radius:14px;width:min(920px,100%);display:flex;flex-direction:column;overflow:hidden}
.vh{display:flex;align-items:center;gap:8px;padding:8px 8px 8px 16px;border-bottom:1px solid var(--line)}
.vh .t{flex:1;font-weight:600;font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.vh button{min-height:40px;padding:0 14px;font-size:15px}
.pages{flex:1;overflow:auto;background:var(--soft);padding:12px;display:flex;flex-direction:column;align-items:center;gap:12px}
.pages canvas{background:#fff;box-shadow:0 1px 6px rgba(0,0,0,.18);border-radius:2px;max-width:100%}
.pages iframe{width:100%;height:100%;border:0;background:#fff}
.vmsg{color:var(--mute);margin:24px 0}
@media(max-width:600px){.acts .b{flex:1}.co{font-size:17px}.card{padding:14px}}
@media(prefers-reduced-motion:no-preference){.card{transition:border-color .2s,box-shadow .2s}}
</style></head><body>
<div class="wrap">
<h1 id="h">Applications to approve</h1>
<p class="sub">Approve and Claude sends it. Skip to drop. Nothing goes out without your tap.</p>
<div class="note" id="dbnote" hidden></div>
<nav class="nav" id="nav" aria-label="Sections"></nav>
<section id="s-jobs"><h2>To approve <span id="c-jobs"></span></h2><div class="stack" id="jobs"></div></section>
<section id="s-mail" hidden><h2>Emails <span id="c-mail"></span></h2><p class="hint">Hiring managers who asked for a portfolio by email. Claude schedules approved ones from your Gmail for a weekday morning.</p><div class="stack" id="mail"></div></section>
<section id="s-refs" hidden><h2>Outreach <span id="c-refs"></span></h2><p class="hint">Recruiters, designers and studios at companies you applied to or want to join. Emails: approve and Claude sends them (5 a day at most). LinkedIn: you send these yourself; copy, paste, then tap what happened.</p><div class="stack" id="refs"></div></section>
<section id="s-appr" hidden><h2>Approved <span id="c-appr"></span></h2><div class="stack" id="appr"></div></section>
<section id="s-others" hidden><h2>Also found <span id="c-others"></span></h2><p class="hint">Weaker fits. Tap Prepare and Claude gets one ready on the next run.</p><div class="stack" id="others"></div></section>
<p class="foot" id="foot"></p>
</div>
<div class="viewer" id="viewer" hidden role="dialog" aria-modal="true" aria-labelledby="vt">
  <div class="sheet"><div class="vh"><div class="t" id="vt"></div><button class="b" id="vsave" hidden>Save</button><button class="b ok" id="vclose">Close</button></div>
  <div class="pages" id="pages"></div></div>
</div>
<script id="data" type="application/json">__DATA__</script>
<script>
{
const D = JSON.parse(document.getElementById('data').textContent);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const okUrl = u => /^https:\/\//.test(u || '') || /^\/_blob\//.test(u || '');
const ICON = {doc: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M4 1.75h5.5L12.25 4.5v9.75H4z"/><path d="M9.25 1.75V4.75h3"/></svg>',
  out: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M9 2.75h4.25V7M13 3 7.5 8.5M11.5 9.5v3.75h-8.75V4.5H6.5"/></svg>'};
const link = (u, t) => okUrl(u) ? `<a class="fl" href="${esc(u)}" target="_blank" rel="noopener">${esc(t)} ${ICON.out}</a>` : '';
let decisions = {}, db = null, dl = null, busy = {}, open = {}, copied = '', saved = {}, PDFS = [];
const mailJobs = D.jobs.filter(j => j.kind === 'email'), formJobs = D.jobs.filter(j => j.kind !== 'email');

function pdf(url, label, name, title) {
  if (!okUrl(url)) return '';
  PDFS.push({url, name, title});
  return `<button class="fb" data-pdf="${PDFS.length - 1}">${ICON.doc}${esc(label)}</button>`;
}
function score(v) {
  const n = +v;
  if (v === '@' ) return '<div class="score icon" aria-label="Email">@</div>';
  if (v === 'in') return '<div class="score icon" aria-label="LinkedIn">in</div>';
  if (v === '✓') return '<div class="score icon" aria-label="Approved">✓</div>';
  return `<div class="score${n >= 85 ? ' hi' : ''}" aria-label="Match score ${esc(v)}">${esc(v)}</div>`;
}
function actions(id, d, labels) {
  if (d.decision === 'approved') return `<div class="state"><span>Approved ✓ Claude takes it from here</span><button class="b" data-id="${esc(id)}" data-d="">Undo</button></div>`;
  if (d.decision === 'skipped') return `<div class="state sk"><span>Skipped</span><button class="b" data-id="${esc(id)}" data-d="">Undo</button></div>`;
  if (d.decision === 'prepare') return `<div class="state"><span>Will prepare on the next run</span><button class="b" data-id="${esc(id)}" data-d="">Undo</button></div>`;
  return `<div class="acts"><button class="b ok" data-id="${esc(id)}" data-d="${labels[1]}">${labels[0]}</button><button class="b" data-id="${esc(id)}" data-d="skipped">Skip</button></div>`;
}
function head(company, role, sc) {
  return `<div class="top"><div><div class="co">${esc(company)}</div><div class="role">${esc(role)}</div></div>${score(sc)}</div>`;
}

function jobCard(j) {
  const d = decisions[j.id] || {};
  const tag = j.auto ? '<span class="chip auto">Auto-submit</span>' : '<span class="chip br">Needs your browser</span>';
  const more = open[j.id] ? `<div class="more">
    <h3>Why you fit</h3><ul>${(j.fit || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
    <h3>Things to know</h3><ul>${(j.gaps || []).map(x => `<li>${esc(x)}</li>`).join('') || '<li>Nothing major.</li>'}</ul>
    ${(j.answers || []).length ? `<h3>Form answers</h3><table>${j.answers.map(([k, v]) => `<tr class="${/^ASK/.test(v) ? 'ask' : ''}"><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join('')}</table>` : ''}
    <input class="in" id="n-${esc(j.id)}" placeholder="Anything to change before applying? (optional)" value="${esc(d.note || '')}" aria-label="Note"></div>` : '';
  return `<article class="card ${esc(d.decision || '')}" id="${esc(j.id)}">${head(j.company, j.title, j.score)}
    <p class="why">${esc(j.why)}</p>
    <div class="chips">${(j.chips || []).map(c => `<span class="chip">${esc(c)}</span>`).join('')}${tag}</div>
    <div class="files">${pdf(j.resume, 'Resume', `Syed_Abrar_Ali_Resume_${j.co}.pdf`, `Resume · ${j.company}`)}${pdf(j.cover, 'Cover letter', `Syed_Abrar_Ali_Cover_Letter_${j.co}.pdf`, `Cover letter · ${j.company}`)}${link(j.url, 'Job post')}<button class="fl ghost" data-more="${esc(j.id)}" aria-expanded="${!!open[j.id]}">${open[j.id] ? 'Hide details' : 'Details'}</button></div>
    ${more}${actions(j.id, d, ['Approve', 'approved'])}</article>`;
}

function emailCard(j) {
  const d = decisions[j.id] || {}, e = j.email || {};
  const label = j.label || (j.followup ? 'Follow-up email' : 'Email');
  const role = j.person ? `${j.person}${j.ptitle ? ' · ' + j.ptitle : ''}` : j.title;
  return `<article class="card ${esc(d.decision || '')}" id="${esc(j.id)}">${head(j.company, role, j.score)}
    <p class="why">${esc(j.why)}</p>
    <div class="chips"><span class="chip em">${esc(label)}</span>${(j.chips || []).map(c => `<span class="chip">${esc(c)}</span>`).join('')}</div>
    <div class="mail"><div class="h"><span>To</span><span>${esc(e.to)}</span><span>Subject</span><span>${esc(e.subject || (j.followup ? 'Reply in the same thread' : ''))}</span></div><div class="body">${esc(e.body)}</div></div>
    <div class="files">${pdf(j.resume, 'Resume attached', `Syed_Abrar_Ali_Resume_${j.co || 'Abrar'}.pdf`, `Resume · ${j.company}`)}${link(e.post, j.linklabel || 'LinkedIn post')}${link(j.job_url, 'Job post')}</div>
    <input class="in" id="n-${esc(j.id)}" placeholder="Change anything in this email? (optional)" value="${esc(d.note || '')}" aria-label="Edit to the email">
    ${actions(j.id, d, [j.followup ? 'Approve follow-up' : 'Approve email', 'approved'])}</article>`;
}

const MSG = {note: 'Connection note', nonote: 'If you connect without a note: first message after they accept', followup: 'After they accept', blurb: 'Blurb for their referral form', nudge: 'Nudge (no reply after 4 days)'};
function liCard(r) {
  const d = decisions[r.id] || {}, st = d.decision || r.status || 'prepared';
  const days = d.accepted_at ? (Date.now() - Date.parse(d.accepted_at)) / 864e5 : 0, nudge = st === 'accepted' && days >= 4;
  const show = st === 'prepared' ? ['note', 'nonote'] : st === 'accepted' ? ['followup', 'blurb'].concat(nudge ? ['nudge'] : []) : [];
  const state = {prepared: 'Send a connection request with this note (or without one), then tap Sent.', sent: 'Waiting for them to accept. Tap Accepted when they do.',
    accepted: nudge ? 'No reply after 4 days: send the nudge once, then tap Nudge sent.' : 'They accepted: send the message with the blurb, then wait for a reply.',
    nudged: 'Nudge sent. Tap Replied if they answer.', replied: 'They replied ✓ Add a note if they referred you.', skipped: 'Skipped.'}[st] || '';
  const msgs = show.filter(k => r.msgs[k]).map(k => `<div class="msg"><div class="h"><span><b>${MSG[k]}</b> · ${r.msgs[k].length} chars</span><button class="b" data-rcopy="${esc(r.id)}" data-k="${k}">${copied === r.id + k ? 'Copied ✓' : 'Copy'}</button></div><div class="body">${esc(r.msgs[k])}</div></div>`).join('');
  const b = (dec, label) => `<button class="b${st === dec ? ' on' : ''}" data-rid="${esc(r.id)}" data-d="${dec}">${st === dec ? label + ' ✓' : label}</button>`;
  return `<article class="card ${st === 'skipped' ? 'skipped' : st === 'replied' ? 'approved' : ''}" id="${esc(r.id)}">${head(r.company, `${r.person} · ${r.title}`, 'in')}
    <p class="why">${esc(r.why)}</p>
    <div class="chips"><span class="chip br">You send this on LinkedIn</span></div>
    <div class="files">${link(r.profile, 'Their profile')}${link(r.job_url, 'Job post')}</div>
    <p class="steps">${state}</p>${msgs}
    <div class="acts">${b('sent', 'Sent')}${b('accepted', 'Accepted')}${nudge || st === 'nudged' ? b('nudged', 'Nudge sent') : ''}${b('replied', 'Replied')}${b('skipped', 'Skip')}</div>
    <input class="in" id="n-${esc(r.id)}" placeholder="Note for Claude, e.g. 'referred me'" value="${esc(d.note || '')}" aria-label="Note"></article>`;
}
const refCard = r => r.kind === 'email' ? emailCard(r) : liCard(r);
const openMail = xs => xs.filter(r => r.kind === 'email' && !(decisions[r.id] || {}).decision);
function refGroups(refs) {
  const g = new Map();
  for (const r of refs) { if (!g.has(r.company)) g.set(r.company, []); g.get(r.company).push(r); }
  return [...g];
}
function fillRefs(refs) {
  const box = document.getElementById('refs');
  box.innerHTML = refGroups(refs).map(([co, xs]) => {
    const jobs = [...new Set(xs.map(r => r.job).filter(Boolean))], left = openMail(xs);
    const hdr = xs.length > 1 ? `<div class="grp"><b>${esc(co)}</b><span>${jobs.length ? 'for ' + esc(jobs.join(', ')) + ' · ' : ''}${xs.length} people</span>${left.length > 1 ? `<button class="b ok" data-all="${esc(co)}">Approve all ${left.length} emails</button>` : ''}</div>` : '';
    return hdr + xs.map(refCard).join('');
  }).join('');
  document.getElementById('s-refs').hidden = !refs.length;
}
async function approveAll(co) {
  const xs = openMail((D.refs || []).filter(r => r.company === co));
  for (const r of xs) await decide(r.id, 'approved');
}

function otherCard(o) {
  const d = decisions[o.id] || {};
  return `<article class="card ${esc(d.decision === 'prepare' ? 'approved' : d.decision || '')}">${head(o.company, o.title, o.score)}
    <p class="why">${esc(o.why)}</p><div class="files">${link(o.url, 'Job post')}</div>${actions(o.id, d, ['Prepare', 'prepare'])}</article>`;
}

function approvedCard(a, i) {
  const dd = decisions[a.id] || {}, sent = dd.decision === 'applied';
  const [co, ...rest] = String(a.name).split(' · ');
  if (a.email) return `<article class="card approved">${head(co, rest.join(' · '), '@')}
    <p class="why">${sent ? 'Scheduled from your Gmail ✓' : `Claude schedules this to ${esc(a.to)} from your Gmail on the next night run. Nothing to do.`}</p>
    <div class="files">${link(a.url, 'LinkedIn post')}</div></article>`;
  if (a.auto) {
    const ask = !sent && a.asks.length ? `<p class="steps">Claude submits this after you answer ${a.asks.length > 1 ? 'these' : 'this'} (one or two real sentences):</p>${a.asks.map(q => `<p class="why"><b>${esc(q)}</b></p>`).join('')}
      <input class="in" id="n-${esc(a.id)}" placeholder="Your answer" value="${esc(dd.note || '')}" aria-label="Your answer">
      <div class="acts"><button class="b ok" data-id="${esc(a.id)}" data-d="approved">${dd.note ? 'Saved ✓' : 'Save answer'}</button></div>` : '';
    const state = sent ? 'Submitted by Claude ✓' : a.asks.length && !dd.note ? 'Waiting for your answer' : 'Claude submits this on the next run. Nothing to do.';
    return `<article class="card approved">${head(co, rest.join(' · '), '✓')}<div class="chips"><span class="chip auto">Auto-submit</span></div>
      <p class="why">${state}</p>${ask}<div class="files">${link(a.url, 'Job post')}</div></article>`;
  }
  const rn = `Syed_Abrar_Ali_Resume_${a.co}.pdf`, cn = `Syed_Abrar_Ali_Cover_Letter_${a.co}.pdf`;
  const self = open['self' + a.id];
  return `<article class="card ${sent ? 'applied' : 'approved'}">${head(co, rest.join(' · '), '✓')}<div class="chips"><span class="chip br">Night run · your Dia browser</span></div>
    <p class="why">${sent ? 'Submitted ✓' : 'Claude submits this in your Dia browser on the next night run (weekdays and Sunday night). Nothing to do. If it needs you (captcha, sign-in), you get a phone alert.'}</p>
    <div class="files">${pdf(a.resume, 'Resume', rn, `Resume · ${co}`)}${pdf(a.cover, 'Cover letter', cn, `Cover letter · ${co}`)}${link(a.url, 'Job post')}${sent ? '' : `<button class="fl ghost" data-more="self${esc(a.id)}" aria-expanded="${!!self}">${self ? 'Hide' : 'Do it yourself'}</button>`}</div>
    ${self && !sent ? `<p class="steps">Only if you'd rather apply yourself: copy the steps, paste them into Claude in Chrome, check and submit, then tap Submitted so the night run skips it.</p>` : ''}
    <div class="acts">${self && a.steps && !sent ? `<button class="b ok" data-copy="${i}">${copied === 'steps' + i ? 'Copied ✓' : 'Copy steps'}</button>` : ''}${sent ? `<button class="b on" data-id="${esc(a.id)}" data-d="approved">Submitted ✓ · Undo</button>` : `<button class="b" data-id="${esc(a.id)}" data-d="applied">I submitted it myself</button>`}</div></article>`;
}

function fill(key, items, fn, empty) {
  const box = document.getElementById(key);
  box.innerHTML = items.map(fn).join('') || (empty ? `<div class="empty">${empty}</div>` : '');
  document.getElementById('s-' + key).hidden = !items.length && !empty;
}
function render() {
  PDFS = [];
  const undecided = xs => xs.filter(j => !(decisions[j.id] || {}).decision).length;
  const left = undecided(formJobs), mleft = undecided(mailJobs), refs = D.refs || [];
  const total = left + mleft + refs.filter(r => r.kind === 'email' && !(decisions[r.id] || {}).decision).length;
  document.getElementById('h').textContent = D.jobs.length || refs.length ? (total ? `${total} to approve` : 'All done for today') : 'Nothing to approve today';
  fill('jobs', formJobs, jobCard, 'New matches appear here after the next daily run.');
  fill('mail', mailJobs, emailCard); fillRefs(refs);
  fill('appr', D.approved || [], approvedCard); fill('others', D.others, otherCard);
  const counts = {jobs: [formJobs.length, left], mail: [mailJobs.length, mleft], refs: [refs.length, 0], appr: [(D.approved || []).length, 0], others: [D.others.length, 0]};
  const names = {jobs: 'To approve', mail: 'Emails', refs: 'Outreach', appr: 'Approved', others: 'Also found'};
  document.getElementById('nav').innerHTML = Object.keys(names).filter(k => counts[k][0]).map(k =>
    `<button data-go="${k}" class="${counts[k][1] ? 'hot' : ''}">${names[k]}<b>${counts[k][1] || counts[k][0]}</b></button>`).join('');
  for (const k in counts) document.getElementById('c-' + k).textContent = counts[k][1] ? `${counts[k][1]} left of ${counts[k][0]}` : counts[k][0] || '';
  document.getElementById('foot').textContent = `Batch of ${D.date} · ${D.total} jobs checked so far. Only strong Hyderabad and remote-India matches are listed.`;
}

function showNote(t) { const n = document.getElementById('dbnote'); n.textContent = t; n.hidden = !t; }

async function decide(id, decision) {
  if (busy[id]) return;
  if (!db) { showNote('Saving is not available in this view. Open this page on claude.ai while signed in.'); return; }
  busy[id] = true;
  const note = (document.getElementById('n-' + id) || {}).value ?? (decisions[id] || {}).note ?? '';
  const prev = decisions[id], at = new Date().toISOString();
  decisions[id] = decision ? {decision, note, at} : {};
  render();
  try {
    if (decision) await db.doc('decisions/' + id).set({decision, note, at});
    else await db.doc('decisions/' + id).delete();
  } catch (e) { decisions[id] = prev; render(); showNote('Could not save that. Please tap again.'); }
  finally { busy[id] = false; }
}
async function refDecide(id, decision) {
  if (busy[id]) return;
  if (!db) { showNote('Saving is not available in this view. Open this page on claude.ai while signed in.'); return; }
  busy[id] = true;
  const prev = decisions[id] || {}, at = new Date().toISOString();
  const note = (document.getElementById('n-' + id) || {}).value ?? prev.note ?? '';
  const next = {...prev, decision, note, at, [decision + '_at']: at};
  decisions[id] = next; render();
  try { await db.doc('decisions/' + id).set(next); }
  catch (e) { decisions[id] = prev; render(); showNote('Could not save that. Please tap again.'); }
  finally { busy[id] = false; }
}

/* PDF sheet: fetch the blob, draw each page with pdf.js; fall back to an embedded blob URL. */
const V = {box: document.getElementById('viewer'), t: document.getElementById('vt'), pages: document.getElementById('pages'), save: document.getElementById('vsave')};
let cur = null, lastFocus = null, objUrl = '';
async function openPdf(p) {
  cur = {...p, buf: null}; lastFocus = document.activeElement;
  V.t.textContent = p.title; V.save.hidden = !dl; V.save.textContent = 'Save';
  V.pages.innerHTML = '<p class="vmsg">Opening…</p>'; V.box.hidden = false; document.body.style.overflow = 'hidden';
  document.getElementById('vclose').focus();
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
document.getElementById('vclose').addEventListener('click', closePdf);
V.box.addEventListener('click', e => { if (e.target === V.box) closePdf(); });
document.addEventListener('keydown', e => { if (e.key === 'Escape' && !V.box.hidden) closePdf(); });
V.save.addEventListener('click', async () => {
  if (!dl || !cur) return;
  try {
    const data = cur.buf ? new Blob([cur.buf], {type: 'application/pdf'}) : await fetch(cur.url).then(r => { if (!r.ok) throw 0; return r.blob(); });
    await dl.save({filename: cur.name, data}); V.save.textContent = 'Saved ✓';
  } catch (e) { V.save.textContent = 'Not saved, tap again'; }
});

document.addEventListener('click', e => {
  const pd = e.target.closest('[data-pdf]');
  if (pd) { openPdf(PDFS[+pd.dataset.pdf]); return; }
  const go = e.target.closest('[data-go]');
  if (go) { document.getElementById('s-' + go.dataset.go).scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'}); return; }
  const c = e.target.closest('[data-copy]');
  if (c) { const t = D.approved[+c.dataset.copy].steps;
    navigator.clipboard.writeText(t).then(() => { copied = 'steps' + c.dataset.copy; render(); }, () => showNote('Copy was blocked here. Open the page on claude.ai and try again.'));
    return; }
  const rc = e.target.closest('[data-rcopy]');
  if (rc) { const r = (D.refs || []).find(x => x.id === rc.dataset.rcopy), k = rc.dataset.k;
    navigator.clipboard.writeText(r.msgs[k]).then(() => { copied = r.id + k; render(); }, () => showNote('Copy was blocked here. Open the page on claude.ai and try again.'));
    return; }
  const m = e.target.closest('[data-more]');
  if (m) { open[m.dataset.more] = !open[m.dataset.more]; render(); return; }
  const ab = e.target.closest('button[data-all]');
  if (ab) { approveAll(ab.dataset.all); return; }
  const rb = e.target.closest('button[data-rid]');
  if (rb) { refDecide(rb.dataset.rid, rb.dataset.d); return; }
  const b = e.target.closest('button[data-id]');
  if (b) decide(b.dataset.id, b.dataset.d);
});

render();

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
print(f"wrote {OUT} ({len(jobs)} to approve, {len(others)} others)")
