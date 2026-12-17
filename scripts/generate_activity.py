"""Generate public, repository-based profile graphics from GitHub's REST API."""

import collections
import datetime as dt
import html
import json
import os
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com"
USER = "gargdev07"


def get(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-activity-report"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    with urllib.request.urlopen(urllib.request.Request(API + path, headers=headers), timeout=30) as response:
        return json.load(response)


def svg(title, content, height):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="360" height="{height}" '
            f'viewBox="0 0 360 {height}" role="img" aria-label="{html.escape(title)}">'
            f'<title>{html.escape(title)}</title><rect width="360" height="{height}" rx="12" fill="#101c30"/>'
            f'<g font-family="Arial,sans-serif" fill="#e6edf7">{content}</g></svg>\n')


def main():
    repos = []
    page = 1
    while True:
        batch = get(f"/users/{USER}/repos?type=owner&per_page=100&page={page}")
        repos.extend(r for r in batch if not r["fork"] and not r["archived"] and not r["private"])
        if len(batch) < 100:
            break
        page += 1
    languages = collections.Counter()
    for repo in repos:
        languages.update(get(f"/repos/{USER}/{repo['name']}/languages"))
    now = dt.datetime.now(dt.timezone.utc)
    cutoff = now - dt.timedelta(days=90)
    recent = sum(bool(r["pushed_at"]) and dt.datetime.fromisoformat(r["pushed_at"].replace("Z", "+00:00")) >= cutoff for r in repos)
    top = languages.most_common(4)
    total = sum(languages.values())
    content = '<text x="18" y="27" font-size="16" font-weight="bold">Languages by repository bytes</text>'
    for i, (name, count) in enumerate(top):
        y = 50 + i * 23
        percent = count / total * 100 if total else 0
        content += (f'<text x="18" y="{y}" font-size="12">{html.escape(name)}</text>'
                    f'<rect x="112" y="{y-10}" width="180" height="8" rx="4" fill="#263951"/>'
                    f'<rect x="112" y="{y-10}" width="{180*percent/100:.1f}" height="8" rx="4" fill="#58c6df"/>'
                    f'<text x="340" y="{y}" font-size="12" text-anchor="end">{percent:.1f}%</text>')
    date = now.date().isoformat()
    content += f'<text x="18" y="145" font-size="10" fill="#a8bdd5">Public, non-fork, non-archived repos · {date}</text>'
    activity = ('<text x="18" y="28" font-size="16" font-weight="bold">Public repository activity</text>'
                f'<text x="18" y="72" font-size="34" fill="#58c6df">{recent} / {len(repos)}</text>'
                '<text x="18" y="96" font-size="13">repositories pushed in the last 90 days</text>'
                f'<text x="18" y="145" font-size="10" fill="#a8bdd5">Public, non-fork, non-archived repos · {date}</text>')
    (ROOT / "assets/language-activity.svg").write_text(svg("Public repository languages", content, 160), encoding="utf-8")
    (ROOT / "assets/repository-activity.svg").write_text(svg("Public repository activity", activity, 160), encoding="utf-8")


if __name__ == "__main__":
    main()
