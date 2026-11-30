"""Verify internal page links and #anchor fragments in the built docs site and root docs.

Run after `python scripts/docs.py build --clean --strict`:
    python scripts/check_links.py
"""

from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
CONFIG = ROOT / "zensical.toml"
ROOT_DOCS = ["README.md", "ROADMAP.md", "STYLE-GUIDE.md"]
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+[\"'][^\"']*[\"'])?\)")
SITE_URL_RE = re.compile(r'^site_url\s*=\s*"([^"]+)"', re.MULTILINE)


class HtmlLinkCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if elem_id := attr_map.get("id"):
            self.ids.add(elem_id)
        if tag == "a" and (href := attr_map.get("href")):
            self.hrefs.append(href)


def site_base_path() -> str:
    match = SITE_URL_RE.search(CONFIG.read_text(encoding="utf-8"))
    if not match:
        return "/"
    path = urlparse(match.group(1)).path
    return path if path.endswith("/") else path + "/"


def check_built_site() -> tuple[int, list[str]]:
    if not SITE.is_dir():
        return 0, [f"Built site directory not found: {SITE}. Run `python scripts/docs.py build` first."]

    base_path = site_base_path()
    page_ids: dict[Path, set[str]] = {}
    page_hrefs: dict[Path, list[str]] = {}

    for html_file in sorted(SITE.rglob("*.html")):
        collector = HtmlLinkCollector()
        collector.feed(html_file.read_text(encoding="utf-8"))
        resolved = html_file.resolve()
        page_ids[resolved] = collector.ids
        page_hrefs[resolved] = collector.hrefs

    errors: list[str] = []
    checked = 0
    site_root = SITE.resolve()

    for page, hrefs in page_hrefs.items():
        rel_page = page.relative_to(site_root).as_posix()
        for href in hrefs:
            if not href or href.startswith(("http://", "https://", "mailto:", "tel:", "javascript:")):
                continue
            checked += 1
            path_part, sep, frag = href.partition("#")
            frag = unquote(frag)
            if not path_part:
                target = page
            elif path_part.startswith(base_path):
                sub = unquote(path_part[len(base_path):]).lstrip("/")
                target = (site_root / sub).resolve()
            elif path_part.startswith("/"):
                target = (site_root / unquote(path_part.lstrip("/"))).resolve()
            else:
                target = (page.parent / unquote(path_part)).resolve()

            if target.is_dir():
                target = target / "index.html"

            if not target.exists():
                errors.append(f"site/{rel_page}: broken link target `{href}`")
                continue

            if sep and frag and target in page_ids and frag not in page_ids[target]:
                errors.append(f"site/{rel_page}: broken anchor `{href}`")

    return checked, errors


def check_root_markdown(site_root: Path, page_ids: dict[Path, set[str]]) -> tuple[int, list[str]]:
    errors: list[str] = []
    checked = 0
    research_root = (ROOT / "research").resolve()

    for name in ROOT_DOCS:
        md = ROOT / name
        if not md.exists():
            continue
        in_fence = False
        for lineno, line in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip(" >").startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for match in LINK_RE.finditer(line):
                href = match.group(1)
                if href.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                checked += 1
                path_part, sep, frag = href.partition("#")
                target = (md.parent / unquote(path_part)).resolve()
                if not target.exists():
                    errors.append(f"{name}:{lineno}: broken link target `{href}`")
                    continue
                if sep and frag and target.is_relative_to(research_root) and target.suffix == ".md":
                    rel = target.relative_to(research_root)
                    if rel.name == "README.md":
                        html_target = site_root / rel.parent / "index.html"
                    else:
                        html_target = site_root / rel.with_suffix("") / "index.html"
                    ids = page_ids.get(html_target.resolve())
                    if ids is not None and unquote(frag) not in ids:
                        errors.append(f"{name}:{lineno}: broken anchor `{href}`")

    return checked, errors


def main() -> None:
    site_checked, site_errors = check_built_site()

    page_ids: dict[Path, set[str]] = {}
    if SITE.is_dir():
        for html_file in sorted(SITE.rglob("*.html")):
            collector = HtmlLinkCollector()
            collector.feed(html_file.read_text(encoding="utf-8"))
            page_ids[html_file.resolve()] = collector.ids

    root_checked, root_errors = check_root_markdown(SITE.resolve(), page_ids)
    errors = site_errors + root_errors
    for err in errors:
        print(f"FAIL {err}")
    print(f"Checked {site_checked} built-site links and {root_checked} root-doc links: {len(errors)} failed")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
