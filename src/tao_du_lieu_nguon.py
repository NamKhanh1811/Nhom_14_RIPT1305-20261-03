"""
tao_du_lieu_nguon.py
--------------------
Sinh dữ liệu cho HAI NGUỒN khác định dạng:

  1. data/sinh_vien.csv          – danh sách sinh viên (file CSV do phòng Đào tạo xuất)
  2. data/thanh_toan_mysql.sql   – script tạo CSDL MySQL `hoc_phi_db`, bảng `thanh_toan`
  3. data/sinh_vien_dot2.csv     – lô dữ liệu cập nhật (dùng cho lần chạy thứ 3,
                                   minh họa chính sách cập nhật)

Dữ liệu được sinh CÓ CHỦ ĐÍCH gồm 3 nhóm:
  - hợp lệ (nhưng định dạng không đồng nhất: mã SV viết hoa/thường, có gạch, ngày nhiều kiểu)
  - sai định dạng / sai nghiệp vụ (ngày 31/02, email hỏng, số tiền âm, SV không tồn tại...)
  - trùng lặp (trùng hoàn toàn, trùng khóa nhưng khác nội dung, nghi trùng giao dịch)

Chạy:  python src/tao_du_lieu_nguon.py
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(2026)
GOC = Path(__file__).resolve().parent.parent
DATA = GOC / "data"
DATA.mkdir(exist_ok=True)

HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng", "Bùi", "Đỗ"]
DEM = ["Văn", "Thị", "Minh", "Ngọc", "Đức", "Thanh", "Quang", "Thu", "Hải", "Gia"]
TEN = ["An", "Bình", "Chi", "Dũng", "Giang", "Hà", "Hùng", "Khánh", "Linh", "Long",
       "Mai", "Nam", "Phương", "Quân", "Sơn", "Trang", "Tuấn", "Vy", "Yến", "Đạt"]
LOP = ["CNTT01", "CNTT02", "HTTT01", "KHMT01", "ATTT01"]
KHONG_DAU = str.maketrans("àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ",
                          "aaaaaaaaaaaaaaaaaeeeeeeeeeeeiiiiiooooooooooooooooouuuuuuuuuuuyyyyyd")


def bo_dau(s: str) -> str:
    return s.lower().translate(KHONG_DAU)


def ma_sv_lon_xon(so: int) -> str:
    """Viết cùng một mã SV theo nhiều kiểu khác nhau như dữ liệu thực tế."""
    goc = f"SV{so:06d}"
    kieu = random.choice(["chuan", "thuong", "gach", "chi_so", "khoang_trang"])
    return {"chuan": goc, "thuong": goc.lower(), "gach": f"SV-{so:06d}",
            "chi_so": f"{so:06d}", "khoang_trang": f"  {goc} "}[kieu]


def ngay_lon_xon(d: date) -> str:
    """Cùng một ngày nhưng ghi theo nhiều định dạng."""
    kieu = random.choice(["iso", "vn_gach_cheo", "vn_gach_ngang", "vn_cham", "iso_cheo"])
    return {"iso": d.strftime("%Y-%m-%d"), "vn_gach_cheo": d.strftime("%d/%m/%Y"),
            "vn_gach_ngang": d.strftime("%d-%m-%Y"), "vn_cham": d.strftime("%d.%m.%Y"),
            "iso_cheo": d.strftime("%Y/%m/%d")}[kieu]


# ---------------------------------------------------------------- SINH VIÊN (CSV)
COT_SV = ["ma_sv", "ho_ten", "ngay_sinh", "email", "so_dien_thoai", "lop", "cap_nhat_luc"]
sinh_vien = []          # bản ghi "đúng" để dùng lại khi sinh thanh toán
dong_csv = []

for i in range(1, 46):                                   # 45 SV hợp lệ
    so = 210000 + i
    ho, dem, ten = random.choice(HO), random.choice(DEM), random.choice(TEN)
    ho_ten = f"{ho} {dem} {ten}"
    ns = date(2002, 1, 1) + timedelta(days=random.randint(0, 1100))
    email = f"{bo_dau(ten)}.{bo_dau(ho)}{so}@student.edu.vn"
    sdt = "0" + str(random.choice([3, 7, 8, 9])) + "".join(random.choices("0123456789", k=8))
    if random.random() < 0.3:
        sdt = "+84" + sdt[1:]                            # định dạng quốc tế
    if random.random() < 0.3:
        ho_ten = "  " + ho_ten.upper() + " "             # chữ hoa, thừa khoảng trắng
    sinh_vien.append(so)
    dong_csv.append([ma_sv_lon_xon(so), ho_ten, ngay_lon_xon(ns),
                     email.upper() if random.random() < 0.2 else email,
                     sdt, random.choice(LOP), "2026-09-01 08:00:00"])

# --- Bản ghi SAI định dạng / sai nghiệp vụ (mỗi dòng 1 lỗi khác nhau)
dong_csv += [
    ["SV21A046", "Lê Văn Lỗi", "2003-04-05", "loi.le@student.edu.vn", "0912345678", "CNTT01", "2026-09-01 08:00:00"],   # mã SV có chữ
    ["SV2147", "Trần Mã Ngắn", "2003-04-05", "ngan@student.edu.vn", "0912345679", "CNTT01", "2026-09-01 08:00:00"],      # mã SV thiếu số
    ["", "Không Có Mã", "2003-01-01", "khongma@student.edu.vn", "0912345680", "HTTT01", "2026-09-01 08:00:00"],          # thiếu mã
    ["SV210049", "Phạm Ngày Sai", "31/02/2003", "ngaysai@student.edu.vn", "0912345681", "KHMT01", "2026-09-01 08:00:00"],  # ngày không tồn tại
    ["SV210050", "Vũ Ngày Chữ", "mười hai/5/2003", "ngaychu@student.edu.vn", "0912345682", "KHMT01", "2026-09-01 08:00:00"],  # ngày là chữ
    ["SV210051", "Đỗ Quá Tuổi", "1890-01-01", "quatuoi@student.edu.vn", "0912345683", "ATTT01", "2026-09-01 08:00:00"],   # ngày ngoài miền giá trị
    ["SV210052", "Bùi Email Hỏng", "2003-06-07", "emailhong@@student", "0912345684", "ATTT01", "2026-09-01 08:00:00"],    # email sai
    ["SV210053", "", "2003-06-08", "khongten@student.edu.vn", "0912345685", "CNTT02", "2026-09-01 08:00:00"],             # thiếu họ tên
]

# --- Bản ghi TRÙNG LẶP
dong_csv += [
    list(dong_csv[0]),                                                         # trùng hoàn toàn dòng 1
    list(dong_csv[4]),                                                         # trùng hoàn toàn dòng 5
    [f"sv-{210003:06d}", dong_csv[2][1], dong_csv[2][2], dong_csv[2][3],
     dong_csv[2][4], dong_csv[2][5], dong_csv[2][6]],                          # trùng sau chuẩn hóa mã (viết khác)
    [f"SV{210010:06d}", dong_csv[9][1], dong_csv[9][2],
     "email.moi.210010@student.edu.vn", dong_csv[9][4], dong_csv[9][5],
     "2026-09-15 10:30:00"],                                                   # trùng khóa, khác nội dung, MỚI hơn -> giữ
    [f"SV{210020:06d}", dong_csv[19][1], dong_csv[19][2],
     "email.cu.210020@student.edu.vn", dong_csv[19][4], "CNTT99",
     "2026-08-01 07:00:00"],                                                   # trùng khóa, khác nội dung, CŨ hơn -> loại
]

with open(DATA / "sinh_vien.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(COT_SV)
    w.writerows(dong_csv)

# ---------------------------------------------------------------- THANH TOÁN (MySQL)
HINH_THUC_THO = ["Chuyển khoản", "CK", "chuyen khoan", "BANK", "Tiền mặt", "TM", "cash", "Thẻ", "VISA", "card"]
HOC_KY_THO = ["HK1-2026", "2026-1", "1/2026", "HK1 2026", "2026.1"]
gd = []
for k in range(1, 56):                                   # 55 giao dịch hợp lệ
    so = random.choice(sinh_vien)
    tien = random.choice([4500000, 5250000, 6000000, 7800000, 3000000])
    ngay = date(2026, 8, 15) + timedelta(days=random.randint(0, 45))
    tien_tho = random.choice([str(tien), f"{tien:,}".replace(",", "."), f"{tien:,} VND", f"{tien:,}đ"])
    gd.append([f"GD{k:05d}", ma_sv_lon_xon(so), tien_tho, ngay_lon_xon(ngay),
               random.choice(HINH_THUC_THO), random.choice(HOC_KY_THO), "2026-10-01 09:00:00"])

gd += [
    ["GD00056", "SV210002", "-500000", "2026-09-01", "CK", "HK1-2026", "2026-10-01 09:00:00"],      # tiền âm
    ["GD00057", "SV210003", "năm triệu", "2026-09-02", "CK", "HK1-2026", "2026-10-01 09:00:00"],   # tiền là chữ
    ["GD00058", "SV999999", "4500000", "2026-09-03", "TM", "HK1-2026", "2026-10-01 09:00:00"],     # SV không tồn tại (mồ côi)
    ["GD00059", "SV210004", "4500000", "2026-13-45", "TM", "HK1-2026", "2026-10-01 09:00:00"],     # ngày sai
    ["GD00060", "SV210005", "4500000", "2030-01-01", "TM", "HK1-2026", "2026-10-01 09:00:00"],     # ngày ở tương lai
    ["GD00061", "SV210006", "4500000", "2026-09-04", "Bitcoin", "HK1-2026", "2026-10-01 09:00:00"],  # hình thức không ánh xạ được
    ["GD00062", "SV210049", "4500000", "2026-09-05", "CK", "HK1-2026", "2026-10-01 09:00:00"],     # SV bị loại ở nguồn CSV
    ["",        "SV210007", "4500000", "2026-09-06", "CK", "HK1-2026", "2026-10-01 09:00:00"],     # thiếu mã GD
]
gd += [
    list(gd[0]),                                                                                  # trùng hoàn toàn
    [" gd00002 "] + gd[1][1:],                                                                    # trùng sau chuẩn hóa mã GD
    ["GD00003", gd[2][1], "9999000", gd[2][3], gd[2][4], gd[2][5], "2026-10-05 14:00:00"],       # trùng khóa, bản MỚI hơn -> giữ
    ["GD00070", gd[3][1], gd[3][2], gd[3][3], gd[3][4], gd[3][5], gd[3][6]],                      # khác mã GD nhưng y hệt nội dung -> nghi trùng
]

DDL_MYSQL = """-- ==========================================================
-- Nguồn 2: CSDL MySQL của hệ thống thu học phí (hệ thống cũ)
-- Lưu ý: so_tien, ngay_thanh_toan để kiểu VARCHAR vì hệ thống cũ
-- cho nhập tự do -> đây chính là nguyên nhân dữ liệu bẩn.
-- Chạy:  mysql -u root -p < data/thanh_toan_mysql.sql
-- ==========================================================
CREATE DATABASE IF NOT EXISTS hoc_phi_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE hoc_phi_db;
DROP TABLE IF EXISTS thanh_toan;
CREATE TABLE thanh_toan (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    ma_gd            VARCHAR(20),
    ma_sinh_vien     VARCHAR(20),
    so_tien          VARCHAR(30),
    ngay_thanh_toan  VARCHAR(20),
    hinh_thuc        VARCHAR(30),
    hoc_ky           VARCHAR(20),
    updated_at       DATETIME
);
"""


def sql_str(v):
    return "'" + str(v).replace("'", "''") + "'"


with open(DATA / "thanh_toan_mysql.sql", "w", encoding="utf-8") as f:
    f.write(DDL_MYSQL)
    f.write("INSERT INTO thanh_toan (ma_gd, ma_sinh_vien, so_tien, ngay_thanh_toan, hinh_thuc, hoc_ky, updated_at) VALUES\n")
    f.write(",\n".join("(" + ", ".join(sql_str(v) for v in r) + ")" for r in gd) + ";\n")

# ---------------------------------------------------------------- LÔ CẬP NHẬT (lần chạy 3)
# Giữ nguyên toàn bộ file gốc + 2 SV mới + 1 SV đổi email (bản mới hơn)
dot2 = [list(r) for r in dong_csv]
dot2 += [
    ["SV210101", "Ngô Thị Mới", "15/03/2004", "moi1@student.edu.vn", "0901111222", "CNTT01", "2026-11-10 08:00:00"],
    ["SV210102", "Lý Văn Mới", "2004-07-20", "moi2@student.edu.vn", "0901111333", "HTTT01", "2026-11-10 08:00:00"],
    ["SV210001", dong_csv[0][1], dong_csv[0][2], "da.doi.email@student.edu.vn", dong_csv[0][4], dong_csv[0][5],
     "2026-11-10 08:00:00"],
]
with open(DATA / "sinh_vien_dot2.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(COT_SV)
    w.writerows(dot2)

print(f"sinh_vien.csv      : {len(dong_csv)} bản ghi")
print(f"thanh_toan (MySQL) : {len(gd)} bản ghi")
print(f"sinh_vien_dot2.csv : {len(dot2)} bản ghi")
