"""
kiem_thu_xung_dot.py – kiểm thử chính sách "bảo vệ giao dịch" của bảng thanh_toan.
1. Ở NGUỒN hoc_phi_db: đổi số tiền của GD00001 (và updated_at = NOW()).
2. Chạy lại ETL thanh_toan.
   Kỳ vọng: 1 xung đột, 0 cập nhật; số tiền GD00001 trong kho KHÔNG đổi;
   etl_nhat_ky_loai có 1 dòng XUNG_DOT_GIAO_DICH; trạng thái lần chạy MOT_PHAN.
3. Khôi phục số tiền ở nguồn như cũ.
Chạy sau ít nhất một lần chay_tat_ca.py.
"""
import etl_thanh_toan
from kho_mysql import ket_noi


def tien_trong_kho():
    con = ket_noi("kho_tong_hop")
    with con.cursor() as cur:
        cur.execute("SELECT so_tien FROM thanh_toan WHERE ma_gd = 'GD00001'")
        v = cur.fetchone()["so_tien"]
    con.close()
    return v


nguon = ket_noi("hoc_phi_db")
with nguon.cursor() as cur:
    cur.execute("SELECT id, so_tien, updated_at FROM thanh_toan WHERE TRIM(ma_gd) = 'GD00001' ORDER BY id LIMIT 1")
    goc = cur.fetchone()
    cur.execute("UPDATE thanh_toan SET so_tien = '1', updated_at = NOW() WHERE TRIM(ma_gd) = 'GD00001'")
nguon.commit()

truoc = tien_trong_kho()
try:
    kq = etl_thanh_toan.chay()
finally:
    with nguon.cursor() as cur:                      # luôn khôi phục nguồn
        cur.execute("UPDATE thanh_toan SET so_tien = %s, updated_at = %s WHERE TRIM(ma_gd) = 'GD00001'",
                    (goc["so_tien"], goc["updated_at"]))
    nguon.commit()
    nguon.close()
sau = tien_trong_kho()

print(f"Số tiền GD00001 trong kho: trước = {truoc}, sau = {sau}")
print(f"xung_dot = {kq['xung_dot']}, cap_nhat = {kq['cap_nhat']}, trạng thái = {kq['trang_thai']}")
dat = truoc == sau and kq["xung_dot"] == 1 and kq["cap_nhat"] == 0
print("KẾT QUẢ:", "ĐẠT" if dat else "KHÔNG ĐẠT")
