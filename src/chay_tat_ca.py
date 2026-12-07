"""chay_tat_ca.py – chạy 3 bảng đúng thứ tự: sinh_vien trước vì 2 bảng kia tham chiếu tới nó."""
import etl_sinh_vien
import etl_thanh_toan
import etl_dang_ky

if __name__ == "__main__":
    for module in (etl_sinh_vien, etl_thanh_toan, etl_dang_ky):
        module.chay()
