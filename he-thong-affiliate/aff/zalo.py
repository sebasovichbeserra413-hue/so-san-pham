"""Gửi báo cáo vào nhóm Zalo qua chat.zalo.me (trình duyệt đã quét QR đăng nhập 1 lần)."""
from __future__ import annotations

import time

from .trinh_duyet import chup_loi, trang_moi

O_TIM = "#contact-search-input"
O_NHAP = '#richInput, div[contenteditable="true"]'


class LoiZalo(RuntimeError):
    pass


def gui_nhom(ctx, ten_nhom: str, noi_dung: str) -> None:
    page = trang_moi(ctx)
    try:
        page.goto("https://chat.zalo.me/", wait_until="domcontentloaded")
        o_tim = page.locator(O_TIM)
        o_tim.wait_for(state="visible", timeout=60_000)
        o_tim.click()
        o_tim.fill(ten_nhom)
        time.sleep(3)
        page.get_by_text(ten_nhom, exact=True).first.click()
        time.sleep(3)
        o = page.locator(O_NHAP).last
        o.wait_for(state="visible", timeout=20_000)
        # Zalo giới hạn độ dài 1 tin: chia thành nhiều tin ~1800 ký tự
        for doan in _chia(noi_dung, 1800):
            o.click()
            dong = doan.split("\n")
            for i, d in enumerate(dong):
                page.keyboard.insert_text(d)
                if i < len(dong) - 1:
                    page.keyboard.press("Shift+Enter")
            page.keyboard.press("Enter")
            time.sleep(2)
    except Exception as e:
        raise LoiZalo(f"{e} | ảnh: {chup_loi(page, 'zalo')}") from e
    finally:
        page.close() if len(ctx.pages) > 1 else None


def _chia(s: str, n: int) -> list[str]:
    kq, cur = [], ""
    for d in s.split("\n"):
        if len(cur) + len(d) + 1 > n and cur:
            kq.append(cur.rstrip("\n"))
            cur = ""
        cur += d + "\n"
    if cur.strip():
        kq.append(cur.rstrip("\n"))
    return kq
