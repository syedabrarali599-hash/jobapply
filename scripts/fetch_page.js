#!/usr/bin/env node
// Print the visible text of a web page (works for JavaScript-heavy job pages).
//   node scripts/fetch_page.js <url> [maxChars]
const { chromium } = require('playwright');
(async () => {
  const [url, max = '12000'] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36' });
  try {
    const res = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(2500);
    const text = (await page.evaluate(() => document.body.innerText)).replace(/\n{3,}/g, '\n\n');
    console.log(`URL: ${page.url()}\nHTTP: ${res && res.status()}\n---\n${text.slice(0, +max)}`);
  } catch (e) { console.log(`URL: ${url}\nERROR: ${e.message}`); }
  await browser.close();
})();
