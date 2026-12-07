"""etl_sinh_vien.py – ETL bảng sinh_vien (TV2). Nguồn: tệp CSV."""
import os

from etl import GOC, extract_sinh_vien, transform_sinh_vien
from khung_etl import chay_etl

BANG = "sinh_vien"
COT_KHOA = ["ma_sv"]
COT_DU_LIEU = ["ho_ten", "ngay_sinh", "email", "so_dien_thoai", "ma_lop"]
# Mặc định đọc sinh_vien.csv; lượt 3 đặt biến môi trường ETL_CSV_SINH_VIEN=data/sinh_vien_dot2.csv
TEP_CSV = GOC / os.getenv("ETL_CSV_SINH_VIEN", "data/sinh_vien.csv")


def extract() -> list:
    return extract_sinh_vien(TEP_CSV)


def transform(tho: list, con_kho, ds_loai: list) -> list:
    return transform_sinh_vien(tho, ds_loai)


def chay():
    return chay_etl(BANG, "CSV_SINH_VIEN", COT_KHOA, COT_DU_LIEU, extract, transform,
                    chinh_sach="ghi_de")


if __name__ == "__main__":
    chay()
