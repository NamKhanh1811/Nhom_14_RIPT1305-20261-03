USE kho_tong_hop;

-- 1. Duy nhất: khóa trùng (phải = 0) và email trùng
SELECT 'sinh_vien' AS bang, COUNT(*) AS so_khoa_trung FROM
  (SELECT ma_sv FROM sinh_vien GROUP BY ma_sv HAVING COUNT(*) > 1) a
UNION ALL SELECT 'thanh_toan', COUNT(*) FROM
  (SELECT ma_gd FROM thanh_toan GROUP BY ma_gd HAVING COUNT(*) > 1) b
UNION ALL SELECT 'dang_ky_hoc_phan', COUNT(*) FROM
  (SELECT ma_sv FROM dang_ky_hoc_phan GROUP BY ma_sv, ma_hp, hoc_ky HAVING COUNT(*) > 1) c;
SELECT email, COUNT(*) AS so_sv FROM sinh_vien GROUP BY email HAVING COUNT(*) > 1;

-- 2. Nhất quán: bản ghi mồ côi
SELECT 'thanh_toan' AS bang, COUNT(*) AS mo_coi
FROM thanh_toan t LEFT JOIN sinh_vien s ON s.ma_sv = t.ma_sv WHERE s.ma_sv IS NULL
UNION ALL
SELECT 'dang_ky_hoc_phan', COUNT(*)
FROM dang_ky_hoc_phan d LEFT JOIN sinh_vien s ON s.ma_sv = d.ma_sv WHERE s.ma_sv IS NULL;

-- 3. Hợp lệ: đúng mẫu
SELECT
  (SELECT COUNT(*) FROM sinh_vien        WHERE ma_sv  COLLATE utf8mb4_bin NOT REGEXP '^SV[0-9]{6}$')        AS ma_sv_sai,
  (SELECT COUNT(*) FROM thanh_toan       WHERE ma_gd  COLLATE utf8mb4_bin NOT REGEXP '^GD[0-9]{5}$')        AS ma_gd_sai,
  (SELECT COUNT(*) FROM dang_ky_hoc_phan WHERE ma_hp  COLLATE utf8mb4_bin NOT REGEXP '^[A-Z]{2}[0-9]{4}$') AS ma_hp_sai,
  (SELECT COUNT(*) FROM dang_ky_hoc_phan WHERE hoc_ky NOT REGEXP '^[0-9]{4}-[1-3]$')                        AS hoc_ky_sai,
  (SELECT COUNT(*) FROM thanh_toan       WHERE so_tien <= 0)                                                 AS so_tien_sai;

-- 4. Đầy đủ
SELECT ROUND(100 * COUNT(so_dien_thoai) / COUNT(*), 1) AS phan_tram_co_sdt FROM sinh_vien;

-- 5. Lịch sử chạy và đối soát số lượng (so_doc = so_sach + so_loai)
SELECT lan_chay, bang, trang_thai, so_doc, so_sach, so_loai, so_them, so_sua, so_giu, so_bo_qua, so_xung_dot,
       (so_doc = so_sach + so_loai) AS doi_soat_ok, bat_dau, ket_thuc
FROM etl_lan_chay ORDER BY lan_chay;

-- 5b. Kết quả kiểm tra chất lượng theo quy tắc
SELECT lan_chay, bang, quy_tac, so_kiem_tra, so_dat, so_khong_dat
FROM etl_chat_luong ORDER BY lan_chay, bang, quy_tac;

-- 6. Nhật ký loại theo bảng và mã lỗi
SELECT lan_chay, bang, ma_loi, COUNT(*) AS so_dong
FROM etl_nhat_ky_loai GROUP BY lan_chay, bang, ma_loi ORDER BY lan_chay, bang, so_dong DESC;
