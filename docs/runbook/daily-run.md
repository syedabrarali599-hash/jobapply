# Daily run and submitting (morning run)

Part of the jobapply runbook. CLAUDE.md (always loaded) holds the core rules: files, status values,
tailoring, matching projects, applying rules. Everything there still applies here.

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
6. **Apply** (only `approved` jobs): see "Submitting approved jobs" below. Then
   `python3 scripts/status.py <id> applied --proof "<confirmation>"`.

## Daily automated run (scheduled task, fresh session each morning)

Abrar only taps Approve/Skip on the review page. Keep everything else off his plate.

**Never skip a step** (set by Abrar 2026-12-15). Every step below runs every morning: find, prepare, outreach for
every job (incl. the 30-day backlog), referrals, agencies, studios, publish. A step may be left out only for a
strong, concrete reason (a hard rule forbids it, a limit is reached, a site blocks the cloud, no public email
exists); "to save time" or "nothing new" is never one. Write each skipped step and its reason in the commit
message and in the final reply.

1. Setup: `cd` into the repo, `npm install`. Then `python3 scripts/learn.py brief`: what earlier runs learned and the changes
   Abrar approved; follow them. On **Mondays** also do the weekly review in `docs/runbook/learning.md` (after step 2, before searching).
2. **Collect decisions**: `db_list` slug `eb426da7-3953-4b57-aec9-0b2de8942d31`, collection `decisions`.
   `approved` on a job that was never prepared (status `found`, `shortlisted`, `unverified` or `skipped`: Abrar
   tapped Approve in the Applications page's "Jobs found" panel, set 2026-12-27) = his approval as is, whatever
   the score: prepare it in step 5 like a `prepare` job (overrides score cut-off and soft filters; say in job.md it
   was approved from Jobs found), set status `approved` and submit it in step 6 with no second review. Hard rules
   still stop it (pay below his floor, Enspirit, a question answers.yaml doesn't cover): then tell Abrar.
   Keep that decision doc (the page shows it under "Being submitted").
   Docs `sug-*` are his answers to suggested changes: `python3 scripts/learn.py decide <sug-id> <decision>` for each, then do what it
   prints (idempotent; leave the doc). At the end of the run, before the page is built and committed: `python3 scripts/learn.py save "morning"`, and one
   `learn.py lesson` if the run taught something new.
   Write each with `python3 scripts/status.py <id> <status> --note/--proof` (never edit statuses by hand; it logs to job.md too): `approved` → status `approved`, `applied` → `applied`
   (log the date in job.md), `skipped` → `skipped`,
   `prepare` → prepare that job in step 5 (also for a `found`, `unverified` or `skipped` job: Abrar tapped
   "Prepare it (anyway)" in a run's job list, which overrides the score cut-off and soft filters; still never
   invent facts, and say in job.md why it was prepared), then DELETE its `prepare` decision doc (`db_write` op delete)
   so the page shows it as a fresh card to approve (a leftover `prepare` doc hides it as already decided).
   Apply any `note` to that job's files.
3. **Find**: `python3 scripts/search_linkedin.py search --days 3 --pages 5` (Abrar approved 5 pages 2026-12-30; prepare good LinkedIn jobs first; searches
   Hyderabad only), plus web search for the target titles + Hyderabad on
   company career pages / Greenhouse / Lever / Ashby / Workable. Skip postings older than 45 days.
   **Known blocked sites** (Abrar 2026-12-31): read `data/blocked_sites.yaml` first. Skip every site there whose
   `retest` date is still ahead: don't open it, don't list it as a problem. On its retest date try it once and update
   the row. A site that fails 3 runs in a row gets a row of its own. This is the one allowed standing skip.
   Also search these no-login portals with `node scripts/fetch_page.js "<url>"` (first page each; tested
   2026-12-17, see `docs/job-portals.md`). Keep only Hyderabad onsite/hybrid design cards posted in the
   last 7 days; `source` = the site name in lower case; url = the job's own page on that site (open it to
   verify, then prefer the company's own posting if the card links one):
   - Shine: `https://www.shine.com/job-search/<kw>-jobs-in-hyderabad` for ux-designer, ui-ux-designer, product-designer
   - Cutshort: `https://cutshort.io/jobs/user-experience-ux-design-jobs-in-hyderabad` and `.../ui-ux-designer-jobs-in-hyderabad`
   - Peerlist: `https://peerlist.io/jobs?location=Hyderabad` (design titles only)
   - Weekday: `https://www.weekday.works/jobs/product-designer-jobs-in-hyderabad`
   - Built In: `https://builtin.com/jobs/as/india/hyderabad/design-ux`
   - **Company careers pages** (set up 2026-12-25): `python3 scripts/watch_careers.py --add` checks the ~36 companies in
     `data/companies.yaml` straight from their own boards and adds new Hyderabad design jobs as `unverified`
     (source `watch:<company>`). Verify, score and prepare them first: they are fresh and often on no job board,
     so applying the same day is the point. A `page`-type row's url is the company's careers page: open it and
     find the posting's own link before scoring; drop headings that aren't jobs as `skipped`. Boards that fail are
     listed in the output; note them in the commit message, never retry in a loop. "Workday asked for
     a robot check" is expected: never retry or work around it, and leave those companies out of the report. The Mac also runs `--alert`
     six times a day (launchd `com.jobapply.careers-watch`, copy in `scripts/`), which only sends phone alerts.
   Google Jobs blocks scripts with a robot check: never try to get around it; the web search above covers it.
   A site that returns 403/429 or a sign-in page from the cloud is skipped that morning with the reason in
   the commit message (never retried in a loop). Naukri, Indeed, foundit, Instahyre and Wellfound stay with
   the night run (they block scripts or need a login).
   Also take every `unverified` row with source `night:<site>`: the 12:30 am night run found it on
   Naukri, Indeed, foundit, Instahyre, Wellfound, Shine, Hirist or Dribbble in Abrar's browser. Verify, score and
   prepare those like any other job (open the posting; if the cloud can't open it, score it from
   the notes and mark it a browser job in `why`). If the notes hold too little to score it (no years, duties or skills),
   set it `found` and add the word `needs-details` to its notes: the night run opens it in Chrome, adds the details
   and makes it `unverified` again, and the next morning run scores it. Never add `needs-details` to a job twice.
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
   (skip its page if `data/blocked_sites.yaml` lists it; `scripts/fetch_page.js`, or web search "<company> careers UX designer Hyderabad" when the url is
   empty; save a working url back into the file). Any UX/UI/product/experience design role in Hyderabad
   that passes the hard filters is shortlisted from score 60 instead of 70 (the 15-a-day cap still
   applies; mark `why` "big co"). Most need an account (Workday etc.): they are browser jobs.
   Then the **follow-up queue** (set up 2026-12-25): `python3 scripts/followups.py` lists every applied job (day 2-30)
   by next step. Work it top down: `prepare` → draft for the found person (Referrals step 2); `find`/`next` rows
   marked `<- today` (4 a day, newest applications first) → research people as in "Outreach for every job" and draft
   for them in the same run. `you` and `waiting` need nothing from the run. Most applied jobs had no person at all
   (37 of 54 on 2026-12-25): this is the main way they now get one. Its limits still apply (2 people per company,
   ~10-email queue, public addresses only). **Email first**: find a public email before making any LinkedIn card;
   a LinkedIn connect not accepted in 7 days makes the job `next` again (outreach.md "Referrals" step 4).
   Then "Outreach for every job" (people for newly approved jobs), the "Referrals" step, the "Recruitment agencies" step (targets, up to 3 agency emails,
   `docs/agencies.md`, new `data/inbox.csv` messages) and the "Design studios" step below.
6. **Publish**: upload new PDFs with `upload_asset`, add urls to `data/review_assets.json`,
   `python3 scripts/build_review.py data/review_assets.json`, `get_artifact` for the live
   version, `publish_files` `out/review/index.html`. The page shows only `prepared` jobs.
7. **Commit and push** to `main`: `Daily run YYYY-MM-DD: X found, Y to approve`.
8. **Final reply = the notification Abrar reads on his phone.** At most 4 short lines:
   "N new applications to approve: https://claude.ai/artifact/W3x3KpgUHqzpJNJ9gNJNZe",
   then the top 1-3 as "Company - Role (score)", then "M approved, waiting to be submitted"
   if any, "K LinkedIn messages waiting for you" when followups.py has `you` rows older than 2 days, "N recruiter messages (Naukri + Gmail)" when data/inbox.csv got new ones (`site` naukri or gmail; Gmail rows come from the night run's Part G-inbox), and "Emails paused until <date>" while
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
  a few minutes apart. Exit 0 = confirmed: `python3 scripts/status.py <id> applied --proof
  "<submit_result.txt summary>"`, then the `db_write` it prints.
  Exit 1 (captcha, missing field) or 2 (no confirmation): leave it `approved`, note "submit unconfirmed
  <date>" in job.md, mention it in the final reply, never retry blindly (a second submit can duplicate the
  application). Only a confirmation email from the company (the night run checks Gmail) turns it `applied`.
- **Browser** (needs an account: LinkedIn Easy Apply, Naukri, Workday, amazon.jobs...). These
  can't be submitted from the cloud. The review page offers Save resume / Save cover letter,
  Copy steps (a prompt for Claude in Chrome that stops before Submit) and a Submitted button
  (writes decision `applied`). Never ask for or store Abrar's passwords. An account a job needs may be created
  with "Continue with Google" (his Gmail, no password; Abrar allowed this 2026-12-14); password- or code-only sign-ups go
  to him as an alert.
  **Night run** (local Mac task `night-login-applications`: fires every 30 min 8 pm-7 am IST and works in pieces via `scripts/night_gate.sh`: a checklist of parts (core every night; other portals and profiles on odd night-dates, LinkedIn posts and referral people on even ones; Wellfound, Dribbble, job-alert emails and the employer-block check once a week), split since 2026-12-31 into 3 blocks (inbox + forms + emails, job sites, profiles + people + submit check), each in its own fresh session to save tokens; a lid closed midway is resumed by the next fire after the laptop wakes; it waits when Chrome is closed or the extension is down; a run heartbeat stops two runs overlapping; the night only counts as done when every part is done or blocked; the schedule stays fixed (every 30 min, 8 pm-7 am; the task never changes its own schedule since 2026-12-23, when a failed self-restore had stopped it for 4 nights), and once a night is done the remaining fires stop at the gate; anything that needs Abrar (captcha, sign-in, stuck job, extension down) goes to his phone with `scripts/notify.sh`, since PushNotification can't reach his phone from a scheduled run): searches Naukri, Indeed,
  foundit, Instahyre, Wellfound, Shine, Hirist and Dribbble Jobs (the last three search only) in Chrome and adds new jobs as `unverified`
  (source `night:<site>`) for the morning run to score. It also refreshes his profile on Naukri, foundit,
  Instahyre and Wellfound (never LinkedIn; not Indeed or Cutshort, where it is hidden) with one tiny truthful edit, and once a
  week checks Enspirit/Enterpi are still blocked or the profile hidden (`profile/portal_profile.md` has the text and privacy state). It also searches
  LinkedIn posts for hiring managers asking for portfolios by email (source `post:linkedin`, see
  "Hiring-post emails"), schedules approved emails and follow-ups from his Gmail, works at a slow
  human pace (`scripts/pause.sh`; ~1.5-2 h a night, Naukri: last 7 days, up to 12 searches x 3 pages, at most 60 Naukri page loads, full stop for the night at any captcha or warning; one-click "I'm interested" on up to 6 well-fitting Hyderabad design jobs a night, never a form), and fills
  approved browser jobs (weekend hold: not on the Saturday night run; the Sunday night run fills them) in Abrar's **Chrome** browser (switched from Dia 2026-12-24 after Dia 1.63 broke the extension; the Claude extension runs there; tools are
  named `mcp__claude-in-chrome__*`). **It never clicks the final Submit** (set by Abrar 2026-12-14: Claude's
  safety check blocks that click in the unattended run): it fills every step, writes `applications/<id>/filled.yaml`
  (shown as "What I entered"), leaves the tab open in Chrome and sends one phone alert listing the forms right after filling them; Abrar
  presses Submit himself, usually within minutes. The night run's last part (H-submit-check, read only; it replaced the
  4 pm task on 2026-12-18) checks those tabs, the sites' "Applied" markers and Gmail, and marks the submitted ones
  `applied`, so he needn't tap Submitted (he still can). The job stays `approved` until then; a Submitted decision or
  the company's confirmation email makes it `applied` (`scripts/status.py` renames filled.yaml to submitted.yaml). Stop only for sign-in, OTP,
  assessment, fees or a question `answers.yaml` doesn't cover (a captcha is fine: he solves it at Submit). Everything else (decisions, no-login submits, search, prepare, publish) stays in
  the 7:45 am cloud run.

Prefer auto jobs: when two jobs score close, keep the auto one, and say in `why` when a job
needs his browser. Final reply adds "K submitted for you" when the run submitted any.
