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
# === Ghi timestamp 1 lần duy nhất ===
timestamp = datetime.now()
date_str = timestamp.strftime("%Y-%m-%d")
time_str = timestamp.strftime("%H:%M")

df = pd.DataFrame(rows, columns=["STT", "Đơn vị", "Điểm"])
df["Điểm"] = (
    df["Điểm"]
    .astype(str)
    .str.replace("\u00A0", "")   # xoá ký tự khoảng trắng đặc biệt
    .str.replace(" ", "")        # xoá space thường
    .str.replace(",", ".")       # đổi , → .
    .astype(float)               # ép kiểu float
)

# thêm NGÀY + GIỜ dùng chung
df["Ngày"] = date_str
df["Giờ"] = time_str

# === Ghi vào Google Sheet (append) ===
SPREADSHEET_ID = "1_aCKYlzEDwvRHPAzmDZm44ga1HD7jrvpYOsMbRJbdJs"
SHEET_NAME = "Sheet1"

creds = Credentials.from_service_account_file(
    "service_account.json",
    scopes=["https://www.googleapis.com/auth/spreadsheets"]
)
client = gspread.authorize(creds)
sheet = client.open_by_key(SPREADSHEET_ID).worksheet(SHEET_NAME)

# Append thêm dữ liệu vào cuối sheet
sheet.append_rows(df.values.tolist(), value_input_option="USER_ENTERED")

# Ghi thời gian cập nhật vào ô G1:H1
sheet.update(
    "G1:H1",
    [["Thời gian cập nhật:", datetime.now().strftime("%d/%m/%Y %H:%M")]],
    value_input_option="USER_ENTERED"
)

print("✅ Đã ghi dữ liệu lên Google Sheet thành công.")
