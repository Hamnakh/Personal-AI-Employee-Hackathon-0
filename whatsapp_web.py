from playwright.sync_api import sync_playwright
import time


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch_persistent_context(
            "whatsapp_session",
            headless=False
        )
        page = browser.pages[0]
        page.goto("https://web.whatsapp.com")
        
        print("WhatsApp Web opened.")
        print("Scan the QR code to login (if needed).")
        print("The browser will stay open. Close it when done.")
        
        # Keep script running while browser is open
        try:
            while browser.is_connected():
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nExiting...")
        finally:
            browser.close()
            print("Browser closed.")


if __name__ == "__main__":
    main()
