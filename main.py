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

def send_messages(data):
    driver = setup_driver()
    driver.get("https://web.whatsapp.com")
    
    print("Aapke paas 20 seconds hain QR code scan karne ke liye...")
    time.sleep(20) # Pehli baar login ke liye waqt

    for item in data:
        phone = item['phone_number'].strip()
        message = item['message']
        
        print(f"sending....: {phone}")
        
        # Link open karna
        url = f"https://web.whatsapp.com/send?phone={phone}&text={message}"
        driver.get(url)
        
        try:
            # Wait karein jab tak chat box load na ho jaye
            wait = WebDriverWait(driver, 35)
            # Chat box ka generic selector
            chat_box = wait.until(EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]')))
            
            time.sleep(2) # Thoda mazeed wait safety ke liye
            chat_box.send_keys(Keys.ENTER) # Automatic Enter press karna
            
            print(f"Done: {phone}  message delivered.")
            time.sleep(5) # Har message ke darmiyan 5 second ka gap (Account safety)
            
        except Exception as e:
            print(f"error: {phone} message is not send. {e}")

    print("All the messages are delivered.")
    driver.quit()

if __name__ == "__main__":
    # For standalone use, read from Excel
    EXCEL_FILE = 'agent.xlsx'
    if not os.path.exists(EXCEL_FILE):
        print(f"Error: {EXCEL_FILE} nahi mili!")
        return

    df = pd.read_excel(EXCEL_FILE)
    
    # Column names check
    if 'phone_number' not in df.columns or 'message' not in df.columns:
        print("Excel mein 'phone_number' aur 'message' columns hona lazmi hain.")
        return

    data = [{'phone_number': str(int(row['phone_number'])), 'message': str(row['message'])} for _, row in df.iterrows()]
    send_messages(data)