#!/usr/bin/env python3
"""Render assets/stats.svg from live GitHub data.

Why this exists: the popular third-party card services (github-readme-stats,
github-profile-trophy, github-readme-activity-graph) regularly answer with
HTTP 402/503, which leaves broken images on the profile. This script renders a
single self-hosted SVG instead, so the card is always available and always
matches the profile's visual language.

Runs daily in .github/workflows/stats.yml with the workflow token; can also be
run locally with any token that can read public data:

    GH_TOKEN=<token> python scripts/render_stats.py
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USER = "SadafAAnsari"
API = "https://api.github.com"
OUT = Path(__file__).resolve().parent.parent / "assets" / "stats.svg"

BRAND = {
    "Python": "#3776AB",
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "C++": "#F34B7D",
    "C": "#8E8E8E",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "Shell": "#89E051",
    "Dockerfile": "#384D54",
    "Jinja": "#A91E50",
    "PowerShell": "#4B9CD3",
    "Batchfile": "#C1F12E",
    "Makefile": "#427819",
}
FALLBACK = ["#22D3EE", "#34D399", "#A78BFA", "#F59E0B", "#F472B6"]


def request(url: str, token: str | None, graphql: dict | None = None) -> dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USER}-profile-stats",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if graphql is not None:
        data = json.dumps(graphql).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def contributions(token: str | None) -> int | None:
    if not token:
        return None
    query = {
        "query": "query($login:String!){user(login:$login){contributionsCollection{"
        "contributionCalendar{totalContributions}}}}",
        "variables": {"login": USER},
    }
    try:
        payload = request(f"{API}/graphql", token, graphql=query)
        return int(
            payload["data"]["user"]["contributionsCollection"]["contributionCalendar"][
                "totalContributions"
            ]
        )
    except (urllib.error.URLError, KeyError, TypeError, ValueError):
        return None


def languages(token: str | None, repos: list[dict]) -> list[tuple[str, float]]:
    totals: dict[str, int] = {}
    for repo in sorted(repos, key=lambda r: r.get("size", 0), reverse=True)[:12]:
        try:
            data = request(f"{API}/repos/{USER}/{repo['name']}/languages", token)
        except urllib.error.URLError:
            continue
        for name, size in data.items():
            totals[name] = totals.get(name, 0) + int(size)
    if not totals:
        return []
    grand = sum(totals.values()) or 1
    ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:5]
    return [(name, size * 100.0 / grand) for name, size in ranked]


def esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def tile(x: int, y: int, w: int, h: int, value: str, label: str, colour: str) -> str:
    return f"""    <g>
      <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#0F1A2E" stroke="#1E293B"/>
      <text x="{x + 18}" y="{y + 44}" class="sans" font-size="30" font-weight="700" fill="{colour}">{esc(value)}</text>
      <text x="{x + 18}" y="{y + 72}" class="mono" font-size="10" letter-spacing="1.7" fill="#7C8DA6">{esc(label.upper())}</text>
    </g>"""


def render(stats: dict, langs: list[tuple[str, float]]) -> str:
    W, H = 1040, 250
    tiles = [
        ("Repositories", f"{stats['repos']}", "#22D3EE"),
        ("Stars earned", f"{stats['stars']}", "#F59E0B"),
        ("Followers", f"{stats['followers']}", "#34D399"),
        ("Contributions", "—" if stats["contrib"] is None else f"{stats['contrib']}", "#A78BFA"),
    ]
    tile_svg = "\n".join(
        tile(32 + i * 144, 66, 132, 94, value, label, colour)
        for i, (label, value, colour) in enumerate(tiles)
    )

    rows = []
    for i, (name, pct) in enumerate(langs):
        y = 108 + i * 27
        colour = BRAND.get(name, FALLBACK[i % len(FALLBACK)])
        width = max(6.0, 208.0 * (pct / max(p for _, p in langs)))
        rows.append(
            f"""      <text x="648" y="{y + 4}" class="sans" font-size="12.5" fill="#C9D1D9">{esc(name)}</text>
      <rect x="752" y="{y - 5}" width="208" height="8" rx="4" fill="#16233A"/>
      <rect x="752" y="{y - 5}" width="{width:.1f}" height="8" rx="4" fill="{colour}"/>
      <text x="1008" y="{y + 4}" class="mono" font-size="11" text-anchor="end" fill="#7C8DA6">{pct:.1f}%</text>"""
        )
    lang_svg = "\n".join(rows) or (
        '      <text x="648" y="112" class="sans" font-size="12.5" fill="#7C8DA6">'
        "language data unavailable</text>"
    )

    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="GitHub statistics for {USER}">
  <title>GitHub statistics for {USER}</title>
  <defs>
    <linearGradient id="sheen" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#22D3EE" stop-opacity="0.10"/>
      <stop offset="0.6" stop-color="#22D3EE" stop-opacity="0"/>
      <stop offset="1" stop-color="#A78BFA" stop-opacity="0.08"/>
    </linearGradient>
    <clipPath id="card"><rect width="{W}" height="{H}" rx="16"/></clipPath>
    <style>
      .sans {{ font-family: "Segoe UI", Inter, Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: "JetBrains Mono", "Cascadia Code", Consolas, "Courier New", monospace; }}
    </style>
  </defs>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="#0B1220"/>
    <rect width="{W}" height="{H}" fill="url(#sheen)"/>
    <rect width="{W}" height="{H}" fill="none" stroke="#1E293B"/>

    <text x="32" y="40" class="mono" font-size="12" letter-spacing="3" fill="#22D3EE">GITHUB AT A GLANCE</text>
    <text x="1008" y="40" class="mono" font-size="10.5" text-anchor="end" fill="#5B6B82">updated {updated} · live from the GitHub API</text>

{tile_svg}

    <path d="M616 66V160" stroke="#1E293B"/>

    <text x="648" y="80" class="mono" font-size="10" letter-spacing="1.7" fill="#7C8DA6">TOP LANGUAGES</text>
{lang_svg}
  </g>
</svg>
"""


def main() -> int:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    try:
        user = request(f"{API}/users/{USER}", token)
        repos = request(f"{API}/users/{USER}/repos?per_page=100&type=owner", token)
    except urllib.error.HTTPError as exc:
        print(f"GitHub API error: {exc.code} {exc.reason}", file=sys.stderr)
        return 1

    stats = {
        "repos": int(user.get("public_repos", 0)),
        "stars": sum(int(r.get("stargazers_count", 0)) for r in repos),
        "followers": int(user.get("followers", 0)),
        "contrib": contributions(token),
    }
    svg = render(stats, languages(token, repos))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg, encoding="utf-8", newline="\n")
    print(f"wrote {OUT} ({len(svg)} bytes) {stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
