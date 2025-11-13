from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import pandas as pd
import time
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime

# === Selenium lấy dữ liệu ===
options = Options()
options.add_argument("--headless=new")
driver = webdriver.Chrome(options=options)
driver.set_window_size(1600, 1000)
driver.get("https://dichvucong.gov.vn/p/home/dvc-index-tinhthanhpho-tonghop.html")

wait = WebDriverWait(driver, 20)
wait.until(EC.element_to_be_clickable((By.ID, "select2-tinhtp-container"))).click()
hp_option = wait.until(EC.element_to_be_clickable(
    (By.XPATH, "//li[contains(text(), 'Hải Phòng')]")
))
hp_option.click()
time.sleep(5)

html = driver.page_source
soup = BeautifulSoup(html, "html.parser")

tables = soup.find_all("table")
target_table = None
for t in tables:
    if "UBND" in t.text and "xã" in t.text:
        target_table = t
        break

rows = []
for tr in target_table.find_all("tr")[1:]:
    cols = [td.get_text(strip=True) for td in tr.find_all("td")]
    if cols:
        rows.append(cols)
driver.quit()

df = pd.DataFrame(rows, columns=["STT", "Đơn vị", "Điểm"])

# === Ghi vào Google Sheet ===
# SPREADSHEET_ID = "1ccuboj2cscbjNICqtdSEK1Ey51WimpeUsAKPBr43wSU" #File cu
SPREADSHEET_ID = "1_aCKYlzEDwvRHPAzmDZm44ga1HD7jrvpYOsMbRJbdJs" #File moi Dich vu cong 2025_Day
SHEET_NAME = "Sheet1"  # đổi nếu khác

creds = Credentials.from_service_account_file("service_account.json", scopes=["https://www.googleapis.com/auth/spreadsheets"])
client = gspread.authorize(creds)
sheet = client.open_by_key(SPREADSHEET_ID).worksheet(SHEET_NAME)

# sheet.clear()
# sheet.update([df.columns.tolist()] + df.values.tolist(),
#              value_input_option="USER_ENTERED")
## --- ghi vào cột E:F ---
sheet.update(
    "A1",
    [df.columns.tolist()] + df.values.tolist(),
    value_input_option="USER_ENTERED"
)
sheet.update(
    "G1:H1",
    [["Thời gian cập nhật:", datetime.now().strftime("%d/%m/%Y %H:%M:%S")]],
    value_input_option="USER_ENTERED"
)
#Ghi chú phần cập nhật dữ liệu
print("✅ Đã ghi dữ liệu lên Google Sheet thành công.")
