"""Run against the built frontend with an isolated, in-memory API."""

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from api import main

main.engine = create_engine(
    "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
with TestClient(main.app) as client, sync_playwright() as pw:

    def route_api(route):
        r = route.request
        res = client.request(
            r.method,
            r.url.split("8000")[1],
            content=r.post_data_buffer,
            headers={"content-type": r.headers.get("content-type", "application/json")},
        )
        if not res.is_success:
            print(r.url, res.status_code, res.text[:250])
        route.fulfill(
            status=res.status_code,
            body=res.content,
            headers={
                "Access-Control-Allow-Origin": "*",
                "Content-Type": res.headers.get("content-type", "application/json"),
            },
        )

    browser = pw.chromium.launch(channel="msedge", headless=True)
    import re
    from pathlib import Path
    from urllib.parse import urlsplit

    out = Path("../evidence/p11").resolve()
    out.mkdir(exist_ok=True, parents=True)
    static = Path("../frontend/out").resolve()

    def serve(route):
        path = urlsplit(route.request.url).path.strip("/") or "index"
        asset = (static / path).resolve()
        if not asset.is_relative_to(static):
            return route.abort()
        if not asset.is_file():
            asset = asset.with_suffix(".html")
        if not asset.is_file():
            return route.fulfill(status=404)
        route.fulfill(path=asset)

    ctx = browser.new_context(
        viewport={"width": 1440, "height": 940}, record_video_dir=out
    )
    page = ctx.new_page()
    page.route("**/*", lambda r: r.abort())
    page.route("http://127.0.0.1:3000/**", serve)
    page.route("http://127.0.0.1:8000/**", route_api)
    page.on("dialog", lambda d: d.accept())
    page.on("pageerror", lambda e: print("JS", e))
    page.set_default_timeout(9000)

    def click(name):
        print(name, flush=True)
        page.get_by_role("button", name=name, exact=True).first.click()

    def snap(name):
        page.screenshot(path=out / (name + ".png"))

    try:
        page.goto("http://127.0.0.1:3000/")
        page.wait_for_timeout(1500)
        snap("desktop")
        click("50 box")
        page.get_by_text("Quantity confirmed", exact=True).wait_for()
        page.set_viewport_size({"width": 390, "height": 844})
        snap("mobile")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size({"width": 1440, "height": 940})
        page.goto("http://127.0.0.1:3000/signup")
        page.locator("[name=name]").fill("Demo Dealer")
        page.locator("[name=email]").fill("demo@example.invalid")
        for field in page.locator("input[type=password]").all():
            field.fill("ExampleOnly123!")
        page.locator("[type=checkbox]").check()
        click("Continue to onboarding")
        page.wait_for_url("**/onboarding")
        page.locator("input").first.fill("Jaipur Electricals DEMO")
        click("Continue")
        page.get_by_text("Import Excel / CSV next").click()
        click("Continue")
        click("Continue")
        with page.expect_response("**/business-profile") as saved:
            click("Save & Open Workspace")
        assert saved.value.ok
        page.wait_for_url("**/app")
        click("Products")
        click("Import catalogue")
        page.get_by_label("Catalogue file").set_input_files(
            {
                "name": "sample.csv",
                "mimeType": "text/csv",
                "buffer": b"SKU,Product Name,Brand,Unit,Price\nA6,Anchor switch,Anchor,pcs,45\n",
            }
        )
        click("Confirm import")
        page.get_by_text("Import recorded", exact=False).first.wait_for()
        snap("catalogue")
        click("New order")
        page.locator("[name=customer]").fill("Gupta Electricals DEMO")
        page.locator("[name=raw]").fill("A6 3 pcs")
        click("Read order")
        page.get_by_label("Quantity", exact=True).first.fill("4")
        snap("review")
        click("Approve order")
        page.get_by_text("Export Excel").first.wait_for()
        with page.expect_download() as sheet:
            click("Export Excel")
        sheet.value.save_as(out / "approved.xlsx")
        click("Quotations")
        page.get_by_placeholder("Customer name (optional)").fill(
            "Gupta Electricals DEMO"
        )
        page.get_by_placeholder(re.compile("e.g. Havells")).fill("A6 4 pcs")
        click("Create quotation draft")
        page.get_by_text("Save Draft").first.wait_for()
        snap("quote")
        click("Booklets")
        with page.expect_download() as dl:
            click("Download PDF")
        dl.value.save_as(out / "studio.pdf")
        snap("studio")
        click("Ask Pilot")
        page.get_by_placeholder(re.compile("Ask Pilot")).fill(
            "Anchor ki price list bana do"
        )
        page.get_by_placeholder(re.compile("Ask Pilot")).press("Enter")
        page.get_by_text("Open Booklets (Anchor)", exact=True).wait_for()
        snap("pilot")
        click("Open Booklets (Anchor)")
        click("Close Pilot")
        page.locator('input[type="checkbox"]:checked').first.wait_for()
        click("Products")
        page.get_by_text("A6", exact=True).first.wait_for()
        click("Ask Pilot")
        ask = page.get_by_placeholder(re.compile("Ask Pilot"))
        ask.fill("Help me import my catalogue")
        ask.press("Enter")
        click("Start walkthrough")
        click("Close Pilot")
        if page.get_by_role("button", name="Import catalogue", exact=True).count():
            click("Import catalogue")
        click("Next step")
        page.get_by_text("A6", exact=True).first.wait_for()
        snap("walkthrough-catalogue")
        print("Workflow complete")
    except Exception as error:
        print(error, flush=True)
        print(page.url, ascii(page.locator("body").inner_text()[-950:]))
        raise
    finally:
        video = page.video
        ctx.close()
        Path(video.path()).replace(out / "walkthrough.webm")

        browser.close()
