SELECT bang, ma_loi, COUNT(*) AS so_dong
FROM kho_tong_hop.etl_nhat_ky_loai
WHERE lan_chay IN (1, 2, 3)
GROUP BY bang, ma_loi ORDER BY bang, so_dong DESC;