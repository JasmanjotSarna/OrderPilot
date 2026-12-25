"""Run against the built frontend with an isolated, in-memory API."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from playwright.sync_api import sync_playwright
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from api import main

main.engine = create_engine(
    "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
evidence = Path("../evidence")
evidence.mkdir(exist_ok=True)
server = ThreadingHTTPServer(
    ("127.0.0.1", 3000), partial(SimpleHTTPRequestHandler, directory="../frontend/out")
)
Thread(target=server.serve_forever, daemon=True).start()
with TestClient(main.app) as client, sync_playwright() as pw:

    def route_api(route):
        r = route.request
        res = client.request(
            r.method,
            r.url.split("8000")[1],
            content=r.post_data,
            headers={"content-type": "application/json"},
        )
        route.fulfill(
            status=res.status_code,
            body=res.content,
            headers={
                "Access-Control-Allow-Origin": "*",
                "Content-Type": res.headers.get("content-type", "application/json"),
            },
        )

    with Session(main.engine) as db:
        other = main.provision(db, "Second fictional business").id
        db.add(main.Membership(business_id=other, subject="second", role="owner"))
        db.commit()
    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page()
    page.set_default_timeout(20000)
    page.route("http://127.0.0.1:8000/**", route_api)
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto("http://127.0.0.1:3000")

    def click(label):
        page.get_by_role("button", name=label, exact=True).first.click()

    def shot(name):
        page.screenshot(path=str(evidence / (name + ".png")))
        assert page.evaluate("document.body.scrollWidth<=innerWidth")

    click("Product catalogue")
    click("Import catalogue")
    with page.expect_download() as template:
        click("Download template")
    assert load_workbook(template.value.path().open("rb")).worksheets[0]["A1"].value == "SKU"
    page.get_by_label("Catalogue file").set_input_files("../load/private/sample.xlsx")
    page.get_by_label("Decision row 2", exact=True).select_option("add")
    page.get_by_label("Decision row 3", exact=True).select_option("skip")
    click("Validate preview")
    page.get_by_text("Add 500", exact=False).first.wait_for()
    shot("import")
    click("Confirm import")
    page.get_by_text("Import recorded", exact=False).wait_for()
    assert len(client.get("/products?offset=475").json()["items"]) == 25
    click("Close import")
    page.get_by_placeholder("Search name, SKU or alias").fill("EL-499")
    page.get_by_text("EL-499", exact=True).wait_for()
    click("New order")
    page.locator("textarea").fill(
        "Bhai EL-000 3 pcs aur counter favourite 2 pcs bhej do"
    )
    click("Extract and review")
    qty = page.get_by_label("Quantity", exact=True)
    assert qty.first.input_value() == "3" and qty.nth(1).input_value() == "2"
    qty.first.fill("4")
    page.get_by_placeholder("Name, SKU or alias").fill("EL-001")
    select = page.locator("select").filter(has_text="Select a product").nth(1)
    select.select_option(label="Switch 6A model Z1 · EL-001")
    page.get_by_role("button", name="Approve alias").last.click()
    page.get_by_text("Approved Alias", exact=False).first.wait_for()
    page.evaluate("window.scrollTo(0,0)")
    shot("review")
    page.set_viewport_size({"width": 390, "height": 844})
    shot("mobile")
    page.set_viewport_size({"width": 1280, "height": 800})
    click("Approve order")
    page.get_by_text("Export Excel").wait_for()
    with page.expect_download() as export:
        click("Export Excel")
    assert load_workbook(export.value.path().open("rb")).worksheets
    click("New order")
    page.locator("textarea").fill("counter favourite 3 pcs")
    click("Extract and review")
    page.get_by_text("Approved Alias", exact=False).first.wait_for()
    page.reload()
    click("Order history")
    page.locator("tbody tr").filter(has_text="Approved").first.click()
    page.get_by_text("Export Excel").wait_for()
    assert client.get("/orders/1").json()["lines"][0]["quantity"] == 4
    assert client.get("/orders/2").json()["lines"][0]["product_id"] == 2
    browser.close()
    main.app.dependency_overrides[main.identity] = lambda: ("second", other)
    assert client.get("/orders/1").status_code == 404
    assert not client.get("/products").json()["items"]
    assert not client.get("/imports").json()
    server.shutdown()
    print("Browser flow passed")
