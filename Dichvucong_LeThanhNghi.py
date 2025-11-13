from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import pandas as pd
import time

# --- 1. Khởi tạo trình duyệt ---
options = Options()
options.add_argument("--headless=new")  # bỏ nếu muốn xem trình duyệt chạy
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
driver = webdriver.Chrome(options=options)
driver.set_window_size(1600, 1000)

url = "https://dichvucong.gov.vn/p/home/dvc-index-tinhthanhpho-tonghop.html"
driver.get(url)

wait = WebDriverWait(driver, 20)

# --- 2. Chọn tỉnh thành ---
print("Đang chọn Hải Phòng...")
wait.until(EC.element_to_be_clickable((By.ID, "select2-tinhtp-container"))).click()
hp_option = wait.until(EC.element_to_be_clickable(
    (By.XPATH, "//li[contains(text(), 'Hải Phòng')]")
))
hp_option.click()

# --- 3. Đợi tải dữ liệu ---
time.sleep(5)

# --- 4. Lấy mã HTML trang ---
html = driver.page_source
soup = BeautifulSoup(html, "html.parser")

# --- 5. Tìm bảng xã/phường ---
tables = soup.find_all("table")
target_table = None
for t in tables:
    if "UBND" in t.text and "xã" in t.text:
        target_table = t
        break

if not target_table:
    print("Không tìm thấy bảng xã/phường. Có thể trang chưa load xong.")
    driver.quit()
    exit()

# --- 6. Trích xuất dữ liệu ---
rows = []
for tr in target_table.find_all("tr")[1:]:  # bỏ tiêu đề
    cols = [td.get_text(strip=True) for td in tr.find_all("td")]
    if cols:
        rows.append(cols)

driver.quit()

# --- 7. Xuất CSV ---
df = pd.DataFrame(rows, columns=["STT", "Đơn vị", "Điểm"])
df.to_csv("haiphong_xa_phuong.csv", index=False, encoding="utf-8-sig")

print("✅ Đã lưu dữ liệu vào haiphong_xa_phuong.csv")
print(df.head(10))
