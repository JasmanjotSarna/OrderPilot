from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1366, "height": 900})
    page.set_default_timeout(7000)
    page.on("pageerror", lambda error: print(error))
    page.goto("http://127.0.0.1:3000")
    page.get_by_text("Recent orders").wait_for()
    page.get_by_text("Demo data", exact=False).wait_for()
    page.screenshot(path="dashboard.png")
    page.get_by_text("View all").click()
    page.locator("tr").filter(has_text="Approved").first.click()
    with page.expect_download() as d:
        page.get_by_text("Export Excel").click()
    print(d.value.suggested_filename, d.value.path().stat().st_size)
    page.get_by_text("Product catalogue").first.click()
    page.locator("tbody tr").nth(24).wait_for()
    assert page.locator("tbody tr").count() == 25
    first = page.locator("tbody tr td").first.inner_text()
    with page.expect_response(
        lambda response: "/products?" in response.url and "offset=25" in response.url
    ) as second:
        page.get_by_role("button", name="Next", exact=True).click()
    sku = second.value.json()["items"][0]["sku"]
    assert sku != first
    page.get_by_text(sku, exact=True).first.wait_for()
    page.set_viewport_size({"width": 390, "height": 844})
    page.reload()
    page.get_by_text("Recent orders").wait_for()
    assert page.evaluate("document.body.scrollWidth") == 390
    browser.close()
