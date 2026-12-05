#!/usr/bin/env python3
"""Refresh the profile README's local SVG cards from public GitHub repository data."""
import html
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

OWNER = "lianggii"
API = "https://api.github.com"
ROOT = Path(__file__).resolve().parents[1]
HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "lianggii-profile-stats",
    "X-GitHub-Api-Version": "2022-11-28",
}
if os.environ.get("GITHUB_TOKEN"):
    HEADERS["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]


def get_json(url):
    request = Request(url, headers=HEADERS)
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except (HTTPError, URLError, TimeoutError) as exc:
        raise SystemExit(f"GitHub API request failed: {exc}") from exc


def get_repositories():
    repos = []
    page = 1
    while True:
        url = f"{API}/users/{OWNER}/repos?type=owner&per_page=100&page={page}&sort=updated"
        batch = get_json(url)
        if not isinstance(batch, list):
            raise SystemExit("GitHub returned an unexpected repository list.")
        repos.extend(repo for repo in batch if not repo.get("private", False))
        if len(batch) < 100:
            break
        page += 1
    return repos


def svg_text(value):
    return html.escape(str(value), quote=True)


def stats_svg(repo_count, stars, forked_repos):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="520" height="220" viewBox="0 0 520 220" role="img" aria-labelledby="title desc">
<title id="title">lianggii GitHub repository stats</title><desc id="desc">Public repository count, stars, and forked repositories.</desc>
<rect x="1" y="1" width="518" height="218" rx="18" fill="#14151a" stroke="#363541"/>
<text x="26" y="38" fill="#e3d8d4" font-family="Segoe UI,Arial,sans-serif" font-size="18" font-weight="600">GitHub activity</text>
<text x="26" y="61" fill="#8d8a94" font-family="Segoe UI,Arial,sans-serif" font-size="12">Public repositories on lianggii</text>
<line x1="26" y1="77" x2="494" y2="77" stroke="#363541"/>
<g font-family="Segoe UI,Arial,sans-serif">
<text x="26" y="119" fill="#a4afc2" font-size="29" font-weight="700">{repo_count}</text><text x="26" y="145" fill="#bdb8bb" font-size="12">PUBLIC REPOS</text>
<text x="200" y="119" fill="#a4afc2" font-size="29" font-weight="700">{stars}</text><text x="200" y="145" fill="#bdb8bb" font-size="12">STARS</text>
<text x="374" y="119" fill="#a4afc2" font-size="29" font-weight="700">{forked_repos}</text><text x="374" y="145" fill="#bdb8bb" font-size="12">FORKED REPOS</text>
</g>
<text x="26" y="190" fill="#8d8a94" font-family="Segoe UI,Arial,sans-serif" font-size="11">Includes public forks owned by lianggii</text>
</svg>
'''


def languages_svg(counts, total):
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0].lower()))[:6]
    max_count = ranked[0][1] if ranked else 1
    rows = []

    def format_bytes(value):
        if value >= 1024 ** 3:
            return f"{value / (1024 ** 3):.1f} GB"
        if value >= 1024 ** 2:
            return f"{value / (1024 ** 2):.1f} MB"
        if value >= 1024:
            return f"{value / 1024:.1f} KB"
        return f"{value} B"

    for index, (name, count) in enumerate(ranked):
        y = 92 + index * 20
        width = max(4, round(468 * count / max_count))
        percent = round(count * 100 / total) if total else 0
        label = svg_text(name)
        rows.append(
            f'<text x="26" y="{y}" fill="#d4ced4" font-family="Segoe UI,Arial,sans-serif" font-size="12">{label}</text>'
            f'<text x="494" y="{y}" text-anchor="end" fill="#8d8a94" font-family="Segoe UI,Arial,sans-serif" font-size="11">{format_bytes(count)} · {percent}%</text>'
            f'<rect x="26" y="{y+5}" width="468" height="4" rx="2" fill="#292a32"/>'
            f'<rect x="26" y="{y+5}" width="{width}" height="4" rx="2" fill="#a4afc2"/>'
        )
    body = "".join(rows) or '<text x="26" y="103" fill="#bdb8bb" font-family="Segoe UI,Arial,sans-serif" font-size="13">No language data found.</text>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="520" height="220" viewBox="0 0 520 220" role="img" aria-labelledby="title desc">
<title id="title">Languages across lianggii repositories</title><desc id="desc">Code volume by language across public repositories, including forks.</desc>
<rect x="1" y="1" width="518" height="218" rx="18" fill="#14151a" stroke="#363541"/>
<text x="26" y="38" fill="#e3d8d4" font-family="Segoe UI,Arial,sans-serif" font-size="18" font-weight="600">Repository languages</text>
<text x="26" y="61" fill="#8d8a94" font-family="Segoe UI,Arial,sans-serif" font-size="12">Code volume across public repos, including forks</text>
<line x1="26" y1="77" x2="494" y2="77" stroke="#363541"/>
{body}
</svg>
'''


def main():
    repos = get_repositories()
    language_counts = {}
    stars = 0
    forked_repos = 0
    for repo in repos:
        languages = get_json(f"{API}/repos/{OWNER}/{repo['name']}/languages")
        for language, byte_count in languages.items():
            language_counts[language] = language_counts.get(language, 0) + int(byte_count)
        stars += int(repo.get("stargazers_count") or 0)
        forked_repos += int(bool(repo.get("fork")))

    assets = ROOT / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "github-stats.svg").write_text(
        stats_svg(len(repos), stars, forked_repos), encoding="utf-8"
    )
    (assets / "languages.svg").write_text(
        languages_svg(language_counts, sum(language_counts.values())), encoding="utf-8"
    )
    print(f"Updated cards for {len(repos)} public repositories, including {forked_repos} forks.")


if __name__ == "__main__":
    main()
