#!/usr/bin/env node
// Render a resume or cover letter YAML file to PDF.
//
//   node scripts/render.js resume profile/resume.yaml out/resume.pdf
//   node scripts/render.js cover  applications/<id>/cover_letter.yaml applications/<id>/cover_letter.pdf
//
// A cover letter YAML only needs: company, role, paragraphs (list).
// Optional: date, greeting, closing, hiring_manager. Contact details come from profile/resume.yaml.

const fs = require('fs');
const path = require('path');
const yaml = require('js-yaml');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..');
const FONT_DIR = path.join(ROOT, 'node_modules/@fontsource/lato/files');

const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const font = (w, style) => {
  const f = path.join(FONT_DIR, `lato-latin-${w}-${style}.woff2`);
  return fs.existsSync(f)
    ? `@font-face{font-family:Lato;font-weight:${w};font-style:${style};src:url("file://${f}") format("woff2");}`
    : '';
};

const BASE_CSS = `
${font(400, 'normal')}${font(700, 'normal')}${font(400, 'italic')}${font(700, 'italic')}
@page { size: A4; margin: 12mm 15mm 10mm; }
* { box-sizing: border-box; }
body { font-family: Lato, Carlito, Inter, sans-serif; color: #2b2b2b; font-size: 9.6pt; line-height: 1.33; margin: 0; }
a { color: #1f3a68; }
.name { font-size: 25pt; font-weight: 700; color: #1f3a68; letter-spacing: .3px; text-transform: uppercase; line-height: 1.05; }
.headline { font-size: 12pt; color: #555; margin-top: 2px; }
.contact { color: #555; font-size: 9pt; margin-top: 6px; }
.contact + .contact { margin-top: 1px; }
h2 { font-size: 10.8pt; color: #1f3a68; text-transform: uppercase; margin: 11px 0 4px; padding-bottom: 2px; border-bottom: 1.2px solid #1f3a68; letter-spacing: .2px; }
.row { display: flex; justify-content: space-between; gap: 12px; }
.muted { color: #555; }
ul { margin: 2px 0 4px 0; padding-left: 16px; }
li { margin: 1px 0; }
.proj { margin-top: 4px; }
.proj-intro { font-style: italic; color: #555; margin-bottom: 2px; }
.skills div { margin: 1px 0; }
`;

function resumeHtml(r) {
  const contactBits = [r.contact.location, `<a href="mailto:${esc(r.contact.email)}">${esc(r.contact.email)}</a>`, esc(r.contact.phone)];
  const links = (r.links || []).map((l) => `${esc(l.label)}: <a href="${esc(l.url)}">${esc(l.text || l.url)}</a>`);
  const bullets = (b) => `<ul>${(b || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul>`;
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><title>${esc(r.name)} - Resume</title><style>${BASE_CSS}</style></head><body>
<div class="name">${esc(r.name)}</div>
<div class="headline">${esc(r.headline)}</div>
<div class="contact">${contactBits.join(' | ')}</div>
<div class="contact">${links.join(' | ')}</div>

<h2>Summary</h2>
<div>${esc(r.summary)}</div>

<h2>Work Experience</h2>
${(r.experience || []).map((e) => `
<div class="row"><div><b>${esc(e.title)}</b>, ${esc(e.company)}${e.location ? ', ' + esc(e.location) : ''}</div><div class="muted">${esc(e.dates)}</div></div>
${bullets(e.bullets)}`).join('')}

${r.projects && r.projects.length ? `<h2>Projects</h2>
${r.projects_intro ? `<div class="proj-intro">${esc(r.projects_intro)}</div>` : ''}
${r.projects.map((p) => `<div class="proj"><b>${esc(p.name)}</b>${p.subtitle ? ' | ' + esc(p.subtitle) : ''}</div>${bullets(p.bullets)}`).join('')}` : ''}

<h2>Skills</h2>
<div class="skills">${(r.skills || []).map((s) => `<div><b>${esc(s.group)}:</b> ${s.items.map(esc).join(', ')}</div>`).join('')}</div>

<h2>Education</h2>
${(r.education || []).map((e) => `<div class="row"><div><b>${esc(e.degree)}</b>, ${esc(e.school)}</div><div class="muted">${esc(e.dates)}</div></div>`).join('')}
</body></html>`;
}

function coverHtml(c, r) {
  const today = new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' });
  const links = (r.links || []).map((l) => `<a href="${esc(l.url)}">${esc(l.text || l.url)}</a>`);
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><title>${esc(r.name)} - Cover Letter</title><style>${BASE_CSS}
body { font-size: 10.5pt; line-height: 1.55; }
.letter p { margin: 0 0 10px; }
.meta { margin: 18px 0 14px; }
</style></head><body>
<div class="name">${esc(r.name)}</div>
<div class="headline">${esc(r.headline)}</div>
<div class="contact">${esc(r.contact.location)} | <a href="mailto:${esc(r.contact.email)}">${esc(r.contact.email)}</a> | ${esc(r.contact.phone)}</div>
<div class="contact">${links.join(' | ')}</div>
<h2>Cover Letter</h2>
<div class="meta">${esc(c.date || today)}<br><b>${esc(c.hiring_manager || 'Hiring Team')}</b><br>${esc(c.company)}<br>Re: ${esc(c.role)}</div>
<div class="letter">
<p>${esc(c.greeting || 'Dear Hiring Team,')}</p>
${(c.paragraphs || []).map((p) => `<p>${esc(p)}</p>`).join('')}
<p>${esc(c.closing || 'Thank you for your time and consideration.')}</p>
<p>Sincerely,<br><b>${esc(r.name)}</b></p>
</div></body></html>`;
}

async function main() {
  const [kind, input, output] = process.argv.slice(2);
  if (!['resume', 'cover'].includes(kind) || !input || !output) {
    console.error('usage: node scripts/render.js resume|cover <input.yaml> <output.pdf>');
    process.exit(2);
  }
  const data = yaml.load(fs.readFileSync(input, 'utf8'));
  const master = yaml.load(fs.readFileSync(path.join(ROOT, 'profile/resume.yaml'), 'utf8'));
  const html = kind === 'resume' ? resumeHtml(data) : coverHtml(data, master);

  fs.mkdirSync(path.dirname(path.resolve(output)), { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.setContent(html, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  await page.pdf({ path: output, format: 'A4', printBackground: true, preferCSSPageSize: true });
  await browser.close();
  const pages = (fs.readFileSync(output, 'latin1').match(/\/Type\s*\/Page[^s]/g) || []).length;
  console.log(`wrote ${output} (${pages} page${pages === 1 ? '' : 's'})`);
  // Forms and emails show the file name to recruiters: keep a copy with Abrar's name next to resume.pdf / cover_letter.pdf.
  const named = { 'resume.pdf': 'Syed_Abrar_Ali_Resume.pdf', 'cover_letter.pdf': 'Syed_Abrar_Ali_Cover_Letter.pdf' }[path.basename(output)];
  if (named) { const dest = path.join(path.dirname(output), named); fs.copyFileSync(output, dest); console.log(`wrote ${dest} (copy to attach)`); }
  if (kind === 'resume' && pages > 1) console.log('WARNING: resume is longer than one page - trim bullets');
}

main().catch((e) => { console.error(e); process.exit(1); });
