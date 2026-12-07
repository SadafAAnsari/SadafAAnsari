#!/usr/bin/env python3
"""Render every README badge as a local SVG in assets/badges/.

GitHub proxies remote images through camo, and camo regularly times out on
shields.io (HTTP 504), which leaves broken badge icons on the profile. These
badges are generated once, committed, and served from the repository itself,
so they cannot break.

    python scripts/render_badges.py
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from pathlib import Path

from PIL import ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "badges"
CACHE = ROOT / ".cache" / "logos"

REG = "C:/Windows/Fonts/verdana.ttf"
BOLD = "C:/Windows/Fonts/verdanab.ttf"
ICONS = "https://cdn.jsdelivr.net/npm/simple-icons@13/icons/{}.svg"

# name, text, colour, style, logo, text colour, border
BADGES = [
    ("linkedin", "LinkedIn", "0A66C2", "badge", "linkedin", "FFFFFF", None),
    ("email", "akhtersadaf341@gmail.com", "EA4335", "badge", "gmail", "FFFFFF", None),
    ("github", "SadafAAnsari", "181717", "badge", "github", "FFFFFF", None),
    ("location", "Lalitpur, Nepal", "1F2937", "badge", "googlemaps", "FFFFFF", None),
    ("autopsy", "Autopsy", "5B21B6", "flat", None, "FFFFFF", None),
    ("ftk-imager", "FTK Imager", "5B21B6", "flat", None, "FFFFFF", None),
    ("regripper", "RegRipper", "5B21B6", "flat", None, "FFFFFF", None),
    ("samdump2", "SAMDump2", "5B21B6", "flat", None, "FFFFFF", None),
    ("john-the-ripper", "John the Ripper", "5B21B6", "flat", None, "FFFFFF", None),
    ("hashcalc", "HashCalc", "5B21B6", "flat", None, "FFFFFF", None),
    ("owasp-zap", "OWASP ZAP", "0E7490", "flat", "owasp", "FFFFFF", None),
    ("python", "Python", "1D4ED8", "flat", "python", "FFFFFF", None),
    ("c", "C", "1D4ED8", "flat", "c", "FFFFFF", None),
    ("cpp", "C++", "1D4ED8", "flat", "cplusplus", "FFFFFF", None),
    ("html5", "HTML5", "1D4ED8", "flat", "html5", "FFFFFF", None),
    ("sql", "SQL", "1D4ED8", "flat", "sqlite", "FFFFFF", None),
    ("typescript", "TypeScript", "1D4ED8", "flat", "typescript", "FFFFFF", None),
    ("linux", "Linux (Ubuntu Server)", "047857", "flat", "linux", "FFFFFF", None),
    ("windows", "Windows", "047857", "flat", "windows", "FFFFFF", None),
    ("cisco", "Cisco Networking", "047857", "flat", "cisco", "FFFFFF", None),
    ("bash", "Shell / Bash", "047857", "flat", "gnubash", "FFFFFF", None),
    ("networking", "Network Troubleshooting", "047857", "flat", "wireshark", "FFFFFF", None),
    ("fastapi", "FastAPI", "7C3AED", "flat", "fastapi", "FFFFFF", None),
    ("react", "React", "7C3AED", "flat", "react", "FFFFFF", None),
    ("docker", "Docker", "7C3AED", "flat", "docker", "FFFFFF", None),
    ("git", "Git", "7C3AED", "flat", "git", "FFFFFF", None),
    ("github-actions", "GitHub Actions", "7C3AED", "flat", "githubactions", "FFFFFF", None),
    ("sqlite", "SQLite", "7C3AED", "flat", "sqlite", "FFFFFF", None),
    ("source", "Source", "181717", "flat", "github", "FFFFFF", None),
    ("tests", "186 tests passing", "16A34A", "flat", None, "FFFFFF", None),
    ("connect-linkedin", "Connect on LinkedIn", "0A66C2", "badge", "linkedin", "FFFFFF", None),
    ("say-hello", "Say hello", "EA4335", "badge", "gmail", "FFFFFF", None),
    ("follow", "Follow  ·  SadafAAnsari", "EAEEF3", "flat", "github", "24292F", "D0D7DE"),
]


def logo_path(slug: str | None) -> str | None:
    """Download a simple-icons path once and keep it in .cache/logos."""
    if not slug:
        return None
    CACHE.mkdir(parents=True, exist_ok=True)
    cached = CACHE / f"{slug}.json"
    if cached.exists():
        return json.loads(cached.read_text(encoding="utf-8")).get("path")
    try:
        with urllib.request.urlopen(ICONS.format(slug), timeout=20) as resp:
            svg = resp.read().decode("utf-8")
    except urllib.error.URLError as exc:
        print(f"  logo {slug}: unavailable ({exc})")
        return None
    match = re.search(r'<path[^>]*\sd="([^"]+)"', svg)
    path = match.group(1) if match else None
    cached.write_text(json.dumps({"path": path}), encoding="utf-8")
    return path


def measure(text: str, size: int, bold: bool, spacing: float) -> float:
    font = ImageFont.truetype(BOLD if bold else REG, size)
    return font.getlength(text) + spacing * max(0, len(text) - 1)


def build(name: str, text: str, colour: str, style: str, slug: str | None,
          text_colour: str, border: str | None) -> tuple[str, str]:
    if style == "badge":
        height, size, pad, spacing, bold, upper = 28, 10, 10, 0.8, True, True
    else:
        height, size, pad, spacing, bold, upper = 20, 11, 8, 0.2, False, False

    label = text.upper() if upper else text
    text_width = measure(label, size, bold, spacing)
    path = logo_path(slug)
    logo_width = 13.0 if path else 0.0
    gap = 6.0 if path else 0.0
    width = pad + logo_width + gap + text_width + pad
    radius = 3 if style == "flat" else 3

    font = ImageFont.truetype(BOLD if bold else REG, size)
    ascent, descent = font.getmetrics()
    baseline = (height + ascent - descent) / 2 - 1.2
    text_x = pad + logo_width + gap

    logo = ""
    if path:
        scale = logo_width / 24.0
        top = (height - logo_width) / 2
        logo = (
            f'<g transform="translate({pad:.1f} {top:.1f}) scale({scale:.5f})">'
            f'<path d="{path}" fill="#{text_colour}"/></g>'
        )

    stroke = f' stroke="#{border}" stroke-width="1"' if border else ""
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height}" '
        f'viewBox="0 0 {width:.0f} {height}" role="img" aria-label="{label}">\n'
        f'  <title>{label}</title>\n'
        f'  <rect width="{width:.0f}" height="{height}" rx="{radius}" fill="#{colour}"{stroke}/>\n'
        f'  {logo}\n'
        f'  <text x="{text_x:.1f}" y="{baseline:.1f}" font-family="Verdana,DejaVu Sans,sans-serif" '
        f'font-size="{size}" font-weight="{"bold" if bold else "normal"}" '
        f'letter-spacing="{spacing}" fill="#{text_colour}">{label}</text>\n'
        f'</svg>\n'
    )
    return name, svg


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for spec in BADGES:
        name, svg = build(*spec)
        (OUT / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
        print(f"  {name}.svg")
    print(f"wrote {len(BADGES)} badges to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
