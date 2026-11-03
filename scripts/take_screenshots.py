"""Capture REAL screenshots of the running app (needs: pip install playwright && playwright install chromium)."""
import sys, time, pathlib
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "screenshots"; OUT.mkdir(parents=True, exist_ok=True)
URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8501"
PAGES = [("Overview", "overview"), ("Security Events", "events"), ("Analytics", "analytics"),
         ("Zones", "zones"), ("Reports", "reports"), ("Settings", "settings")]
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.goto(URL); pg.wait_for_timeout(5000)
    for label, name in PAGES:
        pg.get_by_text(label, exact=False).first.click(); pg.wait_for_timeout(4000)
        pg.screenshot(path=str(OUT / f"{name}.png"), full_page=True); print("saved", name)
    pg.get_by_text("Live Monitoring").first.click(); pg.wait_for_timeout(3000)
    pg.get_by_role("button", name="▶ Start").click(); pg.wait_for_timeout(30000)
    pg.screenshot(path=str(OUT / "live.png"), full_page=True); print("saved live")
    b.close()
