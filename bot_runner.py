from playwright.sync_api import sync_playwright
import mysql.connector
import os
import time
from dotenv import load_dotenv

load_dotenv()

def get_latest_form():
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM form_data ORDER BY id DESC LIMIT 1")
    data = cursor.fetchone()
    cursor.close()
    conn.close()
    return data


def run(headless=False):
    form_data = get_latest_form()
    if not form_data:
        print("No data found in database.")
        return

    print("Data Loaded:", form_data)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page()
        page.goto("https://testautomationpractice.blogspot.com/")
        page.evaluate("document.body.style.zoom='0.5'")
        print("🔍 Zoom ke 50% untuk tampilan penuh")

        page.wait_for_selector("#name", timeout=10000)

        # Fill Form Fields
        page.fill("#name", form_data['name'])
        page.fill("#email", form_data['email'])
        page.fill("#phone", form_data['phone'])
        page.fill("#textarea", form_data['address'])

        page.locator("input#male").check()
        page.locator("input#wednesday").check()
        page.select_option("#country", "australia")

        page.fill("#datepicker", form_data['date1'])
        page.click("#txtDate")
        selector = f"td[data-month='{form_data['month2']}'][data-year='{form_data['year2']}'] a[data-date='{form_data['day2']}']"
        page.locator(selector).click()

        file_path = form_data['file_path']
        if os.path.exists(file_path):
            page.set_input_files("#singleFileInput", file_path)
            page.click("form#singleFileForm >> button[type='submit']")
            print(f"File uploaded: {file_path}")
        else:
            print(f" File not found: {file_path}")

        page.screenshot(path="filled_form.png")
        print("📸 Screenshot saved: filled_form.png")

        time.sleep(6)
        browser.close()


if __name__ == "__main__":
    run(headless=False)
