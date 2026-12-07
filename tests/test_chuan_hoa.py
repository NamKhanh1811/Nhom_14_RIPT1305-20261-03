"""Kiểm thử đơn vị cho các hàm chuẩn hóa.  Chạy: python -m unittest discover tests -v"""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from etl import (LoiDuLieu, chuan_hoa_hinh_thuc, chuan_hoa_hoc_ky, chuan_hoa_ma_sv,  # noqa: E402
                 chuan_hoa_ngay, chuan_hoa_sdt, chuan_hoa_tien)

TU, DEN = date(1960, 1, 1), date(2012, 12, 31)


class TestChuanHoa(unittest.TestCase):
    def test_ma_sv(self):
        for vao in ["SV210001", "sv210001", "SV-210001", "210001", "  SV210001 "]:
            self.assertEqual(chuan_hoa_ma_sv(vao), "SV210001")
        for sai, ma in [("", "THIEU_MA_SV"), ("SV21A046", "MA_SV_SAI_DINH_DANG"),
                        ("SV2147", "MA_SV_SAI_DINH_DANG")]:
            with self.assertRaises(LoiDuLieu) as ctx:
                chuan_hoa_ma_sv(sai)
            self.assertEqual(ctx.exception.ma, ma)

    def test_ngay(self):
        for vao in ["2003-05-12", "12/05/2003", "12-05-2003", "12.05.2003", "2003/05/12"]:
            self.assertEqual(chuan_hoa_ngay(vao, TU, DEN, "ngay_sinh"), "2003-05-12")
        for sai, ma in [("31/02/2003", "NGAY_SINH_SAI_DINH_DANG"), ("abc", "NGAY_SINH_SAI_DINH_DANG"),
                        ("", "THIEU_NGAY_SINH"), ("1890-01-01", "NGAY_SINH_NGOAI_MIEN")]:
            with self.assertRaises(LoiDuLieu) as ctx:
                chuan_hoa_ngay(sai, TU, DEN, "ngay_sinh")
            self.assertEqual(ctx.exception.ma, ma)

    def test_tien(self):
        for vao in ["4500000", "4.500.000", "4,500,000 VND", "4.500.000đ"]:
            self.assertEqual(chuan_hoa_tien(vao), 4500000)
        for sai, ma in [("-500000", "SO_TIEN_KHONG_DUONG"), ("0", "SO_TIEN_KHONG_DUONG"),
                        ("năm triệu", "SO_TIEN_SAI_DINH_DANG")]:
            with self.assertRaises(LoiDuLieu) as ctx:
                chuan_hoa_tien(sai)
            self.assertEqual(ctx.exception.ma, ma)

    def test_anh_xa(self):
        self.assertEqual(chuan_hoa_hinh_thuc("Chuyển khoản"), "CHUYEN_KHOAN")
        self.assertEqual(chuan_hoa_hinh_thuc("cash"), "TIEN_MAT")
        self.assertEqual(chuan_hoa_hinh_thuc("VISA"), "THE")
        with self.assertRaises(LoiDuLieu) as ctx:
            chuan_hoa_hinh_thuc("Bitcoin")
        self.assertEqual(ctx.exception.ma, "HINH_THUC_KHONG_ANH_XA")
        for vao in ["HK1-2026", "2026-1", "1/2026", "HK1 2026", "2026.1"]:
            self.assertEqual(chuan_hoa_hoc_ky(vao), "2026-1")

    def test_sdt(self):
        self.assertEqual(chuan_hoa_sdt("+84912345678"), "0912345678")
        self.assertIsNone(chuan_hoa_sdt("12345"))


if __name__ == "__main__":
    unittest.main()
