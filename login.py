from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from datetime import date, timedelta
import requests
import os

load_dotenv()

USERNAME = os.getenv("AURIGA_USERNAME")
PASSWORD = os.getenv("AURIGA_PASSWORD")

TOKEN = None


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    def log_request(request):
        global TOKEN

        auth = request.headers.get("authorization")

        if auth and auth.lower().startswith("bearer "):
            TOKEN = auth.split(" ", 1)[1]

    page.on("request", log_request)

    print("Opening Auriga...")

    page.goto(
        "https://isaesupaero-production.np-auriga.nfrance.net/",
        wait_until="domcontentloaded",
        timeout=120000
    )

    page.wait_for_load_state("networkidle")

    print("Page title:", page.title())

    print("Body preview:")
    print(page.locator("body").inner_text()[:2000])


    print("Clicking SSO button...")
    page.get_by_text("SSO", exact=False).click(timeout=60000)
    page.screenshot(path="homepage.png")

    page.wait_for_timeout(5000)
    print("Current URL:", page.url)

    print("Username field count:", page.locator("#username").count())
    print("Password field count:", page.locator("#password").count())
    print("Entering username...")
    page.locator("#username").fill(USERNAME)

    print("Entering password...")
    page.locator("#password").fill(PASSWORD)

    print("Clicking login button...")
    page.get_by_role("button", name="Se connecter").click()

    page.wait_for_timeout(5000)

    print("Opening Mon planning...")

    page.locator(
        '[data-cy="menu-entry-title-APP_000_040_PLANNING"]'
    ).click()

    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(10000)

    if not TOKEN:
        print("ERROR: Token not found")
        browser.close()
        raise SystemExit(1)

    print("Token captured successfully")

    today = date.today()

    start_date = date(2026, 9, 1)
    end_date = date(2027, 9, 1)

    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "accept": "application/json",
    }

    print(
        f"Requesting planning from "
        f"{start_date.isoformat()} "
        f"to "
        f"{end_date.isoformat()}"
    )

    response = requests.get(
        "https://isaesupaero-production.np-auriga.nfrance.net/api/plannings/me",
        params={
            "startDate": start_date.isoformat(),
            "endDate": end_date.isoformat(),
        },
        headers=headers,
        timeout=60,
    )

    print("STATUS:", response.status_code)

    with open("planning_full.json", "w", encoding="utf-8") as f:
        f.write(response.text)

    print("planning_full.json saved")

    browser.close()