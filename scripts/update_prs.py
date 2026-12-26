#!/usr/bin/env python3
"""Fetch a user's merged & open public GitHub PRs and update README.md with count-based bars and badges."""

from __future__ import annotations

import argparse
import datetime as dt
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

START_MARKER = "<!-- MERGED-PRS:START -->"
END_MARKER = "<!-- MERGED-PRS:END -->"
API_BASE = "https://api.github.com"

ORG_COLORS: dict[str, str] = {
    "deepspeedai": "#a78bfa",    # vibrant purple (DeepSpeed)
    "nvidia-nemo": "#3ee06f",    # vibrant green (NVIDIA)
    "nvidia": "#3ee06f",         # vibrant green (NVIDIA)
    "tencentcloud": "#56ccf2",   # sky blue (TencentCloud)
}
FALLBACK_COLORS: list[str] = [
    "#fbbf24",  # amber
    "#f472b6",  # pink
    "#34d399",  # emerald
    "#60a5fa",  # blue
    "#fb923c",  # orange
]
UNIFORM_COLOR = "#3fb950"


def get_github_token() -> str | None:
    """Return GITHUB_TOKEN from env, falling back to `gh auth token`."""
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
    """Perform a GET request against the GitHub REST API with brief retries."""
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
    """Fetch merged public PRs authored by `username` using the Search Issues API."""
    query = urllib.parse.quote(f"is:pr is:merged author:{username} is:public", safe="")
    items: list[dict[str, Any]] = []

    for page in range(1, max_pages + 1):
        url = f"{API_BASE}/search/issues?q={query}&sort=updated&order=desc&per_page=100&page={page}"
        payload = github_get_json(url, token)
        batch = payload.get("items") or []
        items.extend(batch)
        total_count = payload.get("total_count", len(items))
        if len(batch) < 100 or len(items) >= total_count:
            break

    return items


def fetch_open_pr_count(username: str, token: str | None) -> int:
    """Fetch total count of open/in-review public PRs authored by `username`."""
    query = urllib.parse.quote(f"is:pr is:open author:{username} is:public", safe="")
    url = f"{API_BASE}/search/issues?q={query}&per_page=1"
    try:
        payload = github_get_json(url, token)
        return int(payload.get("total_count", 0))
    except (urllib.error.URLError, http.client.HTTPException, TimeoutError, json.JSONDecodeError, ValueError) as exc:
        print(f"Warning: failed to fetch open PR count: {exc}", file=sys.stderr)
        return 0


def fetch_repo_metadata(repo: str, token: str | None) -> dict[str, Any]:
    """Fetch stars, description, and primary language for a repository."""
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


def slugify_repo(repo: str) -> str:
    """Convert owner/repo into a safe SVG filename slug."""
    return re.sub(r"[^a-zA-Z0-9._-]+", "-", repo).strip("-").lower()


def format_stars(stars: int | None) -> str:
    """Format star count compactly (e.g. 43.5k)."""
    if stars is None:
        return ""
    if stars >= 1000:
        value = stars / 1000.0
        return f"★ {value:.1f}k" if value < 100 else f"★ {int(round(value))}k"
    return f"★ {stars}"


def format_date(iso_str: str | None) -> str:
    """Extract YYYY-MM-DD from an ISO timestamp."""
    if not iso_str:
        return "—"
    return iso_str[:10]


def assign_repo_color(owner: str, fallback_idx: int) -> tuple[str, int]:
    """Return brand hex color for known orgs, otherwise cycle through FALLBACK_COLORS."""
    color = ORG_COLORS.get(owner.lower())
    if color:
        return color, fallback_idx
    chosen = FALLBACK_COLORS[fallback_idx % len(FALLBACK_COLORS)]
    return chosen, fallback_idx + 1


def generate_bar_svg(
    count: int,
    max_count: int,
    color: str,
    width: int = 180,
    height: int = 14,
) -> str:
    """Generate a transparent-canvas solid colored horizontal bar scaled by count / max_count."""
    if max_count <= 0 or count <= 0:
        fill_width = 0.0
    else:
        ratio = max(0.0, min(1.0, count / float(max_count)))
        fill_width = max(10.0, round(ratio * width, 2))
        fill_width = min(float(width), fill_width)

    label = f"{count} merged PR" if count == 1 else f"{count} merged PRs"
    rect_el = ""
    if fill_width > 0:
        rect_el = (
            f'  <rect x="0" y="0" width="{fill_width:.2f}" height="{height}" '
            f'rx="2.5" ry="2.5" fill="{color}" />\n'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{label}">\n'
        f"{rect_el}"
        f"</svg>\n"
    )


def generate_badge_svg(label: str, value: str, box_color: str, height: int = 24) -> str:
    """Generate a flat-square transparent-label badge matching the reference screenshot."""
    label_upper = label.upper()
    # Character widths tuned for clean monospace uppercase label & bold value box
    label_w = int(len(label_upper) * 7.6 + 10)
    box_w = max(26, int(len(value) * 8.2 + 16))
    gap = 6
    total_w = label_w + gap + box_w
    text_y = 16

    label_x = label_w - 2
    box_x = label_w + gap
    val_cx = box_x + box_w / 2.0

    aria = f"{label_upper}: {value}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{height}" '
        f'viewBox="0 0 {total_w} {height}" role="img" aria-label="{aria}">\n'
        f'  <text x="{label_x}" y="{text_y}" text-anchor="end" '
        f'font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" '
        f'font-size="11" font-weight="600" letter-spacing="0.8" fill="#8b949e">{label_upper}</text>\n'
        f'  <rect x="{box_x}" y="0" width="{box_w}" height="{height}" rx="2" ry="2" fill="{box_color}" />\n'
        f'  <text x="{val_cx:.1f}" y="{text_y}" text-anchor="middle" '
        f'font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" '
        f'font-size="12" font-weight="700" fill="#ffffff">{value}</text>\n'
        f"</svg>\n"
    )


def build_data(
    username: str,
    exclude_own: bool,
    exclude_repos: set[str],
    max_repos: int,
    token: str | None,
) -> dict[str, Any]:
    """Fetch PRs, group by repo, fetch repo metadata & open count, and assign bar colors."""
    raw_items = fetch_merged_prs(username, token)
    in_review_count = fetch_open_pr_count(username, token)
    grouped: dict[str, dict[str, Any]] = {}

    for item in raw_items:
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

        merged_date = format_date(item.get("closed_at") or item.get("updated_at"))
        pr_info = {
            "number": item.get("number"),
            "title": item.get("title") or "",
            "url": item.get("html_url") or "",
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
                "count": 0,
                "latest_merged": merged_date,
                "latest_pr_number": pr_info["number"],
                "latest_pr_url": pr_info["url"],
                "prs": [],
                "stars": None,
                "description": "",
                "language": "",
            }

        entry = grouped[repo_full]
        entry["prs"].append(pr_info)
        entry["count"] += 1
        if merged_date > entry["latest_merged"] or (
            merged_date == entry["latest_merged"]
            and (pr_info["number"] or 0) > (entry["latest_pr_number"] or 0)
        ):
            entry["latest_merged"] = merged_date
            entry["latest_pr_number"] = pr_info["number"]
            entry["latest_pr_url"] = pr_info["url"]

    repos = list(grouped.values())
    for entry in repos:
        entry["prs"].sort(key=lambda p: (p["merged_at"], p["number"] or 0), reverse=True)
        meta = fetch_repo_metadata(entry["repo"], token)
        entry["stars"] = meta["stars"]
        entry["description"] = meta["description"]
        entry["language"] = meta["language"]

    # Sort by merged PR count desc, then latest merged date desc, then stars desc
    repos.sort(
        key=lambda r: (r["count"], r["latest_merged"], r["stars"] or 0, r["repo"].lower()),
        reverse=True,
    )

    if max_repos and max_repos > 0:
        repos = repos[:max_repos]

    total_prs = sum(r["count"] for r in repos)
    max_count = max((r["count"] for r in repos), default=0)

    fallback_idx = 0
    for entry in repos:
        color, fallback_idx = assign_repo_color(entry["owner"], fallback_idx)
        entry["color"] = color
        entry["merged_prs_url"] = (
            f"https://github.com/{entry['repo']}/pulls"
            f"?q=is%3Apr+is%3Amerged+author%3A{urllib.parse.quote(username, safe='')}"
        )
        entry["bar_svg_file"] = f"bar-{entry['slug']}.svg"

    badges = {
        "merged": {
            "file": "badge-merged.svg",
            "label": "PRS MERGED",
            "value": str(total_prs),
            "color": "#2da44e",
        },
        "orgs": {
            "file": "badge-orgs.svg",
            "label": "UPSTREAM REPOS",
            "value": str(len(repos)),
            "color": "#3b82f6",
        },
        "review": {
            "file": "badge-review.svg",
            "label": "IN REVIEW",
            "value": str(in_review_count),
            "color": "#d99b1e",
        },
    }

    return {
        "username": username,
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "exclude_own": exclude_own,
        "total_prs": total_prs,
        "repo_count": len(repos),
        "in_review_count": in_review_count,
        "max_count": max_count,
        "repos": repos,
        "badges": badges,
    }


def write_svgs(data: dict[str, Any], svg_dir: Path, color_mode: str = "brand") -> None:
    """Clean stale SVGs and write count-based bar SVGs + flat-square stat badges."""
    svg_dir.mkdir(parents=True, exist_ok=True)
    for pattern in ("total.svg", "repo-*.svg", "bar-*.svg", "badge-*.svg"):
        for old_file in svg_dir.glob(pattern):
            old_file.unlink()

    max_count = data["max_count"]
    for repo in data["repos"]:
        fill_color = UNIFORM_COLOR if color_mode == "uniform" else repo["color"]
        svg = generate_bar_svg(
            count=repo["count"],
            max_count=max_count,
            color=fill_color,
            width=180,
            height=14,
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


def render_markdown(data: dict[str, Any], svg_rel_dir: str = "./assets/prs") -> str:
    """Render count-based horizontal bar table and flat-square summary badges."""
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
            f'alt="{alt_text}" width="180" height="14" valign="middle" />'
            f"&nbsp;&nbsp;[**{repo['count']}**]({repo['merged_prs_url']})"
        )
        latest_cell = f"[{repo['latest_merged']}]({repo['latest_pr_url']})"
        lines.append(f"| {repo_cell} | {bar_cell} | {latest_cell} |")

    badges = data["badges"]
    badge_imgs = "&nbsp;&nbsp;&nbsp;".join(
        f'<img src="{svg_rel_dir}/{b["file"]}" alt="{b["label"]} {b["value"]}" height="24" />'
        for b in (badges["merged"], badges["orgs"], badges["review"])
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


def update_readme(readme_path: Path, section_markdown: str) -> None:
    """Replace content between MERGED-PRS markers in README.md."""
    content = readme_path.read_text(encoding="utf-8")
    replacement = f"{START_MARKER}\n{section_markdown}\n{END_MARKER}"

    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        flags=re.DOTALL,
    )
    if not pattern.search(content):
        raise ValueError(
            f"Could not find {START_MARKER} ... {END_MARKER} markers in {readme_path}"
        )

    updated = pattern.sub(replacement, content, count=1)
    readme_path.write_text(updated, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Update GitHub Profile README with count-based merged PR bars and stat badges."
    )
    parser.add_argument("--username", default="shsaihdsaiudh", help="GitHub username to query.")
    parser.add_argument("--readme", default="README.md", help="Path to README.md.")
    parser.add_argument("--svg-dir", default="assets/prs", help="Directory to write generated SVGs.")
    parser.add_argument("--json-out", default="", help="Optional path to export JSON data for preview UI.")
    parser.add_argument(
        "--color-mode",
        choices=["brand", "uniform"],
        default="brand",
        help="Bar color scheme: per-org brand colors or uniform green.",
    )
    parser.add_argument(
        "--exclude-own",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Exclude repositories owned by the user (default: true).",
    )
    parser.add_argument("--exclude-repos", default="", help="Comma-separated owner/repo list to exclude.")
    parser.add_argument("--max-repos", type=int, default=0, help="Maximum repositories to display (0 = all).")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    token = get_github_token()
    exclude_repos = {r.strip().lower() for r in args.exclude_repos.split(",") if r.strip()}

    data = build_data(
        username=args.username,
        exclude_own=args.exclude_own,
        exclude_repos=exclude_repos,
        max_repos=args.max_repos,
        token=token,
    )

    svg_dir = Path(args.svg_dir)
    write_svgs(data, svg_dir, color_mode=args.color_mode)

    svg_rel_dir = f"./{svg_dir.as_posix().lstrip('./')}"
    md_active = render_markdown(data, svg_rel_dir=svg_rel_dir)

    readme_path = Path(args.readme)
    if readme_path.exists():
        update_readme(readme_path, md_active)

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        export_payload = {
            **data,
            "color_mode": args.color_mode,
            "uniform_color": UNIFORM_COLOR,
            "markdown": md_active,
        }
        out_path.write_text(json.dumps(export_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        f"Updated {readme_path} with {data['total_prs']} merged PRs across "
        f"{data['repo_count']} repos ({data['in_review_count']} in review, color_mode={args.color_mode})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
