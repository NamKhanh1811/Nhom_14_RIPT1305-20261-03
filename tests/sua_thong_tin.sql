UPDATE dao_tao_db.dang_ky SET ngay_dang_ky = '2026-08-30', updated_at = NOW() WHERE id = 10;
INSERT INTO dao_tao_db.dang_ky (ma_sinh_vien, ma_hoc_phan, ten_hoc_phan, so_tin_chi, hoc_ky, ngay_dang_ky, updated_at)
VALUES ('SV210045', 'IT3100', 'Lập trình Python', '2', 'HK1-2026', '2026-08-30', NOW());