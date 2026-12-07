"""
khung_etl.py – khung điều phối DÙNG CHUNG cho mọi bảng: E -> T -> L -> Q.
Mỗi tệp etl_<bang>.py chỉ khai báo cột, hàm extract(), hàm transform() rồi gọi chay_etl().
"""
import json
import logging
from typing import Callable

from etl import GOC, ghi_csv
from kho_mysql import (ket_noi, bat_dau_lan_chay, ket_thuc_lan_chay, upsert, ghi_nhat_ky_loai,
                       dem_trung_khoa, dem_mo_coi, ghi_chat_luong)


def _logger(thu_muc, bang):
    log = logging.getLogger(f"etl.{bang}")
    log.handlers.clear()
    log.setLevel(logging.INFO)
    log.propagate = False
    for h in (logging.StreamHandler(), logging.FileHandler(thu_muc / "etl.log", encoding="utf-8")):
        h.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
        log.addHandler(h)
    return log


def chay_etl(bang: str, nguon: str, cot_khoa: list, cot_du_lieu: list,
             extract: Callable[[], list], transform: Callable[[list, object, list], list],
             chinh_sach: str = "ghi_de", co_khoa_ngoai_sv: bool = False) -> dict:
    con = ket_noi("kho_tong_hop")
    lan = bat_dau_lan_chay(con, bang)
    thu_muc = GOC / "output" / bang / f"lan_chay_{lan:02d}"
    thu_muc.mkdir(parents=True, exist_ok=True)
    log = _logger(thu_muc, bang)
    try:
        # ---------------- E: đọc nguyên trạng, lưu bản sao
        tho = extract()
        ghi_csv(thu_muc / "01_extract.csv", tho)
        log.info("[E] lần %d: đọc %d dòng từ %s", lan, len(tho), nguon)

        # ---------------- T: chuẩn hóa, kiểm tra, khử trùng
        ds_loai: list = []
        sach = transform(tho, con, ds_loai)
        so_loai_t = len(ds_loai)
        ghi_csv(thu_muc / "02_transform.csv", sach)
        log.info("[T] sạch %d, bị loại %d", len(sach), so_loai_t)

        # ---------------- L: một giao dịch duy nhất
        tk = upsert(con, bang, cot_khoa, cot_du_lieu, sach, lan, chinh_sach, ds_loai, nguon)
        ghi_nhat_ky_loai(con, lan, bang, ds_loai)
        con.commit()
        ghi_csv(thu_muc / "03_ban_ghi_bi_loai.csv", ds_loai)        # gồm cả xung đột phát hiện khi nạp
        (thu_muc / "04_ket_qua_nap.json").write_text(json.dumps(tk, indent=2), encoding="utf-8")
        log.info("[L] %s", tk)

        # ---------------- Q: kiểm tra chất lượng sau nạp
        trung = dem_trung_khoa(con, bang, cot_khoa)
        quy_tac = [
            ("doi_soat_so_luong", len(tho), len(sach), so_loai_t),
            ("khoa_duy_nhat_trong_kho", len(sach), len(sach), trung),
        ]
        mo_coi = dem_mo_coi(con, bang) if co_khoa_ngoai_sv else 0
        if co_khoa_ngoai_sv:
            quy_tac.append(("toan_ven_tham_chieu_sinh_vien", len(sach), len(sach), mo_coi))
        if chinh_sach == "bao_ve":
            quy_tac.append(("khong_ghi_de_giao_dich", len(sach), len(sach) - tk["xung_dot"], tk["xung_dot"]))
        ghi_chat_luong(con, lan, bang, quy_tac)
        cl = {"doc_vao": len(tho), "sach": len(sach), "bi_loai": so_loai_t,
              "doi_soat_ok": len(tho) == len(sach) + so_loai_t,
              "trung_khoa_trong_kho": trung, "mo_coi": mo_coi}
        cl["DAT"] = cl["doi_soat_ok"] and trung == 0 and mo_coi == 0
        (thu_muc / "05_chat_luong.json").write_text(json.dumps(cl, indent=2), encoding="utf-8")

        if not cl["DAT"]:
            trang_thai = "CANH_BAO"            # kho có vấn đề chất lượng, cần xem ngay
        elif so_loai_t or tk["xung_dot"]:
            trang_thai = "MOT_PHAN"            # nạp xong nhưng có bản ghi không được chấp nhận
        else:
            trang_thai = "THANH_CONG"
        ket_thuc_lan_chay(con, lan, trang_thai, {**cl, **tk}, {"nap": tk, "chat_luong": cl})
        log.info("[Q] %s – trạng thái %s", "ĐẠT" if cl["DAT"] else "KHÔNG ĐẠT", trang_thai)
        return {"lan": lan, "trang_thai": trang_thai, **tk, **cl}
    except Exception:
        con.rollback()
        ket_thuc_lan_chay(con, lan, "THAT_BAI", {}, {})
        log.exception("Lần %d thất bại – đã rollback toàn bộ bước nạp", lan)
        raise
    finally:
        con.close()
