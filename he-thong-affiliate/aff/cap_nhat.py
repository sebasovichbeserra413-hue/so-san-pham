"""Tự cập nhật bản mới nhất từ GitHub, GIỮ NGUYÊN cấu hình và dữ liệu của bạn."""
from __future__ import annotations

import io
import re
import shutil
import time
import urllib.request
import zipfile

from .tienich import GOC

NGUON = ("https://codeload.github.com/sebasovichbeserra413-hue/so-san-pham/zip/refs/heads/"
         "claude/hopeful-euler-txwgfd")
THU_MUC_CON = "he-thong-affiliate/"
GIU_NGUYEN = ("config.yaml", "du_lieu/", "nhap/", "nhac_nen/")  # không bao giờ ghi đè


def cap_nhat(nguon: str = NGUON) -> int:
    try:
        from .phien_ban import PHIEN_BAN as ban_cu
    except ImportError:
        ban_cu = "(rất cũ)"
    print(f"Thư mục công cụ: {GOC}")
    print(f"Bản đang dùng: {ban_cu}")
    print("Đang tải bản mới nhất từ GitHub ...")
    yc = urllib.request.Request(nguon + f"?t={int(time.time())}", headers={"Cache-Control": "no-cache"})
    with urllib.request.urlopen(yc, timeout=120) as r:
        du_lieu = r.read()
    ban_moi = ""
    so = 0
    with zipfile.ZipFile(io.BytesIO(du_lieu)) as z:
        for ten in z.namelist():
            if THU_MUC_CON not in ten or ten.endswith("/"):
                continue
            tuong_doi = ten.split(THU_MUC_CON, 1)[1]
            if not tuong_doi or tuong_doi.startswith(GIU_NGUYEN) or ".." in tuong_doi:
                continue
            if tuong_doi == "aff/phien_ban.py":
                m = re.search(r'PHIEN_BAN = "([^"]*)"', z.read(ten).decode("utf-8", "replace"))
                ban_moi = m.group(1) if m else ""
            dich = GOC / tuong_doi
            dich.parent.mkdir(parents=True, exist_ok=True)
            with z.open(ten) as nguon_f, open(dich, "wb") as f:
                shutil.copyfileobj(nguon_f, f)
            so += 1
    print(f"✅ Đã cập nhật {so} file: {ban_cu}  →  {ban_moi or '?'}")
    print("   Cấu hình, dữ liệu, file nhập và nhạc nền được giữ nguyên.")
    print("Hãy ĐÓNG rồi MỞ LẠI bảng điều khiển để dùng bản mới.")
    return so
