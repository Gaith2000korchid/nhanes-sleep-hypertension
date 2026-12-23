"""Exercise the actual local dashboard in Chromium and capture aggregate-only screenshots."""

import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

PAGES = {
    "Overview": "Study overview",
    "Descriptive statistics": "Descriptive statistics",
    "Regression": "Survey-weighted regression",
    "Continuous sleep": "Continuous sleep · natural spline",
    "Sensitivity analyses": "Sensitivity analyses",
    "Adjusted prevalence": "Adjusted marginal prevalence",
    "Provenance and methods": "Provenance and methods",
}


def main():
    out = Path("results/browser")
    out.mkdir(parents=True, exist_ok=True)
    blocked = []
    errors = []
    checked = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1000},
                                device_scale_factor=1)

        def restrict(route):
            if urlsplit(route.request.url).hostname == "127.0.0.1":
                route.continue_()
            else:
                blocked.append(1)
                route.abort()

        page.route("**/*", restrict)
        page.on("pageerror", lambda _: errors.append(1))
        page.goto("http://127.0.0.1:8501/", wait_until="domcontentloaded")
        page.get_by_role("heading", name="Sleep duration & hypertension").wait_for(
            timeout=60000
        )
        for index, (label, heading) in enumerate(PAGES.items()):
            if index:
                page.get_by_test_id("stSidebar").get_by_text(label, exact=True).click()
            page.get_by_role("heading", name=heading, exact=True).wait_for(timeout=30000)
            if index == 0:
                page.get_by_text("4,315", exact=True).first.wait_for(timeout=30000)
                page.get_by_text("48.94%", exact=True).first.wait_for(timeout=30000)
            page.wait_for_timeout(700)
            assert page.get_by_test_id("stException").count() == 0
            assert page.locator("input[type=file]").count() == 0
            page.screenshot(path=str(out / f"view-{index + 1}.png"), full_page=True)
            checked.append(label)
        version = browser.version
        browser.close()
    assert not errors, "Browser JavaScript errors observed"
    data = {"status": "pass", "browser": "Chromium " + version, "views": checked,
            "screenshots": len(checked), "file_upload_controls": 0,
            "page_errors": len(errors), "external_requests_blocked": len(blocked),
            "scope": "automated desktop browser checks; no manual visual review"}
    (out / "browser.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    print("BROWSER_PASS", len(checked))


if __name__ == "__main__":
    main()
