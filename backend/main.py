import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import os
import sys

# Configuration
CHROME_DATA_DIR = os.path.join(os.getcwd(), 'chrome_data')

def setup_driver():
    options = Options()
    options.add_argument(f"user-data-dir={CHROME_DATA_DIR}")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver

class WhatsAppSender:
    """Reusable sender that opens Web WhatsApp once and sends multiple messages.
    Use start() before send(), and close() when finished.
    """
    def __init__(self, chrome_data_dir=None, headless=False):
        self.chrome_data_dir = chrome_data_dir or CHROME_DATA_DIR
        self.headless = headless
        self.driver = None

    def start(self, wait_for_qr_seconds=20):
        if self.driver:
            return
        options = Options()
        options.add_argument(f"user-data-dir={self.chrome_data_dir}")
        if self.headless:
            options.add_argument('--headless=new')
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        self.driver.get("https://web.whatsapp.com")
        # Instead of sleeping, wait until the WhatsApp UI indicates a logged-in session
        if not self.headless:
            print("Please scan QR code in the opened browser (waiting up to {}s)...".format(wait_for_qr_seconds))
            try:
                wait = WebDriverWait(self.driver, wait_for_qr_seconds)
                # The left pane with chats has id 'pane-side' when logged in
                wait.until(EC.presence_of_element_located((By.ID, 'pane-side')))
                print("WhatsApp Web logged in.")
            except Exception:
                print(f"Timeout waiting for WhatsApp login after {wait_for_qr_seconds}s; capturing screenshot for debugging.")
                try:
                    path = os.path.join(os.getcwd(), 'whatsapp_qr.png')
                    self.driver.save_screenshot(path)
                    print(f"Saved screenshot to {path}. Open this image and scan the QR shown (if any) with your phone." )
                except Exception as e:
                    print(f"Failed to save screenshot: {e}")
                print("If you don't see a QR in the screenshot: ensure Chrome opened, close other Chrome instances, or remove existing chrome profile at chrome_data/ to force fresh login.")

    def send(self, phone, message, timeout=35):
        if not self.driver:
            raise RuntimeError('Driver not started; call start() first')
        try:
            url = f"https://web.whatsapp.com/send?phone={phone}&text={message}"
            self.driver.get(url)
            wait = WebDriverWait(self.driver, timeout)
            chat_box = wait.until(EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]')))
            time.sleep(1)
            chat_box.send_keys(Keys.ENTER)
            time.sleep(2)
            return True
        except Exception as e:
            print(f"send error for {phone}: {e}")
            return False

    def close(self):
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None


def send_messages(data):
    """Send a list of dicts {'phone_number':..., 'message':...} and return a list of bools.
    When `ENABLE_SELENIUM=1` the function will open a browser once and send all messages.
    Otherwise it simulates successful sends.
    """
    enabled = os.environ.get('ENABLE_SELENIUM', '0') in ('1', 'true', 'True')
    results = []
    if enabled:
        sender = WhatsAppSender()
        sender.start()
        for item in data:
            phone = item.get('phone_number', '').strip()
            message = item.get('message', '')
            ok = sender.send(phone, message)
            results.append(ok)
        sender.close()
    else:
        for item in data:
            # simulation
            results.append(True)
    return results


def send_single(phone, message):
    """Convenience wrapper to send a single message; returns True on success."""
    return send_messages([{'phone_number': phone, 'message': message}])[0]

if __name__ == "__main__":
    # For standalone use, read from Excel
    EXCEL_FILE = 'agent.xlsx'
    if not os.path.exists(EXCEL_FILE):
        print(f"Error: {EXCEL_FILE} nahi mili!")
        sys.exit(1)

    df = pd.read_excel(EXCEL_FILE)
    
    # Column names check
    if 'phone_number' not in df.columns or 'message' not in df.columns:
        print("Excel mein 'phone_number' aur 'message' columns hona lazmi hain.")
        sys.exit(1)

    data = [{'phone_number': str(int(row['phone_number'])), 'message': str(row['message'])} for _, row in df.iterrows()]
    send_messages(data)