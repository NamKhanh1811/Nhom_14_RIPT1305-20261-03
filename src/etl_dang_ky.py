"""etl_dang_ky.py – ETL bảng dang_ky_hoc_phan (TV3)."""
import re
from datetime import date

from etl import (NGAY_CHAY, LoiDuLieu, bam_dong, chuan_hoa_hoc_ky, chuan_hoa_ma_sv,
                 chuan_hoa_ngay, ghi_loai, khu_trung)
from khung_etl import chay_etl
from kho_mysql import ket_noi, lay_ma_sv_trong_kho

BANG = "dang_ky_hoc_phan"
NGUON = "MYSQL_DANG_KY"
COT_KHOA = ["ma_sv", "ma_hp", "hoc_ky"]
COT_DU_LIEU = ["ten_hp", "so_tin_chi", "ngay_dang_ky"]

# Danh mục học phần chuẩn: mã -> (tên chuẩn, số tín chỉ)
DANH_MUC_HP = {
    "IT3020": ("Cơ sở dữ liệu", 3), "IT3090": ("Kho dữ liệu", 3), "IT3100": ("Lập trình Python", 2),
    "IT4030": ("Phân tích dữ liệu", 3), "MI2020": ("Xác suất thống kê", 3), "IT3040": ("Mạng máy tính", 3),
}


def chuan_hoa_ma_hp(gia_tri: str) -> str:
    """'it3020', 'IT 3020', 'IT-3020 ' -> 'IT3020'; phải có trong danh mục."""
    s = re.sub(r"[\s\-_.]", "", gia_tri or "").upper()
    if not s:
        raise LoiDuLieu("THIEU_MA_HP", "Thiếu mã học phần")
    if not re.fullmatch(r"[A-Z]{2}\d{4}", s):
        raise LoiDuLieu("MA_HP_SAI_DINH_DANG", f"Mã HP '{gia_tri}' không theo mẫu 2 chữ + 4 số")
    if s not in DANH_MUC_HP:
        raise LoiDuLieu("HP_KHONG_TON_TAI", f"Mã HP {s} không có trong danh mục")
    return s


def chuan_hoa_so_tin_chi(gia_tri: str, ma_hp: str) -> int:
    """'3', '03', '3 TC', '3 tín chỉ' -> 3; trong 1..6 và khớp danh mục."""
    m = re.fullmatch(r"\s*(\d+)\s*(tc|tín chỉ|tin chi)?\s*", (gia_tri or "").lower())
    if not m:
        raise LoiDuLieu("SO_TIN_CHI_SAI_DINH_DANG", f"Số tín chỉ '{gia_tri}' không phải số")
    tc = int(m.group(1))
    if not 1 <= tc <= 6:
        raise LoiDuLieu("SO_TIN_CHI_NGOAI_MIEN", f"Số tín chỉ {tc} ngoài khoảng 1..6")
    if tc != DANH_MUC_HP[ma_hp][1]:
        raise LoiDuLieu("TIN_CHI_KHONG_KHOP", f"{ma_hp} có {DANH_MUC_HP[ma_hp][1]} TC, nguồn ghi {tc}")
    return tc


def extract() -> list:
    con = ket_noi("dao_tao_db")
    with con.cursor() as cur:
        cur.execute("SELECT id, ma_sinh_vien, ma_hoc_phan, ten_hoc_phan, so_tin_chi, hoc_ky, "
                    "ngay_dang_ky, updated_at FROM dang_ky ORDER BY id")
        dong = cur.fetchall()
    con.close()
    return [{"_dong_nguon": r.pop("id"), **{k: "" if v is None else str(v) for k, v in r.items()}}
            for r in dong]


def transform(tho: list, con_kho, ds_loai: list) -> list:
    ma_sv_hop_le = lay_ma_sv_trong_kho(con_kho)
    sach = []
    for r in tho:
        try:
            ma_hp = chuan_hoa_ma_hp(r.get("ma_hoc_phan"))
            d = {
                "ma_sv": chuan_hoa_ma_sv(r.get("ma_sinh_vien")),
                "ma_hp": ma_hp,
                "hoc_ky": chuan_hoa_hoc_ky(r.get("hoc_ky")),
                "ten_hp": DANH_MUC_HP[ma_hp][0],              # lấy tên chuẩn từ danh mục
                "so_tin_chi": chuan_hoa_so_tin_chi(r.get("so_tin_chi"), ma_hp),
                "ngay_dang_ky": chuan_hoa_ngay(r.get("ngay_dang_ky"), date(2020, 1, 1), NGAY_CHAY, "ngay_dang_ky"),
                "cap_nhat_nguon": (r.get("updated_at") or "").strip(),
            }
            if d["ma_sv"] not in ma_sv_hop_le:
                raise LoiDuLieu("SV_KHONG_TON_TAI", f"Mã SV {d['ma_sv']} chưa có trong kho")
        except LoiDuLieu as e:
            ghi_loai(ds_loai, NGUON, "T-kiem_tra", r, e.ma, str(e), (r.get("ma_sinh_vien") or "").strip())
            continue
        d["row_hash"] = bam_dong(d, COT_KHOA + COT_DU_LIEU)
        d["khoa"] = f"{d['ma_sv']}|{d['ma_hp']}|{d['hoc_ky']}"   # khóa phức hợp gộp 1 chuỗi cho khu_trung
        d["_dong_nguon"], d["_tho"] = r["_dong_nguon"], r
        sach.append(d)
    return khu_trung(sach, "khoa", NGUON, ds_loai)
def chay():
    return chay_etl(BANG, NGUON, COT_KHOA, COT_DU_LIEU, extract, transform,
                    chinh_sach="ghi_de", co_khoa_ngoai_sv=True)


if __name__ == "__main__":
    chay()
