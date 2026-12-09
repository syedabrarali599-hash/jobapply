#!/usr/bin/env python3
"""Build the review page (out/review/index.html) from applications/*/ and data/jobs.csv.

  python3 scripts/build_review.py [data/review_assets.json]

Shows only jobs with status `prepared` in data/jobs.csv (plus `found` ones under "Also found").
Each applications/<id>/meta.yaml needs a short `why` line (under ~80 characters).
assets json maps "<job id>/resume.pdf" and "<job id>/cover_letter.pdf" to /_blob/ urls.
Decisions are stored in the artifact's db collection "decisions", one doc per job id:
  {decision: "approved" | "skipped" | "prepare", note: str, at: ISO time}
"""
import csv, json, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out/review/index.html"

assets = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else {}
rows = list(csv.DictReader(open(ROOT / "data/jobs.csv")))
status = {r["id"]: r["status"] for r in rows}

jobs = []
for d in sorted((ROOT / "applications").glob("*/meta.yaml")):
    m = yaml.safe_load(d.read_text())
    if status.get(m["id"], "prepared") != "prepared":
        continue
    ans = yaml.safe_load((d.parent / "answers.yaml").read_text())
    m["answers"] = [[k.replace("_", " "), str(v)] for k, v in ans.items()
                    if k not in ("email", "resume_file", "cover_letter_file", "platform", "apply_url")]
    m["resume"] = assets.get(f"{m['id']}/resume.pdf", "")
    m["cover"] = assets.get(f"{m['id']}/cover_letter.pdf", "")
    m.setdefault("why", m["fit"][0] if m.get("fit") else "")
    jobs.append(m)
jobs.sort(key=lambda j: -j["score"])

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
        m = yaml.safe_load((d / "meta.yaml").read_text()); a = yaml.safe_load((d / "answers.yaml").read_text())
        co = m["company"].split(" (")[0].split()[0]
        plan = d / "submit_plan.json"
        auto = plan.exists()
        asks = [f.get("q", f["sel"]) for f in json.loads(plan.read_text())["fields"] if "ASK" in str(f.get("fill", ""))] if auto else []
        approved.append(dict(id=r["id"], name=f'{m["company"]} · {m["title"]}', url=m["url"], co=co,
                             resume=assets.get(f"{r['id']}/resume.pdf", ""), cover=assets.get(f"{r['id']}/cover_letter.pdf", ""),
                             steps=steps(m, a), auto=auto, asks=asks))
    else:
        approved.append(dict(id=r["id"], name=f'{r["company"]} · {r["title"]}', url=r["url"], co="", resume="", cover="", steps=""))
date = max((r["found_on"] for r in rows), default="")
data = json.dumps(dict(jobs=jobs, others=others, approved=approved, total=len(rows), date=date), ensure_ascii=False).replace("<", "\\u003c")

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

function row(j) {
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
  const ap = document.getElementById('appr');
  ap.innerHTML = (D.approved || []).map((a, i) => {
    const dd = decisions[a.id] || {};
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
