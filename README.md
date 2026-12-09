# jobapply

A personal job-search assistant for **Product / UI/UX / Design Systems roles in Hyderabad**.

Claude finds jobs across job boards and company career pages, scores them against my resume
and preferences, prepares a tailored resume and cover letter for the best 5–10, and applies
only after I approve each one.

```
find → verify → score → shortlist → tailor resume + cover letter → I approve → apply → track
```

- What I'm looking for: [`profile/profile.yaml`](profile/profile.yaml)
- Master resume: [`profile/resume.yaml`](profile/resume.yaml)
- Every job found and its status: [`data/jobs.csv`](data/jobs.csv)
- Prepared applications: [`applications/`](applications/)
- Sites to stay logged in to: [`docs/job-sites.md`](docs/job-sites.md)
- How Claude runs it: [`CLAUDE.md`](CLAUDE.md)

## Render a PDF

```bash
npm install
node scripts/render.js resume profile/resume.yaml out/resume.pdf
```
