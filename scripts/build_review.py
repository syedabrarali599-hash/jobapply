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
  channel email    -> a "Referral email" card from referrals/<id>/email.md (status prepared; follow-up as above)
  channel linkedin -> profile link, the messages in referrals/<id>/linkedin.md ("## Connection note",
                      "## No note", "## After accept", "## Referral blurb", "## Nudge") with Copy buttons, and
                      Sent / Accepted / Replied / Skip (+ Nudge sent) buttons. Shown while status is prepared,
                      sent, accepted or nudged. Their decision doc keeps <decision>_at times, e.g. accepted_at.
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
                         label="Referral follow-up" if follow else "Referral email", email=e,
                         title=f'{r["name"]} ({r["title"]})', score="@", linklabel="Their LinkedIn",
                         resume="" if follow else assets.get(f'{r["id"]}/resume.pdf', "")))
    elif r["channel"] == "linkedin" and r["status"] in ("prepared", "sent", "accepted", "nudged"):
        sec = read_sections(d / "linkedin.md") if (d / "linkedin.md").exists() else {}
        refs.append(dict(base, msgs={v: sec.get(k, "") for k, v in LI_KEYS.items()}))

date = max((r["found_on"] for r in rows), default="")
data = json.dumps(dict(jobs=jobs, others=others, approved=approved, refs=refs, total=len(rows), date=date), ensure_ascii=False).replace("<", "\\u003c")

HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Approve job applications</title>
<meta name="claude:search" content="A short approval list for prepared job applications: one line per job with a match score, the company and role, a one-line reason, and Approve and Skip buttons. Details, tailored resume, cover letter and form answers open on demand. Works like an approval inbox.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&display=swap" rel="stylesheet">
<style>
/* VOICE: an inbox you clear in a minute; one line per decision.
   IDEA: an approval slip: score, who, why, sign or skip.
   PICTURE: the list itself, each row led by a large score with an orange bar for its strength.
   COLOUR and TYPE: aluminium ground, black ink, orange for score; Geist 500 + Geist.
   LAYOUT: count as the title, rows with buttons on the right; stacks on phones, details fold away. */
:root{color-scheme:light dark;--bg:light-dark(#e9eaec,#141517);--card:light-dark(#fff,#1d1f22);--ink:light-dark(#111214,#eceef0);--mute:light-dark(#5b6068,#9aa0a8);--line:light-dark(#d6d8dc,#2e3136);--acc:#ff4f00;--ok:light-dark(#0b7a3b,#4cc38a);--ask:light-dark(#fff1e8,#3a2414)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Geist,system-ui,sans-serif;overflow-x:clip}
.wrap{max-width:820px;margin:0 auto;padding:clamp(20px,4vw,40px) max(4vw,12px) 56px}
h1{font-size:clamp(28px,6vw,40px);line-height:1.05;font-weight:600;margin:0 0 6px}
.sub{color:var(--mute);margin:0 0 18px;font-size:15px}
.note{background:var(--card);border:1px solid var(--acc);border-radius:10px;padding:10px 14px;margin:0 0 14px;font-size:14px}
.list{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden}
.row{display:grid;grid-template-columns:56px minmax(0,1fr) auto;gap:4px 14px;align-items:center;padding:14px 16px;border-top:1px solid var(--line)}
.row:first-child{border-top:0}
.row.approved{background:light-dark(#eef8f2,#16251d)}.row.skipped{opacity:.55}
.sc{font-size:26px;font-weight:600;line-height:1}.sc i{display:block;height:4px;margin-top:6px;border-radius:2px;background:var(--line);overflow:hidden}.sc i b{display:block;height:100%;background:var(--acc)}
.who{font-weight:600;font-size:17px;line-height:1.25}.who span{color:var(--mute);font-weight:500}
.why{color:var(--mute);font-size:14px;margin-top:2px}
.links{display:flex;flex-wrap:wrap;gap:4px 14px;margin-top:6px;font-size:14px}
.links a,.links button.lk{color:var(--ink);text-decoration:underline;text-underline-offset:3px;background:none;border:0;padding:0;min-height:28px;font:inherit;font-size:14px;cursor:pointer}
.btns{display:flex;gap:8px;align-items:center}
button.b{font:inherit;font-size:16px;font-weight:500;min-height:44px;min-width:44px;padding:0 16px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
button.ok{background:var(--ink);color:var(--card);border-color:var(--ink)}
.done{font-size:14px;font-weight:600;color:var(--ok)}.done.sk{color:var(--mute)}
button:focus-visible,a:focus-visible,input:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
.more{grid-column:2/-1;border-top:1px dashed var(--line);margin-top:8px;padding-top:10px;font-size:14px}
.more h3{font-size:13px;margin:8px 0 4px}.more ul{margin:0;padding-left:18px}.more li{margin:0 0 4px}
.more table{width:100%;border-collapse:collapse;margin-top:4px}.more td{padding:4px 0;border-bottom:1px solid var(--line);vertical-align:top}.more td:first-child{color:var(--mute);width:42%;padding-right:8px}
.more tr.ask td{background:var(--ask)}
.tag{display:inline-block;font-size:12px;font-weight:600;color:var(--acc);border:1px solid var(--acc);border-radius:6px;padding:0 6px;margin-right:4px;vertical-align:2px}
.msg{margin:10px 0 0}.msg .body{margin:4px 0 6px}
.more.mail td:first-child{width:22%}.body{white-space:pre-wrap;background:var(--bg);border-radius:8px;padding:10px 12px;margin:10px 0 6px;font-size:15px}
.more input{width:100%;font:inherit;font-size:16px;min-height:44px;padding:0 12px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink);margin-top:8px}
h2{font-size:18px;margin:28px 0 8px;font-weight:600}
.empty{padding:22px 16px;color:var(--mute)}
.foot{color:var(--mute);font-size:13px;margin-top:20px}
@media(max-width:600px){.row{grid-template-columns:44px minmax(0,1fr)}.sc{font-size:22px}.btns{grid-column:1/-1}.btns .b{flex:1}.more{grid-column:1/-1}}
</style></head><body>
<div class="wrap">
<h1 id="h">Applications to approve</h1>
<p class="sub">Tap Approve to send, Skip to drop. Claude applies only to approved jobs.</p>
<div class="note" id="dbnote" hidden></div>
<div class="list" id="jobs"></div>
<h2 id="rh" hidden>Referrals</h2>
<p class="sub" id="rsub" hidden>Emails: approve and Claude sends them from your Gmail. LinkedIn: you send these yourself; copy, paste, then tap what happened.</p>
<div class="list" id="refs" hidden></div>
<h2 id="ah" hidden>Approved</h2>
<div class="list" id="appr" hidden></div>
<h2 id="oh" hidden>Also found (weaker fit)</h2>
<div class="list" id="others" hidden></div>
<p class="foot" id="foot"></p>
</div>
<script id="data" type="application/json">__DATA__</script>
<script>
{
const D = JSON.parse(document.getElementById('data').textContent);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const okUrl = u => /^https:\/\//.test(u || '') || /^\/_blob\//.test(u || '');
const link = (u, t) => okUrl(u) ? `<a href="${esc(u)}" target="_blank" rel="noopener">${t}</a>` : '';
let decisions = {}, db = null, busy = {}, open = {}, copied = -1, dl = null, saved = {};

function btns(id, d, labels) {
  if (d.decision === 'approved') return `<span class="done">Approved</span><button class="b" data-id="${esc(id)}" data-d="">Undo</button>`;
  if (d.decision === 'skipped') return `<span class="done sk">Skipped</span><button class="b" data-id="${esc(id)}" data-d="">Undo</button>`;
  if (d.decision === 'prepare') return `<span class="done">Will prepare</span><button class="b" data-id="${esc(id)}" data-d="">Undo</button>`;
  return `<button class="b ok" data-id="${esc(id)}" data-d="${labels[0][1]}">${labels[0][0]}</button><button class="b" data-id="${esc(id)}" data-d="skipped">Skip</button>`;
}

function emailRow(j) {
  const d = decisions[j.id] || {}, e = j.email || {};
  return `<div class="row ${esc(d.decision || '')}" id="${esc(j.id)}">
    <div class="sc">${esc(j.score)}<i><b style="width:${Math.max(0, Math.min(100, +j.score || 0))}%"></b></i></div>
    <div><div class="who"><span class="tag">${esc(j.label || (j.followup ? 'Follow-up' : 'Email'))}</span> ${esc(j.company)} <span>· ${esc(j.title)}</span></div><div class="why">${esc(j.why)}</div>
      <div class="links">${link(e.post, j.linklabel || 'LinkedIn post')}${link(j.job_url, 'Job post')}${link(j.resume, 'Resume attached')}</div></div>
    <div class="btns">${btns(j.id, d, [[j.followup ? 'Approve follow-up' : 'Approve email', 'approved']])}</div>
    <div class="more mail"><table><tr><td>To</td><td>${esc(e.to)}</td></tr><tr><td>Subject</td><td>${esc(e.subject || (j.followup ? 'Re: your first email (same thread)' : ''))}</td></tr></table>
      <div class="body">${esc(e.body)}</div>
      <div class="why">Claude schedules it from your Gmail for the next weekday morning, after you approve.</div>
      <input id="n-${esc(j.id)}" placeholder="Change anything in this email? (optional)" value="${esc(d.note || '')}" aria-label="Edit to the email"></div></div>`;
}

const MSG = {note: 'Connection note', nonote: 'If you send without a note: first message after they accept', followup: 'After they accept', blurb: 'Blurb they can paste into the referral form', nudge: 'Nudge (no reply after 4 days)'};
function refState(r) {
  const d = decisions[r.id] || {};
  const st = d.decision || r.status || 'prepared';
  const days = d.accepted_at ? (Date.now() - Date.parse(d.accepted_at)) / 864e5 : 0;
  return {d, st, nudge: st === 'accepted' && days >= 4};
}
function liRow(r) {
  const {d, st, nudge} = refState(r);
  const show = st === 'prepared' ? ['note', 'nonote'] : st === 'accepted' ? ['followup', 'blurb'].concat(nudge ? ['nudge'] : []) : [];
  const state = {prepared: 'Send a connection request with this note (or without one), then tap Sent.',
    sent: 'Waiting for them to accept. Tap Accepted when they do.',
    accepted: nudge ? 'No reply after 4 days: send the nudge once, then tap Nudge sent.' : 'They accepted: send the message below with the blurb, then wait for a reply.',
    nudged: 'Nudge sent. Tap Replied if they answer.', replied: 'They replied ✓ Add a note if they referred you.', skipped: 'Skipped.'}[st] || '';
  const msgs = show.filter(k => r.msgs[k]).map(k => `<div class="msg"><div class="why"><b>${MSG[k]}</b> · ${r.msgs[k].length} characters</div>
    <div class="body">${esc(r.msgs[k])}</div><button class="b" data-rcopy="${esc(r.id)}" data-k="${k}">${copied === r.id + k ? 'Copied ✓' : 'Copy'}</button></div>`).join('');
  const b = (dec, label) => `<button class="b${st === dec ? ' ok' : ''}" data-rid="${esc(r.id)}" data-d="${dec}">${st === dec ? label + ' ✓' : label}</button>`;
  return `<div class="row ${st === 'skipped' ? 'skipped' : ''}" id="${esc(r.id)}"><div class="sc" style="font-size:18px">in</div>
    <div><div class="who"><span class="tag">LinkedIn</span> ${esc(r.person)} <span>· ${esc(r.title)} at ${esc(r.company)}</span></div>
      <div class="why">${esc(r.why)}</div><div class="links">${link(r.profile, 'Their profile')}${link(r.job_url, 'Job post')}</div></div>
    <div></div>
    <div class="more"><div class="why">${state}</div>${msgs}
      <div class="btns" style="flex-wrap:wrap;margin-top:10px">${b('sent', 'Sent')}${b('accepted', 'Accepted')}${nudge || st === 'nudged' ? b('nudged', 'Nudge sent') : ''}${b('replied', 'Replied')}${b('skipped', 'Skip')}</div>
      <input id="n-${esc(r.id)}" placeholder="Note for Claude, e.g. 'referred me for the Sr Product Designer role'" value="${esc(d.note || '')}" aria-label="Note"></div></div>`;
}
function refRow(r) { return r.kind === 'email' ? emailRow(r) : liRow(r); }

function row(j) {
  if (j.kind === 'email') return emailRow(j);
  const d = decisions[j.id] || {};
  const more = open[j.id] ? `<div class="more">
    <h3>Why you fit</h3><ul>${j.fit.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
    <h3>Things to know</h3><ul>${j.gaps.map(x => `<li>${esc(x)}</li>`).join('') || '<li>Nothing major.</li>'}</ul>
    <h3>Form answers</h3><table>${j.answers.map(([k, v]) => `<tr class="${/^ASK/.test(v) ? 'ask' : ''}"><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join('')}</table>
    <input id="n-${esc(j.id)}" placeholder="Anything to change before applying? (optional)" value="${esc(d.note || '')}" aria-label="Note">
  </div>` : '';
  return `<div class="row ${esc(d.decision || '')}" id="${esc(j.id)}">
    <div class="sc">${esc(j.score)}<i><b style="width:${Math.max(0, Math.min(100, +j.score || 0))}%"></b></i></div>
    <div><div class="who">${esc(j.company)} <span>· ${esc(j.title)}</span></div><div class="why">${esc(j.why)}</div>
      <div class="links">${link(j.resume, 'Resume')}${link(j.cover, 'Cover letter')}${link(j.url, 'Job post')}<button class="lk" data-more="${esc(j.id)}">${open[j.id] ? 'Hide details' : 'Details'}</button></div></div>
    <div class="btns">${btns(j.id, d, [['Approve', 'approved']])}</div>${more}</div>`;
}

function other(o) {
  const d = decisions[o.id] || {};
  return `<div class="row ${esc(d.decision || '')}"><div class="sc">${esc(o.score)}<i><b style="width:${Math.max(0, Math.min(100, +o.score || 0))}%"></b></i></div>
    <div><div class="who">${esc(o.company)} <span>· ${esc(o.title)}</span></div><div class="why">${esc(o.why)}</div><div class="links">${link(o.url, 'Job post')}</div></div>
    <div class="btns">${btns(o.id, d, [['Prepare', 'prepare']])}</div></div>`;
}

function render() {
  const left = D.jobs.filter(j => !(decisions[j.id] || {}).decision).length;
  document.getElementById('h').textContent = D.jobs.length ? (left ? `${left} application${left > 1 ? 's' : ''} to approve` : 'All done for today') : 'Nothing to approve today';
  document.getElementById('jobs').innerHTML = D.jobs.map(row).join('') || '<div class="empty">New matches will appear here after the next daily run.</div>';
  const o = document.getElementById('others');
  o.innerHTML = D.others.map(other).join(''); o.hidden = document.getElementById('oh').hidden = !D.others.length;
  const rf = document.getElementById('refs'), refs = D.refs || [];
  rf.innerHTML = refs.map(refRow).join('');
  rf.hidden = document.getElementById('rh').hidden = document.getElementById('rsub').hidden = !refs.length;
  const ap = document.getElementById('appr');
  ap.innerHTML = (D.approved || []).map((a, i) => {
    const dd = decisions[a.id] || {};
    if (a.email) {
      return `<div class="row"><div class="sc">✓</div><div><div class="who"><span class="tag">Email</span> ${esc(a.name)}</div>
        <div class="why">${dd.decision === 'applied' ? 'Scheduled from your Gmail ✓' : `Claude schedules this to ${esc(a.to)} from your Gmail on the next night run. Nothing to do.`}</div>
        <div class="links">${link(a.url, 'LinkedIn post')}</div></div><div></div></div>`;
    }
    if (a.auto) {
      const sent = dd.decision === 'applied';
      const ask = !sent && a.asks.length
        ? `<div class="why">Claude submits this for you after you answer ${a.asks.length > 1 ? 'these' : 'this'} (one or two real sentences):</div>${a.asks.map(q => `<div class="why"><b>${esc(q)}</b></div>`).join('')}
           <div class="links" style="gap:8px"><input id="n-${esc(a.id)}" placeholder="Your answer" value="${esc(dd.note || '')}" aria-label="Your answer" style="flex:1;min-width:220px">
           <button class="b ok" data-id="${esc(a.id)}" data-d="approved">${dd.note ? 'Saved ✓' : 'Save answer'}</button></div>`
        : '';
      const state = sent ? 'Submitted by Claude ✓' : a.asks.length && !dd.note ? 'Waiting for your answer' : 'Claude submits this on the next run. Nothing to do.';
      return `<div class="row"><div class="sc">✓</div><div><div class="who">${esc(a.name)}</div>
        <div class="why">${state}</div>${ask}<div class="links">${link(a.url, 'Job post')}</div></div><div></div></div>`;
    }
    const rn = `Syed_Abrar_Ali_Resume_${a.co}.pdf`, cn = `Syed_Abrar_Ali_Cover_Letter_${a.co}.pdf`;
    const files = dl
      ? `${a.resume ? `<button class="b" data-dl="${i}" data-k="resume">${saved[i + 'resume'] ? 'Resume saved ✓' : 'Save resume'}</button>` : ''}${a.cover ? `<button class="b" data-dl="${i}" data-k="cover">${saved[i + 'cover'] ? 'Letter saved ✓' : 'Save cover letter'}</button>` : ''}`
      : `${link(a.resume, 'Resume')}<span class="why">save as ${esc(rn)}</span>${link(a.cover, 'Cover letter')}<span class="why">save as ${esc(cn)}</span>`;
    return `<div class="row"><div class="sc">✓</div><div><div class="who">${esc(a.name)}</div>
      <div class="why">1. Save both files  2. Copy steps  3. Paste into Claude in Chrome, check, submit  4. Tap Submitted.</div>
      <div class="links">${dl ? '' : files}${link(a.url, 'Job post')}</div></div>
      <div class="btns" style="flex-wrap:wrap">${dl ? files : ''}${a.steps ? `<button class="b ok" data-copy="${i}">${copied === i ? 'Copied ✓' : 'Copy steps'}</button>` : ''}${(decisions[a.id] || {}).decision === 'applied' ? `<span class="done">Submitted ✓</span><button class="b" data-id="${esc(a.id)}" data-d="approved">Undo</button>` : `<button class="b" data-id="${esc(a.id)}" data-d="applied">Submitted</button>`}</div></div>`;
  }).join('');
  ap.hidden = document.getElementById('ah').hidden = !(D.approved || []).length;
  document.getElementById('foot').textContent = `Batch of ${D.date} · ${D.total} jobs checked so far. Only strong Hyderabad matches are listed.`;
}

function showNote(t) { const n = document.getElementById('dbnote'); n.textContent = t; n.hidden = !t; }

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

async function decide(id, decision) {
  if (busy[id]) return;
  if (!db) { showNote('Saving is not available in this view. Open this page on claude.ai while signed in.'); return; }
  busy[id] = true;
  const note = (document.getElementById('n-' + id) || {}).value ?? (decisions[id] || {}).note ?? '';
  const prev = decisions[id];
  const at = new Date().toISOString();
  decisions[id] = decision ? {decision, note, at} : {};
  render();
  try {
    if (decision) await db.doc('decisions/' + id).set({decision, note, at});
    else await db.doc('decisions/' + id).delete();
  } catch (e) { decisions[id] = prev; render(); showNote('Could not save that. Please tap again.'); }
  finally { busy[id] = false; }
}

document.addEventListener('click', e => {
  const f = e.target.closest('[data-dl]');
  if (f && dl) { const a = D.approved[+f.dataset.dl], k = f.dataset.k;
    const url = k === 'resume' ? a.resume : a.cover;
    const filename = k === 'resume' ? `Syed_Abrar_Ali_Resume_${a.co}.pdf` : `Syed_Abrar_Ali_Cover_Letter_${a.co}.pdf`;
    fetch(url).then(r => { if (!r.ok) throw new Error(); return r.blob(); })
      .then(data => dl.save({filename, data}))
      .then(() => { saved[f.dataset.dl + k] = 1; render(); }, () => showNote('The file was not saved. Tap again, or open it from Job post links.'));
    return; }
  const c = e.target.closest('[data-copy]');
  if (c) { const t = D.approved[+c.dataset.copy].steps;
    navigator.clipboard.writeText(t).then(() => { copied = +c.dataset.copy; render(); }, () => showNote('Copy was blocked here. Open Details on claude.ai and try again.'));
    return; }
  const m = e.target.closest('[data-more]');
  if (m) { open[m.dataset.more] = !open[m.dataset.more]; render(); return; }
  const rc = e.target.closest('[data-rcopy]');
  if (rc) { const r = (D.refs || []).find(x => x.id === rc.dataset.rcopy), k = rc.dataset.k;
    navigator.clipboard.writeText(r.msgs[k]).then(() => { copied = r.id + k; render(); }, () => showNote('Copy was blocked here. Open the page on claude.ai and try again.'));
    return; }
  const rb = e.target.closest('button[data-rid]');
  if (rb) { refDecide(rb.dataset.rid, rb.dataset.d); return; }
  const b = e.target.closest('button[data-id]');
  if (b) decide(b.dataset.id, b.dataset.d);
});

render();

(async () => {
  const timer = setTimeout(() => { if (!db) showNote('Connecting… If this stays, open the page on claude.ai while signed in.'); }, 10000);
  try { dl = await claude.use('downloads'); if (dl) render(); } catch (e) { dl = null; }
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
</body></html>
"""

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(HTML.replace("__DATA__", data))
print(f"wrote {OUT} ({len(jobs)} to approve, {len(others)} others)")
