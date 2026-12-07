"""
tao_du_lieu_dang_ky.py – sinh nguồn thứ 3: CSDL MySQL dao_tao_db, bảng dang_ky.
Kết quả: data/dang_ky_mysql.sql  (nạp bằng Workbench hoặc: mysql -u root -p < data/dang_ky_mysql.sql)
Chạy:    python src/tao_du_lieu_dang_ky.py
"""
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(2027)
GOC = Path(__file__).resolve().parent.parent

HOC_PHAN = {  # mã chuẩn: (tên, số tín chỉ)
    "IT3020": ("Cơ sở dữ liệu", 3), "IT3090": ("Kho dữ liệu", 3), "IT3100": ("Lập trình Python", 2),
    "IT4030": ("Phân tích dữ liệu", 3), "MI2020": ("Xác suất thống kê", 3), "IT3040": ("Mạng máy tính", 3),
}
HK_THO = ["HK1-2026", "2026-1", "1/2026", "HK1 2026", "2026.1"]
LUC = "2026-08-20 10:00:00"


def ma_hp_lon_xon(ma):
    return random.choice([ma, ma.lower(), f"{ma[:2]} {ma[2:]}", f"{ma[:2]}-{ma[2:]}"])


def tc_lon_xon(tc):
    return random.choice([str(tc), f"0{tc}", f"{tc} TC", f"{tc} tín chỉ"])


def ngay_lon_xon(d):
    return d.strftime(random.choice(["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"]))


dong = []
cap = set()
while len(dong) < 48:                                     # 48 đăng ký hợp lệ
    sv = 210000 + random.randint(1, 45)
    hp = random.choice(list(HOC_PHAN))
    if (sv, hp) in cap:
        continue
    cap.add((sv, hp))
    ten, tc = HOC_PHAN[hp]
    ngay = date(2026, 8, 1) + timedelta(days=random.randint(0, 20))
    dong.append([f"SV{sv}", ma_hp_lon_xon(hp), ten, tc_lon_xon(tc), random.choice(HK_THO), ngay_lon_xon(ngay), LUC])

dong.append(["SV210001", "IT3020", "Cơ sở dữ liệu", "3", "HK2-2025", "15/01/2026", LUC])  # học lại kỳ khác: HỢP LỆ

dong += [  # 9 dòng SAI
    ["SV210002", "ITX020", "Cơ sở dữ liệu", "3", "HK1-2026", "05/08/2026", LUC],      # mã HP sai mẫu
    ["SV210003", "IT9999", "Học phần lạ", "3", "HK1-2026", "05/08/2026", LUC],        # HP không có trong danh mục
    ["SV210004", "IT3020", "Cơ sở dữ liệu", "0", "HK1-2026", "05/08/2026", LUC],      # tín chỉ = 0
    ["SV210005", "IT3090", "Kho dữ liệu", "ba", "HK1-2026", "05/08/2026", LUC],       # tín chỉ là chữ
    ["SV210006", "IT3100", "Lập trình Python", "4", "HK1-2026", "05/08/2026", LUC],  # tín chỉ không khớp danh mục
    ["SV210007", "IT4030", "Phân tích dữ liệu", "3", "HK1-2026", "32/08/2026", LUC], # ngày không tồn tại
    ["SV210008", "MI2020", "Xác suất thống kê", "3", "HK5-2026", "05/08/2026", LUC], # học kỳ sai
    ["SV999999", "IT3040", "Mạng máy tính", "3", "HK1-2026", "05/08/2026", LUC],     # SV không tồn tại
    ["", "IT3040", "Mạng máy tính", "3", "HK1-2026", "05/08/2026", LUC],             # thiếu mã SV
]

g = dong[0]
ma_g = g[1].replace(" ", "").replace("-", "").upper()
dong += [  # 5 dòng TRÙNG
    list(dong[0]),                                                                       # trùng hoàn toàn
    [dong[1][0], ma_hp_lon_xon(dong[1][1].replace(" ", "").replace("-", "").upper()) + "  ",
     dong[1][2], dong[1][3], dong[1][4], dong[1][5], LUC],                               # trùng sau chuẩn hóa
    [dong[2][0], dong[2][1], dong[2][2], dong[2][3], dong[2][4], "21/08/2026", "2026-08-25 09:00:00"],  # bản MỚI hơn -> giữ
    [dong[3][0], dong[3][1], dong[3][2], dong[3][3], dong[3][4], "01/07/2026", "2026-07-01 09:00:00"],  # bản CŨ hơn -> loại
    [dong[4][0].lower(), dong[4][1], dong[4][2], dong[4][3], dong[4][4], dong[4][5], LUC],             # mã SV viết thường
]


def s(v):
    return "'" + str(v).replace("'", "''") + "'"


sql = """-- Nguồn 3: CSDL đào tạo, bảng đăng ký học phần (hệ thống cũ, nhập tự do)
CREATE DATABASE IF NOT EXISTS dao_tao_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE dao_tao_db;
DROP TABLE IF EXISTS dang_ky;
CREATE TABLE dang_ky (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  ma_sinh_vien  VARCHAR(20),
  ma_hoc_phan   VARCHAR(20),
  ten_hoc_phan  VARCHAR(100),
  so_tin_chi    VARCHAR(20),
  hoc_ky        VARCHAR(20),
  ngay_dang_ky  VARCHAR(20),
  updated_at    DATETIME
);
INSERT INTO dang_ky (ma_sinh_vien, ma_hoc_phan, ten_hoc_phan, so_tin_chi, hoc_ky, ngay_dang_ky, updated_at) VALUES
""" + ",\n".join("(" + ", ".join(s(v) for v in r) + ")" for r in dong) + ";\n"
(GOC / "data").mkdir(exist_ok=True)
(GOC / "data" / "dang_ky_mysql.sql").write_text(sql, encoding="utf-8")
print(f"Đã ghi data/dang_ky_mysql.sql: {len(dong)} bản ghi")
