#!/usr/bin/env python3
"""Careers-page watcher: checks the careers pages of the companies in data/companies.yaml directly
(not job boards) for design roles in Hyderabad, so we apply in the first day, near the top of the pile.

  python3 scripts/watch_careers.py --check   one line per company: how many jobs its board returned (or the error)
  python3 scripts/watch_careers.py --list    every matching Hyderabad design job, new or not
  python3 scripts/watch_careers.py --add     morning run: add jobs not yet in data/jobs.csv as `unverified`
                                             (source `watch:<company>`), print them
  python3 scripts/watch_careers.py --snapshot  copy this script, notify.sh, companies.yaml and jobs.csv to
                                             ~/.jobapply_night/watch/ (macOS won't let launchd read ~/Documents;
                                             night_gate.sh start refreshes it nightly; launchd runs the copy)
  python3 scripts/watch_careers.py --alert   Mac, every 3 h (launchd): phone alert for jobs not in jobs.csv
                                             and not alerted before (state in ~/.jobapply_night/careers_seen.json)

Boards: greenhouse, lever, ashby, smartrecruiters, workday, amazon (public JSON, no login), and `page`
(any other careers page: visible text via scripts/fetch_page.js, design-looking lines are the jobs).
A board that fails is reported and skipped; one bad company never stops the rest.
`pause: true` in companies.yaml skips a company (not `off`: YAML reads `off` as false).

Workday often answers with a robot check (HTTP 429, "cf-mitigated: challenge"). Never try to get around it: at the first
one the run stops calling Workday and lists the companies it did not reach. LinkedIn and Naukri searches cover them.
Each run starts at a different company, and `--alert` takes a third of them, so each gets its turn.
"""
import csv, json, re, subprocess, sys, time, urllib.error, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
JOBS = ROOT / "data/jobs.csv"
SEEN = Path.home() / ".jobapply_night/careers_seen.json"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36",
      "Accept": "application/json"}

DESIGN = re.compile(r"\b(product design|ux|ui|user experience|experience design|interaction design|visual design|"
                    r"design system|ui/ux|ux/ui|product designer|designer)\b", re.I)
NOT_DESIGN = re.compile(r"\b(instructional|graphic designer intern|chip|asic|soc|rtl|silicon|physical design|"
                        r"circuit|mechanical|hardware|verification|analog|layout engineer|pcb|interior|fashion|"
                        r"civil|structural|solution design|network design|database design|engineer|architect|"
                        r"game designer|level designer|learning|curriculum|intern|internship|trainee|researcher|research|motion|social media|"
                        r"copywriter|apply|view all|search)\b|^url:", re.I)
HYD = re.compile(r"hyderabad|telangana|hitec", re.I)


WORKDAY_GAP = 10      # seconds between two Workday calls (only one thread calls Workday)
_last_workday = [0.0]


class RobotCheck(Exception):
    """The site asked for a robot check: stop calling it, never work around it."""


def get(url, data=None):
    if "myworkdayjobs.com" in url:
        time.sleep(max(0, _last_workday[0] + WORKDAY_GAP - time.time()))
        _last_workday[0] = time.time()
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None,
                                 headers={**UA, **({"Content-Type": "application/json"} if data else {})})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        if e.headers.get("cf-mitigated") == "challenge" or (e.code == 429 and "myworkdayjobs.com" in url):
            raise RobotCheck("robot check") from None
        raise


def board(c):
    """All postings of one company as (title, location, url, posted) tuples."""
    kind, slug = c["board"], c.get("slug", "")
    if kind == "greenhouse":
        return [(j["title"], (j.get("location") or {}).get("name", ""), j["absolute_url"], (j.get("updated_at") or "")[:10])
                for j in get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")["jobs"]]
    if kind == "lever":
        return [(j["text"], (j.get("categories") or {}).get("location", "") + " " +
                 " ".join((j.get("categories") or {}).get("allLocations") or []), j["hostedUrl"], "")
                for j in get(f"https://api.lever.co/v0/postings/{slug}?mode=json")]
    if kind == "ashby":
        return [(j["title"], j.get("location", "") + " " + " ".join(s.get("location", "") for s in j.get("secondaryLocations") or []),
                 j["jobUrl"], (j.get("publishedAt") or "")[:10])
                for j in get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")["jobs"]]
    if kind == "smartrecruiters":
        out = []
        for q in ("designer", "ux"):
            for j in get(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=100&q={q}")["content"]:
                loc = j.get("location") or {}
                out.append((j["name"], f'{loc.get("city", "")} {loc.get("region", "")}',
                            f'https://jobs.smartrecruiters.com/{slug}/{j["id"]}', (j.get("releasedDate") or "")[:10]))
        return out
    if kind == "workday":  # slug = tenant/wdN/site, e.g. salesforce/wd12/External_Career_Site
        tenant, wd, site = slug.split("/")
        base = f"https://{tenant}.{wd}.myworkdayjobs.com"
        out = []
        for q in ("designer", "ux"):
            for j in get(f"{base}/wday/cxs/{tenant}/{site}/jobs",
                         {"searchText": f"{q} Hyderabad", "limit": 20, "offset": 0, "appliedFacets": {}})["jobPostings"]:
                out.append((j["title"], j.get("locationsText", "") + " " + j.get("externalPath", ""),
                            f'{base}/en-US/{site}{j["externalPath"]}', j.get("postedOn", "")))
        return out
    if kind == "amazon":
        out = []
        for q in ("ux designer", "product designer"):
            r = get("https://www.amazon.jobs/en/search.json?" + urllib.parse.urlencode(
                {"base_query": q, "loc_query": "Hyderabad", "result_limit": 50, "sort": "recent"}))
            out += [(j["title"], j.get("normalized_location", "") or j.get("location", ""),
                     "https://www.amazon.jobs" + j["job_path"], j.get("posted_date", "")) for j in r["jobs"]]
        return out
    if kind == "page":  # visible text; every short design-looking line is a job, the page url is its link
        txt = subprocess.run(["node", str(ROOT / "scripts/fetch_page.js"), c["url"], "30000"],
                             capture_output=True, text=True, timeout=120).stdout
        if not txt.strip():
            raise RuntimeError("empty page")
        loc = c.get("location", "Hyderabad")
        return [(l.strip(), loc, c["url"], "") for l in txt.splitlines() if 6 < len(l.strip()) < 90]
    raise ValueError(f"unknown board {kind}")


def matches(c):
    out, seen = [], set()
    for t, loc, url, posted in board(c):
        where = f"{loc} {t}"
        if not DESIGN.search(t) or NOT_DESIGN.search(t):
            continue
        if not HYD.search(where) and not (c.get("all_hyderabad") and not re.search(r"bangalore|bengaluru|pune|chennai|mumbai|delhi|noida|gurgaon|gurugram", where, re.I)):
            continue
        if url + t in seen:
            continue
        seen.add(url + t)
        out.append(dict(page=c["board"] == "page", company=c["name"], title=t.strip(), loc=" ".join(loc.split())[:60], url=url, posted=str(posted)[:20]))
    return out


def known():
    rows = list(csv.DictReader(open(JOBS)))
    key = lambda co, t: re.sub(r"\W+", "", (re.sub(r"\(.*?\)", "", co) + t).lower())  # "AbhiBus (ixigo group)" = "AbhiBus"
    urls = {r["url"] for r in rows} | {u.rstrip(".,;)") for r in rows for u in re.findall(r"https?://\S+", r["notes"] or "")}  # a job applied to via another site: its own-site url sits in notes
    return rows, urls, {key(r["company"], r["title"]) for r in rows}, key


def slug(s, n=4):
    return "-".join(re.sub(r"[^a-z0-9 ]", " ", s.lower()).split()[:n])


def main():
    mode = (sys.argv[1:] or ["--list"])[0]
    if mode == "--snapshot":
        import shutil
        dst = SEEN.parent / "watch"
        for f in ("scripts/watch_careers.py", "scripts/notify.sh", "data/companies.yaml", "data/jobs.csv"):
            (dst / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / f, dst / f)
        print(f"snapshot in {dst}")
        return
    only = {x.strip().lower() for x in sys.argv[2].split(",")} if len(sys.argv) > 2 else None  # optional: "Name1,Name2"
    companies = yaml.safe_load(open(ROOT / "data/companies.yaml"))["companies"]
    todo = []
    for c in companies:
        if c["board"] == "page" and not (ROOT / "scripts/fetch_page.js").exists():
            continue  # the launchd copy has no browser; the morning run covers careers pages
        if c.get("pause") or (only and c["name"].lower() not in only):
            continue
        todo.append(c)
    workday = [c for c in todo if c["board"] == "workday"]
    if mode == "--alert" and not only:  # launchd runs at 8, 11, 14, 17, 20, 23: a third of the companies each time
        workday = [c for i, c in enumerate(workday) if i % 3 == (datetime.now().hour // 3) % 3]

    def one(c):
        """(company, result, error); result is a job count for --check, else the matching jobs."""
        try:
            return c, (len(board(c)) if mode == "--check" else matches(c)), None
        except Exception as e:
            return c, None, e

    unreached = []

    def run_workday():
        res, k = [], date.today().toordinal() % max(1, len(workday))
        order = workday[k:] + workday[:k]
        for i, c in enumerate(order):
            r = one(c)
            if isinstance(r[2], RobotCheck):
                unreached.extend(x["name"] for x in order[i:])
                break
            res.append(r)
        return res

    with ThreadPoolExecutor(4) as pool:
        wd = pool.submit(run_workday)
        results = list(pool.map(one, [c for c in todo if c["board"] != "workday"])) + wd.result()
    found, errors = [], []
    for c, res, err in results:
        if err:
            errors.append(c["name"])
        elif mode != "--check":
            found += res
        if mode == "--check":
            print(f'{c["name"]:28} {c["board"]:15} ' + (f"FAILED {str(err)[:70]}" if err else f"ok, {res} jobs"))
    if unreached:
        print(f'Workday asked for a robot check; not reached this time (expected, not a problem): {", ".join(unreached)}')
    if mode == "--check":
        return
    rows, urls, keys, key = known()
    # page-type jobs share the careers page's url, so only the company+title says whether we have them
    new = [j for j in found if key(j["company"], j["title"]) not in keys and (j.get("page") or not any(u.startswith(j["url"]) for u in urls))]
    if mode == "--list":
        for j in found:
            print(("NEW  " if j in new else "     ") + f'{j["company"]} | {j["title"]} | {j["loc"]} | {j["url"]}')
    elif mode == "--add":
        today = date.today().isoformat()
        ids = {r["id"] for r in rows}
        with open(JOBS, "a", newline="") as f:
            w = csv.writer(f)
            for j in new:
                i = f'{today}-{slug(j["company"], 2)}-{slug(j["title"])}'
                if i in ids:
                    continue
                ids.add(i)
                w.writerow([i, today, j["company"], j["title"], j["loc"] or "Hyderabad", "unknown",
                            f'watch:{j["company"]}', j["url"], "", "", "", "unverified",
                            f'careers watcher (company site){"; posted " + j["posted"] if j["posted"] else ""}'])
                print(f'added {i}')
    elif mode == "--alert":
        seen = set(json.loads(SEEN.read_text())) if SEEN.exists() else set()
        fresh = [j for j in new if j["url"] + j["title"] not in seen]
        if fresh:
            names = "; ".join(f'{j["company"]}: {j["title"]}' for j in fresh[:5])
            more = f" (+{len(fresh) - 5} more)" if len(fresh) > 5 else ""
            r = subprocess.run([str(ROOT / "scripts/notify.sh"), f"New on company sites: {names}{more}. The morning run will prepare them."],
                               capture_output=True, text=True).stdout.strip()
            if r.startswith("sent") or r.startswith("already"):
                SEEN.parent.mkdir(parents=True, exist_ok=True)
                SEEN.write_text(json.dumps(sorted(seen | {j["url"] + j["title"] for j in fresh})))
        print(f"{len(fresh)} new to alert")
    print(f'{len(found)} matching, {len(new)} not in jobs.csv, {len(errors)} boards failed{": " + ", ".join(errors) if errors else ""}')


if __name__ == "__main__":
    main()
