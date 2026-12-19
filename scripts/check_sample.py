"""Browser acceptance checks for the standalone build in CI."""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


def check(page, url):
    page.goto(url)
    page.get_by_text("Possible cause", exact=True).wait_for()
    page.evaluate("document.fonts.ready")
    page.screenshot(path="screenshots/investigation.png", full_page=True)
    page.get_by_text("E2", exact=True).click()
    assert page.locator("#step-2").get_attribute("open") is not None
    page.get_by_text("Review", exact=True).click()
    page.get_by_text("supported", exact=True).click()
    page.get_by_label("Review notes").fill("The database check supports this report.")
    page.get_by_text("Save review").click()
    page.get_by_text("Review saved").wait_for()
    page.reload()
    page.get_by_text("Possible cause", exact=True).wait_for()
    with page.expect_download() as download:
        page.get_by_label("Download investigation JSON").click()
    record = json.loads(download.value.path().read_text())
    assert record["review"]["verdict"] == "supported"
    assert record["report"]["evidence_ids"] == [s["evidence_id"] for s in record["steps"]]
    page.get_by_text("Evaluation", exact=True).click()
    page.get_by_text("1 / 5", exact=True).wait_for()
    page.get_by_text("1 / 1", exact=True).wait_for()
    page.screenshot(path="screenshots/evaluation.png", full_page=True)
    page.get_by_text("Investigations", exact=True).click()
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth") <= 390


if __name__ == "__main__":
    Path("screenshots").mkdir(exist_ok=True)
    handler = partial(SimpleHTTPRequestHandler, directory="web/dist")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = pw.chromium.launch()
            check(browser.new_page(viewport={"width": 1440, "height": 940}),
                  f"http://127.0.0.1:{server.server_port}")
            browser.close()
        finally:
            server.shutdown()
