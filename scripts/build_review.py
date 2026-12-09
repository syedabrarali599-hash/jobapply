#!/usr/bin/env python3
"""Build the review page (out/review/index.html) from applications/*/ and data/jobs.csv.

  python3 scripts/build_review.py [assets.json]

assets.json (optional) maps "<job id>/resume.pdf" and "<job id>/cover_letter.pdf" to the
artifact asset urls that upload_asset returned. Decisions made on the page are stored in the
artifact's db collection "decisions", one document per job id:
  {decision: "approved" | "skipped" | "prepare", note: str, at: ISO time}
"""
import csv, json, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out/review/index.html"

assets = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else {}
jobs = []
for d in sorted((ROOT / "applications").glob("*/meta.yaml")):
    m = yaml.safe_load(d.read_text())
    ans = yaml.safe_load((d.parent / "answers.yaml").read_text())
    m["answers"] = [[k.replace("_", " "), str(v)] for k, v in ans.items() if k not in ("email", "resume_file", "cover_letter_file", "platform", "apply_url")]
    m["resume"] = assets.get(f"{m['id']}/resume.pdf", "")
    m["cover"] = assets.get(f"{m['id']}/cover_letter.pdf", "")
    jobs.append(m)
jobs.sort(key=lambda j: -j["score"])

rows = list(csv.DictReader(open(ROOT / "data/jobs.csv")))
others = [dict(id=r["id"], company=r["company"], title=r["title"], score=r["score"], url=r["url"], notes=r["notes"])
          for r in rows if r["status"] == "found"]
counts = {}
for r in rows:
    counts[r["status"]] = counts.get(r["status"], 0) + 1
date = max((r["found_on"] for r in rows), default="")

data = json.dumps(dict(jobs=jobs, others=others, counts=counts, total=len(rows), date=date), ensure_ascii=False).replace("<", "\\u003c")

HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Job applications review</title>
<meta name="claude:search" content="A review queue for prepared job applications. Each card shows a job's match score on a scale, why the candidate fits, gaps, the tailored resume and cover letter, and the form answers, with Approve and Skip buttons. Decisions are saved for the assistant to act on. Works like an approval inbox or hiring checklist.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&display=swap" rel="stylesheet">
<style>
/* VOICE: calm, exact work tool; the decision is the point.
   IDEA: an inspection sheet; every job is measured on the same gauge.
   PICTURE: the stack of job cards, each with a 0-100 scale and an orange pointer, 70 = shortlist line.
   COLOUR and TYPE: aluminium, black ink, one orange pointer; Geist 500 + Geist.
   LAYOUT: modest title and tallies, then one column of cards; actions pinned to each card's foot. */
:root{color-scheme:light dark;--bg:light-dark(#e9eaec,#141517);--card:light-dark(#ffffff,#1d1f22);--ink:light-dark(#111214,#eceef0);--mute:light-dark(#5b6068,#9aa0a8);--line:light-dark(#d3d5d9,#2e3136);--acc:#ff4f00;--ok:light-dark(#0b7a3b,#4cc38a);--skip:light-dark(#7a7f87,#8b9099);--ask:light-dark(#fff1e8,#3a2414)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Geist,system-ui,sans-serif;overflow-x:clip}
.wrap{max-width:880px;margin:0 auto;padding:clamp(20px,4vw,44px) max(4vw,14px) 64px}
h1{font-size:clamp(28px,5vw,40px);line-height:1.05;font-weight:600;margin:0 0 6px;text-wrap:balance}
.sub{color:var(--mute);margin:0 0 18px}
.tally{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 22px}
.tally span{background:var(--card);border:1px solid var(--line);border-radius:999px;padding:4px 12px;font-size:14px}
.tally b{font-weight:600}
.note{background:var(--card);border:1px solid var(--acc);border-radius:10px;padding:10px 14px;margin:0 0 18px;font-size:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;margin:0 0 18px;overflow:hidden}
.card.approved{border-color:var(--ok)}.card.skipped{opacity:.62}
.head{padding:18px 20px 6px;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 16px;align-items:start}
.co{color:var(--mute);font-size:14px;font-weight:500}
.ti{font-size:21px;line-height:1.2;font-weight:600;margin:2px 0 0}
.num{font-size:34px;font-weight:600;line-height:1;text-align:right}.num small{font-size:14px;color:var(--mute);font-weight:400}
.scale{position:relative;height:30px;margin:10px 20px 4px}
.scale .rail{position:absolute;left:0;right:0;top:12px;height:2px;background:var(--line)}
.scale .tick{position:absolute;top:7px;width:1px;height:12px;background:var(--mute)}
.scale .line70{position:absolute;top:2px;height:22px;border-left:1px dashed var(--mute)}
.scale .lab{position:absolute;top:20px;font-size:11px;color:var(--mute);transform:translateX(-50%)}
.scale .ptr{position:absolute;top:3px;width:4px;height:20px;background:var(--acc);border-radius:2px;transform:translateX(-50%);transition:left .6s ease}
@media(prefers-reduced-motion:reduce){.scale .ptr{transition:none}}
.meta{display:flex;flex-wrap:wrap;gap:4px 16px;padding:6px 20px 12px;color:var(--mute);font-size:14px}
.meta b{color:var(--ink);font-weight:500}
.cols{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0;border-top:1px solid var(--line)}
.cols>div{padding:14px 20px}.cols>div+div{border-left:1px solid var(--line)}
h3{font-size:14px;font-weight:600;margin:0 0 6px}
ul{margin:0;padding-left:18px;font-size:15px}li{margin:0 0 6px}
.files{display:flex;flex-wrap:wrap;gap:8px;padding:12px 20px;border-top:1px solid var(--line)}
.files a{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border:1px solid var(--line);border-radius:8px;color:var(--ink);text-decoration:none;font-size:15px;font-weight:500}
.files a:hover{border-color:var(--ink)}.files .na{color:var(--mute);font-size:14px;align-self:center}
details{border-top:1px solid var(--line);padding:10px 20px}
summary{cursor:pointer;font-weight:500;font-size:15px;min-height:32px;display:flex;align-items:center}
table{width:100%;border-collapse:collapse;font-size:14px;margin-top:6px}
td{padding:5px 0;border-bottom:1px solid var(--line);vertical-align:top}td:first-child{color:var(--mute);width:40%;padding-right:10px}
tr.ask td{background:var(--ask)}
.act{display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:14px 20px;border-top:1px solid var(--line);background:light-dark(#f6f6f7,#191b1e)}
.act input{flex:1 1 220px;font:inherit;font-size:16px;min-height:44px;padding:0 12px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink)}
button{font:inherit;font-size:16px;font-weight:500;min-height:44px;padding:0 18px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
button.ok{background:var(--ink);color:var(--card);border-color:var(--ink)}
button:focus-visible,input:focus-visible,a:focus-visible,summary:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
button:disabled{opacity:.5;cursor:default}
.state{font-size:14px;font-weight:600}.state.approved{color:var(--ok)}.state.skipped{color:var(--skip)}.state.prepare{color:var(--acc)}
.others .row{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px 12px;padding:12px 20px;border-top:1px solid var(--line)}
.others .row:first-of-type{border-top:0}.others p{margin:2px 0 0;font-size:14px;color:var(--mute)}
.others .btns{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
h2{font-size:20px;margin:30px 0 10px;font-weight:600}
.foot{color:var(--mute);font-size:13px;margin-top:24px}
@media(max-width:600px){.cols{grid-template-columns:minmax(0,1fr)}.cols>div+div{border-left:0;border-top:1px solid var(--line)}.head{grid-template-columns:minmax(0,1fr)}.num{text-align:left}.others .row{grid-template-columns:minmax(0,1fr)}}
</style></head><body>
<div class="wrap">
<h1>Applications waiting for your approval</h1>
<p class="sub" id="sub">Approve the ones you want sent. Claude applies only to approved jobs, using the resume and cover letter shown on each card.</p>
<div class="tally" id="tally"></div>
<div class="note" id="dbnote" hidden></div>
<div id="cards"></div>
<h2 id="oh" hidden>Also found, not shortlisted</h2>
<div class="card others" id="others" hidden></div>
<p class="foot" id="foot"></p>
</div>
<script id="data" type="application/json">__DATA__</script>
<script>
{
const D = JSON.parse(document.getElementById('data').textContent);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const safeUrl = u => (/^https:\/\//.test(u || '') || /^\/_blob\//.test(u || '')) ? u : '';
const LABEL = {approved:'Approved', skipped:'Skipped', prepare:'Prepare requested'};
let decisions = {}, db = null, saving = {};

const scale = s => `<div class="scale" aria-label="Score ${esc(s)} out of 100"><div class="rail"></div>`
  + [0,25,50,100].map(t => `<div class="tick" style="left:${t}%"></div>`).join('')
  + `<div class="line70" style="left:70%"></div><div class="lab" style="left:70%">shortlist 70</div>`
  + `<div class="ptr" data-s="${Number(s)||0}" style="left:0%"></div></div>`;

function card(j) {
  const d = decisions[j.id] || {};
  const ans = j.answers.map(([k, v]) => `<tr class="${/^ASK/.test(v) ? 'ask' : ''}"><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join('');
  const asks = j.answers.filter(([, v]) => /^ASK/.test(v)).length;
  const file = (u, t) => safeUrl(u) ? `<a href="${esc(safeUrl(u))}" target="_blank" rel="noopener">${t}</a>` : '';
  const files = file(j.resume, 'Tailored resume (PDF)') + file(j.cover, 'Cover letter (PDF)') + file(j.url, 'Job posting');
  return `<article class="card ${esc(d.decision || '')}" id="c-${esc(j.id)}">
  <div class="head"><div><div class="co">${esc(j.company)}</div><div class="ti">${esc(j.title)}</div></div>
  <div class="num">${esc(j.score)}<small> /100</small></div></div>
  ${scale(j.score)}
  <div class="meta"><span><b>${esc(j.location)}</b></span><span>${esc(j.mode)}</span><span>Posted ${esc(j.posted)}</span><span>Asks: ${esc(j.experience)}</span><span>Via ${esc(j.platform)}</span></div>
  <div class="cols"><div><h3>Why you fit</h3><ul>${j.fit.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>
  <div><h3>Gaps and things to know</h3><ul>${j.gaps.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div></div>
  <div class="files">${files || '<span class="na">Files not attached yet</span>'}</div>
  <details><summary>Form answers${asks ? ` (${asks} need your input)` : ''}</summary><table>${ans}</table></details>
  <div class="act">
    <input id="n-${esc(j.id)}" placeholder="Anything to change before applying? (optional)" value="${esc(d.note || '')}" aria-label="Note for ${esc(j.company)}">
    <button class="ok" data-id="${esc(j.id)}" data-d="approved">Approve</button>
    <button data-id="${esc(j.id)}" data-d="skipped">Skip</button>
    ${d.decision ? `<button data-id="${esc(j.id)}" data-d="">Undo</button><span class="state ${esc(d.decision)}">${LABEL[d.decision] || ''}</span>` : ''}
  </div></article>`;
}

function other(o) {
  const d = decisions[o.id] || {};
  return `<div class="row"><div><b>${esc(o.company)}</b>: ${esc(o.title)} · score ${esc(o.score)}<p>${esc(o.notes)}</p>
  ${safeUrl(o.url) ? `<p><a href="${esc(o.url)}" target="_blank" rel="noopener">Job posting</a></p>` : ''}</div>
  <div class="btns">${d.decision ? `<span class="state ${esc(d.decision)}">${LABEL[d.decision] || ''}</span><button data-id="${esc(o.id)}" data-d="">Undo</button>`
    : `<button data-id="${esc(o.id)}" data-d="prepare">Prepare it anyway</button><button data-id="${esc(o.id)}" data-d="skipped">Skip</button>`}</div></div>`;
}

function render() {
  document.getElementById('cards').innerHTML = D.jobs.map(card).join('') || '<p class="sub">Nothing waiting. The next batch will appear here.</p>';
  const oe = document.getElementById('others');
  oe.innerHTML = D.others.map(other).join(''); oe.hidden = document.getElementById('oh').hidden = !D.others.length;
  const n = s => D.jobs.filter(j => (decisions[j.id] || {}).decision === s).length;
  const waiting = D.jobs.length - n('approved') - n('skipped');
  const c = D.counts;
  document.getElementById('tally').innerHTML = [
    [waiting, 'waiting'], [n('approved'), 'approved'], [n('skipped'), 'skipped'],
    [D.total, 'jobs checked'], [c.closed || 0, 'already closed'], [c.skipped || 0, 'filtered out']
  ].map(([v, l]) => `<span><b>${esc(v)}</b> ${esc(l)}</span>`).join('');
  document.getElementById('foot').textContent = `Batch from ${D.date}. Scores: role fit 30, skills and domain 25, seniority 15, location 10, pay 10, company and freshness 10.`;
  requestAnimationFrame(() => document.querySelectorAll('.ptr').forEach(p => p.style.left = Math.min(100, Math.max(0, +p.dataset.s)) + '%'));
}

async function decide(id, decision) {
  if (!db || saving[id]) return;
  saving[id] = true;
  const note = (document.getElementById('n-' + id) || {}).value || (decisions[id] || {}).note || '';
  const prev = decisions[id];
  decisions[id] = decision ? {decision, note, at: new Date().toISOString()} : {};
  render();
  try {
    const ref = db.doc('decisions/' + id);
    if (decision) await ref.set({decision, note, at: new Date().toISOString()});
    else await ref.delete();
  } catch (e) {
    decisions[id] = prev; render(); showNote('Could not save that choice. Please try again.');
  } finally { saving[id] = false; }
}

function showNote(t) { const n = document.getElementById('dbnote'); n.textContent = t; n.hidden = !t; }

document.addEventListener('click', e => {
  const b = e.target.closest('button[data-id]');
  if (!b) return;
  if (!db) { showNote('Saving is not available in this view. Open this page on claude.ai while signed in to record decisions.'); return; }
  decide(b.dataset.id, b.dataset.d);
});

render();

(async () => {
  const timer = setTimeout(() => { if (!db) showNote('Connecting to saved decisions… If this stays, open the page on claude.ai while signed in.'); }, 10000);
  try {
    db = await claude.use('db');
  } catch (e) { db = null; }
  if (!db) { clearTimeout(timer); showNote('Saving is not available in this view. Open this page on claude.ai while signed in to record decisions.'); return; }
  db.collection('decisions').onSnapshot(snap => {
    clearTimeout(timer); showNote('');
    const next = {};
    snap.docs.forEach(d => { next[d.id] = d.data(); });
    decisions = next; render();
  }, () => { clearTimeout(timer); showNote('Could not load saved decisions. Reload the page to try again.'); });
})();
}
</script>
</body></html>
"""

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(HTML.replace("__DATA__", data))
print(f"wrote {OUT} ({len(jobs)} prepared, {len(others)} others)")
