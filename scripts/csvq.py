#!/usr/bin/env python3
"""Look things up in data/jobs.csv or data/referrals.csv without reading the whole file
(the files are big; reading them whole costs thousands of tokens on every later step).

  python3 scripts/csvq.py jobs find <word> [<word>...]   rows whose company/title/url/notes/email contain ALL words
  python3 scripts/csvq.py jobs status <status> [...]     rows with one of these statuses
  python3 scripts/csvq.py jobs id <id>                   one row, every column
  python3 scripts/csvq.py jobs counts                    how many rows per status
  python3 scripts/csvq.py refs find|status|id|counts ... same for data/referrals.csv
  python3 scripts/csvq.py email <address>                is this address anywhere in jobs.csv, referrals.csv
                                                         or applications/*/meta.yaml / referrals/*/meta.yaml?

Matching ignores case. Output is one short line per row (id | company | title/name | status | notes cut to 90 chars);
`id` prints the full row. Add --full to any command to print full rows.
Read only: change a status with scripts/status.py; add new rows with Python csv.
"""
import csv, glob, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = {"jobs": "data/jobs.csv", "refs": "data/referrals.csv"}


def load(kind):
    with open(os.path.join(ROOT, FILES[kind]), newline="") as f:
        return list(csv.DictReader(f))


def short(kind, r):
    name = r.get("title", "") if kind == "jobs" else (r.get("name", "") + (" (" + r.get("title", "") + ")" if r.get("title") else ""))
    extra = r.get("score", "") if kind == "jobs" else r.get("channel", "")
    notes = (r.get("notes") or "").replace("\n", " ")
    return " | ".join([r["id"], r.get("company", ""), name, r.get("status", ""), extra, notes[:90]])


def show(kind, rows, full):
    for r in rows:
        if full:
            print("\n".join(f"{k}: {v}" for k, v in r.items() if v), "\n")
        else:
            print(short(kind, r))
    print(f"({len(rows)} rows)")


def main(a):
    full = "--full" in a
    a = [x for x in a if x != "--full"]
    if not a:
        print(__doc__); return 1
    if a[0] == "email":
        addr = a[1].lower(); hits = []
        for kind in FILES:
            for r in load(kind):
                if addr in " ".join(r.values()).lower():
                    hits.append(f"{FILES[kind]}: {short(kind, r)}")
        for p in glob.glob(os.path.join(ROOT, "applications/*/meta.yaml")) + glob.glob(os.path.join(ROOT, "referrals/*/meta.yaml")):
            if addr in open(p).read().lower():
                hits.append(os.path.relpath(p, ROOT))
        print("\n".join(hits) if hits else "not found anywhere")
        return 0
    kind, cmd, args = a[0], a[1], a[2:]
    rows = load(kind)
    if cmd == "find":
        words = [w.lower() for w in args]
        keys = ["id", "company", "title", "url", "notes", "name", "email", "job_id", "linkedin_url"]
        out = [r for r in rows if all(w in " ".join(r.get(k) or "" for k in keys).lower() for w in words)]
        show(kind, out, full)
    elif cmd == "status":
        want = {s.lower() for s in args}
        show(kind, [r for r in rows if (r.get("status") or "").lower() in want], full)
    elif cmd == "id":
        show(kind, [r for r in rows if r["id"] == args[0]], True)
    elif cmd == "counts":
        c = {}
        for r in rows:
            c[r.get("status", "")] = c.get(r.get("status", ""), 0) + 1
        print(", ".join(f"{k or '(blank)'}: {v}" for k, v in sorted(c.items(), key=lambda x: -x[1])), f"(total {len(rows)})")
    else:
        print(__doc__); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
