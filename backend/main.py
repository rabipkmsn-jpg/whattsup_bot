import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

class WhatsAppSender:
    def __init__(self):
        self.driver = None

    def start(self):
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service)
        self.driver.get("https://web.whatsapp.com")
        print("Waiting for login... Please scan QR.")
        # Intezar jab tak interface fully load na ho jaye
        WebDriverWait(self.driver, 120).until(
            EC.presence_of_element_located((By.XPATH, '//div[@id="pane-side"]'))
        )

    def send(self, phone, message):
        try:
            # Step 1: Chat open karein (Sirf number ke sath, text link mein nahi daal rahe)
            url = f"https://web.whatsapp.com/send?phone={phone}"
            self.driver.get(url)
            
            # Step 2: "Continue to Chat" ya loading screen ka khatma
            wait = WebDriverWait(self.driver, 45)
            
            # Step 3: Naya Message Box XPATH (Universal for 2026)
            # Hum search kar rahe hain kisi bhi div ko jo editable ho aur jisme focus ho
            message_box_xpath = '//footer//div[@contenteditable="true"][@role="textbox"]'
            
            box = wait.until(EC.presence_of_element_located((By.XPATH, message_box_xpath)))
            
            # Step 4: Message Type karna
            time.sleep(2)
            box.click() # Pehle click karein taake focus ho
            box.send_keys(message)
            
            # Step 5: Thora intezar aur ENTER
            time.sleep(1)
            box.send_keys(Keys.ENTER)
            
            print(f"Success: Message sent to {phone}")
            time.sleep(3) # Message deliver hone ka time dein
            return True
        except Exception as e:
            print(f"Failed for {phone}: {str(e)}")
            return False

    def close(self):
        if self.driver:
            time.sleep(2)
            self.driver.quit()