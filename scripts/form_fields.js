#!/usr/bin/env node
// List the fields of a job application form without submitting anything.
//   node scripts/form_fields.js <job-url> [applyButtonText] [screenshot.png]
// Clicks a cookie "accept/decline" banner and the apply button if present, then prints every
// visible input/select/textarea with its label, type, required flag and options.
const { chromium } = require('playwright');
(async () => {
  const [url, applyText = 'apply', shot] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 1800 } });
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await page.waitForTimeout(2500);
  for (const t of [/decline all non-necessary/i, /reject all/i, /accept all/i, /^accept$/i]) {
    const b = page.getByRole('button', { name: t }).first();
    if (await b.count()) { await b.click().catch(() => {}); break; }
  }
  const apply = page.getByRole('link', { name: new RegExp(applyText, 'i') }).or(page.getByRole('button', { name: new RegExp(applyText, 'i') })).first();
  if (await apply.count()) { await apply.click().catch(() => {}); await page.waitForTimeout(3000); }
  const fields = await page.evaluate(() => {
    const vis = (el) => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length) || el.type === 'file';
    const labelOf = (el) => {
      if (el.id) { const l = document.querySelector(`label[for="${CSS.escape(el.id)}"]`); if (l) return l.innerText.trim(); }
      const l = el.closest('label'); if (l) return l.innerText.trim();
      const f = el.closest('fieldset'); if (f && f.querySelector('legend')) return f.querySelector('legend').innerText.trim();
      return el.getAttribute('aria-label') || el.placeholder || el.name || '';
    };
    return [...document.querySelectorAll('input,select,textarea')].filter(el => el.type !== 'hidden' && vis(el)).map(el => ({
      label: labelOf(el).replace(/\s+/g, ' ').slice(0, 140), tag: el.tagName.toLowerCase(), type: el.type, name: el.name, id: el.id,
      required: el.required || el.getAttribute('aria-required') === 'true',
      options: el.tagName === 'SELECT' ? [...el.options].map(o => o.text.trim()).slice(0, 15) : undefined,
    }));
  });
  const captcha = await page.evaluate(() => !!document.querySelector('iframe[src*="recaptcha"],iframe[src*="hcaptcha"],.g-recaptcha,.h-captcha,iframe[src*="turnstile"]'));
  console.log(JSON.stringify({ url: page.url(), captcha, fields }, null, 1));
  if (shot) await page.screenshot({ path: shot, fullPage: true });
  await browser.close();
})().catch(e => { console.error(e.message); process.exit(1); });
