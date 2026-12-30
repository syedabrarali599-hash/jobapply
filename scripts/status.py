#!/usr/bin/env python3
"""Change the status of one job or one outreach person, everywhere at once, so the files never disagree.

  python3 scripts/status.py <id> <status> [options]        id = a job id or a ref-... id
  python3 scripts/status.py <id> --note "text"             only add a note (status stays)

  --note "text"      why / what happened, one line (required for skipped, closed, bounced)
  --proof "text"     what proves it (required for applied and emailed: confirmation page, email, Gmail Sent)
  --at "YYYY-MM-DD HH:MM"   scheduled: when Gmail sends it (also sets followup_due, 6 days later) · applied/emailed: when it went out ·
                     interview/rejected/offer: when they answered (kept as heard_on, for scripts/learn.py)
  --set key=value    also set this line in meta.yaml, e.g. --set reply=2026-12-31 (repeatable);
                     for answers also stage="design brief" and stated_reason="their words, short"
  --dry-run          show what would change, write nothing
  --force            allow a step backwards (e.g. applied -> approved after a mistake)

What it writes: the row in data/jobs.csv or data/referrals.csv (status, notes, last_update), the log line in
applications/<id>/job.md, meta.yaml (sent, scheduled_for, followup_due, --set), and for `applied` it turns
filled.yaml into submitted.yaml with the proof. Values are quoted for YAML, and every changed YAML file is parsed
before anything is saved: a bad one stops the whole change. The review page's decision doc can't be written from
here: the script prints the db_write to do. It never sends, submits or commits anything.
"""
import argparse, csv, io, json, re, sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
IST = timezone(timedelta(hours=5, minutes=30))
JOB = "unverified found shortlisted prepared approved scheduled applied interview rejected offer skipped closed bounced".split()
REF = "target found prepared approved scheduled emailed sent accepted nudged replied referred skipped no_reply closed bounced".split()
# A later step never goes back to an earlier one by accident (an automated email after an interview, say).
RANK = {"unverified": 0, "found": 1, "target": 0, "shortlisted": 2, "prepared": 3, "approved": 4, "scheduled": 5,
        "applied": 6, "emailed": 6, "sent": 6, "accepted": 7, "nudged": 8, "interview": 9, "rejected": 9, "replied": 9, "referred": 10, "offer": 10}


def stop(msg):
    sys.exit(f"STOPPED, nothing changed: {msg}")


def scalar(v):
    """One YAML value on one line, quoted when it needs to be."""
    v = " ".join(str(v).split())
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        return v
    return yaml.safe_dump(v, default_style="'" if re.search(r"[:#'\"{}\[\]&*!|>%@`,]|^[-?\d]", v) else None,
                          allow_unicode=True, width=10**6).replace("\n...", "").strip()


def set_key(text, key, value):
    line = f"{key}: {scalar(value)}"
    # the key's own line plus any indented continuation lines under it
    new, n = re.subn(rf"(?m)^{re.escape(key)}:.*(?:\n[ \t]+\S.*)*", lambda m: line, text, count=1)
    return new if n else text.rstrip("\n") + f"\n{line}\n"


def add_log(text, line):
    """Add to the '## Log' section when there is one, else at the end of the file."""
    m = re.search(r"(?m)^## Log\b.*$", text)
    end = len(text)
    if m:
        nxt = re.search(r"(?m)^## ", text[m.end():])
        end = m.end() + nxt.start() if nxt else end
    head, tail = text[:end].rstrip("\n"), text[end:]
    last = head.splitlines()[-1] if head else ""
    gap = "\n" if m or last.startswith("- ") else "\n\n## Log\n"
    return head + gap + f"- {line}\n" + ("\n" + tail if tail else "")


def main():
    p = argparse.ArgumentParser(usage=__doc__, add_help=True)
    p.add_argument("id"); p.add_argument("status", nargs="?")
    p.add_argument("--note", default=""); p.add_argument("--proof", default=""); p.add_argument("--at", default="")
    p.add_argument("--set", action="append", default=[]); p.add_argument("--dry-run", action="store_true"); p.add_argument("--force", action="store_true")
    a = p.parse_args()
    note, proof = " ".join(a.note.split()), " ".join(a.proof.split())
    today = datetime.now(IST).date().isoformat()
    ref = a.id.startswith("ref-")
    path = ROOT / ("data/referrals.csv" if ref else "data/jobs.csv")
    folder = ROOT / ("referrals" if ref else "applications") / a.id
    raw = path.open(newline="").read(); nl = "\r\n" if "\r\n" in raw else "\n"
    rows = list(csv.DictReader(io.StringIO(raw)))
    hit = [r for r in rows if r["id"] == a.id]
    if len(hit) != 1:
        stop(f"{len(hit)} rows with id {a.id} in {path.name}")
    row, old, new = hit[0], hit[0]["status"], a.status or hit[0]["status"]
    if new not in (REF if ref else JOB):
        stop(f"unknown status {new} (one of: {' '.join(REF if ref else JOB)})")
    if not a.status and not (note or a.set):
        stop("give a status, a --note or a --set")
    if a.status and not a.force and RANK.get(new, 99) < RANK.get(old, -1):
        stop(f"{a.id} is already {old}; {new} would be a step back (use --force if that is really right)")
    if a.status and new != old:
        if new in ("applied", "emailed") and not proof:
            stop(f"{new} needs --proof (confirmation page, company email, or seen in Gmail Sent)")
        if new in ("skipped", "closed", "bounced") and not note:
            stop(f"{new} needs --note with the reason")
    if new == "scheduled" and a.status and not a.at:
        stop('scheduled needs --at "YYYY-MM-DD HH:MM"')
    if a.at and not re.fullmatch(r"\d{4}-\d{2}-\d{2}( \d{2}:\d{2})?", a.at):
        stop('--at must look like "2026-12-31 09:52"')

    changed = a.status and new != old
    if a.status and not changed and not (note or proof or a.at or a.set):
        print(f"{a.id} is already {new}: nothing to do"); return
    day = a.at[:10] if a.at and new in ("applied", "emailed", "interview", "rejected", "offer") else today
    what = {"skipped": f"skipped {today}: {note}"}.get(new) if changed else None
    if not what:
        bits = [new + (f" for {a.at} IST" if new == "scheduled" and a.at else "")] if a.status else []
        bits += [note] if note else []
        bits += [f"proof: {proof}"] if proof else []
        bits += [] if (a.status or note) else ["set " + ", ".join(a.set)]
        what = f"{day}: " + "; ".join(bits)
    row["status"] = new
    row["notes"] = (row["notes"].rstrip(" ;") + "; " if row["notes"].strip() else "") + what
    if ref:
        row["last_update"] = today
    out = io.StringIO(); w = csv.DictWriter(out, list(rows[0]), lineterminator=nl); w.writeheader(); w.writerows(rows)
    write, remove = {path: out.getvalue()}, []

    meta = {}
    if a.at and new == "scheduled":
        meta["scheduled_for"] = a.at
        meta["followup_due"] = (date.fromisoformat(a.at[:10]) + timedelta(days=6)).isoformat()
    mf = folder / "meta.yaml"
    mtext = mf.read_text() if mf.exists() else ""
    is_email = bool(re.search(r"(?m)^platform:\s*['\"]?email\b", mtext)) or (ref and row.get("channel") == "email")
    if changed and new in ("applied", "emailed") and is_email:
        meta["sent"] = (a.at or today)[:10]
    if changed and new in ("interview", "rejected", "offer") and mtext and not re.search(r"(?m)^heard_on:", mtext):
        meta["heard_on"] = day  # learn.py: how fast each company answers
    for kv in a.set:
        k, sep, v = kv.partition("=")
        if not sep or not re.fullmatch(r"[a-z_]+", k):
            stop(f"--set wants key=value, got {kv}")
        meta[k] = v
    if meta and mtext:
        for k, v in meta.items():
            mtext = set_key(mtext, k, v)
        write[mf] = mtext
    elif a.set:
        stop(f"no {mf.relative_to(ROOT)} to --set in")

    jm = folder / "job.md"
    if jm.exists():
        line = what if what[0].isdigit() else f"{today}: skipped; {note}"
        write[jm] = add_log(jm.read_text(), line)

    filled, sub = folder / "filled.yaml", folder / "submitted.yaml"
    if new == "applied" and proof and (filled.exists() or sub.exists()):
        t = (sub if sub.exists() else filled).read_text()
        if not sub.exists():
            m = re.search(r"(?m)^filled:\s*(.*)$", t)
            t = re.sub(r"(?m)^filled:.*$", lambda _: f"submitted: {scalar((a.at + ' IST' if a.at else today) + ' (pressed by Abrar)')}"
                       + (f"\nfilled_by_night_run: {m.group(1)}" if m else ""), t, count=1)
            remove.append(filled)
        if not re.search(r"(?m)^confirmation:\s*\S", t) or "none seen" in t:
            t = set_key(t, "confirmation", proof)
        write[sub] = t

    for f, t in write.items():  # nothing is saved unless every YAML file still parses
        if f.suffix == ".yaml":
            try:
                if not isinstance(yaml.safe_load(t), dict):
                    raise ValueError("not a list of keys")
            except Exception as e:
                stop(f"{f.relative_to(ROOT)} would not be valid YAML ({' '.join(str(e).split())[:160]}). Fix that file first")
    if not a.dry_run:
        for f, t in write.items():
            tmp = f.with_name(f.name + ".tmp")
            with tmp.open("w", newline="") as h:
                h.write(t)
            tmp.replace(f)
        for f in remove:
            f.unlink()
    print(("WOULD CHANGE " if a.dry_run else "") + f"{a.id}: {old} -> {new}" + ("" if changed else " (status unchanged)"))
    print("files: " + ", ".join(str(f.relative_to(ROOT)) for f in write) + (" · removed filled.yaml" if remove else ""))
    dec = {"applied": "applied", "emailed": "applied", "scheduled": "scheduled", "skipped": "skipped"}.get(new) if changed else None
    if dec:
        print(f"now do: db_get decisions/{a.id}, then db_write merge "
              + json.dumps({"decision": dec, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}) + " with ifVersion (skip if already so)")


if __name__ == "__main__":
    main()
