#!/usr/bin/env node
// Builds the Barkath LinkedIn carousel: node case-studies/barkath/build.js
// -> Barkath_Case_Study.pdf (upload this to LinkedIn) and out/case-studies/barkath/NN.png (previews, gitignored)
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const dir = __dirname, out = path.join(dir, '../../out/case-studies/barkath');

const img = (n, w, extra = '') => `<img src="assets/${n}.png" style="width:${w}px;${extra}" alt="">`;
const slides = [
  // 1 cover (phone is a background image: an <img> that crosses the page edge is dropped from the PDF)
  `<h1 class="xl">I designed and built my own app in <em>under 18 hours.</em></h1>
   <p class="lead">Barkath, a budget app for my own money.<br>Just me, Figma and Claude Code.</p>
   <div class="phone" style="left:120px;top:706px;width:840px;height:644px;border-radius:76px 76px 0 0;background:#fafafa url(assets/home-light.png) top/840px auto no-repeat"></div>`,
  // 2 problem
  `<h2>My bank balance never told me what I could spend.</h2>
   <div class="ledger">
     <div class="big"><span>In my banks</span><b>₹70,930</b></div>
     <div><span>Bills still to pay</span><b>−₹3,500</b></div>
     <div><span>Money for the next weeks</span><b>−₹6,429</b></div>
     <div><span>Savings</span><b>−₹14,000</b></div>
     <div><span>Kept aside for surprises</span><b>−₹45,671</b></div>
     <div class="total"><span>Free to spend this week</span><b>₹1,330</b></div>
   </div>
   <p class="note">The rupee amounts in this case study are sample numbers.</p>`,
  // 3 version one
  `<h2>Version one did everything. That was the problem.</h2>
   <div class="two"><div class="phone full" style="width:410px">${img('v1', 410)}</div>
   <div class="side"><p>Separate funds for outings, buffer and emergencies. A bill planner. A salary planner. Charts. A chat.</p>
   <p>It worked, but it was confusing to read.</p>
   <p><b>37 minutes after the first commit, I started again from zero.</b></p></div></div>`,
  // 4 one question
  { dark: 1, html: `<h2>The new version answers one question: how much can I spend this week?</h2>
   ${img('hero-dark', 912, 'margin-top:64px')}
   <div class="cap"><p>16 bars turn orange as I spend the week’s money.</p></div>
   <div class="name"><p>I named it <b>Barkath</b>: the Hindi and Urdu word for money that goes further than it should.</p></div>` },
  // 5 three parts
  `<h2>Behind that number, every rupee has one of three jobs.</h2>
   ${img('tiles', 912, 'margin-top:60px')}
   <dl><div><dt>Balance</dt><dd>What this month needs: bills, and weekly money until the next salary.</dd></div>
   <div><dt>Savings</dt><dd>Set aside first on salary day, before I can spend it.</dd></div>
   <div><dt>Buffer</dt><dd>For one-offs, and for the weeks I overspend.</dd></div></dl>
   <p class="body">The month runs from salary to salary, because that’s how the money arrives.</p>`,
  // 6 setback
  `<h2>Then Google Pay declined my payments.</h2>
   <p class="body">My plan was to scan a QR code in the app, open Google Pay with the amount filled in, and log it.</p>
   <p class="body">Google Pay declined many of them. It protects people from payments that another app starts.</p>
   <ol class="flow off"><li>Scan the QR in my app</li><li>Google Pay opens, amount filled in</li><li class="x">Payment declined</li></ol>`,
  // 7 fix
  `<h2>So I turned it around: pay as usual, and the bank’s SMS logs it.</h2>
   <div class="steps">
     <div><p>I pick what it’s for, then pay inside Google Pay.</p>${img('chip', 520, 'border-radius:60px')}</div>
     <div><p>The bank’s SMS arrives. The app reads it on the phone and logs the real amount.</p>${img('toast', 640, 'border-radius:34px')}</div>
     <div><p>The week updates. I typed nothing.</p>${img('hero-after', 640)}</div>
   </div>`,
  // 8 AI coach (real chat screen; the answer is an example, its numbers are the app's own)
  `<h2>An AI coach helps me plan my salary.</h2>
   <p class="body">It tells me how much I can spend, and how to make the most of what I earn.</p>
   <div style="margin:36px -13px 0">${img('coach', 840)}</div>
   <p class="note">Example chat with sample numbers.</p>`,
  // 9 suggests
  `<h2>The app can suggest. Only I can decide.</h2>
   ${img('suggest', 912, 'margin-top:60px')}
   <p class="body" style="margin-top:60px">Moving leftover money, changing the weekly limit, ideas from the AI coach: each one waits for my tap.</p>
   <p class="body">AI can get maths wrong, so the app does the calculations and hands the AI finished numbers.</p>
   <p class="body">The AI never gets the text of my bank messages.</p>`,
  // 10 goal
  `<h2>A big goal is shown one step at a time.</h2>
   <div style="margin:44px -52px 0">${img('goal', 1016)}</div>
   <p class="body" style="margin-top:36px">₹60,000 feels far away. ₹6,000 to go doesn’t.</p>
   <p class="body">Only the current step gets a progress bar. The later ones stay grey until it’s their turn.</p>`,
  // 11 deleted
  { dark: 1, html: `<h2>Finished work I deleted to keep it simple</h2>
   <ul class="cut"><li>The whole first version</li><li>Four of the five themes</li><li>Four sets of icons</li><li>QR scanning in the Android app</li></ul>` },
  // 12 who did what
  `<h2>AI did the building. The thinking and decisions stayed mine.</h2>
   <div class="split"><div><h3>Claude Code</h3><p>Wrote the code</p><p>Wrote the tests</p><p>Packaged the Android app</p></div>
   <div class="me"><h3>Me</h3><p>Which question the app should answer</p><p>Scrapping version one</p><p>Home cards, in Figma</p><p>What to keep and what to delete</p><p>When the app must ask me first</p></div></div>`,
  // 13 how
  `<h2>Designed in Figma. Built with Claude Code.</h2>
   <p class="body">Fast building gave me room to try an idea, see it on a real screen and change my mind.</p>
   <div class="time"><div><b>0 min</b><span>First version done</span></div><div><b>37 min</b><span>Scrapped, rebuilt around one number</span></div><div><b>Under 18 hours</b><span>A working Android app that logs bank SMS</span></div><div><b>3 days</b><span>The version you see here</span></div></div>`,
  // 14 end
  `<h2>What I’m taking into my next project</h2>
   <p class="body" style="font-size:54px;line-height:1.34;margin-top:56px">Find the one question a screen has to answer. Make that answer the biggest thing on it. Then be ready to delete good work that gets in the way.</p>
   <div class="end"><p><b>Syed Abrar Ali</b><br>UI/UX and Product Designer, Hyderabad</p><p class="url">syed-abrar.vercel.app</p>
   <p class="note" style="position:static;margin-top:44px">Barkath is a personal project with one user: me.<br>3D icons by thiings.co.</p></div>`,
];

const meter = (i) => `<div class="meter">${slides.map((_, k) => `<i${k <= i ? ' class="on"' : ''}></i>`).join('')}</div>`;
const css = `
@font-face{font-family:R;font-weight:400;src:url(assets/open-runde-400.woff2)}
@font-face{font-family:R;font-weight:600;src:url(assets/open-runde-600.woff2)}
@font-face{font-family:R;font-weight:700;src:url(assets/open-runde-700.woff2)}
@page{size:1080px 1350px;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:R;color:#0a0a0a;-webkit-print-color-adjust:exact}
section{position:relative;width:1080px;height:1350px;padding:150px 84px 84px;background:#fafafa;overflow:hidden;break-after:page}
section:last-child{break-after:auto}
section.dark{background:#000;color:#fff}
img{display:block}
h1,h2{font-weight:700;letter-spacing:-.022em;text-wrap:balance}
h1{font-size:108px;line-height:1.05}h1 em{font-style:normal;color:#f06b29;white-space:nowrap}
h2{font-size:76px;line-height:1.1}
.lead{font-size:38px;line-height:1.4;color:#5c5c5c;margin-top:24px}
.body{font-size:39px;line-height:1.42;color:#3d3d3d;margin-top:32px;text-wrap:pretty}
.note{position:absolute;left:84px;bottom:84px;font-size:28px;color:#6b6b6b}
.meter{position:absolute;left:84px;top:72px;display:flex;gap:9px}
.meter i{width:8px;height:34px;border-radius:4px;background:#dedede}.dark .meter i{background:#333}
.meter i.on,.dark .meter i.on{background:#f06b29}
.phone{position:absolute;border-radius:76px;overflow:hidden;background:#fafafa;box-shadow:0 0 0 2px #e2e2e2,0 0 0 16px #fff,0 0 0 18px #dcdcdc,0 40px 90px rgb(0 0 0/.13)}
.phone.full{position:relative;border-radius:48px;box-shadow:0 0 0 2px #dcdcdc,0 30px 70px rgb(0 0 0/.12);flex:none}
.two{display:flex;gap:56px;margin-top:64px}.side p{font-size:36px;line-height:1.42;margin-bottom:34px;color:#3d3d3d}.side b{color:#0a0a0a}
.ledger{margin-top:60px}.ledger div{display:flex;justify-content:space-between;align-items:baseline;font-size:40px;padding:22px 0;color:#5c5c5c}
.ledger b{font-weight:600;font-variant-numeric:tabular-nums}
.ledger .big{font-size:44px;color:#0a0a0a;border-bottom:2px solid #dedede;padding-bottom:30px;margin-bottom:14px}.ledger .big b{font-size:64px;font-weight:700}
.ledger .total{margin:30px -36px 0;padding:40px 36px;background:#0a0a0a;color:#fff;border-radius:48px;font-size:42px}.ledger .total b{font-size:80px;font-weight:700;letter-spacing:-.02em}
.cap p{font-size:36px;line-height:1.42;color:#b8b8b8;margin-top:36px}
.name{position:absolute;left:84px;right:84px;bottom:96px}.name p{text-wrap:balance;font-size:44px;line-height:1.45;color:#b8b8b8}.name b{color:#fff}
dl{margin-top:52px}dl div{display:flex;padding:24px 0;border-bottom:2px solid #e6e6e6;font-size:38px;line-height:1.38}dt{font-weight:700;width:230px;flex:none}dd{color:#3d3d3d}
.flow{list-style:none;margin-top:72px}.flow li{font-size:42px;font-weight:600;background:#fff;border:2px solid #e2e2e2;border-radius:40px;padding:38px 42px;margin-bottom:64px;position:relative}
.flow li:not(:last-child)::after{content:"";position:absolute;left:62px;bottom:-54px;width:6px;height:42px;border-radius:3px;background:#cfcfcf}
.flow .x{background:#0a0a0a;border-color:#0a0a0a;color:#f06b29;margin:0}
.steps{margin-top:54px}.steps>div{margin-bottom:46px}.steps p{font-size:36px;line-height:1.38;color:#3d3d3d;margin-bottom:24px}
.cut{list-style:none;margin-top:90px}.cut li{font-size:56px;font-weight:600;padding:44px 0;color:#a3a3a3;border-bottom:2px solid #2b2b2b;text-decoration:line-through;text-decoration-color:#f06b29;text-decoration-thickness:6px}
.split{display:flex;gap:28px;margin-top:60px;align-items:stretch}.split>div{flex:1;border-radius:52px;padding:46px 40px;background:#fff;border:2px solid #e2e2e2}
.split>.me{flex:1.45;background:#0a0a0a;border-color:#0a0a0a;color:#fff}.split h3{font-size:44px;letter-spacing:-.02em;margin-bottom:22px}
.split p{font-size:37px;line-height:1.32;padding:22px 0;border-top:2px solid #ececec;color:#3d3d3d;text-wrap:balance}.split .me p{border-color:#2e2e2e;color:#fff}
.time{margin-top:64px}.time div{padding:36px 0;border-top:2px solid #dedede}.time b{display:block;font-size:58px;letter-spacing:-.02em}.time span{font-size:37px;color:#5c5c5c;display:block;margin-top:8px}
.end{position:absolute;left:84px;right:84px;bottom:84px}.end p{font-size:38px;line-height:1.45}.end .url{font-size:56px;font-weight:700;margin-top:26px;letter-spacing:-.015em}
.end .note{font-size:28px}
`;
const html = `<!doctype html><html lang="en"><meta charset="utf-8"><base href="file://${dir}/"><title>Barkath: a case study by Syed Abrar Ali</title><style>${css}</style><body>${slides
  .map((s, i) => `<section class="${s.dark ? 'dark' : ''}">${meter(i)}${s.html || s}</section>`).join('')}</body></html>`;

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const file = path.join(out, 'index.html');
  fs.writeFileSync(file, html);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 } });
  await p.goto('file://' + file);
  await p.evaluate(() => document.fonts.ready);
  // anything past the slide's edge (the cover phone is meant to run off it)
  console.log(await p.evaluate(() => [...document.querySelectorAll('section')].flatMap((s, i) => {
    const r = s.getBoundingClientRect(); let max = 0;
    s.querySelectorAll('p,li,img,dd,b,h1,h2').forEach((e) => { if (!e.closest('.phone:not(.full)')) max = Math.max(max, e.getBoundingClientRect().bottom - r.top); });
    return `${i + 1}:${Math.round(max)}`;
  }).join(' ')));
  await p.pdf({ path: path.join(dir, 'Barkath_Case_Study.pdf'), width: '1080px', height: '1350px', printBackground: true });
  let i = 0;
  for (const s of await p.locator('section').all()) await s.screenshot({ path: path.join(out, String(++i).padStart(2, '0') + '.png') });
  await b.close();
})();
