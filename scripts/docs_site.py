"""Render repository documentation and the original workshop through MkDocs."""
from pathlib import Path
import re
import tomllib
from urllib.parse import quote

from mkdocs.structure.files import File

ROOT = Path(__file__).resolve().parents[1]
WORKSHOP = ROOT / "demos/orders-replay/tutorial"
TUTORIAL = WORKSHOP.parent / "TUTORIAL.md"
LINK = re.compile(r"(\]\()(\.\./[^)\s]+)(\))")
WORKSHOP_ASSETS = (".html", ".css", ".js", ".webm")


def on_files(files, config):
    for path in sorted(WORKSHOP.iterdir()):
        if path.suffix not in WORKSHOP_ASSETS:
            continue
        asset = File(f"workshop/{path.name}", None, config.site_dir, False)
        asset.abs_src_path = str(path)
        files.append(asset)
    overview = TUTORIAL.read_text().split("[Back to demos]", 1)[0]
    overview = re.sub(
        r"<!-- workshop-opening:start -->.*?<!-- workshop-opening:end -->",
        "[Read the full project walkthrough](workshop/read-first.html){ .md-button .md-button--primary }"
        "\n\n[Watch the dashboard walkthrough](workshop/index.html#preview) · "
        "[Browse all four workshop chapters](workshop/index.html#tutorials)",
        overview,
        flags=re.DOTALL,
    )
    overview += "\n[Try a four-table retail modeling exercise](JAFFLE_SHOP.md)\n"
    page = File.generated(config, "orders-workshop.md", content=overview)
    files.append(page)
    return files


def on_page_markdown(markdown, page, config, files):
    """Point links outside the published docs at their GitHub source."""
    if page.file.src_uri == "orders-workshop.md":
        page.edit_url = f"{config.repo_url}/edit/main/{TUTORIAL.relative_to(ROOT)}"
        return markdown

    def resolve_link(match):
        path, separator, anchor = match[2].partition("#")
        target = (Path(page.file.abs_src_path).parent / path).resolve()
        relative = target.relative_to(ROOT)
        if target == TUTORIAL:
            return f"{match[1]}orders-workshop.md{match[3]}"
        route = "tree" if target.is_dir() else "blob"
        return f"{match[1]}{config.repo_url}/{route}/main/{quote(str(relative))}{separator}{anchor}{match[3]}"

    if page.file.src_uri == "README.md":
        version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
        markdown = markdown.replace("# ADE documentation", f"# ADE documentation\n\nDevelopment documentation for ADE {version}.\n\n[Give feedback]({config.repo_url}/issues/new/choose)", 1)
    return LINK.sub(resolve_link, markdown)
