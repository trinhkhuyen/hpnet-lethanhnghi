from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import time

# --- Selenium ---
options = Options()
options.add_argument("--headless=new")
driver = webdriver.Chrome(options=options)
driver.set_window_size(1600, 1000)
driver.get("https://dichvucong.gov.vn/p/home/dvc-index-tinhthanhpho-tonghop.html")

wait = WebDriverWait(driver, 30)
wait.until(EC.element_to_be_clickable((By.ID, "select2-tinhtp-container"))).click()
hp_option = wait.until(EC.element_to_be_clickable(
    (By.XPATH, "//li[contains(text(), 'Hải Phòng')]")
))
hp_option.click()

# Đợi dữ liệu tải xong
wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".item")))
time.sleep(2)

# Tìm cả 2 loại khối
items = driver.find_elements(By.CSS_SELECTOR, ".list-note-tlcc .item, .list-note-cttc .item")

data = []
for item in items:
    try:
        name = item.find_element(By.CSS_SELECTOR, ".text-m").text.strip()
        value = item.find_element(By.CSS_SELECTOR, ".bold").text.strip()
        if name and value:
            data.append({"Đơn vị": name, "Tỷ lệ": value})
    except:
        continue

driver.quit()

# --- Ghi vào Google Sheet ---
df = pd.DataFrame(data)
SHEET_ID = "1ccuboj2cscbjNICqtdSEK1Ey51WimpeUsAKPBr43wSU"
SHEET_NAME = "Sheet1"

creds = Credentials.from_service_account_file(
    "service_account.json",
    scopes=["https://www.googleapis.com/auth/spreadsheets"]
)
client = gspread.authorize(creds)
sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_NAME)

# sheet.clear()
# sheet.update([df.columns.tolist()] + df.values.tolist(),
#              value_input_option="USER_ENTERED")
## --- ghi vào cột E:F ---
sheet.update(
    "E1",
    [df.columns.tolist()] + df.values.tolist(),
    value_input_option="USER_ENTERED"
)

print("✅ Đã cập nhật dữ liệu Hải Phòng lên Google Sheet.")
