"""Bước 4: đăng Reels lên Trang qua Meta Business Suite, đọc view, bình luận link — bằng trình duyệt.

Không dùng API: trình duyệt dùng hồ sơ đã đăng nhập tài khoản quản lý chung các Trang.
Giao diện Facebook đổi thường xuyên: các chữ trên nút được gom vào NUT để dễ chỉnh.
"""
from __future__ import annotations

import re
import time

from .tienich import so_luot
from .trinh_duyet import bam_chu, chup_loi, trang_moi

NUT = {
    "tiep": ["Tiếp", "Next"],
    "chia_se": ["Chia sẻ", "Share", "Đăng", "Publish", "Đăng ngay", "Share now"],
    "chuyen_trang": ["Chuyển ngay", "Switch now", "Chuyển", "Switch", "Chuyển sang Trang"],
}
LINK_SOAN_REEL = "https://business.facebook.com/latest/reels_composer/?asset_id={page_id}"
LINK_REELS_TRANG = "https://www.facebook.com/{page_id}/reels/"
O_NHAP_CHU = 'div[contenteditable="true"][role="textbox"]'
CHU_THANH_CONG = re.compile(r"(đã được chia sẻ|đã đăng|đã chia sẻ|has been shared|was shared|published|đang xử lý|processing)", re.I)


class LoiFacebook(RuntimeError):
    pass


def dang_reel(ctx, page_id: str, video: str, caption: str) -> None:
    page = trang_moi(ctx)
    try:
        page.goto(LINK_SOAN_REEL.format(page_id=page_id), wait_until="domcontentloaded")
        time.sleep(6)
        o_file = page.locator('input[type="file"]').first
        o_file.set_input_files(video)
        time.sleep(10)  # chờ tải video lên
        o_chu = page.locator(O_NHAP_CHU).first
        o_chu.wait_for(state="visible", timeout=60_000)
        o_chu.click()
        page.keyboard.insert_text(caption)
        time.sleep(2)
        for _ in range(3):  # 1-2 bước "Tiếp" tùy phiên bản giao diện
            if not bam_chu(page, NUT["tiep"], 5000):
                break
            time.sleep(4)
        if not bam_chu(page, NUT["chia_se"], 15000):
            raise LoiFacebook("không thấy nút Chia sẻ")
        for _ in range(60):  # chờ tối đa ~3 phút
            time.sleep(3)
            if CHU_THANH_CONG.search(page.inner_text("body")[:20000]):
                return
        raise LoiFacebook("không thấy xác nhận đã đăng")
    except Exception as e:
        raise LoiFacebook(f"{e} | ảnh: {chup_loi(page, 'fb_dang')}") from e
    finally:
        page.close() if len(ctx.pages) > 1 else None


JS_REELS = """() => [...document.querySelectorAll('a[href*="/reel/"]')].map(a => ({
  href: a.href.split('?')[0], text: a.innerText || a.getAttribute('aria-label') || ''}))"""


def doc_reels(ctx, page_id: str, cuon: int = 3) -> list[dict]:
    """Danh sách reel mới nhất trên tab Reels của Trang: [{link, view}] theo thứ tự mới -> cũ."""
    page = trang_moi(ctx)
    try:
        page.goto(LINK_REELS_TRANG.format(page_id=page_id), wait_until="domcontentloaded")
        time.sleep(6)
        for _ in range(cuon):
            page.mouse.wheel(0, 2500)
            time.sleep(2)
        kq, da = [], set()
        for r in page.evaluate(JS_REELS):
            link = re.sub(r"/+$", "/", r["href"]).rstrip("/")
            if link in da:
                continue
            da.add(link)
            kq.append({"link": link, "view": so_luot(r["text"])})
        return kq
    except Exception as e:
        raise LoiFacebook(f"{e} | ảnh: {chup_loi(page, 'fb_reels')}") from e
    finally:
        page.close() if len(ctx.pages) > 1 else None


def chuyen_sang_trang(page, page_id: str):
    """Chuyển hồ sơ đang dùng sang Trang để bình luận dưới tên Trang."""
    page.goto(f"https://www.facebook.com/{page_id}", wait_until="domcontentloaded")
    time.sleep(5)
    if bam_chu(page, NUT["chuyen_trang"], 5000):
        time.sleep(3)
        bam_chu(page, NUT["chuyen_trang"], 4000)  # hộp xác nhận (nếu có)
        time.sleep(6)


def binh_luan(ctx, page_id: str, link_bai: str, noi_dung: str) -> None:
    page = trang_moi(ctx)
    try:
        chuyen_sang_trang(page, page_id)
        page.goto(link_bai, wait_until="domcontentloaded")
        time.sleep(6)
        o = page.locator(f'{O_NHAP_CHU}[aria-label*="ình luận"], {O_NHAP_CHU}[aria-label*="omment"]').first
        o.wait_for(state="visible", timeout=20_000)
        o.click()
        dong = noi_dung.split("\n")
        for i, d in enumerate(dong):
            page.keyboard.insert_text(d)
            if i < len(dong) - 1:
                page.keyboard.press("Shift+Enter")
        time.sleep(1)
        page.keyboard.press("Enter")
        time.sleep(5)
        dau = re.split(r"[^\w\s,.!]", noi_dung)[0].strip()[:20]  # phần chữ trước emoji/link
        if dau and dau not in page.inner_text("body"):
            raise LoiFacebook("không thấy bình luận vừa gửi")
    except Exception as e:
        raise LoiFacebook(f"{e} | ảnh: {chup_loi(page, 'fb_binh_luan')}") from e
    finally:
        page.close() if len(ctx.pages) > 1 else None
