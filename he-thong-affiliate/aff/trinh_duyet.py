"""Mở Cốc Cốc (hoặc Chromium) bằng Playwright với hồ sơ riêng đã đăng nhập sẵn."""
from __future__ import annotations

import os
import re
from contextlib import contextmanager
from pathlib import Path

from .tienich import DU_LIEU, bay_gio, duong_dan

_LOCAL = os.environ.get("LOCALAPPDATA", "")
# Cốc Cốc (cài cho mọi người hoặc chỉ người dùng hiện tại) trước, rồi tới Chrome
CHROME = [
    "C:/Program Files/CocCoc/Browser/Application/browser.exe",
    "C:/Program Files (x86)/CocCoc/Browser/Application/browser.exe",
    f"{_LOCAL}/CocCoc/Browser/Application/browser.exe" if _LOCAL else "",
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    f"{_LOCAL}/Google/Chrome/Application/chrome.exe" if _LOCAL else "",
]


def tim_trinh_duyet(cfg: dict) -> str | None:
    """Cốc Cốc trong cấu hình -> Chrome -> None (dùng Chromium của Playwright)."""
    for exe in ((cfg.get("trinh_duyet") or {}).get("duong_dan"), *CHROME):
        if exe and Path(exe).exists():
            return str(exe)
    return None


def mo_de_dang_nhap(cfg: dict, cac_trang: list[str]) -> int:
    """Mở Cốc Cốc như bình thường (KHÔNG chế độ điều khiển tự động) bằng hồ sơ riêng của công cụ,
    để đăng nhập tay. Chờ người dùng đóng cửa sổ — khi đó phiên đăng nhập đã được lưu."""
    import subprocess

    ho_so = duong_dan(cfg["trinh_duyet"]["thu_muc_ho_so"])
    ho_so.mkdir(parents=True, exist_ok=True)
    exe = tim_trinh_duyet(cfg)
    if not exe:
        return -1
    p = subprocess.Popen([exe, f"--user-data-dir={ho_so}", "--no-first-run", "--no-default-browser-check",
                          "--new-window", *cac_trang])
    return p.wait()


@contextmanager
def mo(cfg: dict):
    from playwright.sync_api import sync_playwright

    td = cfg["trinh_duyet"]
    ho_so = duong_dan(td["thu_muc_ho_so"])
    ho_so.mkdir(parents=True, exist_ok=True)
    tham_so = dict(user_data_dir=str(ho_so), headless=bool(td.get("an_cua_so")), viewport=None,
                   locale="vi-VN", accept_downloads=True,
                   # ẩn dấu hiệu "đang bị điều khiển tự động": Rednote hay tự đăng xuất / chặn khi thấy dấu hiệu này
                   ignore_default_args=["--enable-automation"],
                   args=["--start-maximized", "--disable-blink-features=AutomationControlled"])
    exe = tim_trinh_duyet(cfg)  # Cốc Cốc -> Chrome -> Chromium dự phòng
    if exe:
        tham_so["executable_path"] = exe
    with sync_playwright() as p:
        try:
            ctx = p.chromium.launch_persistent_context(**tham_so)
        except Exception as e:
            raise RuntimeError(
                "Không mở được trình duyệt của công cụ. Thường là do cửa sổ Cốc Cốc mở từ nút "
                "'Đăng nhập tài khoản' VẪN ĐANG MỞ: hãy ĐÓNG hẳn cửa sổ đó rồi bấm chạy lại. "
                f"(chi tiết: {str(e).splitlines()[0][:200]})") from e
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
