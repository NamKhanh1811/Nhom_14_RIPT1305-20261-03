USE kho_tong_hop;
SELECT 'sinh_vien' AS bang, COUNT(*) AS so_khoa_trung FROM
  (SELECT ma_sv FROM sinh_vien GROUP BY ma_sv HAVING COUNT(*) > 1) a
UNION ALL SELECT 'thanh_toan', COUNT(*) FROM
  (SELECT ma_gd FROM thanh_toan GROUP BY ma_gd HAVING COUNT(*) > 1) b
UNION ALL SELECT 'dang_ky_hoc_phan', COUNT(*) FROM
  (SELECT ma_sv FROM dang_ky_hoc_phan GROUP BY ma_sv, ma_hp, hoc_ky HAVING COUNT(*) > 1) c;