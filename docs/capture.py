"""Optional Windows browser smoke test. Requires Playwright and installed Edge."""
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width":1500,"height":1024})
    page.goto("http://127.0.0.1:8517")
    for label, heading in [("Overview","Network overview"),("Wallet","Wallet explorer"),("Analysis","Activity analysis")]:
        page.get_by_text(label,exact=True).first.click()
        page.get_by_text(heading,exact=True).first.wait_for()
        page.locator(".js-plotly-plot").first.wait_for()
        page.wait_for_timeout(1800)
        assert not page.locator('[data-testid="stException"]').count()
        page.screenshot(path=str(Path(__file__).with_name(label.lower()+".png")))
        print(label, page.locator(".js-plotly-plot").count())
    page.get_by_text("Query mainnet",exact=True).click()
    page.get_by_text("API QUERY",exact=False).first.wait_for(timeout=150000)
    page.wait_for_timeout(1500)
    assert not page.locator('[data-testid="stException"]').count()
    print("API query OK")
    browser.close()
