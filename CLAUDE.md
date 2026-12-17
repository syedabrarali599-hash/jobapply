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
| `scripts/notify.sh` | Phone alert via the ntfy app: `scripts/notify.sh "msg" [high]`. Topic is private, in `~/.jobapply_night/ntfy_topic` (never in this public repo) |
| `applications/<id>/submitted.yaml` | What was entered on a submitted form: every question as worded and the exact answer, plus confirmation. Written by `submit_form.js --submit` and by the night run before each Submit; shown on the review page as "What I entered" (Abrar asked 2026-12-13) |
| `applications/<id>/email.md` | Email jobs only (LinkedIn hiring posts): To/Subject/Post lines, then `## Body`. `followup.md` same format |
| `data/referrals.csv` | Referral targets and people, one row each; never delete rows (see "Referrals") |
| `referrals/<id>/` | Drafts per person: `meta.yaml` (`why`), `email.md` + `resume.pdf` (email) or `linkedin.md` (LinkedIn) |
| `data/review_assets.json` | PDF urls on the review page |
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
Side exits: `skipped` (low score or Abrar said no; reason in notes), `closed` (posting gone).

Sources: LinkedIn / company sites from the morning run; `night:<site>` (job sites, night run);
`post:linkedin` (a LinkedIn post asking designers to email a portfolio; url = the post, notes start
`email: <address> · poster: <name, title> · posted <date> · ...`). See "Hiring-post emails".

## Daily run

1. **Find.** Run `scripts/search_linkedin.py search`, then search every source in `docs/job-sites.md` plus web search for each title in
   `profile.yaml > target_roles` + "Hyderabad". Prefer the company's own posting
   (career page or Greenhouse/Lever/Ashby/Workable/Keka) over aggregator copies.
   Dedupe against `data/jobs.csv` by company + title. Don't call sites' private/internal
   APIs (e.g. Naukri's) from here; search those in Abrar's logged-in browser instead.
2. **Verify.** Open each posting. Record location, work mode, years, salary, date.
   Mark `closed` if it's gone, `skipped` if it fails a hard filter:
   not in Hyderabad (onsite/hybrid; remote roles are skipped: Abrar wants Hyderabad only) · not full-time · Lead/Principal/Staff/Manager · minimum years
   asked above 7 (e.g. "8+ yrs"; "5-8 yrs" is fine) · pay clearly below 6 LPA · posted more
   than 45 days ago · excluded company (Enspirit/Enterpi).
3. **Score** (0–100, weights in `profile.yaml`):
   - role_fit 30: title and core work match a target role
   - skills_and_domain 25: dashboards/data-heavy, enterprise/B2B, admin/internal tools,
     design systems/tokens, Figma, Framer, AI-assisted design
   - seniority_fit 15, judged by the posting's MINIMUM years: up to 5 yrs (incl. "5-8 yrs") = 15;
     6–7 yrs = 11; above 7 skip. Abrar has 3 yrs but works at a 5–6 yr level: never call him
     "short" on years or cut role/skills points for it. A 5–8 yr role with good fit gets shortlisted.
   - location_fit 10, pay_fit 10, company_and_freshness 10 (posted < 30 days scores high)
   Write a one-line reason in notes. ≥ 70 → `shortlisted`. Keep the best 10–15 per day.
4. **Prepare** each shortlisted job in `applications/<id>/`:
   - `job.md`: posting URL, apply URL, platform, key requirements (near-verbatim), score
     breakdown, and *why Abrar fits* (3 bullets mapping requirements to resume evidence).
   - `meta.yaml`: company, title, location, posted, url, platform, score + breakdown, fit, gaps
     (the review page is built from this).
   - `tailoring.yaml` → `python3 scripts/tailor.py applications/<id>/tailoring.yaml` writes
     `resume.yaml` and `resume.pdf` (must be 1 page). Only headline/summary are free text.
     `project_order` picks the best-matching 3-4 projects from `projects` + `extra_projects`.
   - `cover_letter.yaml` → render `cover_letter.pdf`. 3–4 short paragraphs, specific to the
     company and role, citing the 2 projects that best match the company (see "Matching projects"). No clichés, no flattery, under 300 words.
   - `answers.yaml`: every form question the posting/platform asks, with the answer, taken
     from `profile/answers.yaml`. Unknowns marked `ASK`.
   Set status `prepared`.
5. **Review page** (artifact slug `eb426da7-3953-4b57-aec9-0b2de8942d31`,
   https://claude.ai/artifact/W3x3KpgUHqzpJNJ9gNJNZe):
   - It is a one-screen dashboard (set up 2026-12-13): counts, Needs you, Coming up, What happened, stats,
     All jobs; cards open in a side panel. `build_review.py` computes everything (no tokens). "What happened"
     reads run commit messages into `data/run_log.json` (commit it): keep subjects as
     `Daily run YYYY-MM-DD: ...` / `Night run YYYY-MM-DD Part X: ...`.
     Tapping a "What happened" run opens its full commit message (the body) plus every job that run found,
     grouped by status (to review, approved/applied, found under 70, unchecked, skipped with reason, closed),
     each openable (Abrar asked 2026-12-17). So write each run's commit body as a readable list of what it did
     and why things were skipped; that body is what he reads.
   - Upload new PDFs with `upload_asset`; add their `/_blob/` urls to `data/review_assets.json`.
   - `python3 scripts/build_review.py data/review_assets.json`, then `publish_files` with
     slug + base_version (`get_artifact` gives the live version), file `out/review/index.html`.
   - Read decisions with `db_list` collection `decisions`: one doc per job id,
     `{decision: approved|skipped|prepare, note, at}`. Copy them into `data/jobs.csv`
     (`approved` / `skipped`; `prepare` = prepare that "also found" job next run).
     Apply any note before applying. Remove applied/skipped jobs from the page next run
     (move their folders' status on, keep folders).
6. **Apply** (only `approved` jobs): see "Submitting approved jobs" below. Record date and
   confirmation in `job.md`; set status `applied`.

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
- Keep to one page. Check the rendered PDF.
- Attach the copy named after Abrar, never `resume.pdf`: `render.js` writes `Syed_Abrar_Ali_Resume.pdf` /
  `Syed_Abrar_Ali_Cover_Letter.pdf` next to `resume.pdf` / `cover_letter.pdf` (recruiters see the file name; Abrar 2026-12-17).
  `submit_form.js` picks the named copy itself. Keep `resume.pdf` as the internal name (review assets use it).

## Matching projects (set by Abrar 2026-12-12)

Every application text points to the project of Abrar's that is closest to what the company does,
not Nike/BMI by default. Read the company's product, industry and (for studios) their own case
studies, then pick from `profile/projects.md` using each project's `Matches:` line:
media/entertainment or marketplaces → Seeneemaa · fintech, legal, B2B services, logos → BookMyCA ·
design systems, AI tools → Baseline or BMI Tonic + MUI · branding → Empath, BookMyCA, Seeneemaa ·
travel/booking → Encore (screens private), Empath · consumer/mobile, e-commerce → Nike · data,
dashboards, enterprise → BMI · websites → Enspirit website, BookMyCA, Sportster.
- Emails, cover letters, form answers, referral and studio emails: any project in the bank, said as
  Enspirit work ("at Enspirit" / "for a client at Enspirit"), only what the bank says is safe.
- Resume: the 4 default projects plus the optional `extra_projects` in `profile/resume.yaml`
  (Seeneemaa, BookMyCA, Baseline, Empath); `project_order` picks 3-4. With an optional project in,
  trim with `project_bullet_order` (about 7-8 project bullets in all) so it stays one page. Projects not in resume.yaml
  (Sportster, Landeed Vault...) never go on a resume.
- Wording: simple sentences, a design term only here and there (user flows, information
  architecture, design system...), never a wall of jargon. No numbers except Nike's 6+ min → ~2 min.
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

## Daily automated run (scheduled task, fresh session each morning)

Abrar only taps Approve/Skip on the review page. Keep everything else off his plate.

**Never skip a step** (set by Abrar 2026-12-15). Every step below runs every morning: find, prepare, outreach for
every job (incl. the 30-day backlog), referrals, agencies, studios, publish. A step may be left out only for a
strong, concrete reason (a hard rule forbids it, a limit is reached, a site blocks the cloud, no public email
exists); "to save time" or "nothing new" is never one. Write each skipped step and its reason in the commit
message and in the final reply.

1. Setup: `cd` into the repo, `npm install`.
2. **Collect decisions**: `db_list` slug `eb426da7-3953-4b57-aec9-0b2de8942d31`, collection `decisions`.
   Write them into `data/jobs.csv`: `approved` → status `approved`, `applied` → `applied`
   (log the date in job.md), `skipped` → `skipped`,
   `prepare` → prepare that job in step 5 (also for a `found`, `unverified` or `skipped` job: Abrar tapped
   "Prepare it (anyway)" in a run's job list, which overrides the score cut-off and soft filters; still never
   invent facts, and say in job.md why it was prepared), then DELETE its `prepare` decision doc (`db_write` op delete)
   so the page shows it as a fresh card to approve (a leftover `prepare` doc hides it as already decided).
   Apply any `note` to that job's files.
3. **Find**: `python3 scripts/search_linkedin.py search --days 3 --pages 3` (searches
   Hyderabad only), plus web search for the target titles + Hyderabad on
   company career pages / Greenhouse / Lever / Ashby / Workable. Skip postings older than 45 days.
   Also search these no-login portals with `node scripts/fetch_page.js "<url>"` (first page each; tested
   2026-12-17, see `docs/job-portals.md`). Keep only Hyderabad onsite/hybrid design cards posted in the
   last 7 days; `source` = the site name in lower case; url = the job's own page on that site (open it to
   verify, then prefer the company's own posting if the card links one):
   - Shine: `https://www.shine.com/job-search/<kw>-jobs-in-hyderabad` for ux-designer, ui-ux-designer, product-designer
   - Cutshort: `https://cutshort.io/jobs/user-experience-ux-design-jobs-in-hyderabad` and `.../ui-ux-designer-jobs-in-hyderabad`
   - Peerlist: `https://peerlist.io/jobs?location=Hyderabad` (design titles only)
   - Weekday: `https://www.weekday.works/jobs/<kw>-jobs-in-hyderabad` for product-designer, ux-designer, ui-ux-designer
   - TimesJobs: `https://www.timesjobs.com/candidate/job-search.html?searchType=personalizedSearch&from=submit&txtKeywords=<kw>&txtLocation=Hyderabad` for ux+designer, product+designer
   - Built In: `https://builtin.com/jobs/as/india/hyderabad/design-ux`
   Google Jobs blocks scripts with a robot check: never try to get around it; the web search above covers it.
   A site that returns 403/429 or a sign-in page from the cloud is skipped that morning with the reason in
   the commit message (never retried in a loop). Naukri, Indeed, foundit, Instahyre and Wellfound stay with
   the night run (they block scripts or need a login).
   Also take every `unverified` row with source `night:<site>`: the 12:30 am night run found it on
   Naukri, Indeed, foundit, Instahyre, Wellfound, Shine, Hirist or Dribbble in Abrar's browser. Verify, score and
   prepare those like any other job (open the posting; if the cloud can't open it, score it from
   the notes and mark it a browser job in `why`).
   Also take every `unverified` row with source `gmail:<site>` (job-alert emails the night run read in
   Gmail, Part G): verify, score and prepare them like `night:<site>` rows.
   Also take every `unverified` row with source `post:linkedin` and prepare it as an email job
   (see "Hiring-post emails"); score it from the notes (the cloud can't open LinkedIn posts).
   Skip anything already in `data/jobs.csv` (same company + similar title).
4. **Submit** approved auto jobs (see "Submitting approved jobs"). Weekend hold: on Saturday and Sunday
   (IST) submit nothing; keep them `approved` and say "M approved, will be submitted Monday morning".
   Monday's run submits them so they land before recruiters start the week.
5. **Verify, score, prepare** as in "Daily run" above (plus a `submit_plan.json` for no-login forms): only live postings, score ≥ 70, at most 15
   new per day, every one with `meta.yaml` (incl. a `why` line under ~80 chars), tailored
   resume, cover letter, answers. One page per resume. Never invent facts.
   Big-company track: also check every company in `data/big_companies.yaml` on its own careers site
   (`scripts/fetch_page.js`, or web search "<company> careers UX designer Hyderabad" when the url is
   empty; save a working url back into the file). Any UX/UI/product/experience design role in Hyderabad
   that passes the hard filters is shortlisted from score 60 instead of 70 (the 15-a-day cap still
   applies; mark `why` "big co"). Most need an account (Workday etc.): they are browser jobs.
   Then "Outreach for every job" (people for newly approved jobs), the "Referrals" step, the "Recruitment agencies" step (targets, up to 3 agency emails,
   `docs/agencies.md`, new `data/inbox.csv` messages) and the "Design studios" step below.
6. **Publish**: upload new PDFs with `upload_asset`, add urls to `data/review_assets.json`,
   `python3 scripts/build_review.py data/review_assets.json`, `get_artifact` for the live
   version, `publish_files` `out/review/index.html`. The page shows only `prepared` jobs.
7. **Commit and push** to `main`: `Daily run YYYY-MM-DD: X found, Y to approve`.
8. **Final reply = the notification Abrar reads on his phone.** At most 4 short lines:
   "N new applications to approve: https://claude.ai/artifact/W3x3KpgUHqzpJNJ9gNJNZe",
   then the top 1-3 as "Company - Role (score)", then "M approved, waiting to be submitted"
   if any, "N recruiter messages on Naukri" when data/inbox.csv got new ones, and "Emails paused until <date>" while
   data/email_pause.txt is active. If nothing new:
   "No new strong matches today." Nothing else.

### Submitting approved jobs

Two kinds of approved job:

- **Auto** (no-login company forms: Greenhouse, Lever, Ashby, Workable, SmartRecruiters,
  Teamtailor, Keka, plain career-site forms). When preparing, run `form_fields.js` on the apply
  page and write `applications/<id>/submit_plan.json` (see the header of `submit_form.js`).
  Answer every field from `answers.yaml`; a question it doesn't cover gets `"fill": "ASK"` and a
  short `"q"`; the review page then shows an answer box, and the answer arrives as that job's
  `note`. Never invent an answer. Run a dry run and check `form_filled.png`.
  In each daily run, after collecting decisions, for each `approved` job with a plan and no ASK
  left (put the note into the ASK field first): `node scripts/submit_form.js <plan> --submit`,
  a few minutes apart. Exit 0 = confirmed: status `applied`, write the date and
  `submit_result.txt` summary into job.md, and `db_write` decision `applied` for it.
  Exit 1 (captcha, missing field) or 2 (no confirmation): leave it `approved`, note "submit unconfirmed
  <date>" in job.md, mention it in the final reply, never retry blindly (a second submit can duplicate the
  application). Only a confirmation email from the company (the night run checks Gmail) turns it `applied`.
- **Browser** (needs an account: LinkedIn Easy Apply, Naukri, Workday, amazon.jobs...). These
  can't be submitted from the cloud. The review page offers Save resume / Save cover letter,
  Copy steps (a prompt for Claude in Chrome that stops before Submit) and a Submitted button
  (writes decision `applied`). Never ask for or store Abrar's passwords. An account a job needs may be created
  with "Continue with Google" (his Gmail, no password; Abrar allowed this 2026-12-14); password- or code-only sign-ups go
  to him as an alert.
  **Night run** (local Mac task `night-login-applications`: fires every 30 min 8 pm-7 am IST and works in pieces via `scripts/night_gate.sh`: a checklist of parts (core every night; other portals and profiles on odd night-dates, LinkedIn posts and referral people on even ones, ~1 h a night), so a lid closed midway is resumed by the next fire after the laptop wakes; a run heartbeat stops two runs overlapping; the night only counts as done when every part is done or blocked; once done, the task sets itself to a one-time 8 pm wake-up so it stops firing for the rest of the night, and the 8 pm run puts the half-hourly schedule back; anything that needs Abrar (captcha, sign-in, stuck job, extension down) goes to his phone with `scripts/notify.sh`, since PushNotification can't reach his phone from a scheduled run): searches Naukri, Indeed,
  foundit, Instahyre, Wellfound, Shine, Hirist and Dribbble Jobs (the last three search only) in Dia and adds new jobs as `unverified`
  (source `night:<site>`) for the morning run to score. It also refreshes his profile on those six
  portals (never LinkedIn) with one tiny truthful edit, after checking Enspirit/Enterpi are still
  blocked or the profile is hidden (`profile/portal_profile.md` has the text and privacy state). It also searches
  LinkedIn posts for hiring managers asking for portfolios by email (source `post:linkedin`, see
  "Hiring-post emails"), schedules approved emails and follow-ups from his Gmail, works at a slow
  human pace (`scripts/pause.sh`; ~1.5-2 h a night, Naukri: last 7 days, up to 12 searches x 3 pages, at most 60 Naukri page loads, full stop for the night at any captcha or warning; one-click "I'm interested" on up to 6 well-fitting Hyderabad design jobs a night, never a form), and fills
  approved browser jobs (weekend hold: not on the Saturday night run; the Sunday night run fills them) in Abrar's **Dia** browser (the Claude extension runs there; tools are
  named `mcp__claude-in-chrome__*`). **It never clicks the final Submit** (set by Abrar 2026-12-14: Claude's
  safety check blocks that click in the unattended run): it fills every step, writes `applications/<id>/filled.yaml`
  (shown as "What I entered"), leaves the tab open in Dia and sends one phone alert listing the forms; Abrar presses
  Submit himself. A daily 4 pm local task (`submit-check-4pm`, read only) checks those tabs, the sites' "Applied"
  markers and Gmail, marks the submitted ones `applied` and republishes the review page, so he needn't tap Submitted
  (he still can). The job stays `approved` until then; a Submitted decision or
  the company's confirmation email makes it `applied` (rename filled.yaml to submitted.yaml). Stop only for sign-in, OTP,
  assessment, fees or a question `answers.yaml` doesn't cover (a captcha is fine: he solves it at Submit). Everything else (decisions, no-login submits, search, prepare, publish) stays in
  the 7:45 am cloud run.

### Hiring-post emails (source `post:linkedin`)

Hiring managers post "we're hiring a UI/UX designer, send your portfolio to x@company.com" with no
listing. The night run (Part D) finds them in Abrar's browser and adds `unverified` rows. Nothing is
ever sent without his Approve on the review page.

- **Morning run prepares** `applications/<id>/` with: `meta.yaml` (as usual, plus `platform: email`,
  `to: <address>`, `subject:`, `url:` = the post link, a `why` line ending "· email"); `tailoring.yaml`
  -> tailored `resume.pdf` (1 page; upload it and add its url to review_assets.json); `job.md` (post
  summary, poster, email, score, why he fits); and `email.md`:
  ```
  # Email: <Company> - <Role>
  To: <address>
  Subject: <Role> - Syed Abrar Ali (portfolio + resume)
  Post: <post url>

  ## Body
  Hi <first name>,
  ...
  ```
  The body is 5-7 short lines in Abrar's own voice ("Write as Abrar" rules): he saw their post, why
  this role fits (specific to the post), 1-2 matching real projects (see "Matching projects"), he can
  join by early January, portfolio https://syedabrar.framer.website, resume attached, then "Thanks,
  Abrar" and his phone. No cover letter, no answers.yaml. Status `prepared`.
- **Review page** shows it as an Email card: recipient, post link, subject, full text, Approve email /
  Skip, and a note box (a note is an edit to the email, applied before sending).
- **Night run** (Part A) schedules approved emails from his Gmail in Dia, resume attached, for the
  next weekday 9:30-10:30 am IST, then sets status `scheduled` and `scheduled_for:` / `followup_due:` (+6 days)
  in meta.yaml. Once the send time has passed and the email shows in Gmail's Sent folder, it sets `applied`
  and `sent: <date>`. Never the same address twice. It also records replies as `reply:` in meta.yaml.
- **Follow-up**: when `followup_due` <= today, status is `applied`, and meta.yaml has no `reply` and
  no `followup_sent`, the morning run writes `applications/<id>/followup.md` (same format; a 2-3 line
  polite nudge, no new claims). The review page shows a Follow-up card (decision doc `<id>--followup`);
  after Approve the night run replies in the same Gmail thread. At most one follow-up per address.

### Referrals

Goal: referrals into target companies. EMAIL = Claude finds, drafts, Abrar approves, the night run
sends. LINKEDIN = Claude prepares everything and Abrar sends it himself. Claude NEVER sends LinkedIn
messages or connection requests, and never likes, follows or comments.

`data/referrals.csv` columns: id, added_on, company, job_id, name, title, linkedin_url, email,
email_source, channel, status, last_update, notes.
- A company row (`id ref-<company-slug>`, no name, status `target`). Keep ~25 targets: first companies
  with an open design role in jobs.csv (status found/shortlisted/prepared/approved, score 60+), then
  strong-fit product/SaaS companies with a Hyderabad office (B2B, dashboards, design systems).
  Never Enspirit/Enterpi. Add new targets in the morning run as jobs appear; set `closed` when the
  company has no open role and no person is in progress.
- A person row (`id ref-<company-slug>-<person-slug>`), added by the night run (Part E) or by the morning
  run's web research ("Outreach for every job", studios) with status `found`. `email` only if publicly published (`email_source` says where; never a guessed pattern);
  `channel` = `email` if there is one, else `linkedin`. Never anyone currently at Enspirit/Enterpi.
- Statuses: `target` → `found` → `prepared` (drafts ready, on the review page) →
  email: `approved` → `scheduled` (in Gmail's Scheduled folder) → `emailed` (seen in Sent) → `replied` / `referred` ·
  LinkedIn: `sent` → `accepted` → `nudged` → `replied` / `referred` · side exits `skipped`, `no_reply`, `closed`, `bounced` (see "Email safety").

Morning run, "Referrals" step (after preparing jobs, before publishing):
1. Copy decisions for `ref-*` docs into referrals.csv (`decision` → status; `<decision>_at` → last_update;
   `--followup` docs as for job emails). Email `applied` → `emailed`. Apply any `note`: if it says he was
   referred, set `referred`, and add "referred by <name> (<date>)" to that job's job.md log and jobs.csv notes.
2. Prepare up to 5-10 `found` people a day (open role first, at most 2 per company). In `referrals/<id>/`:
   - `meta.yaml`: `why` (under ~80 chars: role, why them, e.g. "designer on the team · MLRITM alum").
   - channel `email`: `email.md` (same format as hiring-post emails; Subject e.g. "Referral for the
     <Role> role at <Company>" for a designer, "<Role> role - Syed Abrar Ali" for a recruiter) and a
     tailored `resume.pdf` for that job (or the company's best-fit target role). To a designer: 4-6 lines,
     who he is, the specific role (job link), 1 real project that fits, would they be open to referring
     him or pointing him to the right person. To a recruiter: a short pitch for the role. Both: can join
     by early January, portfolio https://syedabrar.framer.website, resume attached, "Thanks, Abrar" + phone.
     Upload the PDF, add `<id>/resume.pdf` to review_assets.json.
   - channel `linkedin`: `linkedin.md` with sections `## Connection note` (under 300 characters, check the
     count), `## No note` (first message if he connects without a note), `## After accept` (thanks, job
     link, portfolio, the ask), `## Referral blurb` (3 lines they can paste into their referral form:
     who he is, years and focus, 1 project), `## Nudge` (2 lines, polite, once).
   All in Abrar's own voice ("Write as Abrar"): plain, short, specific to the person and job, no flattery,
   only facts from profile/resume.yaml. Status `prepared`.
3. Email follow-up: same rule as hiring-post emails (followup.md, `--followup` card, one only).
4. LinkedIn: no follow-up file needed; the page shows the Nudge once if "Accepted" is 4+ days old with no
   "Replied". After 14 days in `sent` with no accept, set `no_reply`.

Review page: a "Referrals" section. Email ones = Email card labelled "Referral email". LinkedIn ones =
profile link, job link, the messages for the current step with Copy buttons, and Sent / Accepted /
Replied / Skip (+ Nudge sent) buttons; decisions go to `decisions/<id>` and keep `<decision>_at` times.

Night run sends approved referral emails exactly like hiring-post emails (Gmail scheduled send, never the
same address twice across jobs and referrals, resume attached, marks `emailed`, records replies), and
finds people for targets in Part E (view only).

Final reply adds "R referral cards" when there are new ones, and "S studio emails" when there are new studio cards.

### Outreach for every job (set by Abrar 2026-12-13)

Applying is never the last step. Every approved job also gets direct, personal outreach to people at that
company, through the Referrals machinery (person rows in `data/referrals.csv` with that `job_id`).

- **When**: in the morning run that collects a job's `approved` decision (and, once, for jobs already
  `approved`/`applied` in the last 30 days that have no outreach yet). Email jobs (`post:linkedin`) already
  write to the hiring manager: count that as the first contact and add at most one more person.
- **Never delay the application for it.** The job is submitted as usual (Approve means submit). An outreach
  email for a job is only sent once that job is `applied`, so "I've just applied for <Role>" is true. At big
  companies with referral programmes the formal referral credit may be lost; the referrer can still message
  the recruiter, which is what helps.
- **Who** (research in the cloud: the posting itself, the careers/contact/team pages, the company's hiring
  posts found by web search, people's portfolios, Dribbble/Behance/Medium/GitHub, talks; the night run's
  Part E adds LinkedIn names):
  1. The recruiter / HR / talent-acquisition person handling the role (or design hiring), or the
     careers@/hr@/jobs@ address published on the company's own site.
  2. 1-2 design people: design manager / head of design / design lead, or a designer on the team
     (MLRITM alumni and 2nd-degree connections first).
  Add each as a person row (`ref-<company-slug>-<person-slug>`, job_id set, status `found`, `email` only
  if written out publicly, `email_source` = where; else channel `linkedin`). Add the `ref-<company-slug>`
  target row if it isn't there.
- **Prepare** in the same run (Referrals step 2): recruiter/HR = "I've just applied for <Role> (link)",
  2-3 lines why he fits with one matching project, portfolio, resume attached; design person = the
  referral ask; no email = LinkedIn card. Mark the recruiter one with `label: Recruiter email` in its
  meta.yaml. Every text personal and different; never the same wording to two people.
- **At most 2 people per company at a time** (rows in `prepared`/`approved`/`emailed`/`sent`/`accepted`/
  `nudged`): normally the recruiter/HR + one design person. Extra people stay `found` as backup. An email
  that got its one follow-up and 7 more days without a reply becomes `no_reply`; only then prepare the next.
- **Stop on reply**: once anyone at the company replies (a row `replied`/`referred`, or `reply:` in a job's
  meta.yaml), set the company's other open rows to `closed` ("someone replied <date>") and prepare no one
  else there. Abrar takes it from there.
- **The list per job**: `applications/<id>/job.md` gets an `## Outreach` section listing each person (name,
  role, channel, status), updated each run. The review page shows a job's outreach cards together, with
  "Approve all" for that company's emails.
- **Queue**: don't let more than ~10 approved-but-unsent emails pile up (sending is 5 a night); prepare new
  outreach only when the queue is below that.

### Email safety (Gmail; set by Abrar 2026-12-13)

Abrar's Gmail is the address he uses everywhere: it must never get flagged. Every email Claude prepares
or schedules follows this.
- **5 emails a night in total**: job emails, recruiter/referral, studio and agency emails and follow-ups
  together. Order: (1) follow-ups in existing threads, (2) hiring-post emails and recruiter/HR emails for
  jobs he applied to, (3) referral asks to design people, (4) studio emails, (5) agency emails; oldest
  approval first. The rest waits for the next night.
- **No bounces**: only addresses written out in full on a public page (`email_source` = that page). Never
  guess or pattern-build one, and never use email-finder tools (Hunter, Apollo, RocketReach, etc.).
- **Personal**: each email written for that person, plain text, one portfolio link (plus the job link),
  resume PDF attached, no tracking, no mail-merge tools. Scheduled one by one at different times between
  9:30 and 10:30 am IST on a weekday.
- **Never the same address twice**, at most one follow-up, never anyone who said no.
- **Pause on trouble**: the night run checks Gmail for bounces (mailer-daemon, "Address not found",
  "message blocked") every night. A bounce, or anyone saying the email landed in spam: that row becomes
  `bounced`, `data/email_pause.txt` gets "paused until <date + 3 days>: <reason>", no new emails go out
  until then (replies to people who answered are fine), and Abrar gets an alert. The morning run mentions
  an active pause in its final reply.

### Recruitment agencies (free for Abrar; set up 2026-12-12)

Agencies are paid by the hiring company. Abrar never pays anything. Same machinery as referrals, with
ids `ref-agency-<agency-slug>` in `data/referrals.csv`.
- **Targets** (morning run, until there are ~15): legitimate staffing/recruitment agencies that place
  UI/UX/product designers in Hyderabad (e.g. Xpheno, TeamLease Digital, Randstad, Michael Page, ABC
  Consultants, CIEL HR, Quess, Adecco, ManpowerGroup, Kelly, Careernet, Antal; check each is real and
  active). Row: company = agency, name "Recruitment team", title "Recruitment agency", channel `email` only
  with a CV-submission address published on the agency's own site (`email_source` = that page; never
  guessed), status `found`; notes "agency" + what they recruit for. Skip any agency that charges candidates,
  asks for "registration fees", or is WhatsApp-only.
- **Emails**: prepare like a recruiter referral email (`referrals/<id>/email.md` + `resume.pdf` from
  `out/general/`): Subject "UI/UX / Product Designer, 3 yrs, Hyderabad - Syed Abrar Ali"; 4-6 lines in his
  voice: who he is, 3 yrs, Nike/BMI work, design systems, Hyderabad only (onsite/hybrid), current 4.2 LPA,
  expected 7-10 LPA negotiable, notice 15-20 days, portfolio, resume attached. At most 3 agency emails a day
  on the review page. Night run sends approved ones like referral emails (never the same address twice).
- **Agency portals** that need an account: list them (name, CV-upload link, what it needs) in
  `docs/agencies.md` for Abrar to register himself. Never create accounts for him.
- **Agency recruiters on LinkedIn**: the night run (Part E, 24b2) adds them as person rows; they get
  LinkedIn cards like referral people (Abrar sends).
- **Published recruiter emails** (night run Part F, every night): agency recruiters' emails written out in a
  LinkedIn post, their Contact info/About, or a Naukri listing (`email_source` = that URL). Rows
  `ref-agency-<agency>-<person>`, channel `email`: prepare an agency email card for them (same template,
  mention the role they posted if any; up to 3 agency emails a day). Never guess or pattern-build an address.
- **One-time CV forms** (approved 2026-12-12): Xpheno, Randstad, CIEL HR, filled by the night run (Part F1).
- **Naukri inbox**: the night run logs recruiter/consultant messages to `data/inbox.csv` (status `new`).
  The morning run lists new ones in the final reply ("N recruiter messages on Naukri"), sets them `seen`,
  and prepares any Hyderabad design role they name like any other job. Flag fee/Aadhaar/PAN/WhatsApp-only
  asks as likely scams.

### Design studios (set up 2026-12-12)

Hyderabad design studios and digital agencies (client work: UI/UX, product, branding, websites) often
hire without posting. Reach them with an email that matches one of *their* projects to one of Abrar's.
Same machinery as referrals: ids `ref-studio-<slug>` in `data/referrals.csv`, drafts in `referrals/<id>/`,
review-page card "Studio email", night run sends approved ones (14b), never the same address twice.
- **Targets** (morning run, keep ~20-30 active): web search "UI UX design studio Hyderabad", "product
  design agency Hyderabad", "branding and digital agency Hyderabad", Clutch/GoodFirms/DesignRush lists, and
  the studios' own sites. Also use every source in `docs/studio-sources.md` (Abrar asked 2026-12-13):
  the Clutch Hyderabad lists (how to read them), other directories, Dribbble/Behance, studios that are
  hiring (incl. studio employers already in jobs.csv), awards/community lists, and the night run's
  LinkedIn finds, at the pace that page gives; verify its seed list. Take each studio's own website from
  its profile and add `website: <url>` to the row's notes. Keep only studios with an office in Hyderabad, **roughly 15-20+ people** (LinkedIn
  company size, team page or Clutch), real client work on their site, and a likely budget of **6 LPA or
  more** (skip tiny freelancer outfits). Never Enspirit/Enterpi. Row: id `ref-studio-<slug>`, company,
  status `target`, notes `studio · ~<size> · work: <1-2 of their projects> · roles: <open design roles or none> · match: <Abrar's project>`.
  Discretion (Abrar accepts the risk, but be a little careful): skip studios that clearly share clients or
  founders with Enspirit; never mention Enspirit's clients' internal details.
- **Research each target**: their Work/Case studies page (pick 1-2 projects) and Careers page (open
  design roles go into data/jobs.csv as normal jobs too). Pick the closest real match from
  `profile/projects.md`. **No close match → still pitch them** (set by Abrar 2026-12-12; never `closed`
  for this): use the default project list (the 4 default resume projects: Nike, BMI, Encore, Enspirit
  website), picking the 1-2 nearest to the studio's general kind of work (apps/mobile → Nike; enterprise,
  SaaS, data → BMI; websites/branding → Enspirit website; booking/multi-role products → Encore). Note
  `match: default (<projects>)` in the row; everything else (email, resume, limits) stays the same.
- **Who to reach: people first, not just careers@** (set by Abrar 2026-12-13). For every target studio,
  research the people: founder(s), creative director, head of design / design director, design lead, and
  the HR / talent person if they have one. Look in the cloud first: the studio's About/Team page, its
  blog and posts, founders' personal sites, Dribbble/Behance/Medium, talks and interviews, the Clutch
  profile (owner's name), LinkedIn profiles found by web search. The night run's Part E adds LinkedIn
  names for studios still without people. One row each: `ref-studio-<slug>-<person>`; a published
  careers@/jobs@/hello@ address is its own row `ref-studio-<slug>-desk` (`email_source` = that page).
  Email only an address written out in full on a public page (see "Email safety"); no email → LinkedIn
  card, Abrar sends it.
  **Who first** (at most 2 people per studio at a time, see "Outreach for every job"):
  - Small studio (under ~50 people): the most senior design person with a public email (founder,
    creative director, head of design), else the design lead. careers@/hello@ only if no person has a
    public email.
  - Bigger studio (~50+): one design person (head of design / design lead) plus the HR/talent person, or
    the careers@ address when no HR person has a public email.
  - The next person only after an active one ends with `no_reply`; nobody else once anyone there replies.
  A person's email is written to them: mention their own work (a project they led, a post or talk of
  theirs), then the studio email below, ending with a referral-style ask: "would you be open to a quick
  chat, or pointing me to the right person for design hiring?".
- **Email** (`referrals/<id>/email.md` + tailored `resume.pdf` with the matching project in `project_order`;
  `meta.yaml` `why` e.g. "their fintech site ↔ BookMyCA · open role" ). Post: line = the studio project page.
  Subject: "<Role> at <Studio> - Syed Abrar Ali" (open role) or "UI/UX designer - Syed Abrar Ali (portfolio)".
  Body 5-7 short lines, "Write as Abrar": the specific project of theirs he saw, the similar project he did
  at Enspirit and how it went (with a default project, don't call it "similar": say what he liked about
  their work, then what he did on his project) (from projects.md, simple words, a design term here and there), then either
  "I think I'd fit your <Role> opening" (open role, link it) or "if you have a design role open now or soon,
  I'd love to be considered"; can join by early January; portfolio https://syedabrar.framer.website;
  resume attached; "Thanks, Abrar" + phone. **At most 3 studio emails a day** on the review page.
  Follow-up: same rule as hiring-post emails (one, after 6 days, no reply).

Prefer auto jobs: when two jobs score close, keep the auto one, and say in `why` when a job
needs his browser. Final reply adds "K submitted for you" when the run submitted any.
