"""Bước 5 + cơ chế sàng lọc: nhập báo cáo Shopee theo Sub_ID, xếp loại trang, tổng hợp báo cáo ca."""
from __future__ import annotations

import shutil
from datetime import date, timedelta

from .kho import (LINK_CHO_DUYET, LINK_DA_GAN, TT_CHO_DUYET, TT_CHO_DUNG, TT_CHO_VIDEO, TT_DA_DANG, TT_LOI,
                  TT_QUA_HAN, TT_SAN_SANG, TT_THIEU_VIDEO, TT_TRANG_DUNG, TT_TRANG_HOAT_DONG, TT_TRANG_LOAI,
                  TT_TRANG_UU_TIEN, VID_DA_GAN, VID_MOI)
from .shopee import doc_bang, tim_cot
from .tienich import bay_gio, chuoi_gio, doc_gio, duong_dan, so_luot, so_tien

COT_BC = {
    "sub": ["Sub_id1", "Sub_id", "Sub ID", "SubID"],
    "ngay": ["Thời gian đặt hàng", "Thời gian nhấp", "Thời gian click", "Order Time", "Click Time", "Ngày", "Date"],
    "don": ["ID đơn hàng", "Mã đơn hàng", "Order ID", "Order id"],
    "doanh_thu": ["Giá trị đơn hàng", "Giá trị mua", "Order Amount", "Purchase Value"],
    "hh": ["Hoa hồng ròng tiếp thị liên kết", "Tổng hoa hồng", "Hoa hồng", "Net Commission", "Commission"],
    "click": ["Số lượt nhấp", "Lượt nhấp", "Số click", "Clicks"],
}


def _sub(v) -> str:
    """Shopee nối các sub_id bằng dấu '-': lấy phần đầu tiên khác rỗng."""
    for p in str(v or "").split("-"):
        if p.strip():
            return p.strip().upper()
    return ""


def _ngay(v) -> str:
    if hasattr(v, "date"):
        return v.date().isoformat()
    t = doc_gio(str(v)[:19])
    return t.date().isoformat() if t else ""


def nhap_bao_cao_shopee(kho, cfg, nk) -> int:
    d = duong_dan(cfg["shopee"]["thu_muc_bao_cao"])
    d.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in d.iterdir() if p.suffix.lower() in (".xlsx", ".csv"))
    gop: dict[str, dict] = {}
    for f in files:
        bang = doc_bang(f)
        if not bang:
            continue
        cot = {k: tim_cot(list(bang[0].keys()), v, chi_chinh_xac=(k == "click")) for k, v in COT_BC.items()}
        if not cot["sub"] or not cot["ngay"]:
            nk.canh("bao_cao_shopee", f"{f.name}: không thấy cột Sub_id/Thời gian. Cột: {list(bang[0].keys())[:15]}")
            continue
        la_file_click = bool(cot["click"]) or not cot["don"]  # không có cột đơn hàng: mỗi dòng là 1 lượt nhấp
        don_da_dem: set = set()
        for r in bang:
            sub, ngay = _sub(r.get(cot["sub"])), _ngay(r.get(cot["ngay"]))
            if not sub or not ngay:
                continue
            g = gop.setdefault(f"{ngay}|{sub}", {"Khóa": f"{ngay}|{sub}", "Ngày": ngay, "Sub_ID": sub})
            g["Nguồn file"] = f.name
            if cot["don"] and not cot["click"]:
                ma_don = r.get(cot["don"])
                if (ngay, sub, ma_don) not in don_da_dem:
                    don_da_dem.add((ngay, sub, ma_don))
                    g["Đơn"] = g.get("Đơn", 0) + 1
                g["Doanh thu"] = g.get("Doanh thu", 0) + (so_tien(r.get(cot["doanh_thu"])) or 0)
                g["Hoa hồng"] = g.get("Hoa hồng", 0) + (so_tien(r.get(cot["hh"])) or 0)
            elif la_file_click:
                g["Click"] = g.get("Click", 0) + ((so_luot(r.get(cot["click"])) or 0) if cot["click"] else 1)
        xong = d.parent / "da_xu_ly"
        xong.mkdir(exist_ok=True)
        shutil.move(str(f), xong / f"{date.today().isoformat()}_{f.name}")
        nk.tin("bao_cao_shopee", f"Đã nhập {f.name}")
    if not gop:
        return 0
    # ghi đè theo (ngày, sub_id) để file xuất trùng khoảng ngày không bị cộng 2 lần
    cu = {r["Khóa"] for r in kho.doc("HIEU_QUA_SUBID")}
    kho.sua("HIEU_QUA_SUBID", "Khóa", {k: v for k, v in gop.items() if k in cu})
    kho.them("HIEU_QUA_SUBID", [v for k, v in gop.items() if k not in cu])
    return len(gop)


def _so(v) -> int:
    return so_luot(v) or 0


def sang_loc(kho, cfg, nk) -> list[str]:
    s = cfg["sang_loc"]
    hang = [h for h in kho.doc("HANG_DOI") if h["Trạng thái"] == TT_DA_DANG and str(h.get("View", "")).strip()]
    moc_ngay = bay_gio() - timedelta(days=int(s["so_ngay_tinh"]))
    ghi, sua = [], {}
    for t in kho.doc("TRANG"):
        ma = str(t.get("Mã trang", "")).strip()
        tt = str(t.get("Trạng thái", "")).strip().upper()
        if not ma or tt in (TT_TRANG_DUNG, TT_TRANG_LOAI):
            continue
        moc = doc_gio(t.get("Mốc sàng lọc")) or moc_ngay
        bai = [h for h in hang if str(h["Mã trang"]).strip() == ma
               and (doc_gio(h.get("Giờ đăng thực")) or moc_ngay) >= max(moc, moc_ngay)]
        bai.sort(key=lambda h: h.get("Giờ đăng thực", ""), reverse=True)
        bai = bai[: int(s["so_video_tinh"])]
        tb = round(sum(_so(h["View"]) for h in bai) / len(bai)) if bai else 0
        thay = {"View TB": tb, "Số video tính": len(bai)}
        if len(bai) >= int(s["so_video_toi_thieu"]):
            if tb < s["nguong_loai"]:
                thay.update({"Trạng thái": TT_TRANG_LOAI, "Mốc sàng lọc": chuoi_gio()})
                ghi.append(f"⛔ Trang {ma} ({t.get('Sub_ID','')}): TB {tb} view/video → CẦN LOẠI BỎ, đã dừng tự đăng. "
                           f"Đổi lại 'HOẠT ĐỘNG' trên Sheet nếu muốn chạy tiếp.")
            elif tb > s["nguong_tot"]:
                if tt != TT_TRANG_UU_TIEN:
                    ghi.append(f"🔥 Trang {ma} ({t.get('Sub_ID','')}): TB {tb} view/video → ƯU TIÊN, +1 suất đăng/ngày")
                thay["Trạng thái"] = TT_TRANG_UU_TIEN
            else:
                thay["Trạng thái"] = TT_TRANG_HOAT_DONG
        sua[t["Mã trang"]] = thay
    kho.sua("TRANG", "Mã trang", sua)
    for g in ghi:
        nk.tin("sang_loc", g)
    return ghi


def dong_ca(kho, ngay: date) -> int:
    """Bài trong ngày chưa đăng được -> QUÁ HẠN; trả video nguồn về kho để dùng lại."""
    ds = ngay.isoformat()
    sua_h, sua_v = {}, {}
    for h in kho.doc("HANG_DOI"):
        if h["Ngày"] == ds and h["Trạng thái"] in (TT_CHO_VIDEO, TT_THIEU_VIDEO, TT_CHO_DUNG, TT_CHO_DUYET, TT_SAN_SANG):
            sua_h[h["Mã bài"]] = {"Trạng thái": TT_QUA_HAN}
            if h.get("Mã video"):
                sua_v[h["Mã video"]] = {"Trạng thái": VID_MOI}
    kho.sua("HANG_DOI", "Mã bài", sua_h)
    kho.sua("VIDEO_NGUON", "Mã video", sua_v)
    return len(sua_h)


def _tien(x) -> str:
    return f"{int(x):,}".replace(",", ".") + "đ"


def tong_hop(kho, cfg, ngay: date, canh_bao: list[str], ghi_sang_loc: list[str], khoa: dict) -> tuple[str, dict]:
    ds = ngay.isoformat()
    hang = [h for h in kho.doc("HANG_DOI") if h["Ngày"] == ds]
    da = [h for h in hang if h["Trạng thái"] == TT_DA_DANG]
    loi = [h for h in hang if h["Trạng thái"] == TT_LOI]
    thieu = [h for h in hang if h["Trạng thái"] in (TT_THIEU_VIDEO, TT_QUA_HAN) and not h.get("Mã video")]
    cho_gan = [h for h in kho.doc("HANG_DOI") if h.get("Trạng thái link") == LINK_CHO_DUYET]
    hq = kho.doc("HIEU_QUA_SUBID")
    ngay_hq = [r for r in hq if r.get("Ngày") == ds]
    thang = [r for r in hq if str(r.get("Ngày", ""))[:7] == ds[:7]]
    click, don = sum(_so(r.get("Click")) for r in ngay_hq), sum(_so(r.get("Đơn")) for r in ngay_hq)
    hh_ngay = sum(so_tien(r.get("Hoa hồng")) or 0 for r in ngay_hq)
    hh_thang = sum(so_tien(r.get("Hoa hồng")) or 0 for r in thang)
    muc_tieu = cfg["shopee"]["muc_tieu_thang"]
    pt = round(hh_thang * 100 / muc_tieu, 1) if muc_tieu else 0

    L = [f"📊 BÁO CÁO CA {ngay:%d/%m/%Y}",
         f"Đã đăng: {len(da)}/{len(hang)} | Lỗi: {len(loi)} | Thiếu video: {len(thieu)}",
         f"💰 Shopee (theo file báo cáo đã nhập): {click} click · {don} đơn · HH ngày {_tien(hh_ngay)}",
         f"🎯 HH tháng {ngay:%m}: {_tien(hh_thang)} / {_tien(muc_tieu)} ({pt}%)", ""]
    if da:
        L.append("Giờ | Trang | Sub_ID | Sản phẩm (giá · HH) | Từ khóa | Link")
        for h in sorted(da, key=lambda h: h.get("Giờ đăng thực", "")):
            gio = str(h.get("Giờ đăng thực", ""))[11:16]
            gia = so_tien(h.get("Giá")) or 0
            sp = (f"{h['Sản phẩm'][:28]} ({gia // 1000}k · {h.get('Tổng HH %')}%)"
                  if not str(h.get("Mã SP", "")).startswith("CHU_DE_") else "chỉ video, chưa có SP")
            L.append(f"{gio} | {h.get('Tên trang') or h['Mã trang']} | {h['Sub_ID']} | {sp} | "
                     f"{h.get('Từ khóa', '')[:20]} | {h.get('Trạng thái link') or '-'}")
        L.append("")
    if cho_gan:
        L.append(f"👉 {len(cho_gan)} video đã lên xu hướng, chờ tick 'Duyệt gắn link' trên Sheet:")
        L += [f"  - {h['Mã bài']} ({h['Sub_ID']}): {h.get('View')} view" for h in cho_gan[:10]]
    if ghi_sang_loc:
        L.append("📋 Sàng lọc trang:")
        L += [f"  {g}" for g in ghi_sang_loc]
    # nhắc nhập sản phẩm mới
    sp = kho.doc("SAN_PHAM")
    moi_nhat = max((str(s.get("Ngày nhập", "")) for s in sp), default="")
    han = cfg["shopee"]["nhac_cap_nhat_sau_ngay"]
    if not moi_nhat or moi_nhat < (ngay - timedelta(days=han)).isoformat():
        L.append(f"🛒 Danh sách sản phẩm đã quá {han} ngày chưa cập nhật — xuất file mới từ Shopee vào nhap/san_pham")
    if khoa:
        L.append("🛑 Bước đang bị khóa do lỗi liên tiếp: " + ", ".join(f"{k} ({v.get('ly_do', '')[:80]})" for k, v in khoa.items()))
    if canh_bao:
        L.append(f"⚠️ {len(canh_bao)} cảnh báo/lỗi trong ca (xem tab NHAT_KY):")
        L += [f"  - {c[:150]}" for c in canh_bao[:8]]
    noi_dung = "\n".join(L).strip()
    dong = {"Ngày": ds, "Kế hoạch": len(hang), "Đã đăng": len(da), "Lỗi": len(loi), "Thiếu video": len(thieu),
            "Click": click, "Đơn": don, "Hoa hồng ngày": hh_ngay, "Hoa hồng tháng": hh_thang, "% mục tiêu": pt,
            "Nội dung": noi_dung[:45000]}
    return noi_dung, dong


def tin_cho_duyet(kho, ngay: date, canh_bao: list[str] | None = None) -> str:
    hang = [h for h in kho.doc("HANG_DOI") if h["Ngày"] == ngay.isoformat()]
    cho = [h for h in hang if h["Trạng thái"] == TT_CHO_DUYET]
    thieu = [h for h in hang if h["Trạng thái"] == TT_THIEU_VIDEO]
    if not cho and not thieu and not canh_bao:
        return ""
    L = [f"🕛 Chuẩn bị ngày {ngay:%d/%m}: {len(cho)} video chờ duyệt, {len(thieu)} suất thiếu video."]
    if cho:
        L.append("Mở tab HANG_DOI, xem file video + caption, tick 'Duyệt đăng' trước khung giờ đầu tiên.")
    if canh_bao:
        L.append("⚠️ Cảnh báo khi chuẩn bị:")
        L += [f"  - {c[:150]}" for c in canh_bao[:8]]
    return "\n".join(L)
