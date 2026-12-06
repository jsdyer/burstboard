"""Exercise the published search and a saved result at the project subpath."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SLUG = ROOT.name


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    config = json.loads((ROOT / "dist/config.json").read_text())
    capture = json.loads((ROOT / "dist/data/catalogue.json").read_text())
    source = config["default_source"]
    measured_count = sum(e["source"] == source for e in capture["events"])
    sample = capture["events"][0]["id"]
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as api:
        shutil.copytree(ROOT / "dist", Path(tmp) / SLUG)
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(QuietHandler, directory=tmp)
        )
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = api.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        try:
            for width in (1280, 390, 320):
                page = browser.new_page(viewport={"width": width, "height": 844})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                base = f"http://127.0.0.1:{server.server_port}/{SLUG}/"
                page.goto(base)
                page.screenshot(path=str(screenshots / f"{width}.png"))
                expect(page.locator("#status")).to_contain_text(
                    f"{measured_count:,} distinct bursts"
                )
                chunk = config["page_size"]
                if measured_count > chunk:
                    page.locator("#next").click()
                    expect(page.locator("#status")).to_contain_text(
                        f"{chunk+1}–{min(measured_count,chunk*2)}"
                    )
                page.locator(".trails a").first.click()
                expect(page.locator("#pair-controls")).to_be_visible()
                first = page.inner_text("#pair-detail")
                page.click("#longest")
                share = page.locator("#share").get_attribute("href")
                longest = page.inner_text("#pair-detail")
                assert longest != first
                page.click("#shortest")
                assert page.inner_text("#pair-detail") == first
                page.goto(base + share)
                expect(page.locator("#pair-controls")).to_be_visible()
                assert page.inner_text("#pair-detail") == longest
                page.locator("#position").press("Home")
                expect(page.locator("#earlier")).to_be_disabled()
                page.locator("#position").press("ArrowRight")
                expect(page.locator("#earlier")).to_be_enabled()
                page.locator(".trails a").nth(1).click()
                expect(page.locator("#pair-controls")).to_be_visible()
                assert page.input_value("#from")==page.input_value("#through")!=""
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.locator("#all").click()
                expect(page.locator("#pair-controls")).to_be_hidden()
                expect(page.locator("#status")).to_contain_text("distinct bursts")
                page.fill("#q", sample)
                page.get_by_role("button", name="Search catalogue").click()
                expect(page.locator("#matches tr")).to_have_count(1)
                expect(page.locator("#matches td:first-child a")).to_have_attribute(
                    "href", "https://chime-frb.ca/catalogs/catalog2/" + sample
                )
                page.goto(base + "results/" + source.lower() + "/")
                expect(page.get_by_role("heading", level=1)).to_contain_text(source)
                expect(page.locator("main")).to_contain_text(
                    "Intervals between detections"
                )
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth"
                )
                page.get_by_role("link", name="Component spectra", exact=True).click()
                page.get_by_role("link", name="FRB20181222A").click()
                expect(page.locator("main")).to_contain_text("includes 600 MHz (#3)")
                # A slow catalogue download must not overwrite a visitor's first search.
                page.add_init_script("""const original = window.fetch;
                    window.fetch = async (...args) => {
                        if (location.search.includes("mhz=600") && String(args[0]).endsWith("spectra.json"))
                            await new Promise(resolve => window.resumeData = resolve);
                        return original(...args);
                    };""")
                page.get_by_role("link", name="Change the frequency for FRB20181222A").click()
                page.wait_for_function("typeof window.resumeData === 'function'")
                expect(page.locator("#band-freq")).to_be_disabled()
                page.evaluate("window.resumeData()")
                expect(page.locator("#band-freq")).to_be_enabled()
                expect(page.locator("#band-matches details[open]")).to_have_count(1)
                expect(page.locator(".fit-match th")).to_have_text("#3")
                expect(page.locator("#band-matches .band-row")).to_have_count(5)
                page.locator("#band-freq").fill("750")
                page.get_by_role("button", name="Find spectra").click()
                expect(page.locator(".fit-match th")).to_have_text(["#0", "#1", "#2"])
                page.locator("#band-share").click()
                expect(page.locator("#band-freq")).to_have_value("750")
                expect(page.locator(".fit-match")).to_have_count(3)
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.get_by_role("button", name="Clear search").click()
                expect(page.locator("#band-status")).to_contain_text(f"{len(capture['events']):,}")
                assert not errors, errors
                page.close()
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
