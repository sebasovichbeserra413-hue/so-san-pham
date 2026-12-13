"""Thử nhanh không cần Google Sheet: tìm & tải video Rednote thật -> dựng -> (tùy chọn) đăng thử 1 Reel.

Dùng để kiểm tra các khâu điều khiển trình duyệt trên máy thật trước khi chạy cả hệ thống.
Kết quả nằm ở du_lieu/thu_nhanh/.
"""
from __future__ import annotations

import copy
from pathlib import Path

from . import dung_video, facebook, rednote
from .kho import VID_DA_GAN, VID_MOI, KhoCucBo
from .noi_dung import tao_noi_dung
from .tienich import DU_LIEU, KhoaTienTrinh, NhatKy
from .trinh_duyet import mo
from .tu_khoa import sinh_tu_khoa, tach_tu_khoa


def chay(cfg: dict, ngach: str, ten_sp: str, tu_khoa: str = "", so: int = 2, page_id: str = "") -> list[Path]:
    nk = NhatKy()
    thu_muc = DU_LIEU / "thu_nhanh"
    kho = KhoCucBo(thu_muc / "sheet")
    kho.khoi_tao()
    cfg = copy.deepcopy(cfg)
    # thử nghiệm: nới tiêu chí để dễ ra kết quả
    cfg["rednote"]["so_ngay_moi"] = max(int(cfg["rednote"]["so_ngay_moi"]), 90)
    cfg["rednote"]["luot_thich_min"] = min(int(cfg["rednote"]["luot_thich_min"]), 30)
    tk = tach_tu_khoa(tu_khoa) or (sinh_tu_khoa(ten_sp, ngach) if ten_sp.strip()
                                   else list((cfg["rednote"].get("tu_khoa_ngach") or {}).get(ngach, [])))
    nk.tin("thu_nhanh", f"Ngách {ngach} · {('sản phẩm ' + repr(ten_sp)) if ten_sp.strip() else 'chỉ video'}"
                        f" · từ khóa Rednote: {', '.join(tk)}")

    ket_qua: list[Path] = []
    with KhoaTienTrinh(), mo(cfg) as ctx:
        n = rednote.tim_video(ctx, kho, cfg, nk, [{"Mã SP": "THU", "Ngách": ngach, "tu_khoa": tk, "can": so}])
        if n == 0:
            nk.loi("thu_nhanh", "Không tải được video nào. Kiểm tra: đã đăng nhập Rednote trong cửa sổ của công cụ "
                                "chưa? Xem ảnh trong du_lieu/anh_loi")
        video = [v for v in kho.doc("VIDEO_NGUON") if v.get("Trạng thái") == VID_MOI][:so]
        for i, v in enumerate(video, 1):
            nd = tao_noi_dung(ten_sp.strip(), ngach, v["Mã video"])
            ra = thu_muc / f"thu_{v['Mã video'][:8]}.mp4"
            try:
                dung_video.dung(Path(v["File gốc"]), ra, nd["Tiêu đề video"], nd["Lời bình"], cfg)
            except Exception as e:
                nk.loi("thu_nhanh", f"Dựng video {i} lỗi: {e}")
                continue
            kho.sua("VIDEO_NGUON", "Mã video", {v["Mã video"]: {"Trạng thái": VID_DA_GAN}})
            (ra.with_suffix(".txt")).write_text(
                f"NGUỒN: {v['Link Rednote']}\nTIÊU ĐỀ GỐC: {v.get('Tiêu đề', '')}\n\n"
                f"LỜI BÌNH: {nd['Lời bình']}\n\nCAPTION:\n{nd['Caption']}\n", encoding="utf-8")
            nk.tin("thu_nhanh", f"✅ Video {i}: {ra}\n   Nguồn: {v['Link Rednote']}\n   Caption: {nd['Caption'].splitlines()[0]}")
            ket_qua.append((ra, nd))
        if page_id and ket_qua:
            ra, nd = ket_qua[0]
            nk.tin("thu_nhanh", f"Đang đăng thử 1 Reel lên Trang {page_id} ...")
            try:
                facebook.dang_reel(ctx, page_id, str(ra.resolve()), nd["Caption"])
                nk.tin("thu_nhanh", "✅ Đã đăng thử. Mở Trang trên Facebook để kiểm tra.")
            except Exception as e:
                nk.loi("thu_nhanh", f"Đăng thử lỗi: {e}")
    nk.tin("thu_nhanh", f"Xong: {len(ket_qua)} video trong {thu_muc}")
    return [r for r, _ in ket_qua]
