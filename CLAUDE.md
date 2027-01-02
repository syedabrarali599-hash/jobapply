# jobapply: Claude's runbook

This repo is Syed Abrar Ali's job-search assistant. Claude finds jobs, shortlists the best,
prepares tailored applications, and applies **only after Abrar approves each one**.

## Files

| Path | What |
|---|---|
| `profile/resume.yaml` | Master resume. Source of truth for every fact. |
| `profile/profile.yaml` | Target roles, location, pay range, exclusions, scoring weights. |
| `profile/answers.yaml` | Standard form answers (CTC, notice, relocation...). |
| `profile/ai_usage.md` | Real examples of how Abrar uses AI (Claude, ChatGPT, Figma AI). Use for any AI question on a form. |
| `profile/about_me.md` | First-person bios (long/short/one line), personal details, interests for profile fields. |
| `profile/projects.md` | Project bank: every project, what is safe to claim, and a `Matches:` line (industries/kinds of work it fits). Pick from it for every email, cover letter and form answer (see "Matching projects"). |
| `data/jobs.csv` | Every job ever found, one row each, with score and status. Never delete rows. |
| `applications/<id>/` | One folder per shortlisted job (see below). |
| `scripts/render.js` | `node scripts/render.js resume\|cover <in.yaml> <out.pdf>` |
| `scripts/search_linkedin.py` | LinkedIn public listings: `search --days 3 --pages 3` (Hyderabad only), `detail <id>` |
| `scripts/fetch_page.js` | Visible text of any job page: `node scripts/fetch_page.js <url>` |
| `scripts/tailor.py`, `scripts/build_review.py` | Tailored resume; review page |
| `scripts/form_fields.js` | List an application form's fields: `node scripts/form_fields.js <url> "apply now"` |
| `scripts/submit_form.js` | Fill a no-login form from `applications/<id>/submit_plan.json`; dry run by default, `--submit` sends |
| `scripts/pause.sh` | Night run's human pacing: `scripts/pause.sh MIN MAX` sleeps an uneven random gap (own speed each night, some quick, some long; Bash timeout 600000) |
| `scripts/shuffle.sh` | Random order of sites/keywords each night, so the night run has no pattern |
| `scripts/watch_careers.py` | Careers-page watcher over `data/companies.yaml`: `--check`, `--list`, `--add` (morning run), `--alert` (Mac launchd, 6x a day) |
| `data/blocked_sites.yaml` | Sites that block the cloud: the morning run skips them until their `retest` date |
| `scripts/followups.py` | Follow-up queue: next step to reach a person for every applied job (find / prepare / you / waiting / next); morning run works it, review page shows it |
| `scripts/status.py` | The one way to change a job's or `ref-*` person's status: `python3 scripts/status.py <id> <status> --note/--proof/--at/--set`. Writes the csv row, job.md log, meta.yaml and submitted.yaml together, checks the YAML, refuses `applied` without proof. |
| `scripts/learn.py` | The learning step: what gets answers, why companies say no, what the market asks for, what went quiet. `brief` at the start of every run, `save` at the end, `lesson` for something new. No tokens |
| `data/suggestions.yaml`, `data/lessons.csv`, `data/learning_log.json` | Suggested changes (Abrar approves each on the Insights page), lessons from runs, numbers after each run |
| `docs/night-run/` | Copy of the night run's rules (they run from `~/.claude/scheduled-tasks/night-login-applications/` and `~/.jobapply_night/rules/` on the Mac). After changing those: `scripts/night_gate.sh save-rules` |
| `scripts/notify.sh` | Phone alert via the ntfy app: `scripts/notify.sh "msg" [high]`. Topic is private, in `~/.jobapply_night/ntfy_topic` (never in this public repo) |
| `applications/<id>/submitted.yaml` | What was entered on a submitted form: every question as worded and the exact answer, plus confirmation. Written by `submit_form.js --submit` and by the night run before each Submit; shown on the review page as "What I entered" (Abrar asked 2026-12-13) |
| `applications/<id>/email.md` | Email jobs only (LinkedIn hiring posts): To/Subject/Post lines, then `## Body`. `followup.md` same format |
| `data/referrals.csv` | Referral targets and people, one row each; never delete rows (see "Referrals") |
| `referrals/<id>/` | Drafts per person: `meta.yaml` (`why`), `email.md` + `resume.pdf` (email) or `linkedin.md` (LinkedIn) |
| `data/review_assets.json` | PDF urls on the review page |
| `case-studies/barkath/` | Barkath case study: `Barkath_Case_Study.pdf` (LinkedIn carousel), `post.md` (post text), `node case-studies/barkath/build.js` rebuilds it |
| `docs/job-sites.md` | Sites Abrar logs in to. |

Setup in a fresh session: `npm install` (Lato font, js-yaml; Playwright + Chromium are preinstalled).

## Job id

`YYYY-MM-DD-<company-slug>-<role-slug>`, e.g. `2026-12-09-optmyzr-pd2`.

## Status values (data/jobs.csv)

`unverified` (found in search, page not read) → `found` (posting read, live) →
`shortlisted` (score ≥ threshold) → `prepared` (folder ready, awaiting review) →
`approved` → (`scheduled`) → `applied` → `interview` / `rejected` / `offer`.
`scheduled` = an email job sitting in Gmail's Scheduled folder: not sent yet, never counted as applied.

**`applied` means it really reached the company** (set by Abrar 2026-12-13). Set it only with proof, and write
the proof into job.md: a confirmation page or message from the company's form ("thank you, received"), a
confirmation email from the company, or, for email jobs, the email visible in Gmail's **Sent** folder (not
Scheduled). No proof = the job stays `approved` (or `scheduled`) and Abrar hears about it. "You already applied"
proves an application exists, but check Gmail for the company's confirmation and its date and write down
whether the application was ours or Abrar's own earlier one (WSA 2026-11-24 was his own).
Referral emails follow the same rule: `scheduled` until seen in Sent, then `emailed`.
Side exits: `skipped` (low score or Abrar said no; end notes with `skipped YYYY-MM-DD: <one plain line why>`, shown on the review page as the skip reason), `closed` (posting gone).

Sources: LinkedIn / company sites from the morning run; `night:<site>` (job sites, night run);
`post:linkedin` (a LinkedIn post asking designers to email a portfolio; url = the post, notes start
`email: <address> · poster: <name, title> · posted <date> · ...`). See "Hiring-post emails".

## Token budget (Abrar is on a small plan; set 2026-12-18)

Everything that enters a session is re-sent on every later step, so keep sessions lean, but never skip work for it.
- Never read `data/jobs.csv` or `data/referrals.csv` whole: use `python3 scripts/csvq.py jobs|refs find|status|id|counts ...`
  and `python3 scripts/csvq.py email <address>` (never-twice check). Add new rows with a short Python csv snippet;
  change a status ONLY with `scripts/status.py` (never by hand).
- Web pages: `scripts/fetch_page.js <url> 6000` first (default 12000); browser tools: get_page_text with max_chars,
  `find` / read_page filter "interactive" to locate controls, screenshots only when text can't answer (scale 0.5).
- Read each file once, only the part you need (grep / offset+limit for big ones); keep Bash output short (-q, | tail).
- One task per session: start a fresh session for unrelated work instead of continuing a long one.

## Runbooks (read the one you need before starting; not loaded automatically)

| Doing this | Read first, in full |
|---|---|
| The morning run (scheduled or by hand), finding/verifying/scoring/preparing jobs, the review page, submitting approved jobs, the night run's rules | `docs/runbook/daily-run.md` |
| The Monday learning review, writing or applying a suggested change, "why no replies?" questions | `docs/runbook/learning.md` |
| Any email (hiring-post, follow-up, recruiter, referral, studio, agency), referrals, outreach people, LinkedIn cards, Gmail safety | `docs/runbook/outreach.md` |

The morning run reads BOTH files before step 1 and follows them fully ("never skip a step").
Section names inside them are unchanged, so "Daily automated run", "Submitting approved jobs",
"Hiring-post emails", "Referrals", "Outreach for every job", "Email safety", "Recruitment agencies"
and "Design studios" refer to sections in those files.

Gmail, always: at most 5 emails a night in total, only addresses written out in full on a public page,
never the same address twice, pause 3 days on any bounce (details: outreach.md "Email safety").

## Tailoring rules (non-negotiable)

- Only facts in `profile/resume.yaml`. Never invent tools, clients, metrics, titles, years,
  degrees or responsibilities. If a JD asks for something Abrar lacks, leave it out.
- Allowed: rewrite the summary for the role, change the headline to the posting's title
  (if it truthfully describes his work), reorder bullets/projects/skills so the most
  relevant come first, mirror the JD's wording for skills he really has, drop weak bullets.
- Don't frame Abrar as a "dashboard designer". He designs web apps, mobile-first consumer flows (Nike),
  websites (Enspirit, built in Framer), a corporate travel platform (Encore) and enterprise dashboards (BMI).
  Lead the headline and summary with what the posting is about; mention dashboards first only when the
  role is dashboard- or data-heavy.
- Use the UX terms recruiters search for wherever they are true for the work (information architecture, progressive disclosure, visual hierarchy,
  cognitive load, usability testing, time on task, semantic tokens, design QA), first the ones the posting uses. Abrar asked 2026-12-28. Never user interviews.
- Portfolio link (Abrar, 2026-12-31): always https://syed-abrar.vercel.app, on resumes, forms, emails and LinkedIn messages. The old
  syedabrar.framer.website stays online for what was already sent, but never goes on anything new. If an older draft still has it, change it before sending.
- Keep to one page. Check the rendered PDF.
- Attach the copy named after Abrar, never `resume.pdf`: `render.js` writes `Syed_Abrar_Ali_Resume.pdf` /
  `Syed_Abrar_Ali_Cover_Letter.pdf` next to `resume.pdf` / `cover_letter.pdf` (recruiters see the file name; Abrar 2026-12-17).
  `submit_form.js` picks the named copy itself. Keep `resume.pdf` as the internal name (review assets use it).

## How Abrar is presented (set by Abrar 2026-12-31; applies to everything: resumes, emails, cover letters, form answers, bios, portfolio)

**A designer who untangles complex products, designs them in Figma, and brings them to life in real code with Claude Code. AI gives speed; he makes the decisions.**
1. Complex problems first: he understands complex flows and multi-role products and makes them simple.
2. Taste and experience: 3 years of designing real products in Figma. He is a designer, never "an AI designer" or a developer.
3. Goes past the mockup: turns his designs into working websites and UI with Claude Code. He knows which tool a job needs, plugs it into Claude Code
   through MCP and makes it part of his process. Say it as that skill (choosing and combining tools for a better result), not just "connected to Figma".
   He also builds quick automations and small tools that speed up his work (example: Adopt, his Figma plugin).
4. He decides what stays, what goes and when it's ready. Never write it so that AI sounds like the one designing.
- Show it with proof, don't claim it: BookMyCA (designed in Figma, built with Claude, live), Baseline (design system AI agents build from),
  his portfolio (built in code with Claude Code), Barkath (his own budget app, designed by him and built with Claude Code). Never write "stands out from other designers", "great taste" or "AI expert".
- How much: the resume summary and AI Tools line always carry it. In emails, cover letters and answers one natural sentence is enough;
  give it more room when the posting mentions AI, prototyping in code, startups or websites. The matching project still leads.
- Limits: say "built with Claude" / "with Claude Code". Never claim hand-written code, production engineering, a programming language, or MCP servers he built himself.

## Matching projects (set by Abrar 2026-12-12)

Every application text points to the project of Abrar's that is closest to what the company does,
not Nike/BMI by default. Read the company's product, industry and (for studios) their own case
studies, then pick from `profile/projects.md` using each project's `Matches:` line:
media/entertainment or marketplaces → Seeneemaa · fintech, payments, personal finance, 0-to-1, "designers who build" → Barkath ·
legal, B2B services, logos → BookMyCA (also fintech) ·
design systems, AI tools → Baseline or BMI Tonic + MUI · branding → Empath, BookMyCA, Seeneemaa ·
travel/booking → Encore (screens private), Empath · consumer/mobile, e-commerce → Nike · data,
dashboards, enterprise → BMI · websites → Enspirit website, BookMyCA, Sportster.
- Emails, cover letters, form answers, referral and studio emails: any project in the bank, said as
  Enspirit work ("at Enspirit" / "for a client at Enspirit"), only what the bank says is safe. Exception: **Barkath is his own
  personal project**, never Enspirit work; never share its app link or repository.
- Resume: the 4 default projects plus the optional `extra_projects` in `profile/resume.yaml`
  (Seeneemaa, BookMyCA, Baseline, Empath, Barkath); `project_order` picks 3-4. With an optional project in,
  trim with `project_bullet_order` (about 7-8 project bullets in all) so it stays one page. Projects not in resume.yaml
  (Sportster, Landeed Vault...) never go on a resume.
- Wording: simple sentences, a design term only here and there (user flows, information
  architecture, design system...), never a wall of jargon. No numbers except Nike's 6+ min → ~2 min
  (and Barkath's build times in projects.md).
  Never write an NDA line ("I can't share numbers because of NDA"): Abrar said no (2026-12-12).

## Applying rules

- Never submit without Abrar's explicit approval for that specific job. His Approve on the review
  page is that approval: after it, fill and submit the job yourself without asking again.
- Never pay fees, never accept terms beyond a normal application, never share passwords. Privacy-policy, data-consent
  and cookie popups that appear while filling or submitting a job application: click Accept / Agree (Abrar, 2026-12-14).
- Stop and ask on captchas, OTPs, assessments, or questions not covered by `answers.yaml`.
- Pace applications like a person (a few minutes apart); don't bulk-apply on LinkedIn.
- Write every free-text answer, bio and cover letter as Abrar writing it himself: first person ("I", "my"),
  plain and natural, like a person typing, not polished AI prose (no buzzwords, no "I'm passionate about
  leveraging", no em-dash flourishes). Keep it short and specific.
- Expected CTC on forms (set by Abrar 2026-12-11):
  - If the posting states a salary range, use the TOP of its range instead (always inside their budget). If their top is below 7, use their top as long as it is at least 6; below 6, skip the job.
  - Otherwise one number = 7 to 9 LPA, picked per job: 7 for small or early-stage startups, 8 for mid-size companies, 8.5-9 for MNCs, well-funded or US companies and senior-leaning or design-systems-heavy roles. Write the chosen number and why in that job's answers.yaml.
  - Free text: "7-10 LPA, negotiable based on the role" (or "<their top> LPA, negotiable based on the role" when the posting states a range). Never put 6 (his private floor) on a form unless it is the top of the posting's own range.

## Commit after every run

Commit `data/jobs.csv` and new `applications/` folders with a message like
`Daily run 2026-12-09: 14 found, 6 shortlisted`.
