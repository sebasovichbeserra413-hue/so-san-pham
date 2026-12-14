"""Bước 2b: tìm & tải video nguồn trên Rednote (xiaohongshu.com) bằng trình duyệt đã đăng nhập.

Nguồn ưu tiên: (1) bài mới của các tài khoản đã follow (tab NGUON_THEO_DOI),
(2) tìm theo từ khóa của sản phẩm. Lọc: video, mới đăng, đủ lượt thích, dọc, không quá dài.

Ghi chú: giao diện web Rednote thay đổi thường xuyên. Các bộ chọn (selector) được gom ở đầu file
để dễ chỉnh. Khi lỗi, ảnh chụp màn hình nằm ở du_lieu/anh_loi.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote

from .dung_video import la_video_doc, tham_do
from .kho import VID_MOI
from .tienich import DU_LIEU, chuoi_gio, la_dung, nghi, so_luot
from .trinh_duyet import chup_loi, trang_moi
from .tu_khoa import khop_tu_khoa

TRANG_CHU = "https://www.xiaohongshu.com"  # đổi bằng rednote.ten_mien trong cấu hình
DUONG_TIM = "/search_result?keyword={kw}&source=web_search_result_notes"

# Lấy danh sách bài đang hiện trên trang (hồ sơ hoặc kết quả tìm kiếm)
JS_DS_BAI = """() => [...document.querySelectorAll('section.note-item, div.note-item')].map(s => {
  const a = [...s.querySelectorAll('a[href]')].find(x => /xsec_token|\\/explore\\//.test(x.getAttribute('href')));
  return a ? {href: a.href, video: !!s.querySelector('.play-icon, [class*="play"], svg.play')} : null;
}).filter(Boolean)"""

# Đọc chi tiết bài từ dữ liệu trang. Link video lấy lần lượt từ: luồng h264/h265/av1, khóa video gốc, thẻ <video>.
JS_CHI_TIET = """() => {
  const s = window.__INITIAL_STATE__; if (!s || !s.note) return null;
  const g = v => (v && typeof v === 'object' && ('_rawValue' in v || '_value' in v)) ? (v._rawValue ?? v._value) : v;
  const m = g(s.note.noteDetailMap) || {};
  const k = Object.keys(m).find(x => m[x] && m[x].note && m[x].note.noteId); if (!k) return null;
  const n = m[k].note, v = n.video || {}, st = ((v.media || {}).stream) || {};
  const ds = [...(st.h264 || []), ...(st.h265 || []), ...(st.av1 || []), ...(st.h266 || [])];
  let url = '';
  for (const h of ds) { url = h.masterUrl || (h.backupUrls || [])[0] || ''; if (url) break; }
  const khoa = ((v.consumer || {}).originVideoKey) || '';
  if (!url && khoa) url = 'https://sns-video-bd.xhscdn.com/' + khoa;
  const el = document.querySelector('video');
  const src = el && /^https?:/.test(el.currentSrc || '') ? el.currentSrc : '';
  return {id: n.noteId, type: n.type || (n.video ? 'video' : ''), co_video: !!n.video, title: n.title || '', desc: n.desc || '',
          time: n.time || 0, likes: (n.interactInfo || {}).likedCount || '0', user: (n.user || {}).nickname || '',
          url: url || src, dur: (v.capa || {}).duration || 0, cac_khoa: Object.keys(n).join(',').slice(0, 200),
          cac_luong: ds.length};
}"""

# Bấm phát (tắt tiếng) để trình duyệt chịu tải video khi dữ liệu trang không có sẵn link
JS_PHAT = """() => { const v = document.querySelector('video'); if (v) { v.muted = true; v.play().catch(() => {}); } }"""

# Trạng thái đăng nhập: đọc dữ liệu trang + thanh bên (mục "Tôi/我" chỉ có khi đã đăng nhập)
JS_DANG_NHAP = """() => {
  const s = window.__INITIAL_STATE__ || {}, u = s.user || {};
  const g = v => (v && typeof v === 'object' && ('_value' in v || '_rawValue' in v)) ? (v._value ?? v._rawValue) : v;
  const info = g(u.userInfo) || {};
  const ben = document.querySelector('.side-bar a[href*="/user/profile/"], li.user a[href*="/user/profile/"]');
  const id_ben = ben ? ben.href.split('/user/profile/')[1].split('?')[0] : '';
  const nut_dn = document.querySelector('.login-btn, #login-btn, .login-container, .qrcode-img');
  const ok = g(u.loggedIn) === true || !!id_ben || (!!info.userId && !info.guest && !nut_dn);
  return {ok, ro: ok || !!nut_dn || g(u.loggedIn) === false, id: id_ben || (ok ? info.userId || '' : '')};
}"""


def cho_dang_nhap(page, trang_chu: str, nk, cho_giay: int = 300) -> str:
    """Mở Rednote; nếu đang bị đăng xuất thì chờ người dùng quét QR ngay trong cửa sổ của công cụ.
    Trả về mã tài khoản của bạn ("" nếu không biết), báo lỗi nếu hết giờ chờ mà vẫn chưa đăng nhập."""
    page.goto(trang_chu + "/explore", wait_until="domcontentloaded")
    time.sleep(5)
    tt = page.evaluate(JS_DANG_NHAP)
    if tt["ok"] or not tt["ro"]:
        return tt["id"]
    nk.canh("rednote", "Rednote ĐANG BỊ ĐĂNG XUẤT trong cửa sổ của công cụ. Hãy quét mã QR (hoặc bấm Đăng nhập) "
                       f"NGAY TRONG CỬA SỔ CỐC CỐC VỪA MỞ — công cụ đợi {cho_giay // 60} phút rồi tự chạy tiếp. "
                       f"{chup_loi(page, 'rednote_dang_xuat')}")
    try:
        page.bring_to_front()
        page.locator(".login-btn, #login-btn").first.click(timeout=3000)
    except Exception:  # noqa: BLE001
        pass
    het = time.time() + cho_giay
    lan = 0
    while time.time() < het:
        time.sleep(5)
        lan += 1
        try:
            if lan % 6 == 0 and not page.locator(".qrcode-img, .login-container").count():
                page.goto(trang_chu + "/explore", wait_until="domcontentloaded")
                time.sleep(3)
            tt = page.evaluate(JS_DANG_NHAP)
        except Exception:  # noqa: BLE001  (trang đang tải lại sau khi đăng nhập)
            continue
        if tt["ok"]:
            nk.tin("rednote", "✅ Đã đăng nhập Rednote, chạy tiếp.")
            page.goto(trang_chu + "/explore", wait_until="domcontentloaded")
            time.sleep(4)
            return page.evaluate(JS_DANG_NHAP)["id"]
    raise RuntimeError("Rednote chưa đăng nhập trong cửa sổ của công cụ. Bấm '4. Đăng nhập tài khoản' (tab Cài đặt "
                       "lần đầu), đăng nhập Rednote, ĐÓNG cửa sổ đó rồi chạy lại.")


def ma_bai(link: str) -> str:
    m = re.search(r"/(?:explore|discovery/item)/([0-9a-f]{20,})", link) or re.search(r"/([0-9a-f]{24})(?:\?|$)", link)
    return m.group(1) if m else ""


def _cuon(page, lan=3):
    for _ in range(lan):
        page.mouse.wheel(0, 2500)
        time.sleep(1.5)


def ds_bai(page, url: str, toi_da: int) -> list[dict]:
    page.goto(url, wait_until="domcontentloaded")
    time.sleep(4)
    _cuon(page, 2)
    kq, da = [], set()
    for b in page.evaluate(JS_DS_BAI):
        m = ma_bai(b["href"])
        if m and m not in da and b["video"]:
            da.add(m)
            kq.append(b)
    return kq[:toi_da]


def chi_tiet(page, link: str) -> dict | None:
    bat_duoc = []

    def nghe(resp):
        u = resp.url
        loai = (resp.headers.get("content-type") or "") if hasattr(resp, "headers") else ""
        if ("xhscdn" in u or "sns-video" in u) and (".mp4" in u or loai.startswith("video/")):
            bat_duoc.append(u)

    page.on("response", nghe)
    try:
        page.goto(link, wait_until="domcontentloaded")
        time.sleep(4)
        d = page.evaluate(JS_CHI_TIET)
        if d and d.get("co_video") and not d.get("url"):
            page.evaluate(JS_PHAT)
            time.sleep(3)
            d = page.evaluate(JS_CHI_TIET) or d
    finally:
        page.remove_listener("response", nghe)
    if not d:
        return None
    if not d.get("url") and bat_duoc:
        d["url"] = bat_duoc[0]
    d["link"] = link
    d["likes_so"] = so_luot(d.get("likes")) or 0
    return d


def tai(ctx, url: str, ra: Path, trang_chu: str = TRANG_CHU) -> Path:
    r = ctx.request.get(url, headers={"Referer": trang_chu + "/"}, timeout=120_000)
    if not r.ok:
        raise RuntimeError(f"tải video lỗi HTTP {r.status}")
    ra.write_bytes(r.body())
    return ra


def dat_tieu_chi(d: dict, cfg: dict) -> tuple[bool, str]:
    r = cfg["rednote"]
    if d.get("type") != "video" or not d.get("url"):
        return False, "không phải video"
    if d.get("time"):
        ngay = datetime.fromtimestamp(int(d["time"]) / 1000)
        if ngay < datetime.now() - timedelta(days=r["so_ngay_moi"]):
            return False, "video cũ"
    if d["likes_so"] < r["luot_thich_min"]:
        return False, "ít lượt thích"
    if d.get("dur") and float(d["dur"]) > r["thoi_luong_max_giay"]:
        return False, "quá dài"
    return True, ""


def tim_video(ctx, kho, cfg, nk, nhu_cau: list[dict]) -> int:
    """nhu_cau: [{"Mã SP", "Ngách", "tu_khoa": [...], "can": số video cần}] -> số video tải được."""
    thu_muc = DU_LIEU / "video_goc"
    thu_muc.mkdir(parents=True, exist_ok=True)
    da_co = {d["Mã video"] for d in kho.doc("VIDEO_NGUON")}
    trang_chu = str(cfg["rednote"].get("ten_mien") or TRANG_CHU).rstrip("/")
    page = trang_moi(ctx)
    them: list[dict] = []
    con_can = {n["Mã SP"]: n for n in nhu_cau if n["can"] > 0}
    if not con_can:
        return 0
    try:
        cho_dang_nhap(page, trang_chu, nk, cho_giay=180)
    except RuntimeError as e:
        nk.loi("rednote", str(e))
        return 0

    def xu_ly(link, tai_khoan_mac_dinh="", ngach_nguon="", sp_dich=None):
        m = ma_bai(link)
        if not m or m in da_co or not con_can:
            return
        da_co.add(m)
        nghi(cfg["rednote"]["nghi_giua_trang_giay"])
        d = chi_tiet(page, link)
        if not d:
            return
        ok, _ = dat_tieu_chi(d, cfg)
        if not ok:
            return
        van_ban = f"{d['title']} {d['desc']}"
        if sp_dich is not None:  # kết quả tìm theo từ khóa của chính sản phẩm này
            sp = sp_dich if sp_dich["Mã SP"] in con_can else None
        else:                    # bài của tài khoản follow: phải khớp từ khóa sản phẩm
            sp = next((n for n in con_can.values() if not n["Mã SP"].startswith("CHU_DE_")
                       and khop_tu_khoa(van_ban, n["tu_khoa"]) and (not ngach_nguon or n["Ngách"] == ngach_nguon)), None)
            if sp is None and ngach_nguon:  # tài khoản đã chọn lọc theo ngách -> nhận cho suất chỉ video
                sp = con_can.get("CHU_DE_" + ngach_nguon)
        if not sp:
            return
        f = thu_muc / f"{m}.mp4"
        try:
            tai(ctx, d["url"], f, trang_chu)
            tt = tham_do(f)
        except Exception as e:
            nk.canh("tim_video", f"tải {link} lỗi: {e}")
            f.unlink(missing_ok=True)
            return
        if not la_video_doc(tt):
            f.unlink(missing_ok=True)
            return
        them.append({"Mã video": m, "Link Rednote": link, "Tiêu đề": d["title"][:120],
                     "Tài khoản": d.get("user") or tai_khoan_mac_dinh, "Ngách": sp["Ngách"], "Mã SP": sp["Mã SP"],
                     "Từ khóa": ", ".join(sp["tu_khoa"][:2]), "Lượt thích": d["likes_so"],
                     "Ngày đăng gốc": datetime.fromtimestamp(int(d["time"]) / 1000).strftime("%Y-%m-%d") if d.get("time") else "",
                     "File gốc": str(f), "Thời lượng": round(tt["dai"], 1), "Trạng thái": VID_MOI,
                     "Ngày tìm": chuoi_gio()})
        sp["can"] -= 1
        if sp["can"] <= 0:
            con_can.pop(sp["Mã SP"], None)

    # (1) tài khoản đã follow
    nguon = [n for n in kho.doc("NGUON_THEO_DOI") if la_dung(n.get("Bật")) and n.get("Link tài khoản Rednote")]
    quet = {}
    for n in nguon:
        if not con_can:
            break
        try:
            for b in ds_bai(page, n["Link tài khoản Rednote"], cfg["rednote"]["so_bai_moi_tai_khoan"]):
                xu_ly(b["href"], n.get("Tên", ""), str(n.get("Ngách", "")).strip().upper())
            quet[n["Link tài khoản Rednote"]] = {"Lần quét cuối": chuoi_gio()}
        except Exception as e:
            nk.canh("tim_video", f"quét {n['Link tài khoản Rednote']} lỗi: {e} {chup_loi(page, 'rednote_follow')}")
    kho.sua("NGUON_THEO_DOI", "Link tài khoản Rednote", quet)

    # (2) tìm theo từ khóa
    for sp in list(con_can.values()):
        for kw in sp["tu_khoa"]:
            if sp["Mã SP"] not in con_can:
                break
            try:
                nghi(cfg["rednote"]["nghi_giua_trang_giay"])
                for b in ds_bai(page, trang_chu + DUONG_TIM.format(kw=quote(kw)), cfg["rednote"]["so_ung_vien_moi_tu_khoa"]):
                    xu_ly(b["href"], sp_dich=sp)
            except Exception as e:
                nk.canh("tim_video", f"tìm '{kw}' lỗi: {e} {chup_loi(page, 'rednote_tim')}")
    kho.them("VIDEO_NGUON", them)
    nk.tin("tim_video", f"Tải được {len(them)} video mới; còn {len(con_can)} sản phẩm chưa có video")
    return len(them)
