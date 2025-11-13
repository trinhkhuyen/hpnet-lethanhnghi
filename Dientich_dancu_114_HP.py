# pip install selenium webdriver-manager pandas
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import re
import time

URL = "https://vi.wikipedia.org/wiki/Hải_Phòng#Hành_chính"

def clean_area(text):
    """
    '17,83' -> 17.83
    Gỡ ký tự ngoài số và dấu phẩy
    """
    if not text:
        return None
    t = text.strip()
    # chỉ giữ số, phẩy, chấm
    t = re.sub(r"[^0-9,\.]", "", t)
    # Wikipedia tiếng Việt dùng phẩy làm dấu thập phân cho diện tích
    # Nếu có cả . và , thì . thường là phân tách nghìn (hiếm), loại bỏ .
    if "," in t:
        t = t.replace(".", "")
        t = t.replace(",", ".")
    try:
        return float(t)
    except:
        return None

def clean_population(text):
    """
    '24.736' -> 24736
    Gỡ dấu chấm phân tách nghìn, bỏ ký tự thừa
    """
    if not text:
        return None
    t = text.strip()
    t = re.sub(r"[^0-9\.]", "", t)
    t = t.replace(".", "")  # bỏ dấu nghìn
    try:
        return int(t)
    except:
        return None

def is_category_cell(text):
    # Dòng nhóm như 'Phường', 'Xã (67)', 'Đặc khu', 'Thị trấn'…
    if not text:
        return False
    t = text.strip().lower()
    return any(k in t for k in ["phường", "xã", "đặc khu", "thị trấn"])

def scrape():
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(options=opts)
    driver.get(URL)


    # chờ bảng wikitable xuất hiện
    table = WebDriverWait(driver, 20).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "table.wikitable"))
    )

    # Wikipedia có thể lazy-load; cuộn qua bảng để chắc DOM đầy đủ
    driver.execute_script("arguments[0].scrollIntoView(true);", table)
    time.sleep(0.5)

    tables = driver.find_elements(By.CSS_SELECTOR, "table.wikitable")
    target = None
    for tb in tables:
        head_txt = tb.text.lower()
        # chọn bảng có cụm "danh sách các đơn vị hành chính"
        if "danh sách các đơn vị hành chính" in head_txt and "diện tích" in head_txt:
            target = tb
            break
    if target is None:
        # fallback: lấy bảng wikitable đầu tiên
        target = tables[0]

    rows = target.find_elements(By.CSS_SELECTOR, "tbody > tr")

    data = []
    current_category = None

    for r in rows:
        cells = r.find_elements(By.CSS_SELECTOR, "th, td")
        # Bảng này ghép 3 cụm (Tên, Diện tích, Dân số) * 3 cột theo hàng ngang.
        # Mỗi hàng có 0..9 ô dữ liệu. Ta quét theo cụm 3 ô: (i, i+1, i+2).
        texts = [c.text.strip() for c in cells]

        # cập nhật loại đơn vị nếu gặp dòng nhóm
        if texts and is_category_cell(texts[0]) and len(texts) <= 3:
            current_category = re.sub(r"\s*\(.*?\)", "", texts[0]).strip().title()
            continue

        # duyệt các cụm 3 cột
        for i in (0, 3, 6):
            if i + 2 >= len(texts):
                continue
            name, area_raw, pop_raw = texts[i], texts[i+1], texts[i+2]
            # bỏ cụm trống hoặc là tiêu đề nhỏ
            if not name or name.lower() in ["tên", "phường", "xã", "đặc khu", "thị trấn"]:
                continue

            area = clean_area(area_raw)
            pop = clean_population(pop_raw)

            # chỉ nhận hàng có số liệu hợp lệ
            if area is None or pop is None:
                continue

            # chuẩn hóa tên
            name = re.sub(r"\s+", " ", name).strip()

            # suy luận loại: ưu tiên từ nhãn nhóm; nếu không có thì đoán bằng hậu tố
            unit_type = current_category
            if not unit_type:
                lower = name.lower()
                if "(phường)" in lower or " phường" in lower:
                    unit_type = "Phường"
                elif "(xã)" in lower or " xã" in lower:
                    unit_type = "Xã"
                elif "đặc khu" in lower:
                    unit_type = "Đặc khu"

            data.append({
                "ten_don_vi": name,
                "loai": unit_type,
                "dien_tich_km2": area,
                "dan_so": pop
            })

    driver.quit()

    # loại trùng và chỉ giữ 114 đơn vị nếu nhiều hơn
    df = pd.DataFrame(data)
    df = df.drop_duplicates(subset=["ten_don_vi"])
    # sắp xếp
    df = df.sort_values(["loai", "ten_don_vi"], na_position="last").reset_index(drop=True)

    # Lọc theo yêu cầu: phường, xã, đặc khu
    mask = df["loai"].fillna("").str.lower().str.contains("phường|xã|đặc khu")
    df_114 = df[mask].copy()

    # Lưu file
    out_file = "haiphong_donvi_114.csv"
    df_114.to_csv(out_file, index=False, encoding="utf-8-sig")
    print(f"Lưu {len(df_114)} đơn vị vào {out_file}")
    print(df_114.head(10))

if __name__ == "__main__":
    scrape()
