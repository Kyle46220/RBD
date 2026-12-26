"""Run with python test_sizes.py using Playwright and Chromium."""
import shutil
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright


def check(page, url):
    sizes = ["small", "medium", "big"]
    page.route("**/art", lambda route: route.fulfill(
        json=["/art/test?size=" + size for size in sizes]))
    page.route("**/art/test?*", lambda route: route.fulfill(
        content_type="image/svg+xml",
        body='<svg xmlns="http://www.w3.org/2000/svg" width="80" height="80"/>'))
    page.goto(url)
    page.locator(".tile img").nth(2).wait_for(state="attached")
    widths = page.evaluate("""items.map(item => {
        const img = item.el.querySelector('img');
        if (!img.src.startsWith('data:')) throw Error('Filter skipped');
        return img.offsetWidth;
    })""")
    print(sizes, widths)
    small, medium, big = widths
    assert small < medium * .82 and big > medium * 1.22


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(viewport={"width": 390, "height": 844})
        url = "http://localhost/"
        if len(sys.argv) > 1:
            url = sys.argv[1]
        else:
            page.route(url, lambda route: route.fulfill(path=Path("index.html")))
        check(page, url)
        browser.close()
