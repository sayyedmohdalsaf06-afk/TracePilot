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
    page.get_by_text("Evaluate an improvement", exact=True).wait_for()
    page.get_by_label("The local workshop endpoint is unreachable.").check()
    page.get_by_role("button", name="Create proposal").click()
    page.get_by_text("Proposal saved as a draft.").wait_for()
    page.get_by_role("button", name="Compare development cases").click()
    page.get_by_text("Comparison saved. Inspect and review the suggestions below.").wait_for()
    page.get_by_label("Human review").first.select_option("supported")
    page.get_by_label("Review note", exact=True).first.fill("The suggested check applies locally.")
    page.get_by_role("button", name="Save assessment").first.click()
    page.get_by_text("Saved · supported").wait_for()
    with page.expect_download() as comparison_download:
        page.get_by_role("button", name="Download comparison JSON").click()
    comparison = json.loads(comparison_download.value.path().read_text())
    assert comparison["model"] == "Scripted example"
    assert comparison["results"][0]["baseline"]["review"]["verdict"] == "supported"
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Use this guidance").click()
    page.get_by_text("Guidance activated.").wait_for()
    page.reload()
    page.get_by_text("Evaluation", exact=True).click()
    page.get_by_text("Evaluate an improvement", exact=True).wait_for()
    page.get_by_text("Saved · supported").wait_for()
    page.get_by_role("button", name="Restore original").click()
    page.get_by_text("Original guidance restored.").wait_for()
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
