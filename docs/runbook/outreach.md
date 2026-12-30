# Outreach: hiring-post emails, referrals, email safety, agencies, studios

Part of the jobapply runbook. CLAUDE.md (always loaded) holds the core rules: files, status values,
tailoring, matching projects, applying rules. Everything there still applies here.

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
  join by early January, portfolio https://syed-abrar.vercel.app, resume attached, then "Thanks,
  Abrar" and his phone. No cover letter, no answers.yaml. Status `prepared`.
- **Review page** shows it as an Email card: recipient, post link, subject, full text, Approve email /
  Skip, and a note box (a note is an edit to the email, applied before sending).
- **Night run** (Part A) schedules approved emails from his Gmail in Chrome, resume attached, for the
  next weekday 9:30-10:30 am IST, then sets status `scheduled` and `scheduled_for:` / `followup_due:` (+6 days)
  in meta.yaml. Once the send time has passed and the email shows in Gmail's Sent folder, it sets `applied`
  and `sent: <date>`. Never the same address twice. It also records replies as `reply:` in meta.yaml.
- **Follow-up**: when `followup_due` <= today, status is `applied`, and meta.yaml has no `reply`, no
  `last_sent` (Abrar wrote to them himself, see the night run's GI4b) and no `followup_sent`, the morning run writes `applications/<id>/followup.md` (same format; a 2-3 line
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
1. Copy decisions for `ref-*` docs into referrals.csv with `python3 scripts/status.py <ref id> <status>` (`decision` → status; `<decision>_at` → last_update;
   `--followup` docs as for job emails). Email `applied` → `emailed`. Apply any `note`: if it says he was
   referred, set `referred`, and add "referred by <name> (<date>)" to that job's job.md log and jobs.csv notes.
2. Prepare up to 5-10 `found` people a day (open role first, at most 2 per company). In `referrals/<id>/`:
   - `meta.yaml`: `why` (under ~80 chars: role, why them, e.g. "designer on the team · MLRITM alum").
   - channel `email`: `email.md` (same format as hiring-post emails; Subject e.g. "Referral for the
     <Role> role at <Company>" for a designer, "<Role> role - Syed Abrar Ali" for a recruiter) and a
     tailored `resume.pdf` for that job (or the company's best-fit target role). To a designer: 4-6 lines,
     who he is, the specific role (job link), 1 real project that fits, would they be open to referring
     him or pointing him to the right person. To a recruiter: a short pitch for the role. Both: can join
     by early January, portfolio https://syed-abrar.vercel.app, resume attached, "Thanks, Abrar" + phone.
     Upload the PDF, add `<id>/resume.pdf` to review_assets.json.
   - channel `linkedin`: `linkedin.md` with sections `## Connection note` (under 300 characters, check the
     count), `## No note` (first message if he connects without a note), `## After accept` (thanks, job
     link, portfolio, the ask), `## Referral blurb` (3 lines they can paste into their referral form:
     who he is, years and focus, 1 project), `## Nudge` (2 lines, polite, once).
   All in Abrar's own voice ("Write as Abrar"): plain, short, specific to the person and job, no flattery,
   only facts from profile/resume.yaml. Status `prepared`.
3. Email follow-up: same rule as hiring-post emails (followup.md, `--followup` card, one only).
4. LinkedIn: no follow-up file needed; the page shows the Nudge once if "Accepted" is 4+ days old with no
   "Replied". After **7 days** in `sent` with no accept (last_update = the Sent connect date), set `no_reply`
   and treat the job as `next` in `followups.py`: look for a public email for someone else there.

**Email first (Abrar 2026-12-25).** LinkedIn only lets him message contacts, so connects sit unaccepted and
he loses track of them. For every person found for an applied job (follow-up queue, referrals, recruiters),
look for an email written out in full on a public page first (their own page or post, the company's careers/
contact/about page, a hiring post; careers@ / hr@ count) and use channel `email`. Make a LinkedIn card only
when no such email exists. Gmail limits in "Email safety" still apply. On the review page the LinkedIn
button is "Sent connect" (saves the date); Outreach → "LinkedIn requests" lists every connect by stage.
If a posting asks candidates not to contact employees (StarRez does), add `no-outreach: <reason>` to that
job's jobs.csv notes: the follow-up queue then leaves it alone.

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
  I'd love to be considered"; can join by early January; portfolio https://syed-abrar.vercel.app;
  resume attached; "Thanks, Abrar" + phone. **At most 3 studio emails a day** on the review page.
  Follow-up: same rule as hiring-post emails (one, after 6 days, no reply).
