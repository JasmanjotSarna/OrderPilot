"""Capture Phase 7 17 screenshots, 5 browser recordings, and 8-viewport overflow checks."""

import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

os.environ["ORDERPILOT_DEMO"] = "1"
from api import main, seed  # noqa: E402

out_dir = Path("../evidence/phase7").resolve()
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


server = ThreadingHTTPServer(("127.0.0.1", 3108), StaticExportHandler)
Thread(target=server.serve_forever, daemon=True).start()

VIEWPORTS = [
    ("360x800", 360, 800),
    ("390x844", 390, 844),
    ("430x932", 430, 932),
    ("768x1024", 768, 1024),
    ("1024x768", 1024, 768),
    ("1366x768", 1366, 768),
    ("1440x900", 1440, 900),
    ("1920x1080", 1920, 1080),
]

overflows: list[str] = []
page_errors: list[str] = []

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

    # Check 8 viewports for overflow on / and /app
    for label, w, h in VIEWPORTS:
        p = browser.new_page(viewport={"width": w, "height": h})
        p.set_default_timeout(20000)
        p.on("pageerror", lambda e: page_errors.append(f"[{label}] {e}"))
        p.route("http://127.0.0.1:8000/**", route_api)
        p.goto("http://127.0.0.1:3108/")
        p.wait_for_selector("text=Messy orders.")
        if p.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
            overflows.append(f"home_{label}")
        if label == "1440x900":
            p.screenshot(path=str(out_dir / "01_homepage_desktop.png"))
        elif label == "390x844":
            p.screenshot(path=str(out_dir / "02_homepage_mobile.png"))
        p.close()

        ap = browser.new_page(viewport={"width": w, "height": h})
        ap.set_default_timeout(20000)
        ap.on("pageerror", lambda e: page_errors.append(f"[{label}-app] {e}"))
        ap.route("http://127.0.0.1:8000/**", route_api)
        ap.goto("http://127.0.0.1:3108/app")
        try:
            ap.wait_for_selector("text=Orders today", timeout=12000)
        except Exception:
            ap.reload()
            ap.wait_for_selector("text=Orders today", timeout=20000)
        if ap.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
            overflows.append(f"app_{label}")
        if label == "390x844":
            ap.screenshot(path=str(out_dir / "16_mobile_workspace.png"))
        ap.close()

    # 17 desktop screenshots
    p = browser.new_page(viewport={"width": 1440, "height": 900})
    p.set_default_timeout(20000)
    p.route("http://127.0.0.1:8000/**", route_api)
    for fname, route_path, sel in [
        ("03_product_page.png", "/product", "text=One connected flow"),
        ("04_interactive_demo.png", "/demo", "text=Interactive Product Sandbox"),
        ("05_login.png", "/login", "text=Welcome back."),
        ("06_signup.png", "/signup", "text=Your first organised order starts here."),
        ("07_onboarding.png", "/onboarding", "text=Tell us about your business"),
    ]:
        p.goto(f"http://127.0.0.1:3108{route_path}")
        p.wait_for_selector(sel)
        p.screenshot(path=str(out_dir / fname))
    p.close()

    ap = browser.new_page(viewport={"width": 1440, "height": 900})
    ap.set_default_timeout(20000)
    ap.route("http://127.0.0.1:8000/**", route_api)
    ap.goto("http://127.0.0.1:3108/app")
    ap.wait_for_selector("text=Orders today")
    ap.screenshot(path=str(out_dir / "08_dashboard.png"))

    ap.get_by_role("button", name="New order", exact=True).first.click()
    ap.wait_for_selector("textarea[name='raw']")
    ap.screenshot(path=str(out_dir / "09_new_order.png"))

    ap.get_by_role("button", name="Orders", exact=True).first.click()
    ap.wait_for_selector("text=OP-")
    ap.locator("tr").nth(1).click()
    ap.wait_for_selector("text=Original order")
    ap.screenshot(path=str(out_dir / "10_order_review.png"))

    for btn, sel, fname in [
        ("Products", "text=SKU", "11_catalogue.png"),
        ("Customers", "text=Customers (", "12_customers.png"),
        ("Quotations", "text=Quotations", "13_quotation_editor.png"),
        ("Booklets", "text=Booklet", "14_booklet_studio.png"),
    ]:
        ap.get_by_role("button", name=btn, exact=True).first.click()
        ap.wait_for_selector(sel)
        ap.screenshot(path=str(out_dir / fname))

    ap.get_by_role("button", name="Ask Pilot", exact=True).first.click()
    ap.wait_for_selector("text=Workspace assistant")
    ap.screenshot(path=str(out_dir / "15_pilot_assistant.png"))
    ap.get_by_role("button", name="Close Pilot", exact=True).click()

    ap.get_by_role("button", name="Overview", exact=True).first.click()
    ap.wait_for_selector("text=Orders today")
    ap.get_by_role("button", name="Toggle theme").click()
    ap.wait_for_timeout(300)
    ap.screenshot(path=str(out_dir / "17_dark_mode.png"))
    ap.close()

    # 5 browser recordings
    def save_video(ctx_page, vid_name):
        vid = ctx_page.video
        ctx_page.context.close()
        if vid:
            src = Path(vid.path())
            dst = out_dir / vid_name
            if dst.exists():
                dst.unlink()
            src.rename(dst)

    def new_vid_page():
        ctx = browser.new_context(
            viewport={"width": 1440, "height": 900},
            record_video_dir=str(out_dir),
            record_video_size={"width": 1440, "height": 900},
        )
        vp = ctx.new_page()
        vp.set_default_timeout(20000)
        vp.route("http://127.0.0.1:8000/**", route_api)
        return vp

    # 1. homepage_experience.webm (desktop)
    vp = new_vid_page()
    vp.goto("http://127.0.0.1:3108/")
    vp.wait_for_selector("text=Messy orders.")
    vp.wait_for_timeout(500)
    vp.evaluate("window.scrollTo({ top: 1200, behavior: 'smooth' })")
    vp.wait_for_timeout(700)
    vp.evaluate("window.scrollTo({ top: 2400, behavior: 'smooth' })")
    vp.wait_for_timeout(700)
    save_video(vp, "homepage_experience.webm")

    # 1b. mobile_walkthrough.webm (390x844)
    mctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        record_video_dir=str(out_dir),
        record_video_size={"width": 390, "height": 844},
    )
    mp = mctx.new_page()
    mp.set_default_timeout(20000)
    mp.route("http://127.0.0.1:8000/**", route_api)
    mp.goto("http://127.0.0.1:3108/")
    mp.wait_for_selector("text=Messy orders.")
    mp.wait_for_timeout(500)
    mp.evaluate("window.scrollTo({ top: 900, behavior: 'smooth' })")
    mp.wait_for_timeout(600)
    mp.goto("http://127.0.0.1:3108/app")
    mp.wait_for_selector("text=Orders today")
    mp.wait_for_timeout(600)
    save_video(mp, "mobile_walkthrough.webm")

    # 2. product_transformation.webm
    vp = new_vid_page()
    vp.goto("http://127.0.0.1:3108/#story")
    vp.wait_for_selector("text=Chapter 01")
    for idx in range(1, 8):
        vp.get_by_role("button", name=f"0{idx}", exact=True).click()
        vp.wait_for_timeout(450)
    save_video(vp, "product_transformation.webm")

    # 3. onboarding_walkthrough.webm
    vp = new_vid_page()
    vp.goto("http://127.0.0.1:3108/onboarding")
    vp.wait_for_selector("text=Tell us about your business")
    vp.get_by_role("button", name="Continue").click()
    vp.wait_for_selector("text=Add or import your catalogue")
    vp.get_by_role("button", name="Continue").click()
    vp.wait_for_selector("text=Try a sample customer order")
    vp.get_by_role("button", name="Continue").click()
    vp.wait_for_selector("text=Ready to review your first order")
    save_video(vp, "onboarding_walkthrough.webm")

    # 4. complete_order_workflow.webm (Overview -> New order -> Orders -> Review -> Customers -> Quotations -> Ask Pilot)
    vp = new_vid_page()
    vp.goto("http://127.0.0.1:3108/app")
    vp.wait_for_selector("text=Orders today")
    vp.wait_for_timeout(500)
    vp.get_by_role("button", name="New order", exact=True).first.click()
    vp.wait_for_selector("textarea[name='raw']")
    vp.wait_for_timeout(400)
    vp.get_by_role("button", name="Orders", exact=True).first.click()
    vp.wait_for_selector("text=OP-")
    vp.locator("tr").nth(1).click()
    vp.wait_for_selector("text=Original order")
    vp.wait_for_timeout(600)
    vp.get_by_role("button", name="Customers", exact=True).first.click()
    vp.wait_for_selector("text=Customers (")
    vp.wait_for_timeout(400)
    vp.get_by_role("button", name="Quotations", exact=True).first.click()
    vp.wait_for_selector("text=Quotations")
    vp.wait_for_timeout(400)
    vp.get_by_role("button", name="Ask Pilot", exact=True).first.click()
    vp.wait_for_selector("text=Workspace assistant")
    vp.wait_for_timeout(500)
    save_video(vp, "complete_order_workflow.webm")

    # 5. pilot_guidance.webm
    vp = new_vid_page()
    vp.goto("http://127.0.0.1:3108/app")
    vp.wait_for_selector("text=Orders today")
    vp.get_by_role("button", name="Ask Pilot", exact=True).first.click()
    vp.wait_for_selector("text=Workspace assistant")
    vp.get_by_role("button", name="Show pending orders").click()
    vp.wait_for_timeout(600)
    save_video(vp, "pilot_guidance.webm")

    browser.close()

print("PAGE_ERRORS:", page_errors)
print("OVERFLOWS:", overflows)
