"""Publish the static search, source-derived profiles and sitemap."""

from html import escape
import json
from pathlib import Path
import shutil
import tempfile
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from profiles import directory, homepage, make_pages, schema
from search_metadata import add_search_metadata
from spectrum_pages import spectrum_pages

ROOT = Path(__file__).resolve().parents[1]
esc = lambda s: escape(str(s), quote=True)


def build(root=ROOT):
    tool = json.loads((root / "tool.json").read_text())
    config = json.loads((root / "web/config.json").read_text())
    snapshot = json.loads((root / "web/data/catalogue.json").read_text())
    base = "https://coolcode.ca" + tool["url"]
    web = root / "web"
    layout = (web / "index.html").read_text()
    spectrum_file = web / "data/spectra.json"
    spectra = json.loads(spectrum_file.read_text()) if spectrum_file.exists() else None
    spectrum_home, examples = spectrum_pages(spectra, snapshot, config)
    pages = list(make_pages(snapshot, config))
    if len({p["slug"] for p in pages}) != len(pages) or not pages:
        raise ValueError("Profile identifiers must be unique")
    related = " · ".join(
        f'<a href="{esc(url)}">{esc(label)}</a>' for label, url in config["related"]
    )
    sources = " · ".join(
        f'<a href="{esc(url)}">{esc(label)}</a>' for label, url in config["sources"]
    )
    if any(
        urlsplit(url).scheme != "https"
        for _, url in config["related"] + config["sources"]
    ):
        raise ValueError("Expected HTTPS source links")
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "site"
        shutil.copytree(web, stage)
        urls = []

        def render(route, title, description, content, prefix):
            urls.append(base + route)
            path = stage / route
            path.mkdir(parents=True, exist_ok=True)
            page = layout
            stamp = dict(
                TITLE=esc(title),
                NAME=esc(tool["title"]),
                DESCRIPTION=esc(description),
                CONTENT=content,
                PREFIX=prefix,
                RELATED=related,
                SOURCES=sources,
                ISSUE=esc(tool["id"]),
                REPO=esc(tool["source"]),
                SCRIPT=(
                    '<script type="module" src="./app.mjs?v=3"></script>'
                    if not route
                    else '<script type="module" src="../spectra.mjs?v=2"></script>' if route == "spectra/" and spectra else ""
                ),
            )
            for key, val in stamp.items():
                page = page.replace("{{" + key + "}}", val)
            if "{{" in page:
                raise ValueError("Unexpanded template field")
            meta = dict(tool, url=tool["url"] + route, description=description)
            page = add_search_metadata(
                page,
                meta,
                category="EducationalApplication",
                datasets=schema(snapshot, base) if not route else (),
            )
            (path / "index.html").write_text(page)

        render(
            "",
            config["search_title"],
            tool["description"],
            homepage(snapshot, config, pages),
            "./",
        )
        render(
            "results/",
            tool["result_directory"]["title"],
            config["directory_description"],
            directory(pages),
            "../",
        )
        render("spectra/", "Fast radio burst spectra by frequency",
               "Search fitted frequency bands for CHIME fast radio bursts. Choose a frequency in MHz to see which components contain it and where each spectrum peaks.",
               spectrum_home, "../")
        for p in examples:
            render("spectra/" + p["slug"] + "/", p["title"], p["description"], p["html"], "../../")
        for p in pages:
            render(
                "results/" + p["slug"] + "/",
                p["title"],
                p["description"],
                p["html"],
                "../../",
            )
        urlset = ET.Element(
            "urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        )
        for url in urls:
            ET.SubElement(ET.SubElement(urlset, "url"), "loc").text = url
        ET.ElementTree(urlset).write(
            stage / "sitemap.xml", encoding="utf-8", xml_declaration=True
        )
        (stage / ".nojekyll").touch()
        output = root / "dist"
        if output.is_symlink():
            raise ValueError("Refusing to write a symlinked dist")
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(stage, output)
    return len(urls)


if __name__ == "__main__":
    print(f"Published {build()} canonical pages.")
