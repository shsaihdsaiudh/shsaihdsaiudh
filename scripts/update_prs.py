#!/usr/bin/env python3
"""Fetch merged public GitHub PRs and generate a restrained flat-square GitHub Profile README."""

from __future__ import annotations

import argparse
import datetime as dt
import html
import http.client
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

API_BASE = "https://api.github.com"

PALETTES: dict[str, dict[str, str]] = {
    "github": {
        "bar_max": "#3fb950",        # GitHub contribution green (top repos)
        "bar_low": "#238636",        # GitHub forest green (other repos)
        "bar_noncore": "#238636",
        "stat_merged": "#238636",    # PRS MERGED badge
        "stat_repos": "#30363d",     # UPSTREAM REPOS badge
        "pr_core": "#8957e5",        # GitHub merge purple
        "pr_noncore": "#8957e5",
    },
    "violet": {
        "bar_max": "#8957e5",        # Monochrome merge violet (top repos)
        "bar_low": "#58429b",        # Deep muted violet (other repos)
        "bar_noncore": "#58429b",
        "stat_merged": "#8957e5",
        "stat_repos": "#30363d",
        "pr_core": "#8957e5",
        "pr_noncore": "#8957e5",
    },
    "focused": {
        "bar_max": "#58a6ff",        # Crisp GitHub blue (core AI Infra)
        "bar_low": "#58a6ff",
        "bar_noncore": "#3b434b",    # Quiet slate (non-core repos)
        "stat_merged": "#1f6feb",
        "stat_repos": "#30363d",
        "pr_core": "#8957e5",        # Highlight core merged PRs
        "pr_noncore": "#30363d",     # Mute non-core merged PRs
    },
}

ORG_BADGE_MAP: dict[str, tuple[str, str, str]] = {
    "nvidia": ("nvidia", "NVIDIA", "#76B900"),
    "nvidia-nemo": ("nvidia", "NVIDIA", "#76B900"),
    "deepspeedai": ("deepspeedai", "deepspeedai", "#F17F00"),
    "tencentcloud": ("tencentcloud", "TencentCloud", "#00A4FF"),
    "huggingface": ("huggingface", "HuggingFace", "#8b949e"),
    "verl-project": ("verl", "verl", "#8b949e"),
    "infinitensor": ("infinitensor", "InfiniTensor", "#8b949e"),
}

DEFAULT_CORE_OWNERS = {"deepspeedai", "nvidia-nemo", "nvidia", "tencentcloud"}

SANS_STACK = "Verdana, Geneva, DejaVu Sans, -apple-system, BlinkMacSystemFont, sans-serif"
MONO_STACK = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"

# Verbatim official DeepSpeed constellation-rocket vector artwork (from assets/logos/deepspeed-dark.svg)
DEEPSPEED_CONSTELLATION_PATHS = (
    '<path d="M34.1305 67.6806C36.4372 65.3739 39.6428 64.8396 41.2905 66.4872C42.9381 68.1349 42.4039 71.3405 40.0971 73.6472C37.7904 75.954 23.9871 83.7906 23.9871 83.7906C23.9871 83.7906 31.8238 69.9873 34.1305 67.6806Z" fill="#F17F00"/>'
    '<path d="M37.4124 39.9359C38.8953 41.4188 41.2995 41.4188 42.7824 39.9359C44.2653 38.453 44.2653 36.0488 42.7824 34.5659C41.2995 33.083 38.8953 33.083 37.4124 34.5659C35.9295 36.0488 35.9295 38.453 37.4124 39.9359Z" fill="#FFD85A"/>'
    '<path d="M52.9258 55.449C54.4087 56.9319 56.813 56.9319 58.2958 55.449C59.7787 53.9661 59.7787 51.5619 58.2958 50.079C56.813 48.5961 54.4087 48.5961 52.9258 50.079C51.4429 51.5619 51.443 53.9661 52.9258 55.449Z" fill="#FFD85A"/>'
    '<path d="M76.1961 32.179C77.679 33.6619 80.0832 33.6619 81.5661 32.179C83.049 30.6961 83.049 28.2919 81.5661 26.809C80.0832 25.3261 77.679 25.3261 76.1961 26.809C74.7132 28.2919 74.7132 30.6961 76.1961 32.179Z" fill="#FFD85A"/>'
    '<path d="M35.6224 59.6258C37.1053 61.1087 39.5095 61.1087 40.9924 59.6258C42.4753 58.1429 42.4753 55.7387 40.9924 54.2558C39.5095 52.7729 37.1053 52.7729 35.6224 54.2558C34.1395 55.7387 34.1395 58.1429 35.6224 59.6258Z" fill="#FFD85A"/>'
    '<path d="M67.8428 70.366C69.3257 71.8489 71.7299 71.8489 73.2128 70.366C74.6957 68.8831 74.6957 66.4789 73.2128 64.996C71.73 63.5131 69.3257 63.5131 67.8428 64.996C66.3599 66.4789 66.3599 68.8831 67.8428 70.366Z" fill="#FFD85A"/>'
    '<path d="M48.1529 72.1561C49.6358 73.639 52.04 73.639 53.5229 72.1561C55.0058 70.6732 55.0058 68.269 53.5229 66.7861C52.04 65.3032 49.6358 65.3032 48.1529 66.7861C46.67 68.269 46.67 70.6732 48.1529 72.1561Z" fill="#FFD85A"/>'
    '<path d="M39.947 37.4136L78.8092 29.4793" stroke="#FFD85A" stroke-width="2.1"/>'
    '<path d="M70.3643 68.1263L78.8823 29.3333" stroke="#FFD85A" stroke-width="2.1"/>'
    '<path d="M40.4923 36.7975L38.4653 57.0154" stroke="#FFD85A" stroke-width="2.1"/>'
    '<path d="M38.1289 56.8053L56.0291 52.4134" stroke="#FFD85A" stroke-width="2.1"/>'
    '<path d="M55.9075 52.2414L50.9373 69.8399" stroke="#FFD85A" stroke-width="1.8"/>'
    '<path d="M50.7678 69.1781L70.8194 67.3004" stroke="#FFD85A" stroke-width="2.1"/>'
    '<path d="M50.4042 69.6991L39.9763 37.0126" stroke="#FFD85A" stroke-width="2.1"/>'
    '<path d="M70.6683 67.6962L38.0867 57.6573" stroke="#FFD85A" stroke-width="2.1"/>'
    '<path d="M55.3218 52.5941L78.8711 29.3586" stroke="#FFD85A" stroke-width="2.1"/>'
)

NVIDIA_EYE_PATH = (
    '<path d="M8.948 8.798v-1.43a6.7 6.7 0 0 1 .424-.018c3.922-.124 6.493 3.374 6.493 3.374s-2.774 3.851-5.75 3.851c-.398 0-.787-.062-1.158-.185v-4.346c1.528.185 1.837.857 2.747 2.385l2.04-1.714s-1.492-1.952-4-1.952a6.016 6.016 0 0 0-.796.035m0-4.735v2.138l.424-.027c5.45-.185 9.01 4.47 9.01 4.47s-4.08 4.964-8.33 4.964c-.37 0-.733-.035-1.095-.097v1.325c.3.035.61.062.91.062 3.957 0 6.82-2.023 9.593-4.408.459.371 2.34 1.263 2.73 1.652-2.633 2.208-8.772 3.984-12.253 3.984-.335 0-.653-.018-.971-.053v1.864H24V4.063zm0 10.326v1.131c-3.657-.654-4.673-4.46-4.673-4.46s1.758-1.944 4.673-2.262v1.237H8.94c-1.528-.186-2.73 1.245-2.73 1.245s.68 2.412 2.739 3.11M2.456 10.9s2.164-3.197 6.5-3.533V6.201C4.153 6.59 0 10.653 0 10.653s2.35 6.802 8.948 7.42v-1.237c-4.84-.6-6.492-5.936-6.492-5.936z"/>'
)

GIT_MERGE_OCTICON = (
    '<path d="M5.45 5.154A4.25 4.25 0 0 0 9.25 7.5h1.378a2.251 2.251 0 1 1 0 1.5H9.25A5.736 5.736 0 0 1 5 7.9v3.154a.25.25 0 0 1-.427.177L2.254 9.427a.25.25 0 0 1 0-.354l2.319-2.32a.25.25 0 0 1 .427.177Zm-.707 1.442a2.75 2.75 0 0 1 0-3.792L7.283 1.08a.25.25 0 0 1 .427.177V4.75A4.25 4.25 0 0 1 11.75 9h1.378a2.251 2.251 0 1 0 0-1.5H11.75A5.736 5.736 0 0 0 7.9 5H5.743ZM3.56 7.25a.25.25 0 0 0-.427-.177L.814 9.323a.25.25 0 0 0 0 .354l2.319 2.32a.25.25 0 0 0 .427-.177V7.25Zm2.94 3.5a.25.25 0 0 0-.427-.177l-2.32 2.319a.25.25 0 0 0 0 .354l2.32 2.319a.25.25 0 0 0 .427-.177v-4.486Z"/>'
)

REPO_OCTICON = (
    '<path d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z"/>'
)


def get_github_token() -> str | None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token.strip()
    try:
        result = subprocess.run(
            ["gh", "auth", "token"],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
        tok = result.stdout.strip()
        return tok or None
    except (FileNotFoundError, subprocess.SubprocessError):
        return None


def github_get_json(url: str, token: str | None, retries: int = 3) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "github-profile-pr-board",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError) as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(0.8 * attempt)
    assert last_exc is not None
    raise last_exc


def fetch_merged_prs(username: str, token: str | None, max_pages: int = 10) -> list[dict[str, Any]]:
    query = urllib.parse.quote(f"is:pr is:merged author:{username} is:public", safe="")
    items: list[dict[str, Any]] = []

    for page in range(1, max_pages + 1):
        url = f"{API_BASE}/search/issues?q={query}&sort=updated&order=desc&per_page=100&page={page}"
        payload = github_get_json(url, token)
        total_count = int(payload.get("total_count", len(items)))
        batch = payload.get("items") or []
        items.extend(batch)
        if len(batch) < 100 or len(items) >= total_count:
            break

    return items


def fetch_repo_metadata(repo: str, token: str | None) -> dict[str, Any]:
    url = f"{API_BASE}/repos/{repo}"
    try:
        data = github_get_json(url, token)
        return {
            "stars": data.get("stargazers_count"),
            "description": data.get("description") or "",
            "language": data.get("language") or "",
        }
    except (urllib.error.URLError, http.client.HTTPException, TimeoutError, json.JSONDecodeError) as exc:
        print(f"Warning: failed to fetch metadata for {repo}: {exc}", file=sys.stderr)
        return {"stars": None, "description": "", "language": ""}


def load_notes_config(notes_path: Path) -> dict[str, Any]:
    if not notes_path.exists():
        return {"core_owners": list(DEFAULT_CORE_OWNERS), "exclude_repos": [], "notes": {}}
    try:
        cfg = json.loads(notes_path.read_text(encoding="utf-8"))
        return {
            "core_owners": [o.lower() for o in cfg.get("core_owners", list(DEFAULT_CORE_OWNERS))],
            "exclude_repos": [
                r.strip().lower()
                for r in cfg.get("exclude_repos", [])
                if isinstance(r, str) and r.strip()
            ],
            "notes": cfg.get("notes") or {},
        }
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Warning: failed to load {notes_path}: {exc}", file=sys.stderr)
        return {"core_owners": list(DEFAULT_CORE_OWNERS), "exclude_repos": [], "notes": {}}


def slugify_repo(repo: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "-", repo).strip("-").lower()


def format_stars(stars: int | None) -> str:
    if stars is None:
        return ""
    if stars >= 1000:
        value = stars / 1000.0
        return f"★ {value:.1f}k" if value < 100 else f"★ {int(round(value))}k"
    return f"★ {stars}"


def format_date(iso_str: str | None) -> str:
    if not iso_str:
        return "—"
    return iso_str[:10]


def normalize_org_badge(owner: str) -> tuple[str, str, str]:
    """Return (org_slug, org_display, icon_accent_color); non-brand orgs stay quiet gray."""
    key = owner.lower()
    if key in ORG_BADGE_MAP:
        return ORG_BADGE_MAP[key]
    return slugify_repo(owner), owner, "#8b949e"


def resolve_bar_color(palette: str, count: int, max_count: int, is_core: bool) -> str:
    pal = PALETTES[palette]
    if palette == "focused":
        return pal["bar_max"] if is_core else pal["bar_noncore"]
    if not is_core:
        return pal["bar_noncore"]
    return pal["bar_max"] if (max_count > 0 and count >= max_count) else pal["bar_low"]


def resolve_pr_badge_color(palette: str, is_core: bool) -> str:
    pal = PALETTES[palette]
    return pal["pr_core"] if is_core else pal["pr_noncore"]


# ---------------------------------------------------------------------------
# Sharp flat-square SVG generators (rx=0, zero border strokes, zero hotlinks)
# ---------------------------------------------------------------------------

def generate_hero_title_svg(dark: bool = True) -> str:
    """Generate a single crisp name line SVG (Line 1 of the 2-line Hero)."""
    name_color = "#f0f6fc" if dark else "#1f2328"
    cn_color = "#8b949e" if dark else "#656d76"
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="420" height="44" viewBox="0 0 420 44" '
        'fill="none" role="img" aria-label="Yeyuan Yang · 杨晔塬">\n'
        f'  <text x="210" y="31" text-anchor="middle" font-family="{SANS_STACK}" '
        f'font-size="30" font-weight="700" letter-spacing="-0.5" fill="{name_color}">'
        f'Yeyuan Yang <tspan font-size="16" font-weight="400" fill="{cn_color}">· 杨晔塬</tspan></text>\n'
        "</svg>\n"
    )


def generate_logo_lockup_svg(org_slug: str, label: str, width: int, dark: bool = True) -> str:
    """Generate a 32px-tall unified logo lockup: 24x24 official vector icon + 18px SemiBold name."""
    text_color = "#e6edf3" if dark else "#1f2328"
    if org_slug == "nvidia":
        icon_el = f'<g transform="translate(2, 4) scale(1.0)" fill="#76B900">{NVIDIA_EYE_PATH}</g>'
    elif org_slug == "deepspeed":
        paths = DEEPSPEED_CONSTELLATION_PATHS
        if not dark:
            paths = paths.replace("#FFD85A", "#D97706")
        icon_el = (
            '<g transform="translate(2, 4) scale(0.40) translate(-23.5, -26.5)">'
            f"{paths}"
            "</g>"
        )
    else:  # tencentcloud
        cloud_color = "#00A4FF" if dark else "#006EFF"
        icon_el = (
            '<g transform="translate(2, 6) scale(0.80)">'
            f'<path d="M12.2 4.2C8.4 4.2 5.2 6.9 4.5 10.6C2.1 11.4 0.4 13.7 0.4 16.4C0.4 19.8 3.2 22.6 6.6 22.6H24.6C27.5 22.6 29.8 20.3 29.8 17.4C29.8 14.8 27.9 12.6 25.4 12.2C24.7 8.8 21.7 6.3 18.1 6.3C17.2 6.3 16.4 6.5 15.6 6.8C14.7 5.2 13.5 4.2 12.2 4.2Z" stroke="{cloud_color}" stroke-width="2.4" stroke-linejoin="round" fill="none"/>'
            f'<path d="M9.6 14.2L15.1 10.4L20.8 14.2L15.1 18.1L9.6 14.2Z" fill="{cloud_color}"/>'
            '<circle cx="24.2" cy="17.2" r="2.1" fill="#00A4FF"/>'
            "</g>"
        )

    aria = html.escape(label, quote=True)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="32" '
        f'viewBox="0 0 {width} 32" fill="none" role="img" aria-label="{aria}">\n'
        f"  {icon_el}\n"
        f'  <text x="35" y="22" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" '
        f'font-size="18" font-weight="600" letter-spacing="-0.2" fill="{text_color}">'
        f"{html.escape(label, quote=False)}</text>\n"
        "</svg>\n"
    )


def write_logo_lockups(logo_dir: Path) -> None:
    """Write 6 unified 32px Dark/Light logo lockups (NVIDIA, DeepSpeed, TencentCloud)."""
    logo_dir.mkdir(parents=True, exist_ok=True)
    specs = (
        ("nvidia", "NVIDIA", 112),
        ("deepspeed", "DeepSpeed", 148),
        ("tencentcloud", "TencentCloud", 172),
    )
    for slug, label, width in specs:
        (logo_dir / f"{slug}-dark.svg").write_text(
            generate_logo_lockup_svg(slug, label, width, dark=True), encoding="utf-8"
        )
        (logo_dir / f"{slug}-light.svg").write_text(
            generate_logo_lockup_svg(slug, label, width, dark=False), encoding="utf-8"
        )


def generate_bar_svg(
    count: int,
    max_count: int,
    color: str,
    width: int = 180,
    height: int = 12,
) -> str:
    if max_count <= 0 or count <= 0:
        fill_width = 0.0
    else:
        ratio = max(0.0, min(1.0, count / float(max_count)))
        fill_width = max(10.0, round(ratio * width, 2))
        fill_width = min(float(width), fill_width)

    label = f"{count} merged PR" if count == 1 else f"{count} merged PRs"
    rect_el = f'  <rect x="0" y="0" width="{fill_width:.2f}" height="{height}" fill="{color}" />\n' if fill_width > 0 else ""

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{label}">\n'
        f"{rect_el}"
        f"</svg>\n"
    )


def generate_badge_svg(label: str, value: str, box_color: str, height: int = 24) -> str:
    label_upper = label.upper()
    label_w = int(len(label_upper) * 8.2 + 16)
    box_w = max(26, int(len(value) * 8.0 + 16))
    gap = 6
    total_w = label_w + gap + box_w
    text_y = 16

    label_x = label_w - 2
    box_x = label_w + gap
    val_cx = box_x + box_w / 2.0

    aria = html.escape(f"{label_upper}: {value}", quote=True)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{height}" '
        f'viewBox="0 0 {total_w} {height}" role="img" aria-label="{aria}">\n'
        f'  <text x="{label_x}" y="{text_y}" text-anchor="end" font-family="{SANS_STACK}" '
        f'font-size="10.5" font-weight="600" letter-spacing="0.8" fill="#8b949e">'
        f"{html.escape(label_upper, quote=False)}</text>\n"
        f'  <rect x="{box_x}" y="0" width="{box_w}" height="{height}" fill="{box_color}" />\n'
        f'  <text x="{val_cx:.1f}" y="{text_y}" text-anchor="middle" font-family="{SANS_STACK}" '
        f'font-size="11.5" font-weight="700" fill="#ffffff">{html.escape(value, quote=False)}</text>\n'
        f"</svg>\n"
    )


def generate_section_pill_svg(label: str, accent_color: str = "#484f58", height: int = 24) -> str:
    upper = label.upper()
    total_w = int(len(upper) * 8.4 + 28)
    aria = html.escape(upper, quote=True)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{height}" '
        f'viewBox="0 0 {total_w} {height}" role="img" aria-label="{aria}">\n'
        f'  <rect x="0" y="0" width="{total_w}" height="{height}" fill="#161b22" />\n'
        f'  <rect x="0" y="0" width="3" height="{height}" fill="{accent_color}" />\n'
        f'  <text x="14" y="16" font-family="{SANS_STACK}" '
        f'font-size="10.5" font-weight="700" letter-spacing="1.2" fill="#e6edf3">'
        f"{html.escape(upper, quote=False)}</text>\n"
        f"</svg>\n"
    )


def _org_icon_svg(org_slug: str, accent_color: str) -> str:
    if org_slug == "deepspeedai":
        return (
            '<g transform="translate(8, 4.5) scale(0.30) translate(-23.5, -26.5)">'
            f"{DEEPSPEED_CONSTELLATION_PATHS}"
            "</g>"
        )
    if org_slug == "nvidia":
        return f'<g transform="translate(8.5, 5.5) scale(0.62)" fill="#76B900">{NVIDIA_EYE_PATH}</g>'
    if org_slug == "tencentcloud":
        return (
            '<g transform="translate(8, 6.5)">'
            '<path d="M5.4 1.6C3.5 1.6 1.9 2.9 1.5 4.7C0.6 5.1 0.1 6.1 0.1 7.3C0.1 9.0 1.4 10.4 3.1 10.4H12.4C13.9 10.4 15.1 9.2 15.1 7.7C15.1 6.3 14.1 5.2 12.8 5.0C12.4 3.3 10.9 2.1 9.1 2.1C8.6 2.1 8.1 2.2 7.7 2.4C7.2 1.9 6.3 1.6 5.4 1.6Z" stroke="#00A4FF" stroke-width="1.5" stroke-linejoin="round" fill="none"/>'
            '<circle cx="11.2" cy="7.4" r="1.4" fill="#00A4FF"/>'
            "</g>"
        )
    return f'<g transform="translate(9, 6.5) scale(0.81)" fill="{accent_color}">{REPO_OCTICON}</g>'


def generate_org_badge_svg(
    org_slug: str,
    org_display: str,
    accent_color: str,
    height: int = 26,
) -> str:
    text_w = int(len(org_display) * 7.2)
    total_w = 32 + text_w + 11
    aria = html.escape(org_display, quote=True)
    icon_svg = _org_icon_svg(org_slug, accent_color)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{height}" '
        f'viewBox="0 0 {total_w} {height}" role="img" aria-label="{aria}">\n'
        f'  <rect x="0" y="0" width="{total_w}" height="{height}" fill="#21262d" />\n'
        f"  {icon_svg}\n"
        f'  <text x="32" y="17" font-family="{SANS_STACK}" '
        f'font-size="11.5" font-weight="600" fill="#e6edf3">{html.escape(org_display, quote=False)}</text>\n'
        f"</svg>\n"
    )


def generate_split_badge_svg(
    left_label: str,
    right_label: str,
    right_color: str,
    left_color: str = "#21262d",
    left_w: int = 0,
    height: int = 26,
    icon_path: str = "",
) -> str:
    icon_offset = 18 if icon_path else 0
    if left_w <= 0:
        left_w = int(len(left_label) * 7.0 + 18 + icon_offset)
    right_w = max(50, int(len(right_label) * 7.6 + 18))
    total_w = left_w + right_w
    aria = html.escape(f"{left_label} {right_label}", quote=True)

    icon_el = ""
    if icon_path:
        icon_y = round((height - 13) / 2.0, 1)
        icon_el = f'<g transform="translate(8, {icon_y}) scale(0.8125)" fill="#e6edf3">{icon_path}</g>'

    label_x = 26 if icon_path else left_w / 2.0
    label_anchor = "start" if icon_path else "middle"
    right_cx = left_w + right_w / 2.0

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{height}" '
        f'viewBox="0 0 {total_w} {height}" role="img" aria-label="{aria}">\n'
        f'  <rect x="0" y="0" width="{left_w}" height="{height}" fill="{left_color}" />\n'
        f'  <rect x="{left_w}" y="0" width="{right_w}" height="{height}" fill="{right_color}" />\n'
        f"  {icon_el}\n"
        f'  <text x="{label_x}" y="17" text-anchor="{label_anchor}" font-family="{SANS_STACK}" '
        f'font-size="11" font-weight="400" fill="#e6edf3">{html.escape(left_label, quote=False)}</text>\n'
        f'  <text x="{right_cx:.1f}" y="17" text-anchor="middle" font-family="{SANS_STACK}" '
        f'font-size="11" font-weight="600" fill="#ffffff">{html.escape(right_label, quote=False)}</text>\n'
        f"</svg>\n"
    )


def generate_pr_merged_badge_svg(number: int, right_color: str = "#8957e5", height: int = 26) -> str:
    return generate_split_badge_svg(
        left_label="merged",
        right_label=f"#{number}",
        right_color=right_color,
        left_color="#21262d",
        left_w=74,
        height=height,
        icon_path=GIT_MERGE_OCTICON,
    )


def write_static_ui_svgs(svg_dir: Path) -> None:
    """Write Hero title, quiet monochrome Section tags, and monochrome Infra Tools badges."""
    (svg_dir / "hero-title-dark.svg").write_text(generate_hero_title_svg(dark=True), encoding="utf-8")
    (svg_dir / "hero-title-light.svg").write_text(generate_hero_title_svg(dark=False), encoding="utf-8")

    # Unified quiet monochrome section tags across all 4 sections
    for fname, label in (
        ("section-overview.svg", "MERGED PRS"),
        ("section-merged.svg", "MERGED UPSTREAM"),
        ("section-tools.svg", "INFRA TOOLS"),
        ("section-stack.svg", "TECH STACK"),
    ):
        (svg_dir / fname).write_text(generate_section_pill_svg(label, "#484f58", height=24), encoding="utf-8")

    # Monochrome Infra Tools badges (no loud blue or neon dots)
    (svg_dir / "tool-stack-cuda.svg").write_text(
        generate_org_badge_svg("cuda-vllm", "CUDA · vLLM", "#8b949e", height=26),
        encoding="utf-8",
    )
    (svg_dir / "tool-stack-python.svg").write_text(
        generate_org_badge_svg("python-trace", "Python · Trace", "#8b949e", height=26),
        encoding="utf-8",
    )
    (svg_dir / "tool-repo-vram.svg").write_text(
        generate_split_badge_svg("repo", "-62% VRAM", "#30363d", left_color="#21262d", left_w=58, height=26, icon_path=REPO_OCTICON),
        encoding="utf-8",
    )
    (svg_dir / "tool-repo-oss.svg").write_text(
        generate_split_badge_svg("repo", "Perfetto", "#30363d", left_color="#21262d", left_w=58, height=26, icon_path=REPO_OCTICON),
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# Data assembly
# ---------------------------------------------------------------------------

def build_data(
    username: str,
    exclude_own: bool,
    exclude_repos: set[str],
    max_repos: int,
    core_only: bool,
    palette: str,
    notes_cfg: dict[str, Any],
    token: str | None,
) -> dict[str, Any]:
    raw_merged = fetch_merged_prs(username, token)
    core_owners = set(notes_cfg["core_owners"])
    notes_map: dict[str, str] = notes_cfg["notes"]

    grouped: dict[str, dict[str, Any]] = {}
    merged_prs: list[dict[str, Any]] = []
    org_badges_to_write: dict[str, tuple[str, str]] = {}

    for item in raw_merged:
        repo_url_api = item.get("repository_url", "")
        if "/repos/" not in repo_url_api:
            continue
        repo_full = repo_url_api.split("/repos/", 1)[1]
        if repo_full.lower() in exclude_repos or "/" not in repo_full:
            continue
        owner, name = repo_full.split("/", 1)
        is_own = owner.lower() == username.lower()
        if exclude_own and is_own:
            continue
        is_core = owner.lower() in core_owners
        if core_only and not is_core:
            continue

        number = int(item.get("number") or 0)
        title = item.get("title") or ""
        pr_url = item.get("html_url") or ""
        merged_date = format_date(item.get("closed_at") or item.get("updated_at"))

        pr_info = {
            "number": number,
            "title": title,
            "url": pr_url,
            "merged_at": merged_date,
        }

        if repo_full not in grouped:
            grouped[repo_full] = {
                "repo": repo_full,
                "owner": owner,
                "org": owner,
                "name": name,
                "repo_url": f"https://github.com/{repo_full}",
                "slug": slugify_repo(repo_full),
                "is_own": is_own,
                "is_core": is_core,
                "count": 0,
                "latest_merged": merged_date,
                "latest_pr_number": number,
                "latest_pr_url": pr_url,
                "prs": [],
                "stars": None,
                "description": "",
                "language": "",
            }

        entry = grouped[repo_full]
        entry["prs"].append(pr_info)
        entry["count"] += 1
        if merged_date > entry["latest_merged"] or (
            merged_date == entry["latest_merged"] and number > (entry["latest_pr_number"] or 0)
        ):
            entry["latest_merged"] = merged_date
            entry["latest_pr_number"] = number
            entry["latest_pr_url"] = pr_url

        org_slug, org_display, org_accent = normalize_org_badge(owner)
        org_badges_to_write[org_slug] = (org_display, org_accent)
        note_key = f"{repo_full}#{number}"
        repo_slug = slugify_repo(repo_full)

        merged_prs.append(
            {
                "repo": repo_full,
                "owner": owner,
                "org_slug": org_slug,
                "org_display": org_display,
                "owner_url": f"https://github.com/{owner}",
                "number": number,
                "title": title,
                "url": pr_url,
                "merged_at": merged_date,
                "note_html": notes_map.get(note_key) or html.escape(title.strip(), quote=False),
                "is_core": is_core,
                "state": "merged",
                "org_badge_file": f"org-{org_slug}.svg",
                "pr_badge_file": f"pr-merged-{repo_slug}-{number}.svg",
                "pr_badge_color": resolve_pr_badge_color(palette, is_core),
            }
        )

    merged_prs.sort(key=lambda p: (p["merged_at"], p["number"]), reverse=True)

    repos = list(grouped.values())
    for entry in repos:
        entry["prs"].sort(key=lambda p: (p["merged_at"], p["number"] or 0), reverse=True)
        meta = fetch_repo_metadata(entry["repo"], token)
        entry["stars"] = meta["stars"]
        entry["description"] = meta["description"]
        entry["language"] = meta["language"]

    repos.sort(
        key=lambda r: (r["count"], r["latest_merged"], r["stars"] or 0, r["repo"].lower()),
        reverse=True,
    )
    if max_repos and max_repos > 0:
        repos = repos[:max_repos]

    total_prs = sum(r["count"] for r in repos)
    max_count = max((r["count"] for r in repos), default=0)

    for entry in repos:
        entry["color"] = resolve_bar_color(palette, entry["count"], max_count, entry["is_core"])
        entry["merged_prs_url"] = (
            f"https://github.com/{entry['repo']}/pulls"
            f"?q=is%3Apr+is%3Amerged+author%3A{urllib.parse.quote(username, safe='')}"
        )
        entry["bar_svg_file"] = f"bar-{entry['slug']}.svg"

    pal = PALETTES[palette]
    badges = {
        "merged": {
            "file": "badge-merged.svg",
            "label": "PRS MERGED",
            "value": str(total_prs),
            "color": pal["stat_merged"],
        },
        "orgs": {
            "file": "badge-orgs.svg",
            "label": "UPSTREAM REPOS",
            "value": str(len(repos)),
            "color": pal["stat_repos"],
        },
    }

    return {
        "username": username,
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "exclude_own": exclude_own,
        "core_only": core_only,
        "palette": palette,
        "total_prs": total_prs,
        "repo_count": len(repos),
        "max_count": max_count,
        "repos": repos,
        "merged_prs": merged_prs,
        "org_badges": {
            slug: {"display": display, "accent": accent, "file": f"org-{slug}.svg"}
            for slug, (display, accent) in sorted(org_badges_to_write.items())
        },
        "badges": badges,
    }


def write_svgs(data: dict[str, Any], svg_dir: Path) -> None:
    svg_dir.mkdir(parents=True, exist_ok=True)
    for pattern in (
        "total.svg",
        "repo-*.svg",
        "bar-*.svg",
        "badge-*.svg",
        "org-*.svg",
        "pr-*.svg",
        "section-*.svg",
        "hero-*.svg",
        "tool-*.svg",
    ):
        for old_file in svg_dir.glob(pattern):
            old_file.unlink()

    write_static_ui_svgs(svg_dir)

    max_count = data["max_count"]
    for repo in data["repos"]:
        svg = generate_bar_svg(
            count=repo["count"],
            max_count=max_count,
            color=repo["color"],
            width=180,
            height=12,
        )
        (svg_dir / repo["bar_svg_file"]).write_text(svg, encoding="utf-8")

    for badge in data["badges"].values():
        badge_svg = generate_badge_svg(
            label=badge["label"],
            value=badge["value"],
            box_color=badge["color"],
            height=24,
        )
        (svg_dir / badge["file"]).write_text(badge_svg, encoding="utf-8")

    for org_slug, info in data["org_badges"].items():
        org_svg = generate_org_badge_svg(
            org_slug=org_slug,
            org_display=info["display"],
            accent_color=info["accent"],
            height=26,
        )
        (svg_dir / info["file"]).write_text(org_svg, encoding="utf-8")

    for pr in data["merged_prs"]:
        pr_svg = generate_pr_merged_badge_svg(
            number=pr["number"],
            right_color=pr["pr_badge_color"],
            height=26,
        )
        (svg_dir / pr["pr_badge_file"]).write_text(pr_svg, encoding="utf-8")


# ---------------------------------------------------------------------------
# Markdown / HTML section renderers
# ---------------------------------------------------------------------------

def render_bars_section(data: dict[str, Any], svg_rel_dir: str = "./assets/prs") -> str:
    svg_rel_dir = svg_rel_dir.rstrip("/")
    lines = [
        "| Repository | Merged PRs | Latest |",
        "| :--- | :--- | :---: |",
    ]

    for repo in data["repos"]:
        stars_str = format_stars(repo["stars"])
        repo_cell = f"[{repo['repo']}]({repo['repo_url']})"
        if stars_str:
            repo_cell += f" <sub>{stars_str}</sub>"

        alt_text = f"{repo['count']} merged PR" if repo["count"] == 1 else f"{repo['count']} merged PRs"
        bar_cell = (
            f'<img src="{svg_rel_dir}/{repo["bar_svg_file"]}" '
            f'alt="{alt_text}" width="180" height="12" valign="middle" />'
            f"&nbsp;&nbsp;[**{repo['count']}**]({repo['merged_prs_url']})"
        )
        latest_cell = f"[{repo['latest_merged']}]({repo['latest_pr_url']})"
        lines.append(f"| {repo_cell} | {bar_cell} | {latest_cell} |")

    badges = data["badges"]
    badge_imgs = "&nbsp;&nbsp;&nbsp;&nbsp;".join(
        f'<img src="{svg_rel_dir}/{b["file"]}" alt="{b["label"]} {b["value"]}" height="24" />'
        for b in (badges["merged"], badges["orgs"])
    )
    lines.extend(
        [
            "",
            '<p align="center">',
            f"  {badge_imgs}",
            "</p>",
            "",
            f"<sub>Last updated: {data['generated_at']} · auto-generated by GitHub Actions</sub>",
        ]
    )
    return "\n".join(lines)


def render_pr_cards_html(prs: list[dict[str, Any]], svg_rel_dir: str = "./assets/prs") -> str:
    svg_rel_dir = svg_rel_dir.rstrip("/")
    rows: list[str] = []
    for pr in prs:
        rows.append(
            "  <tr>\n"
            "    <td>\n"
            f'      <a href="{html.escape(pr["url"], quote=True)}"><strong>{html.escape(pr["repo"], quote=False)}</strong></a><br/>\n'
            f'      {pr["note_html"]}\n'
            "    </td>\n"
            '    <td align="center" width="150">\n'
            f'      <a href="{html.escape(pr["owner_url"], quote=True)}"><img src="{svg_rel_dir}/{pr["org_badge_file"]}" alt="{html.escape(pr["org_display"], quote=True)}" height="26" /></a>\n'
            "    </td>\n"
            '    <td align="right" width="150">\n'
            f'      <a href="{html.escape(pr["url"], quote=True)}"><img src="{svg_rel_dir}/{pr["pr_badge_file"]}" alt="merged #{pr["number"]}" height="26" /></a>\n'
            "    </td>\n"
            "  </tr>"
        )
    return "<table>\n" + "\n".join(rows) + "\n</table>"


def replace_marker_section(content: str, marker_name: str, body: str) -> str:
    start = f"<!-- {marker_name}:START -->"
    end = f"<!-- {marker_name}:END -->"
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), flags=re.DOTALL)
    if not pattern.search(content):
        return content
    return pattern.sub(f"{start}\n{body}\n{end}", content, count=1)


ASSET_URL_RE = re.compile(
    r'(?P<attr>\b(?:src|srcset)=")'
    r'(?:\./|https://cdn\.jsdelivr\.net/gh/[^/"\s]+/[^/"\s]+@[^/"\s]+/)'
    r'(?P<path>assets/(?:prs|logos)/[^"\s]+\.svg")'
)


def rewrite_readme_asset_urls(content: str, cdn_base: str) -> str:
    prefix = cdn_base.rstrip("/") + "/" if cdn_base else "./"
    return ASSET_URL_RE.sub(rf"\g<attr>{prefix}\g<path>", content)


def update_readme(
    readme_path: Path,
    bars_md: str,
    merged_cards_html: str,
    cdn_base: str = "",
) -> None:
    content = readme_path.read_text(encoding="utf-8")
    updated = replace_marker_section(content, "MERGED-PRS", bars_md)
    updated = replace_marker_section(updated, "MERGED-CARDS", merged_cards_html)
    updated = rewrite_readme_asset_urls(updated, cdn_base)
    readme_path.write_text(updated, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Update GitHub Profile README with restrained flat-square merged PR bars & cards."
    )
    parser.add_argument("--username", default="shsaihdsaiudh", help="GitHub username to query.")
    parser.add_argument("--readme", default="README.md", help="Path to README.md.")
    parser.add_argument("--svg-dir", default="assets/prs", help="Directory to write generated PR/UI SVGs.")
    parser.add_argument("--logo-dir", default="assets/logos", help="Directory to write unified logo lockup SVGs.")
    parser.add_argument("--notes", default="pr_notes.json", help="Optional JSON file with curated PR notes.")
    parser.add_argument("--json-out", default="", help="Optional path to export JSON data for preview UI.")
    parser.add_argument(
        "--palette",
        choices=list(PALETTES.keys()),
        default="github",
        help="Color palette: github (green ramp + purple), violet (monochrome purple), focused (core blue/purple + slate).",
    )
    parser.add_argument(
        "--core-only",
        action="store_true",
        default=False,
        help="Only include core AI Infra orgs defined in pr_notes.json.",
    )
    parser.add_argument(
        "--exclude-own",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Exclude repositories owned by the user (default: true).",
    )
    parser.add_argument("--exclude-repos", default="", help="Comma-separated owner/repo list to exclude.")
    parser.add_argument("--max-repos", type=int, default=0, help="Maximum repositories in bar table (0 = all).")
    parser.add_argument(
        "--cdn-base",
        default="",
        help="Optional CDN root prefix (e.g. https://cdn.jsdelivr.net/gh/owner/repo@<sha>) for README asset URLs.",
    )
    parser.add_argument(
        "--rewrite-cdn-only",
        action="store_true",
        default=False,
        help="Only rewrite README asset URLs using --cdn-base without fetching GitHub API or writing SVGs.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    readme_path = Path(args.readme)

    if args.rewrite_cdn_only:
        if not readme_path.exists():
            print(f"Error: {readme_path} does not exist.", file=sys.stderr)
            return 1
        content = readme_path.read_text(encoding="utf-8")
        updated = rewrite_readme_asset_urls(content, args.cdn_base)
        readme_path.write_text(updated, encoding="utf-8")
        target = args.cdn_base.rstrip("/") + "/" if args.cdn_base else "./"
        print(f"Rewrote asset URLs in {readme_path} to {target}")
        return 0

    token = get_github_token()
    notes_cfg = load_notes_config(Path(args.notes))
    cli_exclude_repos = {r.strip().lower() for r in args.exclude_repos.split(",") if r.strip()}
    exclude_repos = set(notes_cfg.get("exclude_repos", [])) | cli_exclude_repos

    data = build_data(
        username=args.username,
        exclude_own=args.exclude_own,
        exclude_repos=exclude_repos,
        max_repos=args.max_repos,
        core_only=args.core_only,
        palette=args.palette,
        notes_cfg=notes_cfg,
        token=token,
    )

    svg_dir = Path(args.svg_dir)
    write_svgs(data, svg_dir)
    write_logo_lockups(Path(args.logo_dir))

    svg_rel_dir = f"./{svg_dir.as_posix().lstrip('./')}"
    bars_md = render_bars_section(data, svg_rel_dir=svg_rel_dir)
    merged_cards_html = render_pr_cards_html(data["merged_prs"], svg_rel_dir=svg_rel_dir)

    if readme_path.exists():
        update_readme(readme_path, bars_md, merged_cards_html, cdn_base=args.cdn_base)

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        export_payload = {
            **data,
            "palettes": PALETTES,
            "markdown": {
                "bars": bars_md,
                "merged_cards": merged_cards_html,
            },
        }
        out_path.write_text(json.dumps(export_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        f"Updated {readme_path}: {data['total_prs']} merged PRs across {data['repo_count']} repos "
        f"(palette={args.palette}, core_only={args.core_only})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
