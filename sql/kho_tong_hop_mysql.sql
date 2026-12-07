CREATE DATABASE IF NOT EXISTS kho_tong_hop
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE kho_tong_hop;

-- Nhật ký mỗi lần chạy (dùng chung cho 3 bảng)
CREATE TABLE IF NOT EXISTS etl_lan_chay (
  lan_chay    INT AUTO_INCREMENT PRIMARY KEY,
  bang        VARCHAR(30) NOT NULL,
  bat_dau     DATETIME    NOT NULL,
  ket_thuc    DATETIME    NULL,
  trang_thai  VARCHAR(20) NOT NULL,          -- DANG_CHAY / THANH_CONG / MOT_PHAN / CANH_BAO / THAT_BAI
  so_doc      INT NULL,                      -- số dòng Extract
  so_sach     INT NULL,                      -- số dòng qua Transform
  so_loai     INT NULL,                      -- số dòng bị loại ở Transform
  so_them     INT NULL,
  so_sua      INT NULL,
  so_giu      INT NULL,                      -- không đổi, không ghi
  so_bo_qua   INT NULL,                      -- bản nguồn cũ hơn bản trong kho
  so_xung_dot INT NULL,                      -- giao dịch đã có, nội dung khác, không ghi đè
  thong_ke    JSON        NULL
) ENGINE=InnoDB;

-- Bảng của TV2
CREATE TABLE IF NOT EXISTS sinh_vien (
  ma_sv          CHAR(8)      NOT NULL PRIMARY KEY,   -- SV + 6 số
  ho_ten         VARCHAR(100) NOT NULL,
  ngay_sinh      DATE         NOT NULL,
  email          VARCHAR(120) NOT NULL,
  so_dien_thoai  CHAR(10)     NULL,
  ma_lop         VARCHAR(20)  NULL,
  cap_nhat_nguon DATETIME     NULL,
  row_hash       CHAR(16)     NOT NULL,
  tao_luc        DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  sua_luc        DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  lan_chay_tao   INT          NOT NULL,
  lan_chay_cuoi  INT          NOT NULL
) ENGINE=InnoDB;

-- Bảng của TV1
CREATE TABLE IF NOT EXISTS thanh_toan (
  ma_gd           CHAR(7)     NOT NULL PRIMARY KEY,  -- GD + 5 số
  ma_sv           CHAR(8)     NOT NULL,
  so_tien         BIGINT      NOT NULL,
  ngay_thanh_toan DATE        NOT NULL,
  hinh_thuc       VARCHAR(20) NOT NULL,
  hoc_ky          CHAR(6)     NOT NULL,              -- 2026-1
  cap_nhat_nguon  DATETIME    NULL,
  row_hash        CHAR(16)    NOT NULL,
  tao_luc         DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  sua_luc         DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  lan_chay_tao    INT         NOT NULL,
  lan_chay_cuoi   INT         NOT NULL,
  CONSTRAINT fk_tt_sv     FOREIGN KEY (ma_sv) REFERENCES sinh_vien (ma_sv),
  CONSTRAINT ck_tt_tien   CHECK (so_tien > 0),
  CONSTRAINT ck_tt_ht     CHECK (hinh_thuc IN ('CHUYEN_KHOAN', 'TIEN_MAT', 'THE'))
) ENGINE=InnoDB;

-- Bảng của TV3 (khóa phức hợp)
CREATE TABLE IF NOT EXISTS dang_ky_hoc_phan (
  ma_sv          CHAR(8)     NOT NULL,
  ma_hp          CHAR(6)     NOT NULL,               -- 2 chữ + 4 số, vd IT3020
  hoc_ky         CHAR(6)     NOT NULL,
  ten_hp         VARCHAR(100) NOT NULL,
  so_tin_chi     TINYINT     NOT NULL,
  ngay_dang_ky   DATE        NOT NULL,
  cap_nhat_nguon DATETIME    NULL,
  row_hash       CHAR(16)    NOT NULL,
  tao_luc        DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  sua_luc        DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  lan_chay_tao   INT         NOT NULL,
  lan_chay_cuoi  INT         NOT NULL,
  PRIMARY KEY (ma_sv, ma_hp, hoc_ky),
  CONSTRAINT fk_dk_sv FOREIGN KEY (ma_sv) REFERENCES sinh_vien (ma_sv),
  CONSTRAINT ck_dk_tc CHECK (so_tin_chi BETWEEN 1 AND 6)
) ENGINE=InnoDB;

-- Nhật ký bản ghi bị loại (dùng chung)
CREATE TABLE IF NOT EXISTS etl_nhat_ky_loai (
  id          BIGINT AUTO_INCREMENT PRIMARY KEY,
  lan_chay    INT          NOT NULL,
  bang        VARCHAR(30)  NOT NULL,
  buoc        VARCHAR(20)  NULL,
  dong_nguon  INT          NULL,
  khoa        VARCHAR(60)  NULL,
  ma_loi      VARCHAR(40)  NOT NULL,
  mo_ta       VARCHAR(255) NULL,
  du_lieu_goc JSON         NULL,
  ghi_luc     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_loai_lan FOREIGN KEY (lan_chay) REFERENCES etl_lan_chay (lan_chay)
) ENGINE=InnoDB;

-- Kết quả kiểm tra chất lượng theo từng quy tắc, từng lần chạy
CREATE TABLE IF NOT EXISTS etl_chat_luong (
  id           BIGINT AUTO_INCREMENT PRIMARY KEY,
  lan_chay     INT          NOT NULL,
  bang         VARCHAR(30)  NOT NULL,
  quy_tac      VARCHAR(60)  NOT NULL,
  so_kiem_tra  INT          NOT NULL,
  so_dat       INT          NOT NULL,
  so_khong_dat INT          NOT NULL,
  kiem_tra_luc DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_cl_lan FOREIGN KEY (lan_chay) REFERENCES etl_lan_chay (lan_chay)
) ENGINE=InnoDB;

-- View khai thác: mỗi sinh viên đăng ký bao nhiêu tín chỉ, đã đóng bao nhiêu
CREATE OR REPLACE VIEW v_tong_hop_sinh_vien AS
SELECT sv.ma_sv, sv.ho_ten, sv.ma_lop,
  (SELECT COUNT(*)                     FROM dang_ky_hoc_phan d WHERE d.ma_sv = sv.ma_sv) AS so_hoc_phan,
  (SELECT COALESCE(SUM(d.so_tin_chi),0) FROM dang_ky_hoc_phan d WHERE d.ma_sv = sv.ma_sv) AS tong_tin_chi,
  (SELECT COALESCE(SUM(t.so_tien),0)    FROM thanh_toan t       WHERE t.ma_sv = sv.ma_sv) AS tong_da_dong
FROM sinh_vien sv;
