#!/usr/bin/env python3
"""Generate self-hosted Khmer Pixel Blue live language & repo telemetry SVGs from GitHub API."""
import json
import os
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "Vedhyk")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = Path(__file__).resolve().parent.parent / "assets"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FONT_MONO = "ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace"
FONT_SANS = "'Segoe UI', system-ui, -apple-system, 'Noto Sans Khmer', sans-serif"

LANG_COLORS = [
    "#f0c869",  # Khmer gold (top)
    "#8fbce6",  # Angkor halo blue
    "#5588c8",  # Sky blue
    "#3b6db5",  # Royal blue
    "#264f8f",  # Deep cobalt
]


def fetch_json(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "vedhyk-profile-telemetry",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def collect_metrics():
    repos = fetch_json(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
    original = [r for r in repos if not r.get("fork")]
    lang_bytes: dict[str, int] = {}
    stars = 0
    for r in original:
        stars += int(r.get("stargazers_count", 0))
        lang_url = r.get("languages_url")
        if not lang_url:
            continue
        try:
            data = fetch_json(lang_url)
            for k, v in data.items():
                lang_bytes[k] = lang_bytes.get(k, 0) + int(v)
        except Exception:
            pass
    ranked = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)
    return {
        "public_original": len(original),
        "public_total": len(repos),
        "stars": stars,
        "languages": ranked[:5],
        "total_bytes": sum(lang_bytes.values()),
    }


def chamfer(x: float, y: float, w: float, h: float, cut: float = 10) -> str:
    return (
        f"M{x+cut},{y} H{x+w-cut} L{x+w},{y+cut} V{y+h-cut} "
        f"L{x+w-cut},{y+h} H{x+cut} L{x},{y+h-cut} V{y+cut} Z"
    )


def render_svg(metrics: dict, theme: str):
    is_dark = theme == "dark"
    w, h = 840, 146
    bg = "#0f2049" if is_dark else "#f2f7fd"
    stroke = "#5588c8" if is_dark else "#3b6db5"
    text_main = "#f4f8ff" if is_dark else "#0d1e47"
    text_sub = "#b8d2f0" if is_dark else "#365685"
    track = "#08132d" if is_dark else "#d6e9ff"

    langs = metrics["languages"]
    total = metrics["total_bytes"] or 1

    bar_x, bar_y, bar_w, bar_h = 34, 64, 772, 18
    segments = []
    legend = []
    cx = bar_x
    for i, (name, b) in enumerate(langs):
        pct = (b / total) * 100
        seg_w = max(8, (b / total) * bar_w)
        if i == len(langs) - 1:
            seg_w = max(4, (bar_x + bar_w) - cx)
        col = LANG_COLORS[i % len(LANG_COLORS)]
        segments.append(
            f'<rect x="{cx:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" fill="{col}"/>'
        )
        cx += seg_w
        lx = 34 + i * 154
        legend.append(
            f'<g>'
            f'<rect x="{lx}" y="102" width="10" height="10" fill="{col}"/>'
            f'<text x="{lx+16}" y="111" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{text_main}">{escape(name)}</text>'
            f'<text x="{lx+16}" y="127" font-family="{FONT_MONO}" font-size="10.5" fill="{text_sub}">{pct:.1f}%</text>'
            f'</g>'
        )

    if not segments:
        segments.append(
            f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="#3b6db5"/>'
        )

    summary = (
        f"{metrics['public_original']} ORIGINAL PUBLIC REPOS  ·  "
        f"{metrics['public_total']} TOTAL PUBLIC  ·  "
        f"{metrics['stars']} STARS"
    )
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <path d="{chamfer(2, 2, w-4, h-4, 10)}" fill="{bg}" stroke="{stroke}" stroke-width="1.8"/>
  <text x="34" y="42" font-family="{FONT_MONO}" font-size="11" font-weight="700" letter-spacing="1.8" fill="{text_main}">PUBLIC CODE DISTRIBUTION · LIVE GITHUB API</text>
  <text x="{w-34}" y="42" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" fill="{text_sub}">{summary}</text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="{track}"/>
  {''.join(segments)}
  {''.join(legend)}
</svg>'''
    (OUT_DIR / f"telemetry-{theme}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    data = collect_metrics()
    render_svg(data, "dark")
    render_svg(data, "light")
    print(json.dumps(data))
