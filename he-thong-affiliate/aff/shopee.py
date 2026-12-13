"""Bước 1: nhập sản phẩm Shopee, lọc theo bộ quy tắc, chấm điểm, tạo link gắn Sub_ID."""
from __future__ import annotations

import csv
import math
import re
import shutil
from datetime import date
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit

from .kho import TT_TRANG_DUNG
from .tienich import DU_LIEU, chuan_hoa, duong_dan, phan_tram, so_luot, so_tien
from .tu_khoa import nhan_ngach, sinh_tu_khoa

# Tên cột hay gặp trong file xuất của Shopee (so khớp không dấu, không phân biệt hoa thường)
COT = {
    "ten": ["Tên sản phẩm", "Product Name", "Item Name", "Tên"],
    "gia": ["Giá", "Giá bán", "Price", "Item Price", "Giá thấp nhất"],
    "hh": ["Tỷ lệ hoa hồng", "Tỉ lệ hoa hồng", "Commission Rate", "Hoa hồng", "Commission"],
    "xtra": ["Hoa hồng Xtra", "Xtra", "Tỷ lệ hoa hồng người bán", "Seller Commission Rate", "Seller Commission"],
    "da_ban": ["Đã bán", "Lượt bán", "Doanh số", "Doanh thu", "Sales", "Sold"],
    "con_hang": ["Còn hàng", "Tồn kho", "Kho", "Stock"],
    "link": ["Link sản phẩm", "Product Link", "Link gốc", "Item Link", "URL", "Link"],
    "ngach": ["Ngách"],
    "ma": ["Mã SP", "Item ID", "ID sản phẩm", "Product ID", "itemid"],
    "tu_khoa": ["Từ khóa Rednote"],
    "ten_ngan": ["Tên ngắn"],
}


def tim_cot(tieu_de: list[str], ten_goi: list[str], chi_chinh_xac: bool = False) -> str | None:
    chuan = {chuan_hoa(t): t for t in tieu_de if t}
    for g in ten_goi:                      # khớp chính xác trước
        if chuan_hoa(g) in chuan:
            return chuan[chuan_hoa(g)]
    if chi_chinh_xac:
        return None
    for g in ten_goi:                      # rồi khớp "chứa"
        for k, t in chuan.items():
            if chuan_hoa(g) and chuan_hoa(g) in k:
                return t
    return None


def doc_bang(f: Path) -> list[dict]:
    """Đọc .xlsx/.csv, tự tìm dòng tiêu đề (dòng đầu tiên có >= 2 ô)."""
    if f.suffix.lower() in (".xlsx", ".xlsm"):
        import openpyxl

        wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
        hang = [list(r) for r in wb.active.iter_rows(values_only=True)]
    else:
        for enc in ("utf-8-sig", "cp1258", "latin-1"):
            try:
                with f.open(encoding=enc, newline="") as fh:
                    hang = list(csv.reader(fh))
                break
            except UnicodeDecodeError:
                continue
    i = next((i for i, r in enumerate(hang) if sum(1 for x in r if str(x or "").strip()) >= 2), None)
    if i is None:
        return []
    td = [str(x or "").strip() for x in hang[i]]
    return [{td[j]: r[j] for j in range(min(len(td), len(r))) if td[j]} for r in hang[i + 1:]
            if any(str(x or "").strip() for x in r)]


def ma_sp_tu_link(link: str) -> str:
    link = str(link or "")
    m = re.search(r"-i\.(\d+)\.(\d+)", link) or re.search(r"/product/(\d+)/(\d+)", link)
    return f"{m.group(1)}_{m.group(2)}" if m else ""


def lam_sach_link(link: str) -> str:
    p = urlsplit(str(link).strip())
    return urlunsplit((p.scheme or "https", p.netloc, p.path, "", ""))


def rut_gon_ten(ten: str, so_tu: int = 6) -> str:
    s = re.sub(r"[\[\(【].*?[\]\)】]", " ", str(ten))            # bỏ [HCM], (tặng kèm...)
    s = re.split(r"\s[-|–]\s|[|,/+]", s)[0]
    s = re.sub(r"\b(chính hãng|hàng chính hãng|freeship|sale|hot|giá rẻ|cao cấp|siêu)\b", " ", s, flags=re.I)
    tu = s.split()
    return " ".join(tu[:so_tu]).strip() or str(ten)[:40]


def tao_sub_id(luong: str, ngach: str, ma_trang) -> str:
    so = re.sub(r"\D", "", str(ma_trang)) or "0"
    return f"{str(luong).strip().upper()}_{str(ngach).strip().upper()}_{int(so):02d}"


def tao_link(link_goc: str, affiliate_id: str, sub_id: str) -> str:
    """Link tiếp thị liên kết dạng chuyển hướng của Shopee, có gắn sub_id."""
    goc = quote(lam_sach_link(link_goc), safe="")
    return f"https://s.shopee.vn/an_redir?origin_link={goc}&affiliate_id={affiliate_id}&sub_id={sub_id}"


def link_hop_le(link: str, sub_id: str) -> bool:
    """Link rút gọn chính chủ (s.shopee.vn/...) lấy từ tab LINK_SUBID, hoặc link dài có đúng sub_id."""
    link = str(link or "").strip()
    if re.fullmatch(r"https://(s\.shopee\.vn|shope\.ee|shp\.ee|vn\.shp\.ee)/[A-Za-z0-9_-]+/?", link):
        return True
    return link.startswith("https://") and "shopee" in link and f"sub_id={sub_id}" in link


def chuan_hoa_dong(d: dict, cot: dict) -> dict | None:
    def lay(k):
        return d.get(cot[k]) if cot.get(k) else None

    ten = str(lay("ten") or "").strip()
    link = str(lay("link") or "").strip()
    if not ten or "shopee" not in link:
        return None
    hh = phan_tram(lay("hh")) or 0.0
    xtra = phan_tram(lay("xtra")) or 0.0
    ton = lay("con_hang")
    if ton in (None, ""):
        con_hang = True
    else:
        s = str(ton).strip().lower()
        con_hang = not (s in ("0", "hết hàng", "het hang", "false", "no") or (s.isdigit() and int(s) == 0))
    return {
        "Mã SP": str(lay("ma") or "").strip() or ma_sp_tu_link(link) or chuan_hoa(ten)[:30],
        "Tên sản phẩm": ten,
        "Tên ngắn": str(lay("ten_ngan") or "").strip() or rut_gon_ten(ten),
        "Ngách": str(lay("ngach") or "").strip().upper() or (nhan_ngach(ten) or ""),
        "Giá": so_tien(lay("gia")) or 0,
        "HH gốc %": hh,
        "HH Xtra %": xtra,
        "Tổng HH %": round(hh + xtra, 2),
        "Đã bán": so_luot(lay("da_ban")) or 0,
        "Còn hàng": con_hang,
        "Link gốc": lam_sach_link(link),
        "Từ khóa Rednote": str(lay("tu_khoa") or "").strip(),
    }


def danh_gia(sp: dict, cfg: dict) -> tuple[bool, str]:
    s = cfg["shopee"]
    if sp["Ngách"] not in cfg["ngach"]:
        return False, "không thuộc ngách nào đang chạy"
    if not (s["gia_min"] <= sp["Giá"] <= s["gia_max"]):
        return False, "giá ngoài khoảng"
    if sp["Tổng HH %"] < s["hoa_hong_min"]:
        return False, f"hoa hồng < {s['hoa_hong_min']}%"
    if not sp["Còn hàng"]:
        return False, "hết hàng"
    return True, ""


def diem(sp: dict) -> float:
    """Ưu tiên tiền hoa hồng/đơn, cộng thêm theo độ bán chạy và mức Xtra."""
    hh_vnd = sp["Giá"] * sp["Tổng HH %"] / 100
    return round(hh_vnd * (1 + math.log10(1 + sp["Đã bán"]) / 3) * (1 + sp["HH Xtra %"] / 100), 1)


def nhap_san_pham(kho, cfg, nk) -> int:
    thu_muc = duong_dan(cfg["shopee"]["thu_muc_nhap"])
    thu_muc.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in thu_muc.iterdir() if p.suffix.lower() in (".xlsx", ".xlsm", ".csv"))
    if not files:
        return 0
    hom_nay = date.today().isoformat()
    cu = {d["Mã SP"]: d for d in kho.doc("SAN_PHAM")}
    moi: dict[str, dict] = {}
    for f in files:
        bang = doc_bang(f)
        if not bang:
            nk.canh("nhap_san_pham", f"{f.name}: không đọc được dòng nào")
            continue
        cot = {k: tim_cot(list(bang[0].keys()), v) for k, v in COT.items()}
        if not cot["ten"] or not cot["link"] or not cot["gia"]:
            nk.loi("nhap_san_pham", f"{f.name}: thiếu cột tên/giá/link. Cột đang có: {list(bang[0].keys())}")
            continue
        for d in bang:
            sp = chuan_hoa_dong(d, cot)
            if sp:
                moi[sp["Mã SP"]] = sp
        da_xu_ly = thu_muc.parent / "da_xu_ly"
        da_xu_ly.mkdir(exist_ok=True)
        shutil.move(str(f), da_xu_ly / f"{hom_nay}_{f.name}")
        nk.tin("nhap_san_pham", f"Đã đọc {f.name}: {len(bang)} dòng")
    return cap_nhat_san_pham(kho, cfg, nk, moi)


def cap_nhat_san_pham(kho, cfg, nk, moi: dict[str, dict]) -> int:
    """Lọc, chấm điểm, ghi vào tab SAN_PHAM và chọn top mỗi ngách (dùng chung cho file Excel và API)."""
    if not moi:
        return 0
    hom_nay = date.today().isoformat()
    cu = {d["Mã SP"]: d for d in kho.doc("SAN_PHAM")}
    # chấm điểm & chọn top theo ngách
    tat_ca = {**{k: v for k, v in cu.items()}, **moi}
    hop_le: dict[str, list] = {}
    them, sua, loai = [], {}, []
    for ma, sp in moi.items():
        ok, ly_do = danh_gia(sp, cfg)
        sp["Điểm"] = diem(sp) if ok else 0
        sp["HH ước tính"] = int(sp["Giá"] * sp["Tổng HH %"] / 100)
        sp["Ngày nhập"] = hom_nay
        if not sp["Từ khóa Rednote"]:
            sp["Từ khóa Rednote"] = ", ".join(sinh_tu_khoa(sp["Tên sản phẩm"], sp["Ngách"]))
        sp["Trạng thái"] = "ĐẠT" if ok else f"LOẠI: {ly_do}"
        if ok:
            hop_le.setdefault(sp["Ngách"], []).append(sp)
        if not ok and ma not in cu:
            loai.append(dict(sp, **{"Lý do loại": ly_do}))   # không đưa lên Sheet
            continue
        if ma in cu:
            # giữ từ khóa/tên ngắn người dùng đã sửa tay
            for c in ("Từ khóa Rednote", "Tên ngắn", "Ngách"):
                if str(cu[ma].get(c, "")).strip():
                    sp[c] = cu[ma][c]
            sua[ma] = sp
        else:
            sp["Số lần dùng"] = 0
            them.append(sp)
    # sản phẩm cũ còn hợp lệ cũng tham gia xếp hạng
    for ma, sp in cu.items():
        if ma not in moi and str(sp.get("Trạng thái", "")).startswith(("ĐANG DÙNG", "DỰ PHÒNG", "ĐẠT")):
            sp2 = dict(sp, **{"Điểm": float(sp.get("Điểm") or 0)})
            hop_le.setdefault(sp["Ngách"], []).append(sp2)
    for ngach, ds in hop_le.items():
        ds.sort(key=lambda x: -float(x["Điểm"]))
        for i, sp in enumerate(ds):
            tt = "ĐANG DÙNG" if i < cfg["shopee"]["so_sp_moi_ngach"] else "DỰ PHÒNG"
            sp["Trạng thái"] = tt
            if sp["Mã SP"] in cu:
                sua.setdefault(sp["Mã SP"], {})["Trạng thái"] = tt
    kho.them("SAN_PHAM", them)
    kho.sua("SAN_PHAM", "Mã SP", {k: {c: v for c, v in d.items() if not c.startswith("_")} for k, d in sua.items()})
    dat_moi = [sp for sp in moi.values() if str(sp.get("Trạng thái", "")).startswith(("ĐANG DÙNG", "DỰ PHÒNG"))]
    file_loc = ghi_file_loc(dat_moi, loai)
    nk.tin("nhap_san_pham", f"Đọc {len(moi)} sản phẩm: {len(dat_moi)} ĐẠT → đưa lên Sheet, {len(loai)} BỊ LOẠI → không đưa lên.")
    if loai:
        dem: dict[str, int] = {}
        for sp in loai:
            dem[sp["Lý do loại"]] = dem.get(sp["Lý do loại"], 0) + 1
        nk.tin("nhap_san_pham", "Lý do loại: " + "; ".join(f"{k}: {v}" for k, v in dem.items()))
    if file_loc:
        nk.tin("nhap_san_pham", f"Xem chi tiết (mở bằng Excel): {file_loc}")
    return len(dat_moi)


COT_FILE_LOC = ["Mã SP", "Tên sản phẩm", "Ngách", "Giá", "Tổng HH %", "HH ước tính", "Đã bán", "Trạng thái",
                "Lý do loại", "Link gốc"]


def ghi_file_loc(dat: list[dict], loai: list[dict]) -> Path | None:
    """File Excel 2 trang (ĐẠT / BỊ LOẠI) để xem kết quả lọc; mở thẳng bằng Excel, không phải tách cột."""
    try:
        import openpyxl
    except ImportError:
        return None
    from .tienich import bay_gio

    thu_muc = DU_LIEU / "loc_san_pham"
    thu_muc.mkdir(parents=True, exist_ok=True)
    f = thu_muc / f"LOC_{bay_gio():%Y-%m-%d_%H%M}.xlsx"
    wb = openpyxl.Workbook()
    for i, (ten, ds) in enumerate((("ĐẠT", dat), ("BỊ LOẠI", loai))):
        ws = wb.active if i == 0 else wb.create_sheet()
        ws.title = ten
        ws.append(COT_FILE_LOC)
        for sp in ds:
            ws.append([sp.get(c) or "" for c in COT_FILE_LOC])
        for cot, rong in zip("ABCDEFGHIJ", (22, 60, 7, 10, 10, 11, 9, 12, 28, 45)):
            ws.column_dimensions[cot].width = rong
        ws.freeze_panes = "A2"
    wb.save(f)
    return f


def chon_san_pham(ds_sp: list[dict], ngach: str, so_luong: int, da_chon: set) -> list[dict]:
    """Xoay vòng: ưu tiên sản phẩm ít dùng gần đây, rồi điểm cao."""
    ung_vien = [s for s in ds_sp if s.get("Ngách") == ngach and s.get("Trạng thái") == "ĐANG DÙNG"]
    ung_vien.sort(key=lambda s: (s["Mã SP"] in da_chon, str(s.get("Lần dùng cuối") or ""), -float(s.get("Điểm") or 0)))
    return ung_vien[:so_luong]


def trang_dang_chay(kho) -> list[dict]:
    kq = []
    for t in kho.doc("TRANG"):
        if not str(t.get("Mã trang", "")).strip():
            continue
        if str(t.get("Trạng thái", "")).strip().upper() == TT_TRANG_DUNG:
            continue
        kq.append(t)
    return kq
