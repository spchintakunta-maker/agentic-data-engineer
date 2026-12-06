"""Check repository Markdown and HTML links, and optionally the built site."""
import argparse
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit

import markdown

ROOT = Path(__file__).resolve().parents[1]


class Document(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.anchors = set()
        self.links = []
        self.feed(content)

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if "id" in attrs:
            self.anchors.add(attrs["id"])
        for name in ("href", "src"):
            if attrs.get(name):
                self.links.append((tag, attrs[name]))


def github_slug(heading, separator):
    return re.sub(r"[^\w -]", "", heading.lower()).replace(" ", separator)


@lru_cache
def read_document(path):
    content = path.read_text(encoding="utf-8")
    if path.suffix == ".md":
        content = markdown.markdown(
            content, extensions=["fenced_code", "tables", "toc"],
            extension_configs={"toc": {"slugify": github_slug}},
        )
    return Document(content)


def check_links(files, root, github):
    errors = []
    for source in files:
        for tag, link in read_document(source).links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            if url.path.startswith("/"):
                target = root / unquote(url.path.lstrip("/"))
            elif url.path:
                target = source.parent / unquote(url.path)
            else:
                target = source
            target = target.resolve()
            reason = None
            if not target.is_relative_to(root):
                reason = "target escapes root"
            elif not target.exists():
                reason = "missing target"
            elif github and source.suffix == ".md" and tag == "a" and target.suffix == ".html":
                reason = "GitHub displays HTML source; link to a Markdown entry point"
            elif url.fragment:
                page = target / "index.html" if target.is_dir() else target
                if page.is_file() and page.suffix in {".md", ".html"}:
                    if unquote(url.fragment) not in read_document(page).anchors:
                        reason = "missing anchor"
            if reason:
                errors.append(f"{source.relative_to(root)}: {link} ({reason})")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-dir", type=Path)
    args = parser.parse_args()
    entries = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT
    ).decode().split("\0")
    sources = [
        ROOT / entry for entry in sorted(set(entries))
        if Path(entry).suffix in {".md", ".html"}
        and not entry.startswith("web/")  # The app router owns its URLs and hash routes.
        and (ROOT / entry).is_file()
    ]
    errors = check_links(sources, ROOT, github=True)
    if args.site_dir:
        site = args.site_dir.resolve()
        pages = list(site.rglob("*.html"))
        if not (site / "workshop/index.html").is_file():
            errors.append("Built site is missing the rendered workshop.")
        errors.extend(check_links(pages, site, github=False))
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Checked {len(sources)} repository documents and their local links.")


if __name__ == "__main__":
    main()
