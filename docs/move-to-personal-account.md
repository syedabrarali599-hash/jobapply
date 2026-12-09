# Moving jobapply to a personal Claude account

Until 2026-12-09 everything ran in Abrar's **work** Claude account: the review page, its
approvals, and the 7:45 IST "Daily job search" cloud run. This file has everything needed to
rebuild it in a **personal** account. GitHub, the repo and the files on the Mac don't change.

**Status 2026-12-09:** Claude's steps 1–4 are done. The new review page is
https://claude.ai/artifact/W3x3KpgUHqzpJNJ9gNJNZe (slug `eb426da7-3953-4b57-aec9-0b2de8942d31`),
owned by syedabrarali599@gmail.com, with the decisions below restored.

## What moves and what doesn't

| Thing | Moves? | How |
|---|---|---|
| Repo, resumes, answers, jobs.csv | No change | Same GitHub repo. |
| Review page (artifact) | Rebuilt | New page in the personal account, so it gets a **new link**. |
| Approvals (`decisions`) | Copied | From the backup below. |
| Morning cloud run (7:45 IST) | Recreated | Same instructions (below), pointing at the new page. |
| Claude in Chrome | Re-sign-in | Sign the extension in to the personal account. |
| Job-site logins in Chrome | No change | LinkedIn, Naukri, Workday and others stay signed in. |

## Abrar's steps (about 15 minutes)

1. **Done 2026-12-09:** the work account's morning run is paused. Use only the personal account,
   syedabrarali599@gmail.com, from now on.
2. **Personal Claude account:** sign up or sign in at claude.ai with a personal email, on a paid
   plan (Claude Code, cloud runs and pages like the review page need one).
3. **Claude desktop app:** profile menu → **Log out**, then log in with the personal account.
4. **Claude in Chrome:** open the extension, log out, then log in with the personal account.
5. **GitHub for cloud runs:** at claude.ai/code, connect GitHub and allow the repo
   `syedabrarali599-hash/jobapply`, so the morning run can save its work.
6. **New session** in the `Job Apply` folder. Paste:
   *"Read docs/move-to-personal-account.md and do the Claude steps."*
7. **Clean up the work account** once the new run works (Claude's step 6 below tells you when):
   log in to the work account once, delete the "Daily job search" scheduled task and the old
   "review" artifact, then log back in to personal.

## Claude's steps (in the new personal-account session)

1. `git pull`, `npm install`, read `CLAUDE.md`.
2. Build the review page (`python3 scripts/build_review.py data/review_assets.json`) and publish
   `out/review/index.html` as a **new** artifact with a `db` capability and a `decisions`
   collection (same shape as before: `{decision, note, at}` per job id). The old PDF links in
   `data/review_assets.json` point at the work account's asset store. Re-upload the PDFs of any
   job still shown to the new artifact and update those URLs.
3. Write the decisions backup below into the new artifact's `decisions` collection.
4. Replace the old slug `a114e46b-3e14-4b47-b076-7a8f1ff9a742` and link
   `https://claude.ai/artifact/LtgUNdWjHiLerbnQSwb74m` with the new ones everywhere
   (`CLAUDE.md`, `docs/new-session.md`, this file). Commit and push.
5. Create the cloud scheduled task (the `schedule` skill / RemoteTrigger) named **Daily job search**,
   cron `45 7 * * *` in `Asia/Kolkata`, repo `syedabrarali599-hash/jobapply` with push access,
   using the prompt below with the new slug and link.
6. Trigger one run now, check that it reads the decisions and pushes, then tell Abrar to do his
   step 7.

## Work-account artifacts (backed up, then deleted 2026-12-09)

All 13 artifacts on the work account were saved to `out/work-account-backup/` and then deleted.
That folder is gitignored, so it stays on this Mac only. Nothing needs to be rebuilt from it for jobapply.

## Decisions backup (2026-12-09)

```json
{
  "2026-12-09-amazon-ux-designer-cs": {"decision": "skipped", "at": "2026-12-09T09:10:00.000Z", "note": "Not submitted: posting 10618912 was removed from amazon.jobs on 2026-12-09. jobs.csv status: closed."},
  "2026-12-09-nationsbenefits-product-designer": {"decision": "applied", "at": "2026-12-09T08:45:00.000Z", "note": "Submitted via LinkedIn Easy Apply from Mac session"},
  "2026-12-09-novartis-uiux-analytics": {"decision": "skipped", "at": "2026-12-09T09:10:00.000Z", "note": "Not submitted: already applied to REQ-10088128 on 2026-10-12 (no longer under consideration); Workday blocks a second application. jobs.csv status: rejected."},
  "2026-12-09-wsa-experience-designer": {"decision": "approved", "at": "2026-12-09T07:28:30.178Z", "note": ""}
}
```

If more decisions were made after this date, read them from the old page before deleting it.
Claude can still read it from the work account.

## Morning run prompt (copy of the work-account task, 2026-12-09)

Replace `<NEW_SLUG>` and `<NEW_LINK>`.

```
Daily job search run (scheduled). Do today's run for Abrar exactly as in the "Daily automated run" section of /home/user/jobapply/CLAUDE.md: if the repo isn't cloned, clone it (add_repo syedabrarali599-hash/jobapply with push access if needed) and run npm install; `git pull`; collect decisions from the review page (db_list slug <NEW_SLUG>, collection decisions) into data/jobs.csv; submit approved jobs that have a submit_plan.json with no ASK left (scripts/submit_form.js --submit, per "Submitting approved jobs"), never retrying a failed submit; find, verify and score new Hyderabad jobs, preferring no-login company forms; prepare the strong ones (score 70+, max 10) with a submit_plan.json where the form needs no login; upload PDFs, rebuild and republish the review page; commit and push to main.

Only submit jobs Abrar approved. Never invent resume facts or form answers, never call job sites' private APIs, never create accounts or use passwords.

When finished, send ONE PushNotification (under 200 characters) like: "3 new jobs to approve, 1 submitted for you: Acme - Product Designer (84)... <NEW_LINK>" or "No new strong matches today." Keep your chat reply to the same 1-4 lines.
```
