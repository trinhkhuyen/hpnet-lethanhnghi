from selenium import webdriver
from selenium.webdriver.common.by import By
from bs4 import BeautifulSoup
import time
from datetime import datetime
import hashlib
import requests
import threading
import json
import os
import winsound
# Thông tin Telegram
from dotenv import load_dotenv
import os

load_dotenv()

ID_ADMIN = os.getenv("ID_ADMIN")
BOT_TOKEN = os.getenv("BOT_TOKEN")

API_URL = f'https://api.telegram.org/bot{BOT_TOKEN}'
# def send_telegram(message):
#     url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
#     requests.post(url, data={"chat_id": ID_ADMIN, "text": message})

def send_telegram(message, chat_id=ID_ADMIN):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML"
    }
    requests.post(url, data=data)
def save_user_info(user_id, username, full_name, file_path="known_users.json"):
    user_id = str(user_id)  # Đảm bảo là string để làm key JSON

    # Nếu file chưa tồn tại, tạo dữ liệu trống
    if not os.path.exists(file_path):
        data = {}
    else:
        with open(file_path, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                data = {}

    user_exists = user_id in data

    if not user_exists:
        # ✅ Thêm mới user với trường "keywords" rỗng
        data[user_id] = {
            "username": username or "N/A",
            "full_name": full_name or "N/A",
            "keywords": [],
            "note": ""  # Thêm trường "note" nếu cần
        }
        print(f"🚀 Đã lưu user mới: {full_name} (@{username}) - ID: {user_id}")
        message = f"🚀 Đã lưu user mới: <b>{full_name} (@{username})</b> - ID: {user_id}\n"
        send_telegram(message, chat_id=ID_ADMIN)
    else:
        # ✅ Nếu user đã có nhưng thiếu "keywords", thì thêm vào
        if "keywords" not in data[user_id]:
            data[user_id]["keywords"] = []
            print(f"➕ Đã thêm trường 'keywords' cho user ID: {user_id}")

    # Ghi lại file
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
# def save_user_info(user_id, username, full_name, file_path="known_users.json"):
#     user_id = str(user_id)  # Đảm bảo là string để làm key JSON

#     # Nếu file chưa tồn tại, tạo dữ liệu trống
#     if not os.path.exists(file_path):
#         data = {}
#     else:
#         with open(file_path, "r", encoding="utf-8") as f:
#             try:
#                 data = json.load(f)
#             except json.JSONDecodeError:
#                 data = {}

#     if user_id not in data:
#         data[user_id] = {
#             "username": username or "N/A",
#             "full_name": full_name or "N/A"
#         }
#         with open(file_path, "w", encoding="utf-8") as f:
#             json.dump(data, f, ensure_ascii=False, indent=2)
#         print(f"✅ Đã lưu user mới: {full_name} (@{username}) - ID: {user_id}")
#         message = f"✅ Đã lưu user mới: <b>{full_name} (@{username})</b> - ID: {user_id}\n"
#         send_telegram(message, chat_id=ID_ADMIN)
#     else:
#         print(f"ℹ️ Đã tồn tại user: {full_name} (@{username}) - ID: {user_id}")
def add_keyword_to_user(user_id, keyword, file_path="known_users.json"):
    user_id = str(user_id)
    if not os.path.exists(file_path):
        return False

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if user_id not in data:
        return False

    if "keywords" not in data[user_id]:
        data[user_id]["keywords"] = []

    if keyword not in data[user_id]["keywords"]:
        data[user_id]["keywords"].append(keyword)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"✅ Đã thêm keyword '{keyword}' cho user ID: {user_id}")
        return True
    else:
        print(f"⚠️ Keyword '{keyword}' đã tồn tại cho user ID: {user_id}")
        return False
def get_keywords_for_user(user_id, file_path="known_users.json"):
    user_id = str(user_id)
    if not os.path.exists(file_path):
        return []

    with open(file_path, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            return []

    return data.get(user_id, {}).get("keywords", [])
def remove_keyword_from_user(user_id, keyword, file_path="known_users.json"):
    user_id = str(user_id)
    if not os.path.exists(file_path):
        return False

    with open(file_path, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            return False

    if user_id not in data or "keywords" not in data[user_id]:
        return False

    if keyword in data[user_id]["keywords"]:
        data[user_id]["keywords"].remove(keyword)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"🗑 Đã xóa keyword '{keyword}' khỏi user ID: {user_id}")
        return True
    else:
        return False
def write_log_command(message, file_path="log_command.txt"):
    # timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"{message}"
    print(f"✅ {line}")
    with open(file_path, "a", encoding="utf-8") as f:
        f.write(line + "\n")

# Lắng nghe lệnh người dùng
def listen_for_commands():
    last_update_id = None
    print("🤖 Đang lắng nghe lệnh từ người dùng...")

    while True:
        try:
            response = requests.get(f"{API_URL}/getUpdates", params={"timeout": 30, "offset": last_update_id})
            updates = response.json()

            if updates.get("ok"):
                for result in updates["result"]:
                    update_id = result["update_id"]
                    message = result.get("message")
                    if not message:
                        continue
                    
                    chat_id = message["chat"]["id"]
                    text = message.get("text", "").strip().lower()
                    user_id = message["from"]["id"]
                    username = message["from"].get("username", "N/A")
                    first_name = message["from"].get("first_name", "")
                    last_name = message["from"].get("last_name", "")
                    full_name = (first_name + " " + last_name).strip()

                    save_user_info(user_id, username, full_name)
                    # message = f"✅ Đã lưu user mới: <b>{full_name} (@{username})</b> - ID: {user_id}\n"
                    
                    # Cập nhật offset để không xử lý lặp lại
                    last_update_id = update_id + 1

                    # Xử lý lệnh
                    # if text == "/week_khcn":
                    #     # In ra tổng số nội dung tách được
                    #     # Tách nội dung theo dấu phân cách
                    #     content_list = [c.strip() for c in content_khcn.strip().split('---------------------------') if c.strip()]

                    #     # In ra tổng số nội dung tách được
                    #     print(f"🧮 Số nội dung đã tách: {len(content_list)}")

                    #     # Gửi từng phần qua Telegram
                    #     for i, item in enumerate(content_list, start=1):
                    #         content_var = f"content_{i}"
                    #         globals()[content_var] = item
                    #         message = f"{content_var}:\n{item[:4000]}"  # Giới hạn 4000 ký tự (Telegram limit)
                    #         send_telegram(message, chat_id=chat_id)
                    
                    # print(f"✅ {user_id}: {text} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                    write_log_command(f"{user_id}: {text} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                    winsound.Beep(2000, 500)  # Phát âm thanh khi nhận lệnh
                    #=========================KHCN=========================
                    if text == "/today_khcn":
                        
                        result = filter_schedule_by_date(content_khcn, mode="today")
                        if result:
                            for i, item in enumerate(result, 1):
                                send_telegram(f"/today_khcn - content_{i} - <b>Sở KHCN HP</b>\n{item[:4000]}", chat_id=chat_id)
                        else:
                            send_telegram("📭 <b>Sở KHCN HP</b> Không có công việc nào trong hôm nay.", chat_id=chat_id)
                    elif text == "/next_khcn":
                        result = filter_schedule_by_date(content_khcn, mode="next")
                        if result:
                            for i, item in enumerate(result, 1):
                                send_telegram(f"/next_khcn - content_{i} - <b>Sở KHCN HP</b>\n{item[:4000]}", chat_id=chat_id)
                        else:
                            send_telegram("📭 <b>Sở KHCN HP</b> Không có công việc sắp tới.", chat_id=chat_id)
                    elif text == "/week_khcn":
                        result = filter_schedule_by_date(content_khcn, mode="week")
                        if result:
                            for i, item in enumerate(result, 1):
                                send_telegram(f"/week_khcn - content_{i} - <b>Sở KHCN HP</b>\n{item[:4000]}", chat_id=chat_id)
                        else:
                            send_telegram("📭 <b>Sở KHCN HP</b> Không có công việc trong tuần.", chat_id=chat_id)
                    #=========================tttt=========================
                    elif text == "/today_tttt":
                        result = filter_schedule_by_date(content_tttt, mode="today")
                        if result:
                            for i, item in enumerate(result, 1):
                                send_telegram(f"/today_tttt - content_{i} - <b>Trung tâm CNTT&TT</b>\n{item[:4000]}", chat_id=chat_id)
                        else:
                            send_telegram("📭 <b>Trung tâm CNTT&TT</b> Không có công việc nào trong hôm nay.", chat_id=chat_id)
                    elif text == "/next_tttt":
                        result = filter_schedule_by_date(content_tttt, mode="next")
                        if result:
                            for i, item in enumerate(result, 1):
                                send_telegram(f"/next_tttt - content_{i} - <b>Trung tâm CNTT&TT</b> \n{item[:4000]}", chat_id=chat_id)
                        else:
                            send_telegram("📭 <b>Trung tâm CNTT&TT</b> Không có công việc sắp tới.", chat_id=chat_id)
                    elif text == "/week_tttt":
                        result = filter_schedule_by_date(content_tttt, mode="week")
                        if result:
                            for i, item in enumerate(result, 1):
                                send_telegram(f"/week_tttt - content_{i} - <b>Trung tâm CNTT&TT</b> \n{item[:4000]}", chat_id=chat_id)
                        else:
                            send_telegram("📭 <b>Trung tâm CNTT&TT</b> Không có công việc trong tuần.", chat_id=chat_id)
                    # ===================== Xử lý lệnh =====================
                    elif text.startswith("/addkeyword"):
                        parts = text.split(" ", 1)
                        if len(parts) < 2 or not parts[1].strip():
                            send_telegram("⚠️ Vui lòng nhập từ khóa sau lệnh /addkeyword", chat_id)
                            continue

                        keyword = parts[1].strip()
                        success = add_keyword_to_user(user_id, keyword)
                        if success:
                            send_telegram(f"✅ Đã thêm từ khóa: <b>{keyword}</b>", chat_id)
                        else:
                            send_telegram(f"⚠️ Từ khóa <b>{keyword}</b> đã tồn tại hoặc lỗi khi lưu.", chat_id)

                    elif text.startswith("/listkeyword"):
                        keywords = get_keywords_for_user(user_id)
                        if keywords:
                            kw_str = "\n".join(f"🔹 {kw}" for kw in keywords)
                            send_telegram(f"📌 Các từ khóa của bạn:\n\n{kw_str}", chat_id)
                        else:
                            send_telegram("📭 Bạn chưa có từ khóa nào. Dùng /addkeyword để thêm.", chat_id)
                    elif text.startswith("/removekeyword"):
                        parts = text.split(" ", 1)
                        if len(parts) < 2 or not parts[1].strip():
                            send_telegram("⚠️ Vui lòng nhập từ khóa sau lệnh /removekeyword", chat_id)
                            continue

                        keyword = parts[1].strip()
                        success = remove_keyword_from_user(user_id, keyword)
                        if success:
                            send_telegram(f"🗑 Đã xóa từ khóa: <b>{keyword}</b>", chat_id)
                        else:
                            send_telegram(f"❌ Không tìm thấy từ khóa <b>{keyword}</b> để xóa.", chat_id)
                    #= ===================== Kết thúc lệnh =====================
                    else:
                        help_msg = "\n".join([
                            "✅ <b>Hướng dẫn sử dụng:</b>\n",
                            "📅 <b>Trung tâm CNTT</b>:",
                            "• /today_tttt - Xem lịch hôm nay",
                            "• /next_tttt - Xem lịch từ nay đến cuối tuần",
                            "• /week_tttt - Xem lịch cả tuần\n",
                            "📅 <b>Sở KHCN Hải Phòng</b>:",
                            "• /today_khcn - Xem lịch hôm nay",
                            "• /next_khcn - Xem lịch từ nay đến cuối tuần",
                            "• /week_khcn - Xem lịch cả tuần\n",
                            "🔑 <b>Quản lý từ khóa:</b>",
                            "• /addkeyword &lt;từ khóa&gt; - Thêm từ khóa để theo dõi",
                            "• /removekeyword &lt;từ khóa&gt; - Xóa từ khóa",
                            "• /listkeyword - Xem danh sách từ khóa đang theo dõi"
                        ])

                        send_telegram(help_msg, chat_id=chat_id)

                        # help_msg = """✅ <b>Hướng dẫn sử dụng:</b>

                        #         📅 <b>Trung tâm CNTT</b>:
                        #         • /today_tttt - Xem lịch hôm nay
                        #         • /next_tttt - Xem lịch từ nay đến cuối tuần
                        #         • /week_tttt - Xem lịch cả tuần

                        #         📅 <b>Sở KHCN Hải Phòng</b>:
                        #         • /today_khcn - Xem lịch hôm nay
                        #         • /next_khcn - Xem lịch từ nay đến cuối tuần
                        #         • /week_khcn - Xem lịch cả tuần

                        #         🔑 <b>Quản lý từ khóa:</b>
                        #         • /addkeyword <từ khóa> - Thêm từ khóa để theo dõi
                        #         • /removekeyword <từ khóa> - Xóa từ khóa
                        #         • /listkeyword - Xem danh sách từ khóa đang theo dõi
                        #         """
                                
                        # send_telegram(help_msg, chat_id=chat_id)

        except Exception as e:
            print("❌ Lỗi:", e)
            time.sleep(5)  # đợi rồi thử lại nếu lỗi
def filter_schedule_by_date(schedule_text, mode="today"):
    today = datetime.now().date()
    today_str = today.strftime("%d/%m/%Y")
    
    content_list = [c.strip() for c in schedule_text.strip().split('---------------------------') if c.strip()]
    if mode == "week":
        return content_list  # Trả về tất cả nếu là tuần
    filtered = []

    for entry in content_list:
        # Lấy dòng chứa ngày từ entry, ví dụ: 🗓 <b>Thứ hai - 12/07/2025</b> - Sáng
        lines = entry.splitlines()
        if not lines:
            continue
        first_line = lines[0]
        
        # Tìm ngày trong dòng đó
        if " - " in first_line:
            try:
                date_part = first_line.split(" - ")[1].strip("</b>")
                date_obj = datetime.strptime(date_part, "%d/%m/%Y").date()

                if (mode == "today" and date_obj == today) or \
                   (mode == "next" and date_obj >= today):
                    filtered.append(entry)
            except:
                continue

    return filtered
def load_config(file_path="config.json"):
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                pass
    return {}
def save_config(config_dict, file_path="config.json"):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(config_dict, f, indent=2, ensure_ascii=False)
# Bắt đầu lắng nghe
def get_current_schedule_tttt(driver, json_file="schedule_tttt.json"):
    driver.get("https://qlvb.hpnet.vn/?action=230")
    time.sleep(5)
    soup = BeautifulSoup(driver.page_source, "html.parser")
    table = soup.find("table", id="tblLichCongtac")
    if not table:
        return "", "", []

    tbody = table.find("tbody")
    rows = tbody.find_all("tr")

    current_date = ""
    buoi = ""
    content_lines = []
    schedule_list = []

    for row in rows:
        cols = row.find_all("td")
        texts = [td.get_text(strip=True) for td in cols]

        if len(texts) == 1 and ("Thứ" in texts[0] or "Chủ" in texts[0]):
            current_date = texts[0]
            for i, char in enumerate(current_date):
                if char.isdigit():
                    split_index = i
                    break
            current_date_1 = current_date[:split_index].strip()
            current_date_2 = current_date[split_index:].strip()
            continue

        if len(texts) == 1 and texts[0] in ["Cả ngày", "Sáng", "Chiều"]:
            buoi = texts[0]
            continue

        if len(texts) >= 6 and any(texts[1:6]):
            time_ = texts[0]

            nd_html = str(cols[1])
            nd_soup = BeautifulSoup(nd_html, "html.parser")
            icon_tag = nd_soup.find("i", class_="fa-paperclip")
            if icon_tag:
                icon_tag.string = "📎 Tài liệu đính kèm"
            noidung = nd_soup.get_text(separator="\n", strip=True)

            chu_tri = texts[2].strip()
            thanh_phan = texts[3].strip()
            dia_diem = texts[4].strip()
            ghi_chu = texts[5].strip()

            entry = f"🗓 <b>{current_date_1} - {current_date_2}</b> - {buoi}\n"
            entry += f"🕒 {time_}\n"
            if noidung: entry += f"📌 {noidung}\n"
            if chu_tri: entry += f"👤 Chủ trì: {chu_tri}\n"
            if thanh_phan:
                entry += "➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤\n"
                entry += f"🔴 <b>{thanh_phan}</b>\n"
                entry += "➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤\n"
            if dia_diem: entry += f"📍 {dia_diem}\n"
            if ghi_chu: entry += f"📝 {ghi_chu}\n"
            entry += "---------------------------"
            content_lines.append(entry)

            item_data = {
                "date": current_date_2,
                "thu": current_date_1,
                "buoi": buoi,
                "time": time_,
                "noidung": noidung,
                "chu_tri": chu_tri,
                "thanh_phan": thanh_phan,
                "dia_diem": dia_diem,
                "ghi_chu": ghi_chu
            }

            item_data["hash"] = hashlib.md5(json.dumps(item_data, ensure_ascii=False).encode()).hexdigest()
            schedule_list.append(item_data)

    full_content = "\n".join(content_lines)
    content_md5 = hashlib.md5(full_content.encode()).hexdigest()

    # Đọc dữ liệu cũ
    old_data = {}
    if os.path.exists(json_file):
        with open(json_file, "r", encoding="utf-8") as f:
            try:
                old_data = json.load(f)
            except json.JSONDecodeError:
                old_data = {}

    old_items = old_data.get("items", [])
    changed_items = []

    def find_old_match(item):
        for old in old_items:
            if old["date"] == item["date"] and old["buoi"] == item["buoi"] and old["time"] == item["time"]:
                return old
        return None

    for item in schedule_list:
        old = find_old_match(item)
        if not old:
            changed_items.append({
                "type": "new",
                "item": item
            })
        elif old["hash"] != item["hash"]:
            # So sánh chi tiết
            diffs = {}
            for key in ["noidung", "chu_tri", "thanh_phan", "dia_diem", "ghi_chu"]:
                if old.get(key) != item.get(key):
                    diffs[key] = {
                        "old": old.get(key),
                        "new": item.get(key)
                    }
            changed_items.append({
                "type": "updated",
                "item": item,
                "old_item": old,
                "differences": diffs
            })

    # Ghi lại dữ liệu mới
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump({"items": schedule_list}, f, ensure_ascii=False, indent=2)

    return full_content, content_md5, changed_items

def get_current_schedule_khcn(driver, json_file="schedule_khcn.json"):
    driver.get("https://qlvb.hpnet.vn/?action=232")
    time.sleep(5)
    soup = BeautifulSoup(driver.page_source, "html.parser")
    table = soup.find("table", id="tblLichCongtac")
    if not table:
        return "", "", []

    tbody = table.find("tbody")
    rows = tbody.find_all("tr")

    current_date = ""
    buoi = ""
    content_lines = []
    schedule_list = []

    for row in rows:
        cols = row.find_all("td")
        texts = [td.get_text(strip=True) for td in cols]

        if len(texts) == 1 and ("Thứ" in texts[0] or "Chủ" in texts[0]):
            current_date = texts[0]
            for i, char in enumerate(current_date):
                if char.isdigit():
                    split_index = i
                    break
            current_date_1 = current_date[:split_index].strip()
            current_date_2 = current_date[split_index:].strip()
            continue

        if len(texts) == 1 and texts[0] in ["Cả ngày", "Sáng", "Chiều"]:
            buoi = texts[0]
            continue

        if len(texts) >= 6 and any(texts[1:6]):
            time_ = texts[0]

            nd_html = str(cols[1])
            nd_soup = BeautifulSoup(nd_html, "html.parser")
            icon_tag = nd_soup.find("i", class_="fa-paperclip")
            if icon_tag:
                icon_tag.string = "📎 Tài liệu đính kèm"
            noidung = nd_soup.get_text(separator="\n", strip=True)

            chu_tri = texts[2].strip()
            thanh_phan = texts[3].strip()
            dia_diem = texts[4].strip()
            ghi_chu = texts[5].strip()

            entry = f"🗓 <b>{current_date_1} - {current_date_2}</b> - {buoi}\n"
            entry += f"🕒 {time_}\n"
            if noidung: entry += f"📌 {noidung}\n"
            if chu_tri: entry += f"👤 Chủ trì: {chu_tri}\n"
            if thanh_phan:
                entry += "➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤\n"
                entry += f"🔴 <b>{thanh_phan}</b>\n"
                entry += "➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤➤\n"
            if dia_diem: entry += f"📍 {dia_diem}\n"
            if ghi_chu: entry += f"📝 {ghi_chu}\n"
            entry += "---------------------------"
            content_lines.append(entry)

            item_data = {
                "date": current_date_2,
                "thu": current_date_1,
                "buoi": buoi,
                "time": time_,
                "noidung": noidung,
                "chu_tri": chu_tri,
                "thanh_phan": thanh_phan,
                "dia_diem": dia_diem,
                "ghi_chu": ghi_chu
            }

            item_data["hash"] = hashlib.md5(json.dumps(item_data, ensure_ascii=False).encode()).hexdigest()
            schedule_list.append(item_data)

    full_content = "\n".join(content_lines)
    content_md5 = hashlib.md5(full_content.encode()).hexdigest()

    # Đọc dữ liệu cũ
    old_data = {}
    if os.path.exists(json_file):
        with open(json_file, "r", encoding="utf-8") as f:
            try:
                old_data = json.load(f)
            except json.JSONDecodeError:
                old_data = {}

    old_items = old_data.get("items", [])
    changed_items = []

    def find_old_match(item):
        for old in old_items:
            if old["noidung"] == item["noidung"] and old["date"] == item["date"]:
                return old
        return None


    for item in schedule_list:
        old = find_old_match(item)
        if not old:
            changed_items.append({
                "type": "new",
                "item": item
            })
        elif old["hash"] != item["hash"]:
            # So sánh chi tiết
            diffs = {}
            for key in ["noidung", "chu_tri", "thanh_phan", "dia_diem", "ghi_chu"]:
                if old.get(key) != item.get(key):
                    diffs[key] = {
                        "old": old.get(key),
                        "new": item.get(key)
                    }
            changed_items.append({
                "type": "updated",
                "item": item,
                "old_item": old,
                "differences": diffs
            })

    # Ghi lại dữ liệu mới
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump({"items": schedule_list}, f, ensure_ascii=False, indent=2)

    return full_content, content_md5, changed_items
def clean(text):
    """Hàm loại bỏ \n và khoảng trắng dư thừa"""
    return text.replace('\n', ' ').replace('\r', '').strip()



content_khcn = ""
content_tttt = ""
content_list_tttt = []
content_list_khcn = []
last_hash_tttt = ""
last_hash_khcn = ""
def main_loop():
    global content_tttt, content_khcn
    global content_list_tttt, content_list_khcn
    global last_hash_tttt, last_hash_khcn
    driver = webdriver.Chrome()
    driver.get("https://qlvb.hpnet.vn/style/qlvb2013/Login.aspx")

    # Đăng nhập
    driver.find_element(By.ID, "Login1_UserName").send_keys("trinhkhuyen.khcn")
    driver.find_element(By.ID, "Login1_Password").send_keys("trinKhuy3n$hpn")
    driver.find_element(By.ID, "Login1_Login").click()

    time.sleep(3)  # Đợi chuyển trang sau đăng nhập


    while True:
        try:
            content_tttt, new_hash_tttt, changes_tttt = get_current_schedule_tttt(driver)
            

            if not content_tttt:
                print("❌ Không lấy được dữ liệu lịch.")
            elif new_hash_tttt != last_hash_tttt:
                print("📢 Phát hiện thay đổi lịch công tác.")
                if changes_tttt:
                    for change in changes_tttt:
                        item = change["item"]
                        base_info = f"🗓 <b>{item['thu']} {item['date']}</b> - {item['buoi']}\n🕒 {item['time']}"

                        if change["type"] == "new":
                            msg = f"🆕 <b>Trung tâm CNTT&TT</b>\n<b>Công việc mới</b>\n{base_info}\n📌 {item['noidung']}\n{item['thanh_phan']} \n{item['dia_diem']}"
                            send_telegram(msg, chat_id=ID_ADMIN)
                            send_telegram(msg, chat_id=5918902972)

                        elif change["type"] == "updated":
                            msg = f"🔄 <b>Trung tâm CNTT&TT</b>\n<b>Công việc đã thay đổi</b>\n{base_info}"
                            for field, diff in change["differences"].items():
                                field_emoji = {
                                    "noidung": "📌 Nội dung",
                                    "chu_tri": "👤 Chủ trì",
                                    "thanh_phan": "🔴 Thành phần",
                                    "dia_diem": "📍 Địa điểm",
                                    "ghi_chu": "📝 Ghi chú"
                                }.get(field, field)

                                msg += f"\n✏️ <b>{field_emoji}:</b>\n- Trước: {diff['old']}\n- Sau:   {diff['new']}"
                            send_telegram(msg, chat_id=ID_ADMIN)
                            # send_telegram(msg, chat_id=5918902972)
                
                last_hash_tttt = new_hash_tttt
                config["last_hash_tttt"] = new_hash_tttt
                save_config(config)
            else:
                print("🔄 Không có thay đổi.")

        except Exception as e:
            print("❌ Lỗi:", e)
        #=================================================
        try:
            content_khcn, new_hash_khcn, changes_khcn = get_current_schedule_khcn(driver)

            if not content_khcn:
                print("❌ Không lấy được dữ liệu lịch.")
            elif new_hash_khcn != last_hash_khcn:
                print("📢 Phát hiện thay đổi lịch công tác KHCN.")

                # Tải danh sách người dùng và từ khóa
                with open("known_users.json", "r", encoding="utf-8") as f:
                    known_users = json.load(f)

                for change in changes_khcn:
                    item = change["item"]
                    base_info = f"🗓 <b>{item['thu']} {item['date']}</b> - {item['buoi']}\n🕒 {item['time']}"

                    # Tập hợp các field sẽ kiểm tra từ khóa
                    fields_to_check = [
                        item.get("noidung", ""),
                        item.get("chu_tri", ""),
                        item.get("thanh_phan", ""),
                        item.get("dia_diem", ""),
                        item.get("ghi_chu", "")
                    ]
                    fields_concat = " ".join(fields_to_check).lower()

                    if change["type"] == "new":
                        msg = f"🆕 <b>Sở KHCN HP</b> \n <b>Công việc mới</b>\n{base_info}\n📌 {item['noidung']}\n{item['thanh_phan']} \n{item['dia_diem']}"
                        send_telegram(msg, chat_id=ID_ADMIN)
                        # send_telegram(msg, chat_id=5918902972)

                        for user_id, info in known_users.items():
                            keywords = info.get("keyword", [])
                            # Bỏ qua nếu không có keyword hoặc toàn là ký tự trống
                            if not keywords or all(not kw.strip() for kw in keywords):
                                continue

                            for kw in keywords:
                                if kw.strip().lower() in fields_concat or kw.strip().lower() == "khcn":
                                    send_telegram(msg, chat_id=user_id)
                                    write_log_command(f"🔄 {user_id}: {kw} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                                    msg = f"{user_id}: {kw} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                                    send_telegram(msg, chat_id=ID_ADMIN)
                                    break

                    elif change["type"] == "updated":
                        msg = f"🔄<b>Sở KHCN HP</b>\n<b>Công việc đã thay đổi</b>\n{base_info}"
                        for field, diff in change["differences"].items():
                            field_emoji = {
                                "noidung": "📌 Nội dung",
                                "chu_tri": "👤 Chủ trì",
                                "thanh_phan": "🔴 Thành phần",
                                "dia_diem": "📍 Địa điểm",
                                "ghi_chu": "📝 Ghi chú"
                            }.get(field, field)

                            msg += f"\n✏️ <b>{field_emoji}:</b>\n- Trước: {diff['old']}\n- Sau:   {diff['new']}"
                        
                        send_telegram(msg, chat_id=ID_ADMIN)

                        for user_id, info in known_users.items():
                            keywords = info.get("keyword", [])
                            # Bỏ qua nếu không có keyword hoặc toàn là ký tự trống
                            if not keywords or all(not kw.strip() for kw in keywords):
                                continue

                            for kw in keywords:
                                if kw.strip().lower() in fields_concat:
                                    send_telegram(msg, chat_id=user_id)
                                    write_log_command(f"🔄 {user_id}: {kw} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                                    msg = f"{user_id}: {kw} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                                    send_telegram(msg, chat_id=ID_ADMIN)
                                    break

                # Cập nhật và lưu hash
                last_hash_khcn = new_hash_khcn
                config["last_hash_khcn"] = new_hash_khcn
                save_config(config)

            else:
                print("🔄 Không có thay đổi.")

        except Exception as e:
            print("❌ Lỗi:", e)

        #==========================
        driver.get("http://qlvb.hpnet.vn/?action=102")
        # Chờ trang load (nếu cần)
        time.sleep(5)
        # Click vào link "Tất cả"
        tat_ca_link = driver.find_element(By.XPATH, '//*[@id="divLeftMenu"]/ul/li[1]/a')
        tat_ca_link.click()
        time.sleep(10)
        # Lấy tất cả các hàng trong bảng

        # Lấy tất cả các hàng văn bản trong bảng
        rows = driver.find_elements(By.CSS_SELECTOR, "table.jtable tbody tr.jtable-data-row")

        data_list = []

        for row in rows:
            tds = row.find_elements(By.TAG_NAME, "td")
            record_key = row.get_attribute("data-record-key")  # ✅ lấy ID duy nhất
            if len(tds) >= 10:  # bắt đầu từ tds[1] => cần ít nhất 10 cột (tds[1] đến tds[9])
                data = {
                    "id": record_key,
                    "So_ky_hieu": clean(tds[1].text),
                    "Trich_yeu": clean(tds[2].text),
                    "Ngay_BH": clean(tds[3].text),
                    "CQ_ban_hanh": clean(tds[4].text),
                    "Lanh_dao": clean(tds[5].text),
                    "Chuyen_vien": clean(tds[6].text),
                    "Thoi_han": clean(tds[7].text),
                    "Trang_thai": clean(tds[8].text),
                    "Xu_ly_VB": clean(tds[9].text)
                }
                data_list.append(data)

        # Lưu ra file JSON
        with open("van_ban_day_du.json", "w", encoding="utf-8") as f:
            json.dump(data_list, f, ensure_ascii=False, indent=4)

        print("✅ Đã lưu dữ liệu vào 'van_ban_day_du.json'")
        # Ghi dữ liệu mới ra file new_data.json để so sánh
        with open("new_data.json", "w", encoding="utf-8") as f:
            json.dump(data_list, f, ensure_ascii=False, indent=4)
        # ====================== GỌI SO SÁNH VỚI DỮ LIỆU CŨ ======================
        from so_sanh_van_ban import main as so_sanh_main
        so_sanh_main()




        
        #=========================================================================
        time.sleep(300)  # chờ 5 phút


if __name__ == "__main__":
    # Khởi chạy luồng lắng nghe lệnh Telegram
    command_thread = threading.Thread(target=listen_for_commands, daemon=True)
    command_thread.start()

    config = load_config()
    last_hash_khcn = config.get("last_hash_khcn", "")
    last_hash_tttt = config.get("last_hash_tttt", "")
    # Bắt đầu luồng chính theo dõi lịch
    main_loop()

    #5918902972