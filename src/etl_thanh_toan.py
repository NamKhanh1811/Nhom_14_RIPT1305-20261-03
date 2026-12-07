"""etl_thanh_toan.py – ETL bảng thanh_toan (TV1). Nguồn: MySQL hoc_phi_db.thanh_toan.
Chính sách "bao_ve": giao dịch đã vào kho thì không bị ghi đè; khác nội dung -> ghi XUNG_DOT_GIAO_DICH."""
from etl import transform_thanh_toan
from khung_etl import chay_etl
from kho_mysql import ket_noi, lay_ma_sv_trong_kho

BANG = "thanh_toan"
COT_KHOA = ["ma_gd"]
COT_DU_LIEU = ["ma_sv", "so_tien", "ngay_thanh_toan", "hinh_thuc", "hoc_ky"]


def extract() -> list:
    con = ket_noi("hoc_phi_db")
    with con.cursor() as cur:
        cur.execute("SELECT id, ma_gd, ma_sinh_vien, so_tien, ngay_thanh_toan, "
                    "hinh_thuc, hoc_ky, updated_at FROM thanh_toan ORDER BY id")
        dong = cur.fetchall()
    con.close()
    return [{"_dong_nguon": r.pop("id"), **{k: "" if v is None else str(v) for k, v in r.items()}}
            for r in dong]


def transform(tho: list, con_kho, ds_loai: list) -> list:
    # SV hợp lệ = SV đã có trong kho -> sinh_vien phải nạp trước
    return transform_thanh_toan(tho, lay_ma_sv_trong_kho(con_kho), ds_loai)


def chay():
    return chay_etl(BANG, "MYSQL_THANH_TOAN", COT_KHOA, COT_DU_LIEU, extract, transform,
                    chinh_sach="bao_ve", co_khoa_ngoai_sv=True)


if __name__ == "__main__":
    chay()
