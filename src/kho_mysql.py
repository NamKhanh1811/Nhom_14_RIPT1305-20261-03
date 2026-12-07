"""
kho_mysql.py – các hàm dùng chung để làm việc với kho_tong_hop trên MySQL:
kết nối, ghi nhật ký lần chạy, UPSERT theo chính sách, ghi bản ghi bị loại,
ghi kết quả kiểm tra chất lượng.
"""
import json

import pymysql

from cau_hinh import MYSQL
from etl import ghi_loai


def ket_noi(ten_csdl: str):
    """Mở kết nối tới một CSDL; mọi dòng trả về dạng dict; tự quản lý giao dịch."""
    return pymysql.connect(database=ten_csdl, autocommit=False,
                           cursorclass=pymysql.cursors.DictCursor, **MYSQL)


# --------------------------------------------------------------- nhật ký lần chạy
def bat_dau_lan_chay(con, bang: str) -> int:
    """Ghi 1 dòng DANG_CHAY vào etl_lan_chay và commit NGAY (trước giao dịch nạp),
    để nếu nạp thất bại thì lịch sử lần chạy vẫn còn."""
    with con.cursor() as cur:
        cur.execute("INSERT INTO etl_lan_chay (bang, bat_dau, trang_thai) "
                    "VALUES (%s, NOW(), 'DANG_CHAY')", (bang,))
        lan = cur.lastrowid
    con.commit()
    return lan


def ket_thuc_lan_chay(con, lan: int, trang_thai: str, so: dict, thong_ke: dict):
    """Ghi trạng thái cuối và các bộ đếm (cột riêng, dễ truy vấn) + chi tiết dạng JSON."""
    with con.cursor() as cur:
        cur.execute(
            "UPDATE etl_lan_chay SET ket_thuc = NOW(), trang_thai = %s, "
            "so_doc = %s, so_sach = %s, so_loai = %s, so_them = %s, so_sua = %s, "
            "so_giu = %s, so_bo_qua = %s, so_xung_dot = %s, thong_ke = %s WHERE lan_chay = %s",
            (trang_thai, so.get("doc_vao"), so.get("sach"), so.get("bi_loai"), so.get("them_moi"),
             so.get("cap_nhat"), so.get("khong_doi"), so.get("bo_qua_ban_cu"), so.get("xung_dot"),
             json.dumps(thong_ke, ensure_ascii=False, default=str), lan))
    con.commit()


# --------------------------------------------------------------- nạp dữ liệu
def upsert(con, bang: str, cot_khoa: list, cot_du_lieu: list, ds: list, lan: int,
           chinh_sach: str = "ghi_de", ds_loai: list | None = None, nguon: str = "") -> dict:
    """
    So sánh từng bản ghi sạch với kho rồi quyết định:
      khóa chưa có                          -> THÊM MỚI
      khóa có, row_hash giống               -> GIỮ NGUYÊN (không ghi)
      khóa có, hash khác:
        chinh_sach = "ghi_de"  (dữ liệu danh mục: sinh viên, đăng ký)
            nguồn mới hơn hoặc bằng         -> CẬP NHẬT (SCD Type 1)
            nguồn cũ hơn                    -> BỎ QUA bản cũ
        chinh_sach = "bao_ve"  (dữ liệu giao dịch tài chính: thanh toán)
                                            -> XUNG ĐỘT: không ghi đè, ghi vào nhật ký loại
    Ghi bằng INSERT ... ON DUPLICATE KEY UPDATE (an toàn hơn kiểu "kiểm tra rồi INSERT").
    KHÔNG commit ở đây: hàm gọi commit một lần cho cả bước nạp.
    """
    tk = {"them_moi": 0, "cap_nhat": 0, "khong_doi": 0, "bo_qua_ban_cu": 0, "xung_dot": 0}
    cot_ghi = cot_khoa + cot_du_lieu + ["cap_nhat_nguon", "row_hash", "lan_chay_tao", "lan_chay_cuoi"]
    cot_sua = cot_du_lieu + ["cap_nhat_nguon", "row_hash", "lan_chay_cuoi"]   # lan_chay_tao giữ nguyên
    sql = (f"INSERT INTO {bang} ({', '.join(cot_ghi)}) "
           f"VALUES ({', '.join(['%s'] * len(cot_ghi))}) "
           f"ON DUPLICATE KEY UPDATE {', '.join(f'{c} = VALUES({c})' for c in cot_sua)}")
    with con.cursor() as cur:
        cur.execute(f"SELECT {', '.join(cot_khoa)}, row_hash, cap_nhat_nguon FROM {bang}")
        hien_co = {tuple(str(r[c]) for c in cot_khoa): (r["row_hash"], r["cap_nhat_nguon"])
                   for r in cur.fetchall()}
        for d in ds:
            khoa = tuple(str(d[c]) for c in cot_khoa)
            moc_moi = d.get("cap_nhat_nguon") or None
            if khoa in hien_co:
                hash_cu, moc_cu = hien_co[khoa]
                if hash_cu == d["row_hash"]:
                    tk["khong_doi"] += 1
                    continue
                if chinh_sach == "bao_ve":
                    tk["xung_dot"] += 1
                    if ds_loai is not None:
                        ghi_loai(ds_loai, nguon, "L-nap", d.get("_tho", d), "XUNG_DOT_GIAO_DICH",
                                 f"{'|'.join(khoa)} đã có trong kho với nội dung khác; không ghi đè",
                                 "|".join(khoa))
                    continue
                if moc_cu and moc_moi and str(moc_moi) < str(moc_cu):
                    tk["bo_qua_ban_cu"] += 1
                    continue
                tk["cap_nhat"] += 1
            else:
                tk["them_moi"] += 1
            cur.execute(sql, [d[c] for c in cot_khoa + cot_du_lieu] + [moc_moi, d["row_hash"], lan, lan])
    return tk


def ghi_nhat_ky_loai(con, lan: int, bang: str, ds_loai: list):
    if not ds_loai:
        return
    with con.cursor() as cur:
        cur.executemany(
            "INSERT INTO etl_nhat_ky_loai (lan_chay, bang, buoc, dong_nguon, khoa, ma_loi, mo_ta, du_lieu_goc) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            [(lan, bang, r["buoc"], r["dong_nguon"], str(r["khoa"])[:60], r["ma_loi"],
              r["mo_ta"][:255], r["du_lieu_goc"]) for r in ds_loai])


# --------------------------------------------------------------- kiểm tra chất lượng
def dem(con, sql: str) -> int:
    with con.cursor() as cur:
        cur.execute(sql)
        return list(cur.fetchone().values())[0]


def dem_trung_khoa(con, bang: str, cot_khoa: list) -> int:
    return dem(con, f"SELECT COUNT(*) AS n FROM (SELECT 1 FROM {bang} "
                    f"GROUP BY {', '.join(cot_khoa)} HAVING COUNT(*) > 1) t")


def dem_mo_coi(con, bang: str) -> int:
    """Số dòng của bảng tham chiếu tới sinh viên không tồn tại."""
    return dem(con, f"SELECT COUNT(*) AS n FROM {bang} x LEFT JOIN sinh_vien s "
                    f"ON s.ma_sv = x.ma_sv WHERE s.ma_sv IS NULL")


def ghi_chat_luong(con, lan: int, bang: str, ket_qua: list):
    """ket_qua: list (quy_tac, so_kiem_tra, so_dat, so_khong_dat) -> bảng etl_chat_luong."""
    with con.cursor() as cur:
        cur.executemany(
            "INSERT INTO etl_chat_luong (lan_chay, bang, quy_tac, so_kiem_tra, so_dat, so_khong_dat) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            [(lan, bang, q, n, d, k) for q, n, d, k in ket_qua])
    con.commit()


def lay_ma_sv_trong_kho(con) -> set:
    """Dùng cho kiểm tra toàn vẹn tham chiếu của thanh_toan và dang_ky_hoc_phan."""
    with con.cursor() as cur:
        cur.execute("SELECT ma_sv FROM sinh_vien")
        return {r["ma_sv"] for r in cur.fetchall()}
