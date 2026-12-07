"""Kiểm thử hàm chuẩn hóa của TV3.  Chạy: python -m unittest tests.test_dang_ky -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from etl import LoiDuLieu                                    # noqa: E402
from etl_dang_ky import chuan_hoa_ma_hp, chuan_hoa_so_tin_chi  # noqa: E402


class TestDangKy(unittest.TestCase):
    def test_ma_hp_hop_le(self):
        for vao in ["IT3020", "it3020", "IT 3020", "IT-3020", "  IT3020 "]:
            self.assertEqual(chuan_hoa_ma_hp(vao), "IT3020")

    def test_ma_hp_sai(self):
        for vao, ma in [("", "THIEU_MA_HP"), ("ITX020", "MA_HP_SAI_DINH_DANG"),
                        ("IT302", "MA_HP_SAI_DINH_DANG"), ("IT9999", "HP_KHONG_TON_TAI")]:
            with self.assertRaises(LoiDuLieu) as ctx:
                chuan_hoa_ma_hp(vao)
            self.assertEqual(ctx.exception.ma, ma)

    def test_tin_chi_hop_le(self):
        for vao in ["3", "03", "3 TC", "3 tín chỉ", " 3 "]:
            self.assertEqual(chuan_hoa_so_tin_chi(vao, "IT3020"), 3)

    def test_tin_chi_sai(self):
        for vao, ma in [("ba", "SO_TIN_CHI_SAI_DINH_DANG"), ("0", "SO_TIN_CHI_NGOAI_MIEN"),
                        ("7", "SO_TIN_CHI_NGOAI_MIEN"), ("4", "TIN_CHI_KHONG_KHOP")]:
            with self.assertRaises(LoiDuLieu) as ctx:
                chuan_hoa_so_tin_chi(vao, "IT3020")
            self.assertEqual(ctx.exception.ma, ma)


if __name__ == "__main__":
    unittest.main()
