"""
etl.py – THƯ VIỆN DÙNG CHUNG của quy trình ETL:
  1. Data Mapping (ánh xạ cột, ánh xạ giá trị)
  2. Hàm chuẩn hóa từng trường (mã SV, ngày, tiền, hình thức, học kỳ, ...)
  3. Extract tệp CSV sinh viên
  4. Transform sinh viên, thanh toán; khử trùng; ghi bản ghi bị loại
  7. Tiện ích ghi kết quả từng bước ra CSV
Phần nạp vào MySQL nằm ở kho_mysql.py; khung điều phối nằm ở khung_etl.py.
"""
from __future__ import annotations

import csv
import hashlib
import json
import logging
import os
import re
import unicodedata
from datetime import date, datetime
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
# "Hôm nay" của quy trình: mặc định là ngày chạy thật; đặt ETL_NGAY_CHAY=YYYY-MM-DD
# để cố định khi cần tái lập đúng một kết quả cũ.
NGAY_CHAY = date.fromisoformat(os.getenv("ETL_NGAY_CHAY", date.today().isoformat()))

# =============================================================================
# 1. DATA MAPPING – ánh xạ cột nguồn -> cột đích, và ánh xạ giá trị
# =============================================================================
MAP_COT_SINH_VIEN = {        # cột CSV       -> cột kho
    "ma_sv": "ma_sv",
    "ho_ten": "ho_ten",
    "ngay_sinh": "ngay_sinh",
    "email": "email",
    "so_dien_thoai": "so_dien_thoai",
    "lop": "ma_lop",
    "cap_nhat_luc": "cap_nhat_nguon",
}
MAP_COT_THANH_TOAN = {       # cột MySQL     -> cột kho
    "ma_gd": "ma_gd",
    "ma_sinh_vien": "ma_sv",
    "so_tien": "so_tien",
    "ngay_thanh_toan": "ngay_thanh_toan",
    "hinh_thuc": "hinh_thuc",
    "hoc_ky": "hoc_ky",
    "updated_at": "cap_nhat_nguon",
}
MAP_HINH_THUC = {            # giá trị thô (đã bỏ dấu, viết thường) -> mã chuẩn
    "chuyen khoan": "CHUYEN_KHOAN", "ck": "CHUYEN_KHOAN", "bank": "CHUYEN_KHOAN",
    "tien mat": "TIEN_MAT", "tm": "TIEN_MAT", "cash": "TIEN_MAT",
    "the": "THE", "visa": "THE", "card": "THE",
}
DINH_DANG_NGAY = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y/%m/%d"]  # ưu tiên kiểu VN dd/mm

# =============================================================================
# 2. HÀM CHUẨN HÓA
# =============================================================================
RE_MA_SV = re.compile(r"^SV\d{6}$")
RE_EMAIL = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")


class LoiDuLieu(ValueError):
    """Lỗi kèm mã lỗi để ghi nhật ký."""
    def __init__(self, ma: str, mo_ta: str):
        super().__init__(mo_ta)
        self.ma = ma


def bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s).replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def chuan_hoa_ma_sv(gia_tri: str) -> str:
    """'  sv-210001 ' / '210001' / 'SV210001' -> 'SV210001'."""
    s = re.sub(r"[\s\-_.]", "", (gia_tri or "")).upper()
    if not s:
        raise LoiDuLieu("THIEU_MA_SV", "Thiếu mã sinh viên")
    if s.isdigit():
        s = "SV" + s
    if not RE_MA_SV.match(s):
        raise LoiDuLieu("MA_SV_SAI_DINH_DANG", f"Mã SV '{gia_tri}' không theo mẫu SV + 6 chữ số")
    return s


def chuan_hoa_ngay(gia_tri: str, tu: date, den: date, ten: str) -> str:
    s = (gia_tri or "").strip()
    if not s:
        raise LoiDuLieu(f"THIEU_{ten.upper()}", f"Thiếu {ten}")
    for fmt in DINH_DANG_NGAY:
        try:
            d = datetime.strptime(s, fmt).date()
            break
        except ValueError:
            continue
    else:
        raise LoiDuLieu(f"{ten.upper()}_SAI_DINH_DANG", f"{ten} '{s}' không đọc được / không tồn tại")
    if not (tu <= d <= den):
        raise LoiDuLieu(f"{ten.upper()}_NGOAI_MIEN", f"{ten} {d} nằm ngoài khoảng {tu}..{den}")
    return d.isoformat()                                   # chuẩn ISO 8601: YYYY-MM-DD


def chuan_hoa_ho_ten(s: str) -> str:
    s = " ".join((s or "").split())
    if not s:
        raise LoiDuLieu("THIEU_HO_TEN", "Thiếu họ tên")
    return s.title()


def chuan_hoa_email(s: str) -> str:
    s = (s or "").strip().lower()
    if not RE_EMAIL.match(s):
        raise LoiDuLieu("EMAIL_SAI", f"Email '{s}' không hợp lệ")
    return s


def chuan_hoa_sdt(s: str) -> str | None:
    s = re.sub(r"\D", "", s or "")
    if s.startswith("84"):
        s = "0" + s[2:]
    return s if re.fullmatch(r"0\d{9}", s) else None      # SĐT sai -> để NULL, không loại bản ghi


def chuan_hoa_tien(s: str) -> int:
    t = re.sub(r"(?i)vn[dđ]|đ|\s", "", s or "").replace(".", "").replace(",", "")
    if not re.fullmatch(r"-?\d+", t):
        raise LoiDuLieu("SO_TIEN_SAI_DINH_DANG", f"Số tiền '{s}' không phải số")
    v = int(t)
    if v <= 0:
        raise LoiDuLieu("SO_TIEN_KHONG_DUONG", f"Số tiền {v} phải > 0")
    return v


def chuan_hoa_hinh_thuc(s: str) -> str:
    k = bo_dau((s or "").strip()).lower()
    if k not in MAP_HINH_THUC:
        raise LoiDuLieu("HINH_THUC_KHONG_ANH_XA", f"Hình thức '{s}' không có trong bảng ánh xạ")
    return MAP_HINH_THUC[k]


def chuan_hoa_hoc_ky(s: str) -> str:
    """'HK1-2026', '1/2026', '2026.1', 'HK1 2026' -> '2026-1'."""
    so = re.findall(r"\d+", s or "")
    nam = next((x for x in so if len(x) == 4), None)
    ky = next((x for x in so if len(x) == 1), None)
    if not nam or ky not in {"1", "2", "3"}:
        raise LoiDuLieu("HOC_KY_SAI", f"Học kỳ '{s}' không hợp lệ")
    return f"{nam}-{ky}"


def bam_dong(d: dict, cot: list[str]) -> str:
    """row_hash: dấu vân tay nội dung để biết bản ghi có thay đổi hay không."""
    return hashlib.sha256("|".join(str(d.get(c)) for c in cot).encode()).hexdigest()[:16]


# =============================================================================
# 3. EXTRACT
# =============================================================================
def extract_sinh_vien(duong_dan: Path) -> list[dict]:
    with open(duong_dan, encoding="utf-8-sig", newline="") as f:
        return [{"_dong_nguon": i, **r} for i, r in enumerate(csv.DictReader(f), start=2)]


# =============================================================================
# 4. TRANSFORM
# =============================================================================
COT_HASH_SV = ["ma_sv", "ho_ten", "ngay_sinh", "email", "so_dien_thoai", "ma_lop"]
COT_HASH_TT = ["ma_gd", "ma_sv", "so_tien", "ngay_thanh_toan", "hinh_thuc", "hoc_ky"]


def ghi_loai(ds_loai, nguon, buoc, ban_ghi, ma_loi, mo_ta, khoa=None):
    ds_loai.append({
        "nguon": nguon, "buoc": buoc, "dong_nguon": ban_ghi.get("_dong_nguon"),
        "khoa": khoa or "", "ma_loi": ma_loi, "mo_ta": mo_ta,
        "du_lieu_goc": json.dumps({k: v for k, v in ban_ghi.items() if not k.startswith("_")}, ensure_ascii=False),
    })


def khu_trung(ds: list[dict], khoa: str, nguon: str, ds_loai: list) -> list[dict]:
    """
    Khử trùng lặp theo khóa định danh:
      - cùng khóa, cùng row_hash      -> TRUNG_HOAN_TOAN, giữ 1 bản
      - cùng khóa, khác nội dung      -> giữ bản có cap_nhat_nguon MỚI NHẤT,
                                         bản còn lại ghi TRUNG_KHOA_BAN_CU
    """
    giu: dict[str, dict] = {}
    for r in ds:
        k = r[khoa]
        if k not in giu:
            giu[k] = r
            continue
        cu = giu[k]
        if r["row_hash"] == cu["row_hash"]:
            ghi_loai(ds_loai, nguon, "T-khu_trung", r["_tho"], "TRUNG_HOAN_TOAN",
                     f"Trùng hoàn toàn với dòng nguồn {cu['_dong_nguon']}", k)
            continue
        moi, bo = (r, cu) if r["cap_nhat_nguon"] >= cu["cap_nhat_nguon"] else (cu, r)
        giu[k] = moi
        ghi_loai(ds_loai, nguon, "T-khu_trung", bo["_tho"], "TRUNG_KHOA_BAN_CU",
                 f"Trùng khóa {k}; giữ dòng {moi['_dong_nguon']} (cập nhật {moi['cap_nhat_nguon']})", k)
    return list(giu.values())


def transform_sinh_vien(tho: list[dict], ds_loai: list) -> list[dict]:
    sach = []
    for r in tho:
        try:
            d = {
                "ma_sv": chuan_hoa_ma_sv(r.get("ma_sv")),
                "ho_ten": chuan_hoa_ho_ten(r.get("ho_ten")),
                "ngay_sinh": chuan_hoa_ngay(r.get("ngay_sinh"), date(1960, 1, 1), date(2012, 12, 31), "ngay_sinh"),
                "email": chuan_hoa_email(r.get("email")),
                "so_dien_thoai": chuan_hoa_sdt(r.get("so_dien_thoai")),
                "ma_lop": (r.get("lop") or "").strip().upper() or None,
                "cap_nhat_nguon": (r.get("cap_nhat_luc") or "").strip(),
            }
        except LoiDuLieu as e:
            ghi_loai(ds_loai, "CSV_SINH_VIEN", "T-kiem_tra", r, e.ma, str(e), (r.get("ma_sv") or "").strip())
            continue
        d["row_hash"] = bam_dong(d, COT_HASH_SV)
        d["_dong_nguon"], d["_tho"] = r["_dong_nguon"], r
        sach.append(d)
    return khu_trung(sach, "ma_sv", "CSV_SINH_VIEN", ds_loai)


def transform_thanh_toan(tho: list[dict], ma_sv_hop_le: set[str], ds_loai: list) -> list[dict]:
    sach = []
    for r in tho:
        try:
            ma_gd = re.sub(r"\s", "", r.get("ma_gd") or "").upper()
            if not re.fullmatch(r"GD\d{5}", ma_gd):
                raise LoiDuLieu("MA_GD_SAI", f"Mã giao dịch '{r.get('ma_gd')}' thiếu hoặc sai mẫu GD + 5 số")
            d = {
                "ma_gd": ma_gd,
                "ma_sv": chuan_hoa_ma_sv(r.get("ma_sinh_vien")),
                "so_tien": chuan_hoa_tien(r.get("so_tien")),
                "ngay_thanh_toan": chuan_hoa_ngay(r.get("ngay_thanh_toan"), date(2020, 1, 1), NGAY_CHAY, "ngay_thanh_toan"),
                "hinh_thuc": chuan_hoa_hinh_thuc(r.get("hinh_thuc")),
                "hoc_ky": chuan_hoa_hoc_ky(r.get("hoc_ky")),
                "cap_nhat_nguon": (r.get("updated_at") or "").strip(),
            }
            # Toàn vẹn tham chiếu: SV phải tồn tại (trong lô này hoặc đã có trong kho)
            if d["ma_sv"] not in ma_sv_hop_le:
                raise LoiDuLieu("SV_KHONG_TON_TAI", f"Mã SV {d['ma_sv']} không có trong danh sách sinh viên hợp lệ")
        except LoiDuLieu as e:
            ghi_loai(ds_loai, "MYSQL_THANH_TOAN", "T-kiem_tra", r, e.ma, str(e), (r.get("ma_gd") or "").strip())
            continue
        d["row_hash"] = bam_dong(d, COT_HASH_TT)
        d["_dong_nguon"], d["_tho"] = r["_dong_nguon"], r
        sach.append(d)

    sach = khu_trung(sach, "ma_gd", "MYSQL_THANH_TOAN", ds_loai)

    # Nghi trùng: khác mã GD nhưng cùng (SV, số tiền, ngày, hình thức, học kỳ)
    # -> không nạp, đưa vào nhật ký để kế toán đối soát thủ công
    da_thay: dict[tuple, str] = {}
    ket_qua = []
    for d in sorted(sach, key=lambda x: x["ma_gd"]):
        dau_van = (d["ma_sv"], d["so_tien"], d["ngay_thanh_toan"], d["hinh_thuc"], d["hoc_ky"])
        if dau_van in da_thay:
            ghi_loai(ds_loai, "MYSQL_THANH_TOAN", "T-khu_trung", d["_tho"], "NGHI_TRUNG_GIAO_DICH",
                     f"Nội dung trùng giao dịch {da_thay[dau_van]} – cần đối soát thủ công", d["ma_gd"])
            continue
        da_thay[dau_van] = d["ma_gd"]
        ket_qua.append(d)
    return ket_qua


# =============================================================================
# 7. TIỆN ÍCH GHI FILE TỪNG BƯỚC
# =============================================================================
def ghi_csv(duong_dan: Path, ds: list[dict]):
    ds = [{k: v for k, v in r.items() if k != "_tho"} for r in ds]
    cot = list(ds[0].keys()) if ds else ["(trong)"]
    with open(duong_dan, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cot)
        w.writeheader()
        w.writerows(ds)


