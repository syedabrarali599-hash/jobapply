#!/usr/bin/env python3
"""Search LinkedIn's public (logged-out) job listings and fetch job descriptions.

  python3 scripts/search_linkedin.py search [--days 14] [--pages 3] > out/linkedin.json
  python3 scripts/search_linkedin.py detail <job_id>          # prints the description text

Search uses the keywords below, full-time only, in two areas: Hyderabad (any work mode) and
India remote-only (catches remote roles listed under other cities). Titles that are clearly too
senior or junior (see SKIP) are dropped; everything else is kept for scoring.
"""
import html, json, re, subprocess, sys, time, urllib.parse

KEYWORDS = [
    "Product Designer", "UI UX Designer", "UX Designer", "UI Designer",
    "Design Systems Designer", "User Interface Designer", "Enterprise UX Designer",
    "Product Designer II", "Framer Designer", "UX Engineer", "Web Designer Figma",
]
AREAS = [  # (label, location, extra filters)
    ("hyderabad", "Hyderabad, Telangana, India", {}),
    ("remote-india", "India", {"f_WT": "2"}),  # f_WT=2: remote only
]
SKIP = re.compile(r"\b(lead|principal|staff|director|head|manager|intern(ship)?|trainee|fresher|vp)\b", re.I)
ROLE = re.compile(r"\b(ux|ui|user experience|user interface|product design(er)?|design systems?|interaction|web designer|framer|experience designer)\b", re.I)
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def get(url):
    for attempt in range(3):
        r = subprocess.run(["curl", "-s", "--max-time", "25", "-A", UA, url], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout:
            return r.stdout
        time.sleep(2 + attempt * 3)
    return ""


def clean(s):
    return html.unescape(re.sub(r"\s+", " ", s or "")).strip()


def search(days=14, pages=3):
    jobs = {}
    for area, location, extra in AREAS:
      for kw in KEYWORDS:
        for p in range(pages):
            q = urllib.parse.urlencode({"keywords": kw, "location": location, "f_TPR": f"r{days*86400}",
                                        "f_JT": "F", "start": p * 10, **extra})
            body = get(f"https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?{q}")
            cards = body.split("<li>")[1:]
            if not cards:
                break
            for li in cards:
                m = lambda pat: (re.search(pat, li, re.S) or [None, None])[1]
                jid = m(r'data-entity-urn="urn:li:jobPosting:(\d+)"')
                title = clean(m(r'base-search-card__title">(.*?)<'))
                if not jid or jid in jobs or not title:
                    continue
                if SKIP.search(title) or not ROLE.search(title):
                    continue
                jobs[jid] = {
                    "linkedin_id": jid,
                    "title": title,
                    "company": clean(m(r'base-search-card__subtitle">.*?>(.*?)</a>')),
                    "location": clean(m(r'job-search-card__location">(.*?)<')),
                    "posted": m(r'datetime="(.*?)"'),
                    "url": f"https://www.linkedin.com/jobs/view/{jid}",
                    "keyword": kw,
                    "area": area,
                }
            time.sleep(1.5)
    return list(jobs.values())


def detail(jid):
    body = get(f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{jid}")
    desc = re.search(r'show-more-less-html__markup[^>]*>(.*?)</div>', body, re.S)
    crit = re.findall(r'description__job-criteria-subheader">\s*(.*?)\s*<.*?criteria-text[^>]*>\s*(.*?)\s*<', body, re.S)
    apply = re.search(r'(https?://[^"\s]*offsite[^"\s]*|data-tracking-control-name="public_jobs_apply-link-offsite)', body)
    text = desc.group(1) if desc else ""
    text = re.sub(r"<\s*(br|/p|/li|/h\d)\s*/?>", "\n", text)
    text = re.sub(r"<li[^>]*>", "- ", text)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    text = re.sub(r"\n\s*\n+", "\n", text).strip()
    closed = "No longer accepting applications" in body
    out = [f"status: {'CLOSED' if closed else 'open'}",
           f"apply: {'external site' if apply else 'LinkedIn Easy Apply or unknown'}"]
    out += [f"{clean(k)}: {clean(v)}" for k, v in crit]
    return "\n".join(out) + "\n---\n" + text


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "detail":
        print(detail(sys.argv[2]))
    else:
        args = dict(zip(sys.argv[2::2], sys.argv[3::2]))
        print(json.dumps(search(int(args.get("--days", 14)), int(args.get("--pages", 3))), indent=1))
