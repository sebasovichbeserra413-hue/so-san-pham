"""Mở Cốc Cốc (hoặc Chromium) bằng Playwright với hồ sơ riêng đã đăng nhập sẵn."""
from __future__ import annotations

import re
from contextlib import contextmanager
from pathlib import Path

from .tienich import DU_LIEU, bay_gio, duong_dan


CHROME = [
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
]


@contextmanager
def mo(cfg: dict):
    from playwright.sync_api import sync_playwright

    td = cfg["trinh_duyet"]
    ho_so = duong_dan(td["thu_muc_ho_so"])
    ho_so.mkdir(parents=True, exist_ok=True)
    tham_so = dict(user_data_dir=str(ho_so), headless=bool(td.get("an_cua_so")), viewport=None,
                   locale="vi-VN", accept_downloads=True, args=["--start-maximized"])
    for exe in (td.get("duong_dan"), *CHROME):  # Cốc Cốc -> Chrome -> Chromium dự phòng
        if exe and Path(exe).exists():
            tham_so["executable_path"] = exe
            break
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(**tham_so)
        ctx.set_default_timeout(30_000)
        try:
            yield ctx
        finally:
            ctx.close()


def trang_moi(ctx):
    return ctx.pages[0] if ctx.pages and ctx.pages[0].url in ("about:blank", "") else ctx.new_page()


def bam_chu(page, cac_chu: list[str], cho_ms: int = 8000) -> bool:
    """Bấm nút/đường dẫn có một trong các chữ (tiếng Việt hoặc tiếng Anh). Trả về False nếu không thấy."""
    mau = re.compile("^\\s*(" + "|".join(re.escape(c) for c in cac_chu) + ")\\s*$", re.I)
    for vai_tro in ("button", "link", "menuitem"):
        o = page.get_by_role(vai_tro, name=mau)
        try:
            o.last.wait_for(state="visible", timeout=cho_ms)
            o.last.click()
            return True
        except Exception:
            cho_ms = 1500  # các vai trò sau chỉ thử nhanh
    return False


def chup_loi(page, ten: str) -> str:
    d = DU_LIEU / "anh_loi"
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{bay_gio():%Y%m%d_%H%M%S}_{re.sub(r'[^A-Za-z0-9_]', '_', ten)}.png"
    try:
        page.screenshot(path=str(f), full_page=False)
    except Exception:
        return ""
    return str(f)
