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
from .tu_khoa import chuan_ngach, la_tai_mua, nhan_ngach, sinh_tu_khoa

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
    "shop": ["Tên cửa hàng", "Shop Name", "Tên shop"],
    "link_uu_dai": ["Link ưu đãi", "Offer Link", "Short Link", "Link rút gọn"],
}
CHI_KHOP_DUNG = ("shop", "link_uu_dai")   # các cột này phải khớp đúng tên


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
    tu = s.strip(" -–—_|:.~*").split()
    return " ".join(tu[:so_tu]).strip(" -–—_|:.") or str(ten)[:40]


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
        "Ngách": chuan_ngach(lay("ngach")) or (nhan_ngach(ten) or ""),
        "Tái mua": la_tai_mua(ten),
        "Giá": so_tien(lay("gia")) or 0,
        "HH gốc %": hh,
        "HH Xtra %": xtra,
        "Tổng HH %": round(hh + xtra, 2),
        "Đã bán": so_luot(lay("da_ban")) or 0,
        "Còn hàng": con_hang,
        "Link gốc": lam_sach_link(link),
        "Từ khóa Rednote": str(lay("tu_khoa") or "").strip(),
        "Tên cửa hàng": str(lay("shop") or "").strip(),
        "Link ưu đãi": str(lay("link_uu_dai") or "").strip(),
    }


def danh_gia_chung(sp: dict, cfg: dict) -> tuple[bool, str]:
    """Điều kiện để vào danh sách sản phẩm trong ngày: giá, hoa hồng, còn hàng."""
    s = cfg["shopee"]
    if sp["Giá"] < s["gia_min"]:
        return False, f"giá dưới {int(s['gia_min']) // 1000}k"
    if s.get("gia_max") and sp["Giá"] > s["gia_max"]:
        return False, f"giá trên {int(s['gia_max']) // 1000}k"
    if sp["Tổng HH %"] < s["hoa_hong_min"]:
        return False, f"hoa hồng dưới {s['hoa_hong_min']}%"
    if not sp["Còn hàng"]:
        return False, "hết hàng"
    return True, ""


def danh_gia(sp: dict, cfg: dict) -> tuple[bool, str]:
    """Điều kiện để dùng cho Page tự đăng: thêm phải thuộc 1 ngách đang chạy."""
    ok, ly_do = danh_gia_chung(sp, cfg)
    if not ok:
        return ok, ly_do
    if sp["Ngách"] not in cfg["ngach"]:
        return False, "không thuộc ngách nào đang chạy"
    return True, ""


def diem(sp: dict) -> float:
    """Ưu tiên tiền hoa hồng/đơn, cộng thêm theo độ bán chạy và mức Xtra."""
    hh_vnd = sp["Giá"] * sp["Tổng HH %"] / 100
    he_so_tai_mua = 1.5 if sp.get("Tái mua", la_tai_mua(sp.get("Tên sản phẩm", ""))) else 1.0
    return round(hh_vnd * (1 + math.log10(1 + sp["Đã bán"]) / 3) * (1 + sp["HH Xtra %"] / 100) * he_so_tai_mua, 1)


def tim_file_moi_tai_ve(thu_muc: Path, da_nhap: set[str], so_ngay: int = 7) -> list[Path]:
    """File 'Lấy link sản phẩm hàng loạt…' (CSV/Excel) mới tải về từ Shopee Affiliate, chưa nhập lần nào."""
    import time

    if not thu_muc.exists():
        return []
    moc = time.time() - so_ngay * 86400
    kq = []
    for p in thu_muc.iterdir():
        if p.suffix.lower() not in (".csv", ".xlsx", ".xlsm") or p.name in da_nhap:
            continue
        if chuan_hoa(p.stem).startswith(("laylinksanphamhangloat", "laylinksanpham")) and p.stat().st_mtime >= moc:
            kq.append(p)
    return sorted(kq, key=lambda p: p.stat().st_mtime)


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
        cot = {k: tim_cot(list(bang[0].keys()), v, k in CHI_KHOP_DUNG) for k, v in COT.items()}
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
    trong_ngay = []
    for ma, sp in moi.items():
        ok_chung, ly_do_chung = danh_gia_chung(sp, cfg)
        ok, ly_do = danh_gia(sp, cfg)
        if ok_chung:
            trong_ngay.append(sp)
        sp["Điểm"] = diem(sp) if ok else 0
        sp["HH ước tính"] = int(sp["Giá"] * sp["Tổng HH %"] / 100)
        sp["Ngày nhập"] = hom_nay
        if not sp["Từ khóa Rednote"]:
            sp["Từ khóa Rednote"] = ", ".join(sinh_tu_khoa(sp["Tên sản phẩm"], sp["Ngách"]))
        sp["Trạng thái"] = "ĐẠT" if ok else f"LOẠI: {ly_do}"
        if ok:
            hop_le.setdefault(sp["Ngách"], []).append(sp)
        if not ok and ma not in cu:
            if not ok_chung:
                loai.append(dict(sp, **{"Lý do loại": ly_do_chung}))   # không đưa lên Sheet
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
    for sp in trong_ngay:
        if not str(sp.get("Trạng thái", "")).startswith(("ĐANG DÙNG", "DỰ PHÒNG")):
            sp["Trạng thái"] = "CHƯA CÓ NGÁCH"
    tab = ghi_tab_ngay(kho, cfg, trong_ngay)
    file_loc = ghi_file_loc(trong_ngay, loai)
    cho_page = sum(1 for sp in trong_ngay if sp["Trạng thái"] != "CHƯA CÓ NGÁCH")
    nk.tin("nhap_san_pham", f"Đọc {len(moi)} sản phẩm: {len(trong_ngay)} ĐẠT"
           + (f" → tab {tab}" if tab else "") + f" ({cho_page} hợp ngách, dùng cho Page), {len(loai)} BỊ LOẠI.")
    if loai:
        dem: dict[str, int] = {}
        for sp in loai:
            dem[sp["Lý do loại"]] = dem.get(sp["Lý do loại"], 0) + 1
        nk.tin("nhap_san_pham", "Lý do loại: " + "; ".join(f"{k}: {v}" for k, v in dem.items()))
    if file_loc:
        nk.tin("nhap_san_pham", f"Xem chi tiết (mở bằng Excel): {file_loc}")
    return len(trong_ngay)


# Bố cục tab theo ngày: cột hay dùng (ngách, tên, link để copy, ô tick) ở bên trái; chi tiết ở bên phải
COT_TAB_NGAY = ["STT", "Ngách", "Tên ngắn", "Tái mua", "Giá", "HH %", "HH/đơn", "Link ưu đãi",
                "Test live", "Test video", "Đã rải link", "Ghi chú",
                "Dùng cho Page", "Đã bán", "Tên cửa hàng", "Link sản phẩm", "Tên sản phẩm", "Mã SP", "Giờ nhập"]
O_TICK_TAB_NGAY = ("Test live", "Test video", "Đã rải link")
# màu nền nhóm ngách theo thứ tự ngách trong cấu hình; màu cuối cho "Khác"
MAU_NGACH = ["E8F0FE", "FCE8F3", "F3E8FD", "FEF7E0", "E6F4EA", "FDEBDD", "F1F3F4"]
RONG_TAB_NGAY = {"STT": 45, "Ngách": 150, "Tên ngắn": 230, "Tái mua": 65, "Giá": 75, "HH %": 55, "HH/đơn": 70,
                 "Link ưu đãi": 230, "Test live": 70, "Test video": 75, "Đã rải link": 80, "Ghi chú": 180,
                 "Dùng cho Page": 95, "Tên sản phẩm": 380, "Link sản phẩm": 260}


def ten_tab_ngay(ngay: date | None = None) -> str:
    return f"SP_{(ngay or date.today()):%d-%m-%Y}"


def _la_tick(v) -> bool:
    return v is True or str(v).strip().upper() in ("TRUE", "1", "X", "✓")


def ghi_tab_ngay(kho, cfg, ds: list[dict], ngay: date | None = None) -> str | None:
    """Gộp sản phẩm đạt lọc vào tab của ngày (bỏ trùng, giữ ô tick/ghi chú đã có),
    xếp theo ngách → hàng tái mua trước → hoa hồng/đơn × độ bán chạy, đánh STT lại từ 1."""
    if not ds or not cfg["shopee"].get("tab_theo_ngay", True) or not hasattr(kho, "ghi_lai"):
        return None
    from .tienich import bay_gio

    tab = ten_tab_ngay(ngay)
    kho.dam_bao_tab(tab, COT_TAB_NGAY)
    ten_ngach = {k: str(v).split(" (")[0] for k, v in cfg["ngach"].items()}
    dong = {str(d.get("Mã SP", "")): d for d in kho.doc(tab) if str(d.get("Mã SP", "")).strip()}
    gio = f"{bay_gio():%H:%M}"
    aid = str(cfg["shopee"].get("affiliate_id", ""))
    for sp in ds:
        ma = str(sp["Mã SP"])
        if ma in dong:
            continue
        link = sp.get("Link ưu đãi") or (tao_link(sp["Link gốc"], aid, "RAI_LINK") if aid.isdigit() else "")
        dong[ma] = {"Ngách": ten_ngach.get(sp.get("Ngách"), "Khác"), "Tên ngắn": sp.get("Tên ngắn") or sp["Tên sản phẩm"],
                    "Tái mua": "♻ có" if la_tai_mua(sp["Tên sản phẩm"]) else "",
                    "Giá": sp["Giá"], "HH %": sp["Tổng HH %"], "HH/đơn": sp.get("HH ước tính", ""),
                    "Link ưu đãi": link, "Test live": False, "Test video": False, "Đã rải link": False,
                    "Dùng cho Page": sp["Trạng thái"] != "CHƯA CÓ NGÁCH", "Đã bán": sp["Đã bán"],
                    "Tên cửa hàng": sp.get("Tên cửa hàng", ""), "Link sản phẩm": sp["Link gốc"],
                    "Tên sản phẩm": sp["Tên sản phẩm"], "Mã SP": ma, "Giờ nhập": gio}
    thu_tu = {ten: i for i, ten in enumerate(ten_ngach.values())}
    def uu_tien(d):  # ngách -> hàng tái mua trước -> tiền hoa hồng/đơn x độ bán chạy
        ban = so_luot(d.get("Đã bán")) or 0
        diem_d = float(d.get("HH/đơn") or 0) * (1 + math.log10(1 + ban) / 3)
        return (thu_tu.get(d.get("Ngách"), 99), not str(d.get("Tái mua", "")).strip(), -diem_d)

    ket_qua = sorted(dong.values(), key=uu_tien)
    for i, d in enumerate(ket_qua, 1):
        d["STT"] = i
        for c in (*O_TICK_TAB_NGAY, "Dùng cho Page"):
            d[c] = _la_tick(d.get(c))
    nhom, dau = [], 0
    for i in range(1, len(ket_qua) + 1):
        if i == len(ket_qua) or ket_qua[i]["Ngách"] != ket_qua[dau]["Ngách"]:
            nhom.append((dau, i, MAU_NGACH[min(thu_tu.get(ket_qua[dau]["Ngách"], 99), len(MAU_NGACH) - 1)]))
            dau = i
    kho.ghi_lai(tab, COT_TAB_NGAY, ket_qua, O_TICK_TAB_NGAY, RONG_TAB_NGAY, nhom)
    return tab


COT_FILE_LOC = ["Mã SP", "Tên sản phẩm", "Ngách", "Giá", "Tổng HH %", "HH ước tính", "Đã bán", "Trạng thái",
                "Lý do loại", "Link gốc", "Link ưu đãi"]


def ghi_file_loc(dat: list[dict], loai: list[dict]) -> Path | None:
    """File Excel 2 trang (ĐẠT / BỊ LOẠI) để xem kết quả lọc; mở thẳng bằng Excel, không phải tách cột."""
    try:
        import openpyxl
    except ImportError:
        return None
    from .tienich import bay_gio

    thu_muc = DU_LIEU / "loc_san_pham"
    thu_muc.mkdir(parents=True, exist_ok=True)
    f = thu_muc / f"LOC_{bay_gio():%Y-%m-%d_%H%M%S}.xlsx"
    i = 2
    while f.exists():
        f = thu_muc / f"LOC_{bay_gio():%Y-%m-%d_%H%M%S}_{i}.xlsx"
        i += 1
    wb = openpyxl.Workbook()
    for i, (ten, ds) in enumerate((("ĐẠT", dat), ("BỊ LOẠI", loai))):
        ws = wb.active if i == 0 else wb.create_sheet()
        ws.title = ten
        ws.append(COT_FILE_LOC)
        for sp in ds:
            ws.append([sp.get(c) or "" for c in COT_FILE_LOC])
        for cot, rong in zip("ABCDEFGHIJK", (22, 60, 7, 10, 10, 11, 9, 16, 28, 45, 32)):
            ws.column_dimensions[cot].width = rong
        ws.freeze_panes = "A2"
    wb.save(f)
    return f


def chon_san_pham(ds_sp: list[dict], ngach: str, so_luong: int, da_chon: set) -> list[dict]:
    """Xoay vòng: ưu tiên sản phẩm ít dùng gần đây, rồi điểm cao."""
    ung_vien = [s for s in ds_sp if chuan_ngach(s.get("Ngách")) == ngach and s.get("Trạng thái") == "ĐANG DÙNG"]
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
