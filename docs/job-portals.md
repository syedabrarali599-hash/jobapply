# Job portals (researched and tested 2026-12-17)

Abrar wants **UI/UX / product designer, full-time, Hyderabad only (onsite or hybrid)**.
Each portal's search page was opened without signing in (`scripts/fetch_page.js`) on 2026-12-17.

Two different things can stop a search:
- **Sign-in wall**: even a person in a browser must log in to see jobs.
- **Script block (403/429)**: the site shows jobs to a person in a browser but refuses scripts and the
  cloud. These still need *no sign-in*, but only the night run (Abrar's Chrome browser) can search them.

"Used now": **morning** = 7:45 am cloud run · **night** = night run in Chrome (odd/even = odd/even-date nights) ·
**alerts** = only via job-alert emails in Gmail · **no** = not used yet.

## 1. Need sign-in to search and find jobs

| Site | What happens without sign-in | Used now |
|---|---|---|
| [Instahyre](https://www.instahyre.com) | Search page shows only Login / Signup, no jobs. Jobs are matched to your profile after login. | night (every night) |
| [Glassdoor India](https://www.glassdoor.co.in) | Shows a few jobs, then a sign-in wall; also blocks scripts (403). | alerts |
| [Wellfound](https://wellfound.com/role/l/ui-ux-designer/hyderabad) | Partly open: a short public list (9 Hyderabad UI/UX results), full search and filters need login. | night (weekly) |

## 2. No sign-in needed to search and find jobs

Sign-in is still needed to **apply** on most of these, but anyone can search.

### 2a. Open to scripts too (the morning cloud run can search them)

| Site | Test result | Used now |
|---|---|---|
| [Shine](https://www.shine.com/job-search/ux-designer-jobs-in-hyderabad) | 200, full list (638 UX jobs, Hyderabad) | morning + night (odd) |
| [Cutshort](https://cutshort.io/jobs/user-experience-ux-design-jobs-in-hyderabad) | 200, full list with designer roles | morning |
| [TimesJobs](https://www.timesjobs.com/candidate/job-search.html?searchType=personalizedSearch&from=submit&txtKeywords=ux+designer&txtLocation=Hyderabad) | 200, full list (Google Hyderabad UX role on page 1) | no (empty page since 2026-12-19) |
| [Peerlist Jobs](https://peerlist.io/jobs/role/product-designer/India) | 200, full list of product designer roles (`?location=Hyderabad` works) | morning |
| [Built In](https://builtin.com/jobs/as/india/hyderabad/design-ux) | 200, Hyderabad design/UX list (links to company sites) | morning |
| [Weekday](https://www.weekday.works/jobs) | 200, list shows; apply needs login | morning |
| [Hirist.tech](https://www.hirist.tech/k/ux-designer-jobs) | 200, but jobs load by JavaScript; open in a browser | night (even) + alerts |
| [Dribbble Jobs](https://dribbble.com/jobs) | 200, list loads by JavaScript; open in a browser | night (weekly) |
| [Google Jobs](https://www.google.com/search?q=ux+designer+jobs+hyderabad&ibp=htl;jobs) | No sign-in for a person, but blocks scripts with a robot check ("unusual traffic") | morning web search only |

### 2b. Block scripts, but no sign-in in a browser (night run only)

| Site | Test result | Used now |
|---|---|---|
| [LinkedIn Jobs](https://www.linkedin.com/jobs/search?keywords=UX%20Designer&location=Hyderabad) | 429 from a plain script; the public search works with `scripts/search_linkedin.py` | morning |
| [Naukri](https://www.naukri.com/ux-designer-jobs-in-hyderabad) | 403 (blocks scripts) | night (every night) |
| [Indeed India](https://in.indeed.com/jobs?q=ux+designer&l=Hyderabad) | 403 (blocks scripts) | night (every night) |
| [foundit](https://www.foundit.in/srp/results?query=ux+designer&locations=Hyderabad) | 403 (blocks scripts) | night (odd) |

## Removed: not suitable or low fit

| Site | Why removed |
|---|---|
| Apna | Built for local, entry-level, retail, delivery and support jobs; almost no mid-level design roles. |
| WorkIndia | Blue-collar and entry-level jobs only. |
| Freshersworld | Freshers only; Abrar has 3 years. |
| Internshala Jobs | Mostly internships and fresher jobs. |
| Unstop | Mostly competitions, hackathons and fresher hiring. |
| iimjobs | Mid/senior management (MBA) roles; the UX search returned "No Job Found". |
| NextLeap | Mainly a paid fellowship/course site; the jobs page is thin and needs login. |
| Hasjob | Barely active: the front page showed no designer jobs. |
| Behance Jobs | Mostly freelance and global gigs, few full-time Hyderabad roles; blocks scripts (403). |
| Work at a Startup (YC) | Only Y Combinator companies, nearly all in the US; very few Hyderabad roles. |
| Uxcel, IxDF, Coroflot, UX Jobs Board, Authentic Jobs | Global boards, mostly US or remote roles; almost nothing onsite in Hyderabad. |
| We Work Remotely, Remote OK, Remotive, Himalayas, Arc, Underdog.io | Remote-only boards; Abrar skips remote roles (Hyderabad onsite/hybrid only). |
| Upwork, Toptal, Braintrust, Uplers | Freelance/contract talent marketplaces, not full-time job boards. |

## Not portals: company hiring systems

Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Teamtailor, Keka, Darwinbox, Zoho Recruit (apply
directly, usually no login) and Workday (one account per company). Big companies: `data/big_companies.yaml`.

## Who searches what (since 2026-12-31)

- **Morning cloud run:** LinkedIn, Shine, Cutshort, Peerlist, Weekday (product designer page), Built In, plus web search.
- **Night run in Chrome:** Naukri, Indeed, Instahyre (every night); foundit, Shine (odd nights); Hirist (even nights); Wellfound, Dribbble (once a week).
- **Known blocked sites**, skipped until their retest date: `data/blocked_sites.yaml`.
- **Job-alert emails only:** Glassdoor.

Sources: Internshala, Keka, Weekday, Apna, CareerFoundry, Uxcel and ADPList roundups of Indian and
design job boards (searched 2026-12-17), then each site opened on 2026-12-17.
