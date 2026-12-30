"""Plain-words helpers shared by build_review.py and learn.py: source names, title groups, why a job was skipped."""
import re

SOURCES = [("watch:", "Careers watcher"), ("post:linkedin", "LinkedIn posts"), ("gmail:", "Job alerts"), ("naukri", "Naukri"), ("indeed", "Indeed"),
           ("instahyre", "Instahyre"), ("foundit", "foundit"), ("wellfound", "Wellfound"), ("cutshort", "Cutshort"), ("shine", "Shine"), ("peerlist", "Peerlist"), ("weekday", "Weekday"), ("timesjobs", "TimesJobs"), ("builtin", "Built In"), ("hirist", "Hirist"), ("dribbble", "Dribbble"),
           ("linkedin", "LinkedIn"), ("greenhouse", "Company sites"), ("lever", "Company sites"), ("keka", "Company sites"),
           ("teamtailor", "Company sites"), ("ashby", "Company sites"), ("workable", "Company sites"),
           ("company site", "Company sites"), ("careers", "Company sites"), ("amazon.jobs", "Company sites")]
SRC_SEG = re.compile(r"^(naukri|indeed|instahyre|foundit|wellfound|shine|linkedin|hirist|cutshort)\b[^,]{0,40}$", re.I)
def _clip(t, n=100):
    t = re.sub(r"\bAbrar wants\b", "you want", re.sub(r"\bAbrar is\b", "You are", t.strip().rstrip(".")))
    t = t[0].upper() + t[1:] if t else t
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"
def skip_reason(n, score=""):
    """One line on why a skipped job was skipped, from its notes (newest 'skipped ...:' line wins)."""
    n = (n or "").strip(); low = n.lower()
    m = re.findall(r"skipped(?: \d{4}-\d{2}-\d{2})?\s*:\s*([^|]+)", n, re.I)
    if m: return _clip(m[-1])
    yrs = re.search(r"(?:needs|min(?:imum)?|requires?)\s*(\d+)\s*(?:-\s*(\d+))?\+?\s*yrs|(\d+)\s*(?:-\s*(\d+)|\+)?\s*yrs", low)
    rules = [
        (r"(not (a )?design|developer role|coding role|ui developer|front-end engineering|frontend engineering|development role|engineering role|requires react)", "A developer role, not design"),
        (r"(over the 45|>\s*45|months? ago|year ago|\(stale\))", "Posting too old (over 45 days)"),
        (r"(closed|expired|no longer|not visible)", "Posting looks closed"),
        (r"(outside hyderabad|bengaluru|bangalore|pune|mumbai|chennai|gurugram|gurgaon|noida|delhi)", "Not in Hyderabad"),
        (r"\b(remote|work from home)\b", "Remote role; you want Hyderabad only"),
        (r"(contract|consultant|freelance|part[- ]time)", "Contract or part-time, not full-time"),
        (r"(intern\b|fresher|entry level|entry-level|0-[12] yrs|junior)", "Entry level; pay likely too low"),
        (r"(\bsenior\b|\blead\b|\bstaff\b|principal|head of|director|manager)", "Too senior a title"),
        (r"(staffing|unnamed client)", "Staffing firm for an unnamed client"),
        (r"((below|under)[^;]{0,20}(floor|lpa|pay|range)|pay (far|likely) below)", "Pay below your range"),
        (r"(duplicate|dupe)", "Duplicate of another posting"),
    ]
    for i, (pat, why) in enumerate(rules):
        if i == 2 and yrs and int([x for x in yrs.groups() if x][0]) >= 5:
            g = [x for x in yrs.groups() if x]; return f"Needs {'-'.join(g[:2])}+ yrs; you have 3" if len(g) == 1 else f"Needs {g[0]}-{g[1]} yrs; you have 3"
        if re.search(pat, low): return why
    if yrs and int([x for x in yrs.groups() if x][0]) >= 5:
        g = [x for x in yrs.groups() if x]; return f"Needs {g[0]}+ yrs; you have 3" if len(g) == 1 else f"Needs {g[0]}-{g[1]} yrs; you have 3"
    for seg in re.split(r"[;|]", n):
        seg = seg.strip()
        if seg and re.search(r"\b(not|needs|requires?|only|already|says|wants|asks)\b", seg, re.I) and not re.search(r"check|captured", seg, re.I):
            return _clip(seg)
    return f"Low match score ({score})" if score else "Low match score"

def src_name(s):
    s = (s or "").lower()
    return next((v for k, v in SOURCES if k in s), "Other sites")

def title_kind(t):
    t = t.lower()
    for k, v in (("product design", "Product Designer"), ("ui/ux", "UI/UX Designer"), ("ui ux", "UI/UX Designer"),
                 ("ux", "UX / Experience"), ("experience", "UX / Experience"), ("visual", "Visual / UI"), ("ui", "Visual / UI")):
        if k in t:
            return v
    return "Other titles"
