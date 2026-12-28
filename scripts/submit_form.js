#!/usr/bin/env node
// Fill a no-login application form from a plan, screenshot it, and submit only with --submit.
//   node scripts/submit_form.js applications/<id>/submit_plan.json [--submit]
// Plan (JSON):
// {
//   "url": "https://...",
//   "open": ["apply now"],                     // buttons/links to click first (regex text), in order
//   "fields": [                                // applied in order; sel is a CSS selector
//     {"sel": "#first_name", "fill": "Syed"},
//     {"sel": "#notice_30", "check": true},     // radio or checkbox
//     {"sel": "#country", "select": "India"},   // <select> option label
//     {"sel": "#resume", "file": "resume.pdf"}, // path relative to the plan's folder
//     {"sel": "button:has-text('India')", "click": true}  // custom dropdowns (e.g. phone country)
//   ],
//   "submit": "input[type=submit][name=commit]",
//   "success": "thank you|application (has been )?(received|submitted)"
// }
// Writes form_filled.png (before submit) and form_result.png + submit_result.txt (after) next to the plan.
// With --submit it also writes submitted.yaml: every question as the form labels it and the exact answer
// sent (the review page shows it as "What I entered").
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');

(async () => {
  const planPath = process.argv[2];
  const doSubmit = process.argv.includes('--submit');
  const dir = path.dirname(path.resolve(planPath));
  const plan = JSON.parse(fs.readFileSync(planPath, 'utf8'));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 1800 } });
  await page.goto(plan.url, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await page.waitForTimeout(2500);
  for (const t of [/decline all non-necessary/i, /reject all/i, /accept all/i]) {
    const b = page.getByRole('button', { name: t }).first();
    if (await b.count()) { await b.click().catch(() => {}); await page.waitForTimeout(500); break; }
  }
  for (const t of plan.open || []) {
    const re = new RegExp(t, 'i');
    const el = page.getByRole('link', { name: re }).or(page.getByRole('button', { name: re })).first();
    if (!(await el.count())) throw new Error(`open: nothing matches "${t}"`);
    await el.click();
    await page.waitForTimeout(2500);
  }
  const captcha = await page.evaluate(() => !!document.querySelector('iframe[src*="recaptcha"],iframe[src*="hcaptcha"],.g-recaptcha,.h-captcha,iframe[src*="turnstile"]'));
  if (captcha) throw new Error('captcha on the form: stop and hand this one to Abrar');
  const entered = [];
  const labelOf = el => el.evaluate(e => {
    const clean = t => (t || '').replace(/\bRequired\.?/g, '').replace(/\s+/g, ' ').replace(/\s*\*\s*$/, '').trim();
    let t = e.id ? (document.querySelector(`label[for="${CSS.escape(e.id)}"]`) || {}).innerText : '';
    if (!t && e.closest('label')) t = e.closest('label').innerText;
    t = clean(t || e.getAttribute('aria-label') || e.placeholder || e.name || '');
    // radios/checkboxes: the question is the group's legend, the label is the option picked
    const g = (e.type === 'radio' || e.type === 'checkbox') && e.closest('fieldset');
    const q = g && g.querySelector('legend') ? clean(g.querySelector('legend').innerText) : '';
    return q && q !== t ? [q, t] : [t, ''];
  }).catch(() => ['', '']);
  for (const f of plan.fields) {
    const el = page.locator(f.sel).first();
    if (!(await el.count())) throw new Error(`field not found: ${f.sel}`);
    if (!('click' in f) && !String(f.fill || '').includes('ASK') && !String(f.select || '').includes('ASK')) {
      const [q, opt] = await labelOf(el);
      const a = 'fill' in f ? String(f.fill) : 'select' in f ? f.select : 'file' in f ? `${({ 'resume.pdf': 'Syed_Abrar_Ali_Resume.pdf', 'cover_letter.pdf': 'Syed_Abrar_Ali_Cover_Letter.pdf' })[path.basename(f.file)] || path.basename(f.file)} (attached)` : (opt || 'Yes (ticked)');
      // public repo: never store a home address, birth date or ID number in the record
      entered.push({ q: q || f.sel, a: /address|street|pin ?code|postal|zip|birth|aadhaar|pan\b|passport/i.test(q) && !/e-?mail/i.test(q) ? '(given)' : a });
    }
    if ('fill' in f) {
      if (String(f.fill).includes('ASK')) {
        if (doSubmit) throw new Error(`unanswered field ${f.sel}`);
        console.log(`unanswered (left blank): ${f.sel}`); continue;
      }
      await el.fill(String(f.fill));
    } else if ('check' in f) await el.check({ force: true });
    else if ('select' in f) {
      if (String(f.select).includes('ASK')) {
        if (doSubmit) throw new Error(`unanswered field ${f.sel}`);
        console.log(`unanswered (left blank): ${f.sel}`); continue;
      }
      await el.selectOption({ label: f.select });
    }
    else if ('file' in f) {
      // Attach the copy named after Abrar (render.js writes it) so recruiters don't see "resume.pdf".
      const named = { 'resume.pdf': 'Syed_Abrar_Ali_Resume.pdf', 'cover_letter.pdf': 'Syed_Abrar_Ali_Cover_Letter.pdf' }[path.basename(f.file)];
      const namedPath = named && path.resolve(dir, path.dirname(f.file), named);
      await el.setInputFiles(namedPath && fs.existsSync(namedPath) ? namedPath : path.resolve(dir, f.file));
      // Dropzone forms (Teamtailor) upload first and store the url in a hidden field: wait for it.
      for (let i = 0; i < 30; i++) {
        await page.waitForLoadState('networkidle').catch(() => {});
        const pending = await page.evaluate(() => !!document.querySelector('.dz-preview.dz-processing:not(.dz-success)'));
        if (!pending) break;
        await page.waitForTimeout(500);
      }
    }
    else if ('click' in f) await el.click();
    await page.waitForTimeout(f.file ? 2500 : f.click ? 700 : 150);
  }
  await page.screenshot({ path: path.join(dir, 'form_filled.png'), fullPage: true });
  // Only the form being submitted: other forms on the page (newsletter, other jobs' modals) stay empty.
  const btn = page.locator(plan.submit).first();
  const formEl = (await btn.count()) ? await btn.evaluateHandle(e => e.form || e.closest('form') || document) : await page.evaluateHandle(() => document);
  const invalid = await formEl.evaluate(root => [...root.querySelectorAll('input,textarea,select')]
    .filter(e => e.type !== 'hidden' && e.willValidate && !e.checkValidity()).map(e => e.name || e.id));
  console.log(JSON.stringify({ filled: plan.fields.length, invalid }, null, 1));
  if (!doSubmit) { console.log('Dry run: filled and screenshotted, not submitted.'); await browser.close(); return; }
  if (invalid.length) throw new Error('invalid fields, not submitting: ' + invalid.join(', '));
  const yaml = require('js-yaml');
  const rec = { submitted: new Date().toLocaleString('sv-SE', { timeZone: 'Asia/Kolkata' }).slice(0, 16) + ' IST',
    how: 'Claude, cloud form submit', where: plan.url, exact: true, answers: entered };
  fs.writeFileSync(path.join(dir, 'submitted.yaml'), yaml.dump(rec, { lineWidth: -1 }));
  await page.locator(plan.submit).first().click();
  await page.waitForTimeout(8000);
  const text = (await page.evaluate(() => document.body.innerText)).replace(/\s+\n/g, '\n');
  await page.screenshot({ path: path.join(dir, 'form_result.png'), fullPage: true });
  const ok = new RegExp((plan.success ? plan.success + '|' : '') + 'thank you|received|submitted|already applied', 'i').test(text);
  rec.confirmation = ok ? (text.match(new RegExp('.{0,80}(' + (plan.success ? plan.success + '|' : '') + 'thank you|received|submitted).{0,120}', 'i')) || [''])[0].trim() : 'none seen (not confirmed)';
  fs.writeFileSync(path.join(dir, 'submitted.yaml'), yaml.dump(rec, { lineWidth: -1 }));
  fs.writeFileSync(path.join(dir, 'submit_result.txt'), `${new Date().toISOString()}\n${ok ? 'CONFIRMED' : 'UNCONFIRMED'}\n${page.url()}\n\n${text.slice(0, 3000)}\n`);
  console.log(ok ? 'SUBMITTED: confirmation found' : 'SUBMITTED? no confirmation text found, check form_result.png');
  await browser.close();
  process.exit(ok ? 0 : 2);
})().catch(e => { console.error('STOPPED: ' + e.message); process.exit(1); });
