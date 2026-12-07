"""
kiem_thu_rollback.py – kiểm thử tính nguyên tử (Atomicity) của bước Load.
Trong CÙNG một giao dịch: (1) sửa họ tên SV210001 -> UPDATE hợp lệ,
(2) chèn giao dịch GD99999 tham chiếu SV999999 -> vi phạm khóa ngoại.
Kỳ vọng: lỗi ở (2) làm hoàn tác cả (1); số dòng kho không đổi; lần chạy ghi THAT_BAI.
Chạy sau ít nhất một lần chay_tat_ca.py.
"""
from etl import bam_dong
from kho_mysql import ket_noi, bat_dau_lan_chay, ket_thuc_lan_chay, upsert


def dem(con):
    with con.cursor() as cur:
        cur.execute("SELECT (SELECT COUNT(*) FROM sinh_vien) AS sv, (SELECT COUNT(*) FROM thanh_toan) AS tt, "
                    "(SELECT ho_ten FROM sinh_vien WHERE ma_sv = 'SV210001') AS ten")
        return cur.fetchone()


con = ket_noi("kho_tong_hop")
truoc = dem(con)
lan = bat_dau_lan_chay(con, "kiem_thu_rollback")
with con.cursor() as cur:
    cur.execute("SELECT * FROM sinh_vien WHERE ma_sv = 'SV210001'")
    sv = cur.fetchone()
sv = {k: (str(v) if v is not None else None) for k, v in sv.items()}
sv["ho_ten"] = "Ten Tam Thoi De Kiem Thu"
sv["cap_nhat_nguon"] = "2099-01-01 00:00:00"
sv["row_hash"] = bam_dong(sv, ["ma_sv", "ho_ten", "ngay_sinh", "email", "so_dien_thoai", "ma_lop"])
gd = {"ma_gd": "GD99999", "ma_sv": "SV999999", "so_tien": 1000000, "ngay_thanh_toan": "2026-09-01",
      "hinh_thuc": "TIEN_MAT", "hoc_ky": "2026-1", "cap_nhat_nguon": "2026-09-01 00:00:00", "row_hash": "x"}
try:
    upsert(con, "sinh_vien", ["ma_sv"], ["ho_ten", "ngay_sinh", "email", "so_dien_thoai", "ma_lop"], [sv], lan)
    upsert(con, "thanh_toan", ["ma_gd"], ["ma_sv", "so_tien", "ngay_thanh_toan", "hinh_thuc", "hoc_ky"], [gd], lan)
    con.commit()
    print("KHÔNG ĐẠT: lẽ ra phải lỗi khóa ngoại")
except Exception as loi:
    con.rollback()
    ket_thuc_lan_chay(con, lan, "THAT_BAI", {}, {"loi": str(loi)[:200]})
    print("Lỗi như kỳ vọng:", type(loi).__name__, str(loi)[:120])
sau = dem(con)
print("Trước:", truoc)
print("Sau  :", sau)
print("KẾT QUẢ:", "ĐẠT" if truoc == sau else "KHÔNG ĐẠT")
con.close()
