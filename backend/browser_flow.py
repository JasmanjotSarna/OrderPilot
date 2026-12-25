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

    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page()
    page.set_default_timeout(5000)
    page.route("http://127.0.0.1:8000/**", route_api)
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto("http://127.0.0.1:3000")

    def click(label):
        page.get_by_role("button", name=label, exact=True).first.click()

    click("Product catalogue")
    click("Add product")
    page.locator("[name=name]").fill("Anchor switch")
    page.locator("[name=sku]").fill("A6")
    click("Save product")
    page.get_by_text("A6", exact=True).wait_for()
    click("New order")
    page.locator("textarea").fill("Bhai A6 3 pcs bhej dena")
    click("Extract and review")
    page.get_by_label("Quantity").fill("4")
    click("Approve order")
    page.get_by_text("Export Excel").wait_for()
    assert client.get("/state").json()["orders"][0]["lines"][0]["quantity"] == 4
    browser.close()
    print("Isolated order flow passed")
