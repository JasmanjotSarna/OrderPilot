"""Capture after-redesign screenshots across 5 viewports and inspect console/layout."""

import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

os.environ["ORDERPILOT_DEMO"] = "1"
from api import main, seed  # noqa: E402

out_dir = Path("../evidence/after")
out_dir.mkdir(parents=True, exist_ok=True)

server = ThreadingHTTPServer(
    ("127.0.0.1", 3102), partial(SimpleHTTPRequestHandler, directory="../frontend/out")
)
Thread(target=server.serve_forever, daemon=True).start()

VIEWPORTS = [
    ("1920x1080", 1920, 1080),
    ("1440x900", 1440, 900),
    ("1366x768", 1366, 768),
    ("1024x768", 1024, 768),
    ("390x844", 390, 844),
]

console_errors: list[str] = []
overflows: list[str] = []

with TestClient(main.app) as client, sync_playwright() as pw:
    try:
        seed.seed()
    except SystemExit:
        pass

    def route_api(route):
        r = route.request
        res = client.request(
            r.method,
            r.url.split("8000")[1],
            content=r.post_data,
            headers={"content-type": r.headers.get("content-type", "application/json")},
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
    for label, w, h in VIEWPORTS:
        page = browser.new_page(viewport={"width": w, "height": h})
        page.set_default_timeout(15000)
        page.on("console", lambda msg: console_errors.append(f"[{label}] {msg.text}") if msg.type == "error" else None)
        page.route("http://127.0.0.1:8000/**", route_api)
        page.goto("http://127.0.0.1:3102")
        page.wait_for_selector("text=Orders today")
        page.screenshot(path=str(out_dir / f"dashboard_{label}.png"))
        if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
            overflows.append(f"dashboard_{label}")
        if label == "1440x900":
            page.get_by_role("button", name="New order", exact=True).first.click()
            page.wait_for_selector("textarea[name='raw']")
            page.screenshot(path=str(out_dir / "new_order_1440x900.png"))
            page.get_by_role("button", name="Order history", exact=True).first.click()
            page.wait_for_selector("text=OP-")
            page.screenshot(path=str(out_dir / "orders_1440x900.png"))
            page.locator("tr").nth(1).click()
            page.wait_for_selector("text=Original order")
            page.screenshot(path=str(out_dir / "review_1440x900.png"))
            page.get_by_role("button", name="Customers", exact=True).first.click()
            page.wait_for_selector("text=Customers (")
            page.screenshot(path=str(out_dir / "customers_1440x900.png"))
            page.get_by_role("button", name="Analytics & Health", exact=True).first.click()
            page.wait_for_selector("text=Catalogue Health")
            page.screenshot(path=str(out_dir / "analytics_1440x900.png"))
            page.get_by_role("button", name="Onboarding", exact=True).first.click()
            page.wait_for_selector("text=Guided Onboarding Checklist")
            page.screenshot(path=str(out_dir / "onboarding_1440x900.png"))
        page.close()
    browser.close()

print("CONSOLE_ERRORS:", len(console_errors), console_errors)
print("OVERFLOWS:", overflows)
