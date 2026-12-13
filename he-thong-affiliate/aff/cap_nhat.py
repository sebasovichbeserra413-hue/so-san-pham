"""Tự cập nhật bản mới nhất từ GitHub, GIỮ NGUYÊN cấu hình và dữ liệu của bạn."""
from __future__ import annotations

import io
import shutil
import urllib.request
import zipfile

from .tienich import GOC

NGUON = ("https://codeload.github.com/sebasovichbeserra413-hue/so-san-pham/zip/refs/heads/"
         "claude/hopeful-euler-txwgfd")
THU_MUC_CON = "he-thong-affiliate/"
GIU_NGUYEN = ("config.yaml", "du_lieu/", "nhap/", "nhac_nen/")  # không bao giờ ghi đè


def cap_nhat(nguon: str = NGUON) -> int:
    print("Đang tải bản mới nhất từ GitHub ...")
    with urllib.request.urlopen(nguon, timeout=120) as r:
        du_lieu = r.read()
    so = 0
    with zipfile.ZipFile(io.BytesIO(du_lieu)) as z:
        for ten in z.namelist():
            if THU_MUC_CON not in ten or ten.endswith("/"):
                continue
            tuong_doi = ten.split(THU_MUC_CON, 1)[1]
            if not tuong_doi or tuong_doi.startswith(GIU_NGUYEN) or ".." in tuong_doi:
                continue
            dich = GOC / tuong_doi
            dich.parent.mkdir(parents=True, exist_ok=True)
            with z.open(ten) as nguon_f, open(dich, "wb") as f:
                shutil.copyfileobj(nguon_f, f)
            so += 1
    print(f"✅ Đã cập nhật {so} file. Cấu hình, dữ liệu, file nhập và nhạc nền được giữ nguyên.")
    print("Hãy ĐÓNG rồi MỞ LẠI bảng điều khiển để dùng bản mới.")
    return so
