"""Hàm dùng chung: cấu hình, nhật ký, chuẩn hóa số liệu, khóa tiến trình, cầu dao an toàn."""
from __future__ import annotations

import copy
import json
import os
import sys
import random
import re
import time
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml

GOC = Path(__file__).resolve().parent.parent
DU_LIEU = GOC / "du_lieu"


# ------------------------------------------------------------------ cấu hình
def _tron(goc: dict, them: dict) -> dict:
    kq = copy.deepcopy(goc)
    for k, v in (them or {}).items():
        if isinstance(v, dict) and isinstance(kq.get(k), dict):
            kq[k] = _tron(kq[k], v)
        else:
            kq[k] = v
    return kq


def tai_cau_hinh(duong_dan: str | Path | None = None) -> dict:
    mac_dinh = yaml.safe_load((GOC / "config.example.yaml").read_text(encoding="utf-8"))
    p = Path(duong_dan) if duong_dan else GOC / "config.yaml"
    rieng = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {}
    return _tron(mac_dinh, rieng or {})


def duong_dan(p: str | Path) -> Path:
    """Đường dẫn tương đối trong cấu hình tính từ thư mục hệ thống."""
    p = Path(p)
    return p if p.is_absolute() else GOC / p


# ------------------------------------------------------------------ thời gian
def bay_gio() -> datetime:
    return datetime.now().replace(microsecond=0)


def chuoi_gio(t: datetime | None = None) -> str:
    return (t or bay_gio()).strftime("%Y-%m-%d %H:%M")


def doc_gio(s: str) -> datetime | None:
    s = str(s or "").strip()
    for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, f)
        except ValueError:
            pass
    return None


def ngay_ca(t: datetime | None = None) -> date:
    """Ca chốt lúc 0h: chạy trước 4h sáng thì tính là ca của ngày hôm trước."""
    t = t or bay_gio()
    return (t - timedelta(days=1)).date() if t.hour < 4 else t.date()


# ------------------------------------------------------------------ chuẩn hóa
def bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D")


def chuan_hoa(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", bo_dau(s).lower())


def la_dung(v) -> bool:
    return str(v).strip().upper() in {"TRUE", "X", "1", "CÓ", "CO", "OK", "YES", "Y", "DUYỆT", "DUYET"}


def so_tien(v) -> int | None:
    """'₫150.000' / '150,000' / 150000 / '120.000 - 180.000' -> số nguyên (lấy mức thấp)."""
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return int(v)
    s = str(v).split("-")[0].split("~")[0]
    # dạng viết tắt của Shopee Affiliate: "89,0k" "1,2tr"
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(k|nghìn|nghin|tr|triệu|trieu)\b", s.lower() + " ")
    if m:
        he_so = 1000 if m.group(2) in ("k", "nghìn", "nghin") else 1_000_000
        return int(round(float(m.group(1).replace(",", ".")) * he_so))
    s = re.sub(r"[^\d.,]", "", s)
    if not s:
        return None
    # dấu . hoặc , theo sau đúng 3 chữ số = phân cách hàng nghìn
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", s):
        return int(re.sub(r"[.,]", "", s))
    try:
        return int(float(s.replace(",", ".")))
    except ValueError:
        return None


def phan_tram(v) -> float | None:
    """'10%' / '10' / 0.1 / '7,5%' -> 10.0 / 10.0 / 10.0 / 7.5"""
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        x = float(v)
    else:
        s = str(v).replace(",", ".")
        m = re.search(r"\d+(\.\d+)?", s)
        if not m:
            return None
        x = float(m.group())
        if "%" in s:
            return x
    return x * 100 if 0 < x < 1 else x


_HE_SO = [
    (r"(triệu|trieu|tr|m)$", 1_000_000),
    (r"(万|w)$", 10_000),
    (r"(nghìn|nghin|n|k|千)$", 1_000),
]


def so_luot(v) -> int | None:
    """Đọc số view/like viết tắt: '1,2K' '3,4 N' '1.5 Tr' '1.2万' '10w' '523' '1.234'."""
    if v is None:
        return None
    s = str(v).strip().lower().replace(" ", " ")
    s = re.sub(r"(lượt xem|lượt thích|views?|plays?|likes?)", "", s).strip()
    m = re.search(r"(\d+(?:[.,]\d+)*)\s*(triệu|trieu|tr|m|万|w|nghìn|nghin|n|k|千)?\b", s + " ")
    if not m:
        m = re.search(r"(\d+(?:[.,]\d+)*)\s*(万|千)", s)
        if not m:
            return None
    so, hau_to = m.group(1), (m.group(2) or "")
    if hau_to:
        he_so = next(h for mau, h in _HE_SO if re.fullmatch(mau, hau_to))
        return int(round(float(so.replace(",", ".")) * he_so))
    return int(re.sub(r"[.,]", "", so))


def nghi(khoang, don_vi: float = 1.0):
    """Nghỉ ngẫu nhiên trong khoảng [a, b] (đơn vị: giây * don_vi)."""
    a, b = khoang
    time.sleep(random.uniform(a, b) * don_vi)


# ------------------------------------------------------------------ nhật ký
class NhatKy:
    def __init__(self, store=None, thu: bool = False):
        self.store = store
        self.thu = thu
        DU_LIEU.mkdir(exist_ok=True)
        self.file = DU_LIEU / "nhat_ky.log"
        self.canh_bao: list[str] = []

    def ghi(self, buoc: str, muc: str, noi_dung: str):
        dong = f"{chuoi_gio()} [{muc}] {buoc}: {noi_dung}"
        print(dong, flush=True)
        with self.file.open("a", encoding="utf-8") as f:
            f.write(dong + "\n")
        if muc in ("LỖI", "CẢNH BÁO"):
            self.canh_bao.append(f"{buoc}: {noi_dung}")
            if self.store is not None:
                try:
                    self.store.them("NHAT_KY", [{"Thời gian": chuoi_gio(), "Bước": buoc, "Mức": muc, "Nội dung": noi_dung[:500]}])
                except Exception as e:  # nhật ký không được làm hỏng luồng chính
                    print("Không ghi được nhật ký lên Sheet:", e)

    def tin(self, buoc, s):
        self.ghi(buoc, "TIN", s)

    def canh(self, buoc, s):
        self.ghi(buoc, "CẢNH BÁO", s)

    def loi(self, buoc, s):
        self.ghi(buoc, "LỖI", s)


# ------------------------------------------------------------------ cầu dao an toàn
class CauDao:
    """Đếm lỗi liên tiếp của từng bước. Quá ngưỡng -> khóa bước đó cho tới khi mở khóa tay."""

    def __init__(self, nguong: int = 3):
        self.nguong = nguong
        self.file = DU_LIEU / "cau_dao.json"
        DU_LIEU.mkdir(exist_ok=True)
        self.tt = json.loads(self.file.read_text(encoding="utf-8")) if self.file.exists() else {}

    def _luu(self):
        self.file.write_text(json.dumps(self.tt, ensure_ascii=False, indent=1), encoding="utf-8")

    def bi_khoa(self, buoc: str) -> bool:
        return self.tt.get(buoc, {}).get("khoa", False)

    def thanh_cong(self, buoc: str):
        if buoc in self.tt and not self.tt[buoc].get("khoa"):
            self.tt[buoc]["dem"] = 0
            self._luu()

    def that_bai(self, buoc: str, ly_do: str) -> bool:
        """Trả về True nếu bước vừa bị khóa."""
        b = self.tt.setdefault(buoc, {"dem": 0, "khoa": False})
        b["dem"] += 1
        b["ly_do"] = ly_do[:300]
        b["luc"] = chuoi_gio()
        if b["dem"] >= self.nguong:
            b["khoa"] = True
        self._luu()
        return b["khoa"]

    def mo_khoa(self, buoc: str | None = None):
        for k in list(self.tt):
            if buoc in (None, "tat-ca", k):
                self.tt[k] = {"dem": 0, "khoa": False}
        self._luu()

    def dang_khoa(self) -> dict:
        return {k: v for k, v in self.tt.items() if v.get("khoa")}


# ------------------------------------------------------------------ khóa tiến trình
def _pid_con_song(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        import ctypes

        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        ma = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(ma))
        k.CloseHandle(h)
        return bool(ok) and ma.value == 259          # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class KhoaTienTrinh:
    """Chỉ cho 1 tác vụ dùng trình duyệt tại một thời điểm (các lịch có thể chồng giờ).
    Khóa của lần chạy đã bị tắt ngang (đóng cửa sổ, tắt máy) được tự xóa."""

    def __init__(self, cho_toi_da_phut: int = 40, cu_sau_gio: int = 4):
        self.file = DU_LIEU / "dang_chay.lock"
        self.cho = cho_toi_da_phut * 60
        self.cu = cu_sau_gio * 3600
        DU_LIEU.mkdir(exist_ok=True)

    def _chu_khoa_con_song(self) -> int | None:
        """Trả về PID đang giữ khóa nếu tiến trình đó còn chạy, ngược lại None."""
        try:
            pid = int(self.file.read_text().strip() or 0)
        except (OSError, ValueError):
            return None
        return pid if pid != os.getpid() and _pid_con_song(pid) else None

    def __enter__(self):
        bat_dau = time.time()
        da_bao = False
        while True:
            try:
                fd = os.open(self.file, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                return self
            except FileExistsError:
                try:
                    cu = time.time() - self.file.stat().st_mtime > self.cu
                except FileNotFoundError:
                    continue
                pid = self._chu_khoa_con_song()
                if cu or pid is None:
                    print("Xóa khóa của lần chạy trước đã bị tắt ngang.", flush=True)
                    self.file.unlink(missing_ok=True)
                    continue
                if not da_bao:
                    print(f"⏳ Đang chờ tác vụ khác (tiến trình {pid}) chạy xong vì chỉ chạy được 1 tác vụ dùng trình "
                          "duyệt mỗi lúc. Nếu bạn không thấy tác vụ nào đang chạy: bấm 'Dừng tác vụ', rồi tắt các cửa "
                          "sổ Cốc Cốc của công cụ.", flush=True)
                    da_bao = True
                if time.time() - bat_dau > self.cho:
                    raise TimeoutError("Một tác vụ khác đang chạy quá lâu, bỏ qua lần này.")
                time.sleep(5)

    def __exit__(self, *a):
        self.file.unlink(missing_ok=True)
        return False
