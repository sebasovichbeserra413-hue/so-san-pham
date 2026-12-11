"""Lồng tiếng Việt: giọng có sẵn trong Windows (mặc định), dự phòng giọng Microsoft Edge online."""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from .tienich import GOC


class LoiGiong(RuntimeError):
    pass


def _windows(chu: str, ra: Path, toc_do: int) -> Path:
    if sys.platform != "win32":
        raise LoiGiong("giọng windows chỉ chạy trên Windows")
    f = ra.with_suffix(".txt")
    f.write_text(chu, encoding="utf-8")
    out = ra.with_suffix(".wav")
    kq = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                         str(GOC / "scripts" / "doc_giong.ps1"), "-FileChu", str(f), "-Ra", str(out),
                         "-TocDo", str(int(toc_do))], capture_output=True, text=True, timeout=180)
    if kq.returncode == 3:
        raise LoiGiong("Windows chưa có giọng tiếng Việt (xem README mục 'Giọng đọc')")
    if kq.returncode != 0 or not out.exists():
        raise LoiGiong(f"PowerShell lỗi: {kq.stderr[-300:]}")
    return out


def _edge(chu: str, ra: Path, giong: str) -> Path:
    out = ra.with_suffix(".mp3")
    f = ra.with_suffix(".txt")
    f.write_text(chu, encoding="utf-8")
    kq = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", giong, "--file", str(f),
                         "--write-media", str(out)], capture_output=True, text=True, timeout=180)
    if kq.returncode != 0 or not out.exists():
        raise LoiGiong(f"edge-tts lỗi: {kq.stderr[-300:]}")
    return out


def _thu(chu: str, ra: Path) -> Path:
    """Chỉ để chạy thử trên máy không có giọng: tạo âm thanh câm dài tương ứng số chữ."""
    out = ra.with_suffix(".wav")
    giay = max(2.0, len(chu.split()) / 3.2)
    subprocess.run([shutil.which("ffmpeg") or "ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "sine=frequency=330:sample_rate=44100", "-af", "volume=0.05", "-t", f"{giay:.2f}", str(out)],
                   check=True)
    return out


def doc(chu: str, ra: Path, cfg: dict) -> Path:
    v = cfg["video"]
    may = v.get("giong_doc", "windows")
    if may == "thu":
        return _thu(chu, ra)
    if may == "edge":
        return _edge(chu, ra, v["giong_edge"])
    try:
        return _windows(chu, ra, v.get("toc_do_doc", 1))
    except LoiGiong as e:
        # tự chuyển sang giọng edge nếu máy chưa có giọng Việt
        try:
            return _edge(chu, ra, v["giong_edge"])
        except LoiGiong as e2:
            raise LoiGiong(f"{e}; dự phòng cũng lỗi: {e2}") from e2
