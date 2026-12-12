"""Tạo link Sub_ID hàng loạt bằng công cụ chính chủ của Shopee — chỉ dùng phiên Shopee trên PC của bạn.

Quy trình (vài ngày 1 lần, ~5 phút):
  1. xuat_file()   -> du_lieu/tao_link/TAO_LINK_<ngày>.csv : mỗi dòng = 1 sản phẩm x 1 Sub_ID cần dùng
                      (tất cả các Trang có cùng ngách, gồm cả Trang REUP lẫn AI)
  2. Bạn tải file đó lên Shopee Affiliate (mục tạo link tùy chỉnh hàng loạt) trên PC, tải file kết quả về.
  3. Thả file kết quả vào nhap/link_shopee/  -> nhap_ket_qua() lưu vào tab LINK_SUBID và tự thay link
     trong các bài chưa gắn.
Công cụ không bao giờ tự đăng nhập hay thao tác trên Shopee.
"""
from __future__ import annotations

import csv
import re
import shutil
from datetime import date
from pathlib import Path

from .kho import LINK_DA_GAN
from .noi_dung import tao_binh_luan
from .shopee import doc_bang, lam_sach_link, ma_sp_tu_link, tao_sub_id
from .tienich import DU_LIEU, GOC, chuan_hoa, chuoi_gio

THU_MUC_KQ = GOC / "nhap" / "link_shopee"
LINK_NGAN = re.compile(r"https?://(s\.shopee\.vn|shope\.ee|shp\.ee|vn\.shp\.ee)/\S+", re.I)


def _khoa(ma_sp: str, sub: str) -> str:
    return f"{ma_sp}|{sub}"


def xuat_file(kho, nk) -> Path | None:
    trang = [t for t in kho.doc("TRANG") if str(t.get("Mã trang", "")).strip()]
    sp = [s for s in kho.doc("SAN_PHAM") if s.get("Trạng thái") == "ĐANG DÙNG"]
    da_co = {r["Khóa"] for r in kho.doc("LINK_SUBID") if r.get("Link rút gọn")}
    dong = []
    for t in trang:
        luong, ngach = str(t.get("Luồng", "")).strip().upper(), str(t.get("Ngách", "")).strip().upper()
        if not luong or not ngach:
            continue
        sub = tao_sub_id(luong, ngach, t["Mã trang"])
        for s in sp:
            if s.get("Ngách") == ngach and _khoa(s["Mã SP"], sub) not in da_co:
                dong.append((s["Link gốc"], sub, s["Mã SP"], s.get("Tên ngắn") or s.get("Tên sản phẩm", "")))
    if not dong:
        nk.tin("tao_link", "Mọi sản phẩm đang dùng đã có link rút gọn cho đủ các Sub_ID — không cần tạo thêm")
        return None
    d = DU_LIEU / "tao_link"
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"TAO_LINK_{date.today():%Y%m%d}.csv"
    with f.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Link gốc", "Sub_id1", "Sub_id2", "Sub_id3", "Sub_id4", "Sub_id5"])
        for link, sub, _, _ in dong:
            w.writerow([link, sub, "", "", "", ""])
    # bản đối chiếu (để ghép theo thứ tự nếu file kết quả không có cột Sub_id)
    with (d / f"{f.stem}_doi_chieu.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Link gốc", "Sub_ID", "Mã SP", "Sản phẩm"])
        w.writerows(dong)
    nk.tin("tao_link", f"Đã tạo {f.name}: {len(dong)} link cần tạo ({len({x[2] for x in dong})} sản phẩm × Sub_ID)")
    return f


def _cot_theo_gia_tri(bang: list[dict], dieu_kien) -> str | None:
    tot, cot_tot = 0, None
    for c in bang[0]:
        n = sum(1 for r in bang[:50] if dieu_kien(str(r.get(c) or "")))
        if n > tot:
            tot, cot_tot = n, c
    return cot_tot


def nhap_ket_qua(kho, cfg, nk) -> int:
    THU_MUC_KQ.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in THU_MUC_KQ.iterdir() if p.suffix.lower() in (".csv", ".xlsx"))
    if not files:
        return 0
    sp_theo_link = {lam_sach_link(s["Link gốc"]): s["Mã SP"] for s in kho.doc("SAN_PHAM")}
    moi: dict[str, dict] = {}
    for f in files:
        bang = doc_bang(f)
        if not bang:
            nk.canh("tao_link", f"{f.name}: không đọc được")
            continue
        c_ngan = _cot_theo_gia_tri(bang, lambda v: bool(LINK_NGAN.search(v)))
        c_goc = _cot_theo_gia_tri(bang, lambda v: "shopee.vn/" in v and not LINK_NGAN.search(v))
        c_sub = next((c for c in bang[0] if chuan_hoa(c) in ("subid1", "subid", "subids")), None)
        if not c_ngan:
            nk.loi("tao_link", f"{f.name}: không thấy cột link rút gọn (s.shopee.vn/...). Cột: {list(bang[0])[:10]}")
            continue
        doi_chieu = []
        if not (c_goc and c_sub):  # ghép theo thứ tự với file đã xuất gần nhất
            ds = sorted((DU_LIEU / "tao_link").glob("*_doi_chieu.csv"))
            if ds:
                with ds[-1].open(encoding="utf-8-sig", newline="") as fh:
                    doi_chieu = list(csv.DictReader(fh))
        for i, r in enumerate(bang):
            m = LINK_NGAN.search(str(r.get(c_ngan) or ""))
            if not m:
                continue
            if c_goc and c_sub:
                goc = lam_sach_link(str(r.get(c_goc)))
                sub = str(r.get(c_sub) or "").split("-")[0].strip().upper()
                ma = sp_theo_link.get(goc) or ma_sp_tu_link(goc)
            elif i < len(doi_chieu):
                goc, sub, ma = doi_chieu[i]["Link gốc"], doi_chieu[i]["Sub_ID"], doi_chieu[i]["Mã SP"]
            else:
                continue
            if ma and sub:
                moi[_khoa(ma, sub)] = {"Khóa": _khoa(ma, sub), "Mã SP": ma, "Sub_ID": sub, "Link gốc": goc,
                                      "Link rút gọn": m.group(0).rstrip(".,;)"), "Ngày tạo": chuoi_gio()}
        xong = THU_MUC_KQ.parent / "da_xu_ly"
        xong.mkdir(exist_ok=True)
        shutil.move(str(f), xong / f"{date.today().isoformat()}_{f.name}")
    if not moi:
        return 0
    cu = {r["Khóa"] for r in kho.doc("LINK_SUBID")}
    kho.sua("LINK_SUBID", "Khóa", {k: v for k, v in moi.items() if k in cu})
    kho.them("LINK_SUBID", [v for k, v in moi.items() if k not in cu])
    # thay link cho các bài chưa gắn link
    sua = {}
    for h in kho.doc("HANG_DOI"):
        k = _khoa(h.get("Mã SP", ""), h.get("Sub_ID", ""))
        if k in moi and h.get("Trạng thái link") != LINK_DA_GAN and h.get("Link Sub_ID") != moi[k]["Link rút gọn"]:
            ln = moi[k]["Link rút gọn"]
            sua[h["Mã bài"]] = {"Link Sub_ID": ln, "Bình luận link": tao_binh_luan(ln, h["Mã bài"])}
    kho.sua("HANG_DOI", "Mã bài", sua)
    nk.tin("tao_link", f"Nhập {len(moi)} link rút gọn chính chủ; cập nhật {len(sua)} bài chưa gắn link")
    return len(moi)


def link_cho(kho_link: dict, ma_sp: str, sub: str) -> str:
    r = kho_link.get(_khoa(ma_sp, sub))
    return r.get("Link rút gọn", "") if r else ""
