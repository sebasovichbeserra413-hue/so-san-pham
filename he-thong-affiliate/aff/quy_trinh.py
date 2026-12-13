"""Điều phối 5 bước: lên lịch -> tìm video -> dựng -> đăng -> theo dõi & gắn link."""
from __future__ import annotations

import random
import time
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

from . import dung_video, facebook, rednote
from .kho import (LINK_CHO_DUYET, LINK_CHO_XU_HUONG, LINK_DA_GAN, TT_CHO_DUNG, TT_CHO_DUYET, TT_CHO_VIDEO,
                  TT_DA_DANG, TT_LOI, TT_SAN_SANG, TT_THIEU_VIDEO, TT_TRANG_DUNG, TT_TRANG_LOAI, TT_TRANG_UU_TIEN,
                  VID_DA_GAN, VID_MOI)
from .link_hang_loat import link_cho
from .noi_dung import caption_hop_le, tao_binh_luan, tao_noi_dung
from .shopee import chon_san_pham, link_hop_le, tao_link, tao_sub_id, trang_dang_chay
from .tienich import DU_LIEU, CauDao, KhoaTienTrinh, NhatKy, bay_gio, chuoi_gio, doc_gio, la_dung, nghi, so_luot
from .tu_khoa import sinh_tu_khoa, tach_tu_khoa, chuan_ngach


class BoiCanh:
    def __init__(self, cfg, kho, thu: bool = False):
        self.cfg, self.kho, self.thu = cfg, kho, thu
        self.nk = NhatKy(kho, thu)
        self.cd = CauDao(cfg["an_toan"]["so_loi_lien_tiep_toi_da"])
        self._ctx = None
        self._mo = None

    @contextmanager
    def trinh_duyet(self):
        """Mở trình duyệt 1 lần cho cả tác vụ (có khóa để các lịch không chạy chồng nhau)."""
        if self._ctx is not None:
            yield self._ctx
            return
        from .trinh_duyet import mo

        with KhoaTienTrinh(), mo(self.cfg) as ctx:
            self._ctx = ctx
            try:
                yield ctx
            finally:
                self._ctx = None

    def loi(self, buoc: str, noi_dung: str):
        self.nk.loi(buoc, noi_dung)
        if self.cd.that_bai(buoc, noi_dung):
            self.nk.loi(buoc, f"ĐÃ KHÓA bước '{buoc}' sau {self.cd.nguong} lỗi liên tiếp. "
                              f"Sửa lỗi rồi chạy: python run.py mo-khoa {buoc}")


CHU_DE = "CHU_DE_"  # mã giả cho suất đăng chế độ chỉ video (ngách chưa có sản phẩm)


def la_chu_de(ma_sp: str) -> bool:
    return str(ma_sp or "").startswith(CHU_DE)


def che_do_duyet(cfg, ngay: date) -> bool:
    bd = date.fromisoformat(str(cfg["lich_dang"]["ngay_bat_dau"]))
    return ngay < bd + timedelta(days=int(cfg["lich_dang"]["so_ngay_duyet_tay"]))


def so_video_trang(t: dict, cfg) -> int:
    ld = cfg["lich_dang"]
    try:
        n = int(float(t.get("Số video/ngày") or ld["so_video_mac_dinh"]))
    except ValueError:
        n = ld["so_video_mac_dinh"]
    if str(t.get("Trạng thái", "")).strip().upper() == TT_TRANG_UU_TIEN:
        n += 1
    return max(0, min(n, ld["so_video_toi_da"]))


def chon_khung(n: int, khung: list[str]) -> list[str]:
    if n <= 0:
        return []
    if n == 1:
        return [khung[len(khung) // 2]]
    if n >= len(khung):
        return list(khung)
    return [khung[round(i * (len(khung) - 1) / (n - 1))] for i in range(n)]


def trang_duoc_tu_dang(t: dict) -> bool:
    return str(t.get("Trạng thái", "")).strip().upper() not in (TT_TRANG_LOAI, TT_TRANG_DUNG)


# ===================================================================== BƯỚC 1: lên lịch + gắn sản phẩm
def len_lich(bc: BoiCanh, ngay: date) -> int:
    cfg, kho, nk = bc.cfg, bc.kho, bc.nk
    trang = trang_dang_chay(kho)
    sp_all = kho.doc("SAN_PHAM")
    hang = kho.doc("HANG_DOI")
    kho_link = {r["Khóa"]: r for r in kho.doc("LINK_SUBID")}
    da_co = {(h["Ngày"], h["Mã trang"]) for h in hang}
    ds_ngay = ngay.isoformat()
    duyet = che_do_duyet(cfg, ngay)
    them, sua_trang, dung_sp, da_chon = [], {}, {}, set()
    for t in trang:
        ma = str(t["Mã trang"]).strip()
        luong, ngach = str(t.get("Luồng", "")).strip().upper(), chuan_ngach(t.get("Ngách", ""))
        if not trang_duoc_tu_dang(t) or (ds_ngay, ma) in da_co:
            continue
        if luong != "REUP":
            nk.canh("len_lich", f"Trang {ma}: luồng {luong or '(trống)'} chưa chạy tự động, bỏ qua")
            continue
        if ngach not in cfg["ngach"]:
            nk.canh("len_lich", f"Trang {ma}: ngách '{ngach}' không hợp lệ")
            continue
        sub = tao_sub_id(luong, ngach, ma)
        if t.get("Sub_ID") != sub:
            sua_trang[t["Mã trang"]] = {"Sub_ID": sub}
        if not str(t.get("Trạng thái", "")).strip():
            sua_trang.setdefault(t["Mã trang"], {})["Trạng thái"] = "HOẠT ĐỘNG"
        khung = chon_khung(so_video_trang(t, cfg), cfg["lich_dang"]["khung_gio"])
        ds_sp = chon_san_pham(sp_all, ngach, len(khung), da_chon)
        for i, gio in enumerate(khung):
            ma_bai = f"{ngay:%y%m%d}-{int(ma):02d}-{i + 1}" if ma.isdigit() else f"{ngay:%y%m%d}-{ma}-{i + 1}"
            if not ds_sp:  # CHẾ ĐỘ CHỈ VIDEO: chưa có sản phẩm -> vẫn đăng video theo chủ đề ngách, chưa gắn link
                them.append({
                    "Mã bài": ma_bai, "Ngày": ds_ngay, "Khung giờ": gio, "Mã trang": ma,
                    "Tên trang": t.get("Tên trang", ""), "Sub_ID": sub, "Mã SP": CHU_DE + ngach,
                    "Sản phẩm": f"(chỉ video) {cfg['ngach'][ngach]}", "Duyệt đăng": False, "Duyệt gắn link": False,
                    "Trạng thái": TT_CHO_VIDEO, "Ghi chú": "Chỉ video — chưa có sản phẩm" + (" · duyệt tay" if duyet else ""),
                })
                continue
            sp = ds_sp[i % len(ds_sp)]
            da_chon.add(sp["Mã SP"])
            # ưu tiên link rút gọn chính chủ đã tạo hàng loạt trên Shopee; chưa có thì tạm dùng link dài
            link = link_cho(kho_link, sp["Mã SP"], sub) or tao_link(sp["Link gốc"], cfg["shopee"]["affiliate_id"], sub)
            them.append({
                "Mã bài": ma_bai, "Ngày": ds_ngay, "Khung giờ": gio, "Mã trang": ma, "Tên trang": t.get("Tên trang", ""),
                "Sub_ID": sub, "Mã SP": sp["Mã SP"], "Sản phẩm": sp.get("Tên ngắn") or sp["Tên sản phẩm"],
                "Giá": sp.get("Giá", ""), "Tổng HH %": sp.get("Tổng HH %", ""), "Link Sub_ID": link,
                "Bình luận link": tao_binh_luan(link, ma_bai), "Duyệt đăng": False, "Duyệt gắn link": False,
                "Trạng thái": TT_CHO_VIDEO, "Ghi chú": "Chế độ duyệt tay" if duyet else "",
            })
            d = dung_sp.setdefault(sp["Mã SP"], {"Lần dùng cuối": ds_ngay,
                                                 "Số lần dùng": int(float(sp.get("Số lần dùng") or 0))})
            d["Số lần dùng"] += 1
    kho.them("HANG_DOI", them)
    kho.sua("TRANG", "Mã trang", sua_trang)
    kho.sua("SAN_PHAM", "Mã SP", dung_sp)
    chi_video = sum(la_chu_de(h["Mã SP"]) for h in them)
    nk.tin("len_lich", f"Ngày {ds_ngay}: tạo {len(them)} suất đăng cho {len({h['Mã trang'] for h in them})} trang"
                       + (f" ({chi_video} suất chỉ video, chưa có sản phẩm)" if chi_video else ""))
    return len(them)


# ===================================================================== BƯỚC 2: tìm & gán video nguồn
def nhu_cau_video(bc: BoiCanh, ngay: date) -> list[dict]:
    hang = [h for h in bc.kho.doc("HANG_DOI") if h["Ngày"] == ngay.isoformat() and h["Trạng thái"] in (TT_CHO_VIDEO, TT_THIEU_VIDEO)]
    co_san: dict[str, int] = {}
    for v in bc.kho.doc("VIDEO_NGUON"):
        if v.get("Trạng thái") == VID_MOI:
            co_san[v["Mã SP"]] = co_san.get(v["Mã SP"], 0) + 1
    sp = {s["Mã SP"]: s for s in bc.kho.doc("SAN_PHAM")}
    can: dict[str, int] = {}
    for h in hang:
        can[h["Mã SP"]] = can.get(h["Mã SP"], 0) + 1
    kq = []
    for ma, n in can.items():
        if la_chu_de(ma):
            ngach = ma[len(CHU_DE):]
            tk = list((bc.cfg["rednote"].get("tu_khoa_ngach") or {}).get(ngach, [])) or sinh_tu_khoa("", ngach)
        else:
            s = sp.get(ma, {})
            ngach = chuan_ngach(s.get("Ngách", ""))
            tk = tach_tu_khoa(s.get("Từ khóa Rednote")) or sinh_tu_khoa(s.get("Tên sản phẩm", ""), ngach)
        kq.append({"Mã SP": ma, "Ngách": ngach, "tu_khoa": tk, "can": max(0, n - co_san.get(ma, 0))})
    return kq


def gan_video(bc: BoiCanh, ngay: date) -> int:
    kho = bc.kho
    hang = [h for h in kho.doc("HANG_DOI") if h["Ngày"] == ngay.isoformat() and h["Trạng thái"] in (TT_CHO_VIDEO, TT_THIEU_VIDEO)]
    video = [v for v in kho.doc("VIDEO_NGUON") if v.get("Trạng thái") == VID_MOI and Path(v.get("File gốc", "")).exists()]
    sua_h, sua_v, n = {}, {}, 0
    for h in hang:
        v = next((v for v in video if v["Mã SP"] == h["Mã SP"] and v["Mã video"] not in sua_v), None)
        if not v:
            sua_h[h["Mã bài"]] = {"Trạng thái": TT_THIEU_VIDEO}
            continue
        sua_v[v["Mã video"]] = {"Trạng thái": VID_DA_GAN}
        sua_h[h["Mã bài"]] = {"Mã video": v["Mã video"], "Nguồn": v.get("Link Rednote", ""),
                              "Từ khóa": v.get("Từ khóa", ""), "Trạng thái": TT_CHO_DUNG}
        n += 1
    kho.sua("VIDEO_NGUON", "Mã video", sua_v)
    kho.sua("HANG_DOI", "Mã bài", sua_h)
    bc.nk.tin("gan_video", f"Gán {n}/{len(hang)} suất đăng có video nguồn")
    return n


# ===================================================================== BƯỚC 3: dựng video
def dung_cac_video(bc: BoiCanh, ngay: date) -> int:
    kho, cfg, nk = bc.kho, bc.cfg, bc.nk
    if bc.cd.bi_khoa("dung_video"):
        nk.loi("dung_video", "Bước dựng video đang bị khóa, bỏ qua")
        return 0
    hang = [h for h in kho.doc("HANG_DOI") if h["Ngày"] == ngay.isoformat() and h["Trạng thái"] == TT_CHO_DUNG]
    video = {v["Mã video"]: v for v in kho.doc("VIDEO_NGUON")}
    sp = {s["Mã SP"]: s for s in kho.doc("SAN_PHAM")}
    duyet = che_do_duyet(cfg, ngay)
    ra_dir = DU_LIEU / "video_dung" / ngay.isoformat()
    ra_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    for h in hang:
        s = sp.get(h["Mã SP"], {})
        ten = "" if la_chu_de(h["Mã SP"]) else (s.get("Tên ngắn") or h["Sản phẩm"])
        nd = tao_noi_dung(ten, s.get("Ngách") or h["Sub_ID"].split("_")[1], h["Mã bài"])
        ra = ra_dir / f"{h['Mã bài']}.mp4"
        try:
            dung_video.dung(Path(video[h["Mã video"]]["File gốc"]), ra, nd["Tiêu đề video"], nd["Lời bình"], cfg)
        except Exception as e:
            bc.loi("dung_video", f"{h['Mã bài']}: {e}")
            kho.sua("HANG_DOI", "Mã bài", {h["Mã bài"]: {"Trạng thái": TT_LOI, "Ghi chú": f"Dựng lỗi: {str(e)[:200]}"}})
            if bc.cd.bi_khoa("dung_video"):
                break
            continue
        bc.cd.thanh_cong("dung_video")
        kho.sua("HANG_DOI", "Mã bài", {h["Mã bài"]: {
            **nd, "File dựng": str(ra), "Trạng thái": TT_CHO_DUYET if duyet else TT_SAN_SANG,
            "Duyệt đăng": False if duyet else True}})
        n += 1
    nk.tin("dung_video", f"Dựng xong {n}/{len(hang)} video")
    return n


def tim_video(bc: BoiCanh, ngay: date) -> int:
    if bc.cd.bi_khoa("tim_video"):
        bc.nk.loi("tim_video", "Bước tìm video đang bị khóa, bỏ qua")
        return 0
    can = [n for n in nhu_cau_video(bc, ngay) if n["can"] > 0]
    if not can:
        return 0
    if bc.thu:
        for n in can:
            bc.nk.tin("tim_video", f"[THỬ] cần {n['can']} video cho {n['Mã SP']} — từ khóa: {', '.join(n['tu_khoa'])}")
        return 0
    try:
        with bc.trinh_duyet() as ctx:
            so = rednote.tim_video(ctx, bc.kho, bc.cfg, bc.nk, can)
    except Exception as e:
        bc.loi("tim_video", str(e))
        return 0
    if so == 0:
        bc.loi("tim_video", f"Không tải được video nào cho {len(can)} sản phẩm")
    else:
        bc.cd.thanh_cong("tim_video")
    return so


def chuan_bi(bc: BoiCanh, ngay: date) -> dict:
    from .shopee import nhap_san_pham

    try:
        nhap_san_pham(bc.kho, bc.cfg, bc.nk)
    except Exception as e:
        bc.loi("nhap_san_pham", str(e))
    len_lich(bc, ngay)
    tim_video(bc, ngay)
    gan_video(bc, ngay)
    dung_cac_video(bc, ngay)
    hang = [h for h in bc.kho.doc("HANG_DOI") if h["Ngày"] == ngay.isoformat()]
    dem = {}
    for h in hang:
        dem[h["Trạng thái"]] = dem.get(h["Trạng thái"], 0) + 1
    return dem


# ===================================================================== BƯỚC 4: đăng
def hang_can_dang(bc: BoiCanh, luc: datetime) -> list[dict]:
    trang = {str(t["Mã trang"]).strip(): t for t in bc.kho.doc("TRANG")}
    gio = luc.strftime("%H:%M")
    hang = [h for h in bc.kho.doc("HANG_DOI") if h["Ngày"] == luc.date().isoformat()
            and str(h.get("Khung giờ", "")).zfill(5) <= gio
            and (h["Trạng thái"] == TT_SAN_SANG or (h["Trạng thái"] == TT_CHO_DUYET and la_dung(h.get("Duyệt đăng"))))]
    hang.sort(key=lambda h: (str(h["Khung giờ"]).zfill(5), h["Mã bài"]))
    kq, da_trang = [], set()
    for h in hang:  # mỗi trang tối đa 1 bài mỗi lượt để giữ khoảng cách
        t = trang.get(str(h["Mã trang"]).strip(), {})
        if h["Mã trang"] in da_trang or not trang_duoc_tu_dang(t):
            continue
        da_trang.add(h["Mã trang"])
        kq.append(dict(h, _page_id=str(t.get("Page ID", "")).strip()))
    random.shuffle(kq)
    return kq


def kiem_tra_truoc_khi_dang(h: dict) -> str:
    if not h["_page_id"]:
        return "trang chưa có Page ID"
    if not Path(h.get("File dựng", "")).exists():
        return "không thấy file video đã dựng"
    if not caption_hop_le(h.get("Caption", "")):
        return "caption có link/chữ shopee — không được phép"
    if la_chu_de(h.get("Mã SP")) and not str(h.get("Link Sub_ID", "")).strip():
        return ""  # chế độ chỉ video: được đăng khi chưa có link
    if not link_hop_le(h.get("Link Sub_ID", ""), h["Sub_ID"]):
        return "link Sub_ID sai hoặc thiếu"
    return ""


def dang_bai(bc: BoiCanh, cho: bool = True) -> int:
    nk, kho, cfg = bc.nk, bc.kho, bc.cfg
    if bc.cd.bi_khoa("dang_bai"):
        nk.loi("dang_bai", "Bước đăng bài đang bị khóa, không đăng")
        return 0
    if cho and not bc.thu:
        nghi(cfg["lich_dang"]["tre_ngau_nhien_phut"], 60)
    hang = hang_can_dang(bc, bay_gio())
    if not hang:
        nk.tin("dang_bai", "Không có bài nào tới giờ đăng (hoặc chưa được duyệt)")
        return 0
    n = 0
    ctx_mgr = bc.trinh_duyet() if not bc.thu else None
    ctx = ctx_mgr.__enter__() if ctx_mgr else None
    try:
        for i, h in enumerate(hang):
            loi = kiem_tra_truoc_khi_dang(h)
            if loi:
                bc.loi("dang_bai", f"{h['Mã bài']}: {loi}")
                kho.sua("HANG_DOI", "Mã bài", {h["Mã bài"]: {"Trạng thái": TT_LOI, "Ghi chú": loi}})
                continue
            if bc.thu:
                nk.tin("dang_bai", f"[THỬ] sẽ đăng {h['Mã bài']} lên trang {h['Mã trang']} ({h['Sub_ID']})")
                continue
            if i > 0:
                nghi(cfg["lich_dang"]["nghi_giua_trang_phut"], 60)
            try:
                facebook.dang_reel(ctx, h["_page_id"], str(Path(h["File dựng"]).resolve()), h["Caption"])
            except Exception as e:
                bc.loi("dang_bai", f"{h['Mã bài']}: {e}")
                kho.sua("HANG_DOI", "Mã bài", {h["Mã bài"]: {"Trạng thái": TT_LOI, "Ghi chú": str(e)[:300]}})
                if bc.cd.bi_khoa("dang_bai"):
                    break
                continue
            bc.cd.thanh_cong("dang_bai")
            kho.sua("HANG_DOI", "Mã bài", {h["Mã bài"]: {"Trạng thái": TT_DA_DANG, "Giờ đăng thực": chuoi_gio(),
                                                        "Trạng thái link": LINK_CHO_XU_HUONG}})
            nk.tin("dang_bai", f"Đã đăng {h['Mã bài']} lên trang {h['Mã trang']}")
            n += 1
    finally:
        if ctx_mgr:
            ctx_mgr.__exit__(None, None, None)
    return n


# ===================================================================== BƯỚC 4b: đo view, xu hướng, gắn link
def theo_doi(bc: BoiCanh) -> dict:
    kho, cfg, nk = bc.kho, bc.cfg, bc.nk
    kq = {"cap_nhat": 0, "xu_huong_moi": [], "da_gan": 0}
    trang = {str(t["Mã trang"]).strip(): t for t in kho.doc("TRANG")}
    hang = kho.doc("HANG_DOI")
    moc = bay_gio() - timedelta(days=int(cfg["sang_loc"]["so_ngay_tinh"]) + 2)
    da_dang = [h for h in hang if h["Trạng thái"] == TT_DA_DANG and (doc_gio(h.get("Giờ đăng thực")) or moc) >= moc]
    if not da_dang:
        return kq
    if bc.thu:
        nk.tin("theo_doi", f"[THỬ] sẽ đo view {len(da_dang)} bài đã đăng")
        return kq
    if bc.cd.bi_khoa("theo_doi"):
        nk.loi("theo_doi", "Bước theo dõi đang bị khóa")
        return kq
    biet = {h["Link bài"] for h in hang if h.get("Link bài")}
    sua: dict[str, dict] = {}
    with bc.trinh_duyet() as ctx:
        # 1) đọc view từng trang + điền link bài còn thiếu
        for ma_trang in sorted({h["Mã trang"] for h in da_dang}):
            pid = str(trang.get(str(ma_trang).strip(), {}).get("Page ID", "")).strip()
            if not pid:
                continue
            try:
                reels = facebook.doc_reels(ctx, pid)
            except Exception as e:
                bc.loi("theo_doi", f"Trang {ma_trang}: {e}")
                continue
            bc.cd.thanh_cong("theo_doi")
            thieu = sorted([h for h in da_dang if h["Mã trang"] == ma_trang and not h.get("Link bài")],
                           key=lambda h: h.get("Giờ đăng thực", ""), reverse=True)
            moi = [r for r in reels if r["link"] not in biet]
            for h, r in zip(thieu, moi):
                h["Link bài"] = r["link"]
                biet.add(r["link"])
                sua.setdefault(h["Mã bài"], {})["Link bài"] = r["link"]
            view = {r["link"]: r["view"] for r in reels if r["view"] is not None}
            for h in da_dang:
                if h["Mã trang"] == ma_trang and h.get("Link bài") in view:
                    h["View"] = view[h["Link bài"]]
                    sua.setdefault(h["Mã bài"], {}).update({"View": h["View"], "Giờ đo view": chuoi_gio()})
                    kq["cap_nhat"] += 1
        # 2) xu hướng
        nguong = int(cfg["xu_huong"]["view_toi_thieu"])
        for h in da_dang:
            v = so_luot(h.get("View")) or 0
            if h.get("Trạng thái link") == LINK_CHO_XU_HUONG and v >= nguong and h.get("Link bài"):
                if cfg["xu_huong"]["gan_link_can_duyet"]:
                    h["Trạng thái link"] = LINK_CHO_DUYET
                    sua.setdefault(h["Mã bài"], {})["Trạng thái link"] = LINK_CHO_DUYET
                    kq["xu_huong_moi"].append(h)
                else:
                    h["Duyệt gắn link"] = "TRUE"
        # 3) gắn link cho bài đã được duyệt
        for h in da_dang:
            if not (la_dung(h.get("Duyệt gắn link")) and h.get("Link bài") and h.get("Trạng thái link") != LINK_DA_GAN):
                continue
            if bc.cd.bi_khoa("gan_link"):
                break
            if not str(h.get("Link Sub_ID", "")).strip():
                nk.canh("gan_link", f"{h['Mã bài']}: video chỉ-video chưa có link — dán link vào cột 'Link Sub_ID' để gắn")
                continue
            if not link_hop_le(h.get("Link Sub_ID", ""), h["Sub_ID"]):
                bc.loi("gan_link", f"{h['Mã bài']}: link Sub_ID sai, không gắn")
                continue
            pid = str(trang.get(str(h["Mã trang"]).strip(), {}).get("Page ID", "")).strip()
            noi_dung_bl = h.get("Bình luận link") or tao_binh_luan(h["Link Sub_ID"], h["Mã bài"])
            try:
                facebook.binh_luan(ctx, pid, h["Link bài"], noi_dung_bl)
            except Exception as e:
                bc.loi("gan_link", f"{h['Mã bài']}: {e}")
                continue
            bc.cd.thanh_cong("gan_link")
            sua.setdefault(h["Mã bài"], {}).update({"Trạng thái link": LINK_DA_GAN, "Duyệt gắn link": True})
            kq["da_gan"] += 1
            time.sleep(random.uniform(20, 60))
    kho.sua("HANG_DOI", "Mã bài", sua)
    nk.tin("theo_doi", f"Cập nhật view {kq['cap_nhat']} bài, {len(kq['xu_huong_moi'])} bài mới lên xu hướng, "
                       f"gắn link {kq['da_gan']} bài")
    return kq
