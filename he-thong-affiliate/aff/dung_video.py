"""Bước 3: dựng video REUP bằng ffmpeg.

- Đưa về khung dọc 1080x1920 (nền mờ nếu tỉ lệ lệch), cắt bỏ đầu/cuối thừa, tùy chọn cắt mép.
- Hook: lặp cảnh kết quả cuối video lên 3 giây đầu + tiêu đề lớn.
- Lồng lời bình tiếng Việt + phụ đề + nhạc nền miễn phí, hạ âm thanh gốc.
- Tùy chọn đóng logo trang.
"""
from __future__ import annotations

import json
import random
import re
import shutil
import subprocess
from pathlib import Path

from . import giong_doc
from .tienich import duong_dan

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"
R, C = 1080, 1920


class LoiDung(RuntimeError):
    pass


def tham_do(f: Path) -> dict:
    kq = subprocess.run([FFPROBE, "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(f)],
                        capture_output=True, text=True)
    if kq.returncode != 0:
        raise LoiDung(f"không đọc được video {f.name}")
    j = json.loads(kq.stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    if not v:
        raise LoiDung(f"{f.name} không có hình")
    rong, cao = int(v["width"]), int(v["height"])
    xoay = abs(int((v.get("tags") or {}).get("rotate", 0) or 0))
    for sd in v.get("side_data_list", []) or []:
        xoay = abs(int(sd.get("rotation", xoay) or 0))
    if xoay in (90, 270):
        rong, cao = cao, rong
    return {"rong": rong, "cao": cao, "dai": float(j["format"].get("duration") or v.get("duration") or 0),
            "co_tieng": any(s["codec_type"] == "audio" for s in j["streams"])}


def la_video_doc(tt: dict) -> bool:
    return tt["cao"] >= tt["rong"] * 1.2


def chia_cau(chu: str, so_tu: int = 7) -> list[str]:
    cau = [c.strip() for c in re.split(r"(?<=[.!?…,])\s+", chu) if c.strip()]
    kq = []
    for c in cau:
        tu = c.split()
        while len(tu) > so_tu + 2:
            kq.append(" ".join(tu[:so_tu]))
            tu = tu[so_tu:]
        kq.append(" ".join(tu))
    return kq


def _tg(giay: float) -> str:
    giay = max(0.0, giay)
    h, giay = divmod(giay, 3600)
    m, s = divmod(giay, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _thoat_ass(s: str) -> str:
    return s.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", " ")


def tao_ass(tieu_de: str, tieu_de_giay: float, loi_binh: str, bat_dau: float, dai_giong: float, f: Path,
            le_tieu_de: int = 260, le_phu_de: int = 420):
    """Phụ đề kiểu ASS: tiêu đề vàng phía trên, phụ đề trắng phía dưới theo lời bình.
    le_tieu_de / le_phu_de: khoảng cách (px) từ mép trên / mép dưới khung 1080x1920."""
    dong = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {R}", f"PlayResY: {C}", "WrapStyle: 0", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
        "MarginR, MarginV, Encoding",
        f"Style: TieuDe,Arial,84,&H0000F0FF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,8,70,70,{le_tieu_de},1",
        f"Style: PhuDe,Arial,66,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,1,2,80,80,{le_phu_de},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    if tieu_de:
        dong.append(f"Dialogue: 1,{_tg(0)},{_tg(tieu_de_giay)},TieuDe,,0,0,0,,{_thoat_ass(tieu_de.upper())}")
    cau = chia_cau(loi_binh)
    tong_chu = sum(len(c) for c in cau) or 1
    t = bat_dau
    for c in cau:
        d = dai_giong * len(c) / tong_chu
        dong.append(f"Dialogue: 0,{_tg(t)},{_tg(t + d)},PhuDe,,0,0,0,,{_thoat_ass(c)}")
        t += d
    f.write_text("\n".join(dong) + "\n", encoding="utf-8")


def _chon_nhac(cfg) -> Path | None:
    d = duong_dan(cfg["video"]["thu_muc_nhac"])
    ds = [p for p in d.glob("*") if p.suffix.lower() in (".mp3", ".m4a", ".wav", ".aac")] if d.exists() else []
    return random.choice(ds) if ds else None


def dung(nguon: Path, ra: Path, tieu_de: str, loi_binh: str, cfg: dict, giu_nguyen: bool = False,
         che_chu: bool = False) -> dict:
    """giu_nguyen: không cắt, không lặp hook, giữ nguyên thứ tự & độ dài video gốc.
    che_chu: làm mờ dải chữ có sẵn (trên/dưới, vị trí trong video.che_chu) rồi đè chữ tiếng Việt lên đúng chỗ đó."""
    v = cfg["video"]
    tt = tham_do(nguon)
    D = tt["dai"]
    cd, cc = float(v["cat_dau_giay"]), float(v["cat_cuoi_giay"])
    if D - cd - cc < 3 or giu_nguyen:
        cd = cc = 0
    het = D - cc
    H = float(v["hook_giay"]) if v.get("hook") == "cuoi" and het - cd > 3 * float(v["hook_giay"]) else 0.0
    if giu_nguyen:
        H = 0.0
    T = H + (het - cd)  # tổng thời lượng

    lam = ra.parent / (ra.stem + "_tam")
    lam.mkdir(parents=True, exist_ok=True)
    giong = giong_doc.doc(loi_binh, lam / "giong", cfg)
    dai_giong = tham_do_am(giong)
    tre = 0.4
    nhanh = min(max(dai_giong / max(T - tre - 0.3, 1), 1.0), 1.5)  # đọc nhanh hơn nếu dài hơn video
    vung = (v.get("che_chu") or {}) if che_chu else {}
    tren, duoi = vung.get("tren") or [0.05, 0.17], vung.get("duoi") or [0.70, 0.86]
    if che_chu:  # chữ tiếng Việt nằm giữa dải đã làm mờ; tiêu đề hiện suốt video để che chữ gốc phía trên
        tao_ass(tieu_de, T, loi_binh, tre, dai_giong / nhanh, lam / "phude.ass",
                le_tieu_de=int(C * tren[0]) + 25, le_phu_de=int(C * (1 - duoi[1])) + 60)
    else:
        tao_ass(tieu_de, max(H, 2.5), loi_binh, tre, dai_giong / nhanh, lam / "phude.ass")

    dau_vao = ["-i", str(nguon), "-i", str(giong)]
    nhac = _chon_nhac(cfg)
    if nhac:
        dau_vao += ["-stream_loop", "-1", "-i", str(nhac)]
    logo = duong_dan(v["logo"]) if v.get("logo") else None
    if logo and logo.exists():
        dau_vao += ["-i", str(logo)]

    t_pct, b_pct = float(v["cat_tren_phan_tram"]) / 100, float(v["cat_duoi_phan_tram"]) / 100
    loc = [
        f"[0:v]crop=iw:ih*{1 - t_pct - b_pct:.4f}:0:ih*{t_pct:.4f},split[a][b]",
        f"[a]scale={R}:{C}:force_original_aspect_ratio=increase,crop={R}:{C},boxblur=20:2[nen]",
        f"[b]scale={R}:{C}:force_original_aspect_ratio=decrease[truoc]",
        "[nen][truoc]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30[v0]",
    ]
    if H:
        loc += [
            "[v0]split[vm][vh]",
            f"[vh]trim=start={het - H:.3f}:end={het:.3f},setpts=PTS-STARTPTS[h]",
            f"[vm]trim=start={cd:.3f}:end={het:.3f},setpts=PTS-STARTPTS[m]",
            "[h][m]concat=n=2:v=1:a=0[v1]",
        ]
    else:
        loc.append(f"[v0]trim=start={cd:.3f}:end={het:.3f},setpts=PTS-STARTPTS[v1]")
    if che_chu:
        y1, h1 = int(C * tren[0]), int(C * (tren[1] - tren[0]))
        y2, h2 = int(C * duoi[0]), int(C * (duoi[1] - duoi[0]))
        loc += [
            "[v1]split=3[k][t][d]",
            f"[t]crop={R}:{h1}:0:{y1},boxblur=30:4,drawbox=t=fill:c=black@0.35[tb]",
            f"[d]crop={R}:{h2}:0:{y2},boxblur=30:4,drawbox=t=fill:c=black@0.35[db]",
            f"[k][tb]overlay=0:{y1}[k1]",
            f"[k1][db]overlay=0:{y2}[v1c]",
            "[v1c]ass=phude.ass[v2]",
        ]
    else:
        loc.append("[v1]ass=phude.ass[v2]")
    nhan_v = "[v2]"
    if logo and logo.exists():
        i_logo = 3 if nhac else 2
        loc += [f"[{i_logo}:v]scale=170:-1[lg]", "[v2][lg]overlay=W-w-40:90[v3]"]
        nhan_v = "[v3]"

    am = []
    if tt["co_tieng"]:
        if H:
            loc += [
                "[0:a]asplit[am][ah]",
                f"[ah]atrim=start={het - H:.3f}:end={het:.3f},asetpts=PTS-STARTPTS[ah2]",
                f"[am]atrim=start={cd:.3f}:end={het:.3f},asetpts=PTS-STARTPTS[am2]",
                f"[ah2][am2]concat=n=2:v=0:a=1,volume={v['am_luong_goc']}[goc]",
            ]
        else:
            loc.append(f"[0:a]atrim=start={cd:.3f}:end={het:.3f},asetpts=PTS-STARTPTS,volume={v['am_luong_goc']}[goc]")
        am.append("[goc]")
    ms = int(tre * 1000)
    loc.append(f"[1:a]atempo={nhanh:.3f},adelay={ms}|{ms},aresample=44100[giong]")
    am.append("[giong]")
    if nhac:
        loc.append(f"[2:a]volume={v['am_luong_nhac']},aresample=44100[nhac]")
        am.append("[nhac]")
    loc.append(f"{''.join(am)}amix=inputs={len(am)}:duration=longest:normalize=0,"
               f"aformat=channel_layouts=stereo[a]")

    lenh = [FFMPEG, "-y", "-loglevel", "error", *dau_vao, "-filter_complex", ";".join(loc),
            "-map", nhan_v, "-map", "[a]", "-t", f"{T:.3f}", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
            str(ra.resolve())]
    kq = subprocess.run(lenh, cwd=lam, capture_output=True, text=True)
    if kq.returncode != 0 or not ra.exists():
        raise LoiDung(f"ffmpeg lỗi: {kq.stderr[-500:]}")
    shutil.rmtree(lam, ignore_errors=True)
    return {"dai": round(T, 1), "nhac": nhac.name if nhac else "", "nhanh": round(nhanh, 2)}


def tham_do_am(f: Path) -> float:
    kq = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                        capture_output=True, text=True)
    try:
        return float(kq.stdout.strip())
    except ValueError as e:
        raise LoiDung(f"không đọc được file giọng {f}") from e
