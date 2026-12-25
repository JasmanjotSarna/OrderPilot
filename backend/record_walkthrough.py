"""Record a full end-to-end UI walkthrough video against the live local servers."""

from pathlib import Path
from playwright.sync_api import sync_playwright

out_dir = Path("../evidence/after").resolve()
out_dir.mkdir(parents=True, exist_ok=True)
target_video = out_dir / "orderpilot_walkthrough.webm"

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    ctx = browser.new_context(
        viewport={"width": 1440, "height": 900},
        record_video_dir=str(out_dir),
        record_video_size={"width": 1440, "height": 900},
    )
    page = ctx.new_page()
    page.set_default_timeout(20000)

    # 1. Public Homepage + First-Visit Splash + Hero + Scroll Story + Public Pilot
    page.goto("http://127.0.0.1:3000/")
    page.wait_for_selector("text=Every order.")
    page.wait_for_timeout(1200)
    page.get_by_role("button", name="Missing Quantity").click()
    page.wait_for_timeout(700)
    for y in (700, 1250, 1800, 2350):
        page.evaluate(f"window.scrollTo({{ top: {y}, behavior: 'smooth' }})")
        page.wait_for_timeout(700)
    page.get_by_role("button", name="Ask Pilot").click()
    page.wait_for_selector("text=Product guide")
    page.get_by_role("button", name="Can I use my Excel catalogue?").click()
    page.wait_for_timeout(900)

    # 2. Interactive Demo & Pricing
    page.goto("http://127.0.0.1:3000/demo")
    page.wait_for_selector("text=Interactive Product Sandbox")
    page.wait_for_timeout(700)
    page.get_by_role("button", name="Correction & Cancellation").click()
    page.wait_for_timeout(800)

    page.goto("http://127.0.0.1:3000/pricing")
    page.wait_for_selector("text=Simple, transparent pricing")
    page.wait_for_timeout(800)

    # 3. Split-Screen Login & Signup
    page.goto("http://127.0.0.1:3000/login")
    page.wait_for_selector("text=Welcome back.")
    page.wait_for_timeout(800)

    page.goto("http://127.0.0.1:3000/signup")
    page.wait_for_selector("text=Let's get your business moving.")
    page.wait_for_timeout(800)

    # 4. Authenticated Workspace (/app)
    page.goto("http://127.0.0.1:3000/app")
    page.wait_for_selector("text=Orders today")
    page.wait_for_timeout(1000)

    # Workspace Pilot
    page.get_by_role("button", name="Ask Pilot", exact=True).first.click()
    page.wait_for_selector("text=Workspace assistant")
    page.get_by_role("button", name="Show pending orders").click()
    page.wait_for_timeout(1000)
    page.get_by_role("button", name="Close Pilot", exact=True).click()
    page.wait_for_timeout(400)

    # Order Review split-screen
    page.get_by_role("button", name="Order history", exact=True).first.click()
    page.wait_for_selector("text=OP-")
    page.wait_for_timeout(600)
    page.locator("tr").nth(1).click()
    page.wait_for_selector("text=Original order")
    page.wait_for_timeout(1000)

    # Quotations, Booklet Studio, Customers, Product Catalogue, Analytics & Onboarding
    for btn_name, wait_txt in [
        ("Quotations", "Quotations"),
        ("Booklet Studio", "Booklet"),
        ("Customers", "Customers ("),
        ("Product catalogue", "SKU"),
        ("Analytics & Health", "Catalogue Health"),
        ("Onboarding", "Guided Onboarding Checklist"),
    ]:
        page.get_by_role("button", name=btn_name, exact=True).first.click()
        page.wait_for_selector(f"text={wait_txt}")
        page.wait_for_timeout(900)

    video = page.video
    ctx.close()
    if video:
        raw_path = Path(video.path())
        if target_video.exists():
            target_video.unlink()
        raw_path.rename(target_video)
    browser.close()

print("WALKTHROUGH_VIDEO:", target_video)
