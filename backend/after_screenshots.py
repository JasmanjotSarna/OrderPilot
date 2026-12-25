"""Capture after-redesign screenshots across 5 viewports and inspect console/layout."""

import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

os.environ["ORDERPILOT_DEMO"] = "1"
from api import main, seed  # noqa: E402

out_dir = Path("../evidence/after")
out_dir.mkdir(parents=True, exist_ok=True)
OUT_ROOT = Path("../frontend/out").resolve()


class StaticExportHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(OUT_ROOT), **kwargs)

    def translate_path(self, path: str) -> str:
        clean = path.split("?", 1)[0].split("#", 1)[0]
        target = OUT_ROOT / clean.lstrip("/")
        if clean != "/" and (not target.exists() or target.is_dir()):
            html_target = OUT_ROOT / (clean.lstrip("/") + ".html")
            if html_target.exists():
                return str(html_target)
        return super().translate_path(path)

    def log_message(self, format: str, *args) -> None:
        return


server = ThreadingHTTPServer(("127.0.0.1", 3102), StaticExportHandler)
Thread(target=server.serve_forever, daemon=True).start()

VIEWPORTS = [
    ("1920x1080", 1920, 1080),
    ("1440x900", 1440, 900),
    ("1366x768", 1366, 768),
    ("1024x768", 1024, 768),
    ("390x844", 390, 844),
    ("360x800", 360, 800),
]

PUBLIC_ROUTES = [
    ("home", "/", "text=Every order."),
    ("demo", "/demo", "text=Interactive Product Sandbox"),
    ("pricing", "/pricing", "text=Simple, transparent pricing"),
    ("login", "/login", "text=Welcome back."),
    ("signup", "/signup", "text=Let's get your business moving."),
    ("onboarding", "/onboarding", "text=Welcome to OrderPilot"),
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
        page.on("pageerror", lambda err: console_errors.append(f"[{label}] PAGEERR: {err}"))
        page.route("http://127.0.0.1:8000/**", route_api)

        page.goto("http://127.0.0.1:3102/")
        page.wait_for_selector("text=Every order.")
        page.screenshot(path=str(out_dir / f"home_{label}.png"))
        if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
            overflows.append(f"home_{label}")

        if label == "1440x900":
            for name, route_path, wait_sel in PUBLIC_ROUTES:
                page.goto(f"http://127.0.0.1:3102{route_path}")
                page.wait_for_selector(wait_sel)
                page.screenshot(path=str(out_dir / f"{name}_1440x900.png"))
                if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                    overflows.append(f"{name}_1440x900")
        page.close()

        app_page = browser.new_page(viewport={"width": w, "height": h})
        app_page.set_default_timeout(20000)
        app_page.on("console", lambda msg: console_errors.append(f"[{label}-app] {msg.text}") if msg.type == "error" else None)
        app_page.on("pageerror", lambda err: console_errors.append(f"[{label}-app] PAGEERR: {err}"))
        app_page.route("http://127.0.0.1:8000/**", route_api)
        app_page.goto("http://127.0.0.1:3102/app")
        try:
            app_page.wait_for_selector("text=Orders today", timeout=12000)
        except Exception:
            app_page.reload()
            app_page.wait_for_selector("text=Orders today", timeout=20000)
        app_page.screenshot(path=str(out_dir / f"dashboard_{label}.png"))
        if app_page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
            overflows.append(f"dashboard_{label}")

        if label == "1440x900":

            # Public Pilot interaction + scroll story video
            vctx = browser.new_context(viewport={"width": 1440, "height": 900}, record_video_dir=str(out_dir))
            vpage = vctx.new_page()
            vpage.set_default_timeout(15000)
            vpage.route("http://127.0.0.1:8000/**", route_api)
            vpage.goto("http://127.0.0.1:3102/")
            vpage.wait_for_selector("text=Every order.")
            vpage.wait_for_timeout(850)
            for y in (550, 1100, 1650, 2200):
                vpage.evaluate(f"window.scrollTo({{ top: {y}, behavior: 'smooth' }})")
                vpage.wait_for_timeout(450)
            vpage.get_by_role("button", name="Ask Pilot").click()
            vpage.wait_for_selector("text=Product guide")
            vpage.screenshot(path=str(out_dir / "pilot_public_1440x900.png"))
            vctx.close()
            for vid in out_dir.glob("*.webm"):
                target_vid = out_dir / "homepage_scroll.webm"
                if vid != target_vid:
                    if target_vid.exists():
                        target_vid.unlink()
                    vid.rename(target_vid)

            app_page.get_by_role("button", name="Ask Pilot", exact=True).first.click()
            app_page.wait_for_selector("text=Workspace assistant")
            app_page.screenshot(path=str(out_dir / "pilot_workspace_1440x900.png"))
            app_page.get_by_role("button", name="Close Pilot", exact=True).click()

            app_page.get_by_role("button", name="New order", exact=True).first.click()
            app_page.wait_for_selector("textarea[name='raw']")
            app_page.screenshot(path=str(out_dir / "new_order_1440x900.png"))
            app_page.get_by_role("button", name="Order history", exact=True).first.click()
            app_page.wait_for_selector("text=OP-")
            app_page.screenshot(path=str(out_dir / "orders_1440x900.png"))
            app_page.locator("tr").nth(1).click()
            app_page.wait_for_selector("text=Original order")
            app_page.screenshot(path=str(out_dir / "review_1440x900.png"))
            app_page.get_by_role("button", name="Customers", exact=True).first.click()
            app_page.wait_for_selector("text=Customers (")
            app_page.screenshot(path=str(out_dir / "customers_1440x900.png"))
            app_page.get_by_role("button", name="Analytics & Health", exact=True).first.click()
            app_page.wait_for_selector("text=Catalogue Health")
            app_page.screenshot(path=str(out_dir / "analytics_1440x900.png"))
            app_page.get_by_role("button", name="Onboarding", exact=True).first.click()
            app_page.wait_for_selector("text=Guided Onboarding Checklist")
            app_page.screenshot(path=str(out_dir / "onboarding_checklist_1440x900.png"))
        app_page.close()
    browser.close()

print("CONSOLE_ERRORS:", len(console_errors), console_errors)
print("OVERFLOWS:", overflows)
