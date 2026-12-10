#!/usr/bin/env python3
"""Search GitHub for other students' work on this course's comprehensive homework.

The course (Biochemistry (2), Tsinghua) has set the same "metabolic network"
homework since at least 2018, so earlier and current classmates' repositories
are on GitHub. This script repeats the searches that found them and lists
repositories not yet reviewed in the peer-review document (any
github.com/<owner>/<repo> link in that file counts as reviewed).

Needs the GitHub CLI (`gh`) logged in; uses only the standard library.

    python3 tools/find_peers.py                 # repos created Oct-Dec this year
    python3 tools/find_peers.py --since 2026-11-01 --until 2026-12-31
    python3 tools/find_peers.py --any-date      # any creation date (noisy)
    python3 tools/find_peers.py --cached        # re-filter the last run, no searching

Only repos created between --since and --until are listed (code-search hits,
which have no date, are always listed). NEW* marks hits with Chinese text or
words like Tsinghua, Lehninger, homework, "metabolic network"; they come first.

Raw results are cached in .cache/peers/ (one JSON per run). Search limits:
30 repository searches and 10 code searches per minute; the script paces
itself. A hit is only a candidate: open it and check the evidence (course
name, teacher, slides, textbook edition) before adding it to the document.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REVIEW_DOCS = os.path.join(ROOT, "docs", "*同届与往届作品*.md")
CACHE = os.path.join(ROOT, ".cache", "peers")

# Queries that found course work in the 2026-12-10 search (see the review doc).
REPO_QUERIES = [
    "生化大作业", "生化 大作业", "生物化学大作业", "生物化学 代谢", "代谢网络", "代谢图",
    "biochem metabolic network", "metabolic-atlas in:name", "metabolism-map in:name",
    "metabolic-map in:name", "metabolic-network in:name",
    "Comprehensive homework in:readme biochemistry", "tsinghua metabolic in:readme",
    "Biochemistry II in:readme metabolic", "Biochemistry(2) in:readme",
]
WINDOW_TERMS = ["metabolic", "metabolism", "代谢", "biochem", "biochemistry", "生化", "生物化学"]
CODE_QUERIES = [
    '"comprehensive homework" biochemistry',
    '"Biochemistry II" "comprehensive homework"',
    '"生化大作业"',
    '"Zhen LI" Tsinghua biochemistry',
]
# Words that suggest course work; anything else is printed only with --loose.
SIGNAL = re.compile(r"metabol|代谢|biochem|生化|生物化学|lehninger|pathway|通路|homework|作业", re.I)
# Stronger hints of this course's homework; such hits are marked NEW* and listed first.
STRONG = re.compile(r"大作业|生化\s*[(（]?(2|二|II)|生物化学\s*[(（]?(2|二|II)|代谢(网络|图|总图|图谱|通路图)|协和|清华|"
                    r"tsinghua|\bthu\b|pumc|lehninger|comprehensive homework|"
                    r"(metabol|biochem)\w*[\s_-]*(network|map|atlas|explorer|graph)", re.I)


def gh(path, retries=4):
    """Call `gh api` and return parsed JSON, or None after repeated failure."""
    err = ""
    for attempt in range(retries):
        try:
            # Some search calls (CJK terms with a date range) hang for minutes; give up and retry.
            r = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            err = "timed out after 60 s"
            continue
        if r.returncode == 0:
            return json.loads(r.stdout)
        err = r.stderr.strip()
        if "rate limit" in err.lower():
            time.sleep(65)
        else:
            time.sleep(3 * (attempt + 1))
    print("  failed:", path[:120], err[:120], file=sys.stderr)
    return None


def reviewed_repos():
    """Repos already linked from the review document(s), lower-cased."""
    seen = set()
    for path in glob.glob(REVIEW_DOCS):
        text = open(path, encoding="utf-8").read()
        for owner, repo in re.findall(r"github\.com/([\w.-]+)/([\w.-]+)", text):
            seen.add(("%s/%s" % (owner, repo)).lower().rstrip("."))
    return seen


def search(args):
    """Run every query; return {full_name: record}."""
    window = "created:%s..%s" % (args.since, args.until)
    queries = [(q, "repo") for q in REPO_QUERIES]
    queries += [("%s %s" % (t, window), "repo") for t in WINDOW_TERMS]
    queries += [(q, "code") for q in CODE_QUERIES]

    found = {}
    for q, kind in queries:
        if kind == "repo":
            items = []
            for page in (1, 2, 3):
                data = gh("search/repositories?per_page=100&page=%d&q=%s" % (page, urllib.parse.quote(q)))
                time.sleep(2.2)
                if data is None:
                    break
                items += data.get("items", [])
                if data.get("total_count", 0) <= page * 100:
                    break
            for it in items:
                rec = found.setdefault(it["full_name"], {
                    "full_name": it["full_name"],
                    "description": it.get("description") or "",
                    "created_at": it.get("created_at", ""),
                    "has_pages": it.get("has_pages"),
                    "queries": [],
                })
                rec["queries"].append(q)
        else:
            data = gh("search/code?per_page=100&q=" + urllib.parse.quote(q))
            items = [] if data is None else data.get("items", [])
            for it in items:
                repo = it["repository"]
                rec = found.setdefault(repo["full_name"], {
                    "full_name": repo["full_name"],
                    "description": repo.get("description") or "",
                    "created_at": "",
                    "has_pages": None,
                    "queries": [],
                })
                rec["queries"].append("%s :: %s" % (q, it["path"]))
            time.sleep(7)
        print("%4d  %s" % (len(items), q), file=sys.stderr)

    os.makedirs(CACHE, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    with open(os.path.join(CACHE, "search-%s.json" % stamp), "w", encoding="utf-8") as f:
        json.dump(found, f, ensure_ascii=False, indent=1)
    return found


def report(found, args):
    """Print repos not yet reviewed, likely ones first."""
    seen = reviewed_repos()
    rows = []
    for rec in found.values():
        is_seen = rec["full_name"].lower() in seen
        if is_seen and not args.all:
            continue
        created = rec["created_at"][:10]
        # Code-search hits carry no creation date; keep them, they are few and specific.
        in_window = not created or args.since <= created <= args.until
        if not in_window and not args.any_date:
            continue
        text = rec["full_name"] + " " + rec["description"]
        if not args.loose and not SIGNAL.search(text):
            continue
        strong = bool(STRONG.search(text))
        rows.append((strong, created, rec["full_name"], is_seen, rec))
    rows.sort(reverse=True)
    print("\n%d candidates (%d repos found, %d already reviewed); likely ones first"
          % (len(rows), len(found), len(seen)))
    for strong, created, name, is_seen, rec in rows:
        mark = "reviewed" if is_seen else ("NEW*" if strong else "NEW")
        pages = " pages" if rec["has_pages"] else ""
        print("%-10s %-8s https://github.com/%s%s | %s" % (created or "?", mark, name, pages, rec["description"][:70]))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    year = dt.date.today().year
    ap.add_argument("--since", default="%d-10-01" % year, help="created on or after (YYYY-MM-DD)")
    ap.add_argument("--until", default="%d-12-31" % year, help="created on or before (YYYY-MM-DD)")
    ap.add_argument("--all", action="store_true", help="also list repos already in the review doc")
    ap.add_argument("--loose", action="store_true", help="list hits without course keywords too")
    ap.add_argument("--any-date", action="store_true",
                    help="list repos created outside --since/--until too (the keyword queries are not date-limited)")
    ap.add_argument("--cached", action="store_true", help="re-filter the newest cached run instead of searching")
    args = ap.parse_args()

    if args.cached:
        runs = sorted(glob.glob(os.path.join(CACHE, "search-*.json")))
        if not runs:
            sys.exit("no cached run in %s" % CACHE)
        print("using", os.path.relpath(runs[-1], ROOT), file=sys.stderr)
        found = json.load(open(runs[-1], encoding="utf-8"))
    else:
        found = search(args)
    report(found, args)


if __name__ == "__main__":
    main()
