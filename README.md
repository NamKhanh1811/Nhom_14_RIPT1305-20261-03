# ETL Chủ đề 02 – Đồng bộ & chuẩn hóa dữ liệu Sinh viên, Thanh toán, Đăng ký học phần

Nguồn: `data/sinh_vien.csv` (CSV) · MySQL `hoc_phi_db.thanh_toan` · MySQL `dao_tao_db.dang_ky`
Đích: MySQL `kho_tong_hop` (sinh_vien, thanh_toan, dang_ky_hoc_phan, etl_lan_chay, etl_nhat_ky_loai)

## Cài đặt
```bash
pip install -r requirements.txt
mysql -u root -p --default-character-set=utf8mb4 < data/thanh_toan_mysql.sql
mysql -u root -p --default-character-set=utf8mb4 < data/dang_ky_mysql.sql
mysql -u root -p --default-character-set=utf8mb4 < sql/kho_tong_hop_mysql.sql
copy .env.example .env               # rồi sửa MYSQL_PASSWORD trong .env (không đưa .env lên GitHub)
```

## Chạy
```bash
python src/chay_tat_ca.py                      # lượt 1
python src/chay_tat_ca.py                      # lượt 2 – phải ra them_moi = 0
set ETL_CSV_SINH_VIEN=data/sinh_vien_dot2.csv
python src/chay_tat_ca.py                      # lượt 3 – minh họa chính sách cập nhật
python src/kiem_thu_xung_dot.py                # kiểm thử không ghi đè giao dịch thanh toán
python src/kiem_thu_rollback.py                # kiểm thử rollback
python -m unittest discover tests -v           # kiểm thử đơn vị
```
Kiểm tra chất lượng bằng SQL: xem `sql/kiem_tra_chat_luong.sql`.

| Tệp | Vai trò |
|---|---|
| src/cau_hinh.py | Đọc thông tin kết nối từ biến môi trường / tệp .env |
| src/etl.py | Thư viện: data mapping, hàm chuẩn hóa, kiểm tra, khử trùng |
| src/kho_mysql.py | Kết nối, UPSERT theo chính sách, nhật ký lần chạy, bản ghi bị loại, chất lượng |
| src/khung_etl.py | Khung điều phối chung E → T → L → Q cho mọi bảng, ghi etl.log |
| src/etl_sinh_vien.py / etl_thanh_toan.py / etl_dang_ky.py | ETL từng bảng |
| src/chay_tat_ca.py | Điều phối 3 bảng theo thứ tự |
| src/kiem_thu_rollback.py | Kiểm thử hoàn tác giao dịch |
| src/kiem_thu_xung_dot.py | Kiểm thử chính sách không ghi đè giao dịch |
| src/tao_du_lieu_nguon.py, tao_du_lieu_dang_ky.py | Sinh dữ liệu nguồn |
