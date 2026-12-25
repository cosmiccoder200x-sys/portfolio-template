"""Refresh source-linked public portfolio activity; retain last good datasets on failure."""
import datetime as dt
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from html.parser import HTMLParser

OWNER = "cosmiccoder200x-sys"
REPOS = [f"{OWNER}/{name}" for name in (
    "Modulr", "local-brain-mcp", "Focusflow", "itsmy-reading-room",
    "refyn", "engineering-vocabulary-desk", "MathSurge",
)]
ROOT = pathlib.Path(__file__).resolve().parents[1]
CALENDAR = f"https://github.com/users/{OWNER}/contributions"


def request(url, api=False):
    headers = {"User-Agent": "portfolio-public-activity-refresh/1.0"}
    if api:
        if urllib.parse.urlparse(url).netloc != "api.github.com":
            raise ValueError("Unexpected API host")
        headers["Accept"] = "application/vnd.github+json"
        headers["X-GitHub-Api-Version"] = "2022-11-28"
        token = os.getenv("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = "Bearer " + token
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=25) as res:
        return res.read().decode("utf-8")


def api(path):
    return json.loads(request("https://api.github.com" + path, True))


class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.tips = {}
        self.tip_id = None
        self.tip = []
        self.heading = False
        self.headings = []
        self.head = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and attrs.get("data-date") and attrs.get("id"):
            self.cells[attrs["id"]] = attrs["data-date"]
        if tag == "tool-tip" and attrs.get("for"):
            self.tip_id, self.tip = attrs["for"], []
        if tag == "h2":
            self.heading, self.head = True, []

    def handle_data(self, data):
        if self.tip_id:
            self.tip.append(data)
        if self.heading:
            self.head.append(data)

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self.tip_id:
            self.tips[self.tip_id] = "".join(self.tip).strip()
            self.tip_id = None
        if tag == "h2" and self.heading:
            self.headings.append(" ".join(self.head))
            self.heading = False


def parse_calendar(html):
    p = CalendarParser()
    p.feed(html)
    days = []
    for key, date in p.cells.items():
        tip = p.tips.get(key, "")
        match = re.match(r"(?:(No)|([\d,]+)) contributions?\b", tip, re.I)
        if not match:
            raise ValueError("Calendar contains unmatched day")
        count = 0 if match.group(1) else int(match.group(2).replace(",", ""))
        days.append({"date": date, "count": count})
    days.sort(key=lambda x: x["date"])
    if not 350 <= len(days) <= 380:
        raise ValueError("Unexpected number of calendar days")
    dates = [dt.date.fromisoformat(x["date"]) for x in days]
    if any(b - a != dt.timedelta(days=1) for a, b in zip(dates, dates[1:])):
        raise ValueError("Non-contiguous or duplicate dates")
    today = dt.datetime.now(dt.timezone.utc).date()
    if not today - dt.timedelta(days=2) <= dates[-1] <= today + dt.timedelta(days=1):
        raise ValueError("Calendar is stale or invalid")
    official = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", " ".join(p.headings), re.I)
    if not official:
        raise ValueError("Official calendar total missing")
    if int(official.group(1).replace(",", "")) != sum(d["count"] for d in days):
        raise ValueError("Calendar count does not match official total")
    return days


def public_repos():
    result = []
    for name in REPOS:
        try:
            repo = api("/repos/" + name)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            raise
        if repo.get("private") is False and repo.get("full_name", "").lower() == name.lower():
            result.append(name)
    if not result:
        raise ValueError("No verified public repositories")
    return result


def commits(repos):
    items = []
    for name in repos:
        for x in api("/repos/" + name + "/commits?per_page=2"):
            items.append(dict(repo=name.split("/")[-1], title=x["commit"]["message"].splitlines()[0],
                              date=x["commit"]["committer"]["date"], url=x["html_url"], sha=x["sha"]))
    return sorted(items, key=lambda x: x["date"], reverse=True)[:8]


def languages(repos):
    totals = Counter()
    for name in repos:
        distribution = api("/repos/" + name + "/languages")
        if any(not isinstance(v, int) or v < 0 for v in distribution.values()):
            raise ValueError("Malformed languages response")
        totals.update(distribution)
    return [dict(name=k, bytes=v) for k, v in totals.most_common() if v > 0]


def releases(repos):
    items = []
    for name in repos:
        try:
            x = api("/repos/" + name + "/releases/latest")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            raise
        if not x["draft"] and not x["prerelease"] and x.get("published_at"):
            items.append(dict(repo=name.split("/")[-1], title=x["tag_name"],
                              date=x["published_at"], url=x["html_url"]))
    return sorted(items, key=lambda x: x["date"], reverse=True)[:8]


def pulls():
    query = urllib.parse.urlencode({"q": f"author:{OWNER} is:pr is:merged is:public", "sort": "updated", "order": "desc", "per_page": 100})
    data = api("/search/issues?" + query)
    if data.get("incomplete_results"):
        raise ValueError("Incomplete pull request search")
    items = []
    for x in data["items"]:
        if not x["html_url"].startswith("https://github.com/tkmfoss/"):
            continue
        pr = x.get("pull_request", {})
        if not pr.get("merged_at"):
            continue
        items.append(dict(repo="/".join(x["html_url"].split("/")[3:5]), title=x["title"],
                          date=pr["merged_at"], url=x["html_url"], state="merged"))
    return sorted(items, key=lambda x: x["date"], reverse=True)[:8]


def refresh(data, key, fn, field="items", **metadata):
    try:
        result = fn()
    except Exception as exc:
        # No credentials, URLs with tokens, or raw provider responses in logs.
        print(f"{key}: refresh failed ({type(exc).__name__}); retaining previous snapshot", file=sys.stderr)
        return False
    data[key] = {field: result, "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(), **metadata}
    return True


def main():
    path = ROOT / "activity/data.json"
    data = json.loads(path.read_text())
    outcomes = [refresh(data, "calendar", lambda: parse_calendar(request(CALENDAR)), "days", source=CALENDAR)]
    outcomes.append(refresh(data, "pulls", pulls))
    try:
        repos = public_repos()
        for key, fn in (("commits", commits), ("languages", languages), ("releases", releases)):
            outcomes.append(refresh(data, key, lambda fn=fn: fn(repos), repositories=repos))
    except Exception as exc:
        print(f"Repository verification failed ({type(exc).__name__}); retaining repo datasets", file=sys.stderr)
    if not any(outcomes):
        raise SystemExit("No dataset refreshed; previous snapshot unchanged")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)


if __name__ == "__main__":
    main()
