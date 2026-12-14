"""Bảng điều khiển dòng lệnh. Chạy: python run.py <lệnh>   (python run.py -h để xem danh sách)"""
from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from aff import bao_cao, quy_trinh  # noqa: E402
from aff.kho import mo_kho  # noqa: E402
from aff.tienich import DU_LIEU, GOC, bay_gio, ngay_ca, tai_cau_hinh  # noqa: E402

TRANG_MAU = [
    {"Mã trang": "01", "Tên trang": "SỬA: tên trang 1", "Luồng": "REUP", "Ngách": "GD", "Số video/ngày": 4},
    {"Mã trang": "02", "Tên trang": "SỬA: tên trang 2", "Luồng": "REUP", "Ngách": "MP", "Số video/ngày": 4},
    {"Mã trang": "03", "Tên trang": "SỬA: tên trang 3", "Luồng": "REUP", "Ngách": "TN", "Số video/ngày": 4},
    {"Mã trang": "04", "Tên trang": "SỬA: tên trang 4", "Luồng": "REUP", "Ngách": "TE", "Số video/ngày": 4},
    {"Mã trang": "05", "Tên trang": "SỬA: tên trang 5", "Luồng": "REUP", "Ngách": "TT", "Số video/ngày": 4},
]


def gui_zalo(bc, noi_dung: str):
    if not noi_dung:
        return
    if bc.thu:
        print("\n----- [THỬ] tin Zalo -----\n" + noi_dung + "\n--------------------------")
        return
    if bc.cd.bi_khoa("zalo"):
        bc.nk.loi("zalo", "Gửi Zalo đang bị khóa; báo cáo vẫn có trong tab BAO_CAO và thư mục du_lieu/bao_cao")
        return
    from aff.zalo import gui_nhom

    try:
        with bc.trinh_duyet() as ctx:
            gui_nhom(ctx, bc.cfg["zalo"]["ten_nhom"], noi_dung)
        bc.cd.thanh_cong("zalo")
    except Exception as e:
        bc.loi("zalo", str(e))


def nhap_link_neu_co(bc):
    """Nguồn link: (1) file kết quả tạo hàng loạt trên PC, (2) Shopee Open API nếu đã có App ID."""
    from aff import shopee_api
    from aff.link_hang_loat import nhap_ket_qua

    try:
        nhap_ket_qua(bc.kho, bc.cfg, bc.nk)
    except Exception as e:
        bc.nk.loi("tao_link", str(e))
    if shopee_api.ShopeeAPI.tu_cau_hinh(bc.cfg) and not bc.thu:
        try:
            shopee_api.tim_theo_ngach(bc.kho, bc.cfg, bc.nk)
            shopee_api.tao_link_con_thieu(bc.kho, bc.cfg, bc.nk)
        except Exception as e:
            bc.loi("shopee_api", str(e))


def chot_ca(bc, ngay: date):
    try:
        quy_trinh.theo_doi(bc)
    except Exception as e:
        bc.loi("theo_doi", str(e))
    try:
        bao_cao.nhap_bao_cao_shopee(bc.kho, bc.cfg, bc.nk)
    except Exception as e:
        bc.nk.loi("bao_cao_shopee", str(e))
    bao_cao.dong_ca(bc.kho, ngay)
    ghi = bao_cao.sang_loc(bc.kho, bc.cfg, bc.nk)
    noi_dung, dong = bao_cao.tong_hop(bc.kho, bc.cfg, ngay, bc.nk.canh_bao, ghi, bc.cd.dang_khoa())
    bc.kho.them("BAO_CAO", [dong])
    d = DU_LIEU / "bao_cao"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{ngay.isoformat()}.txt").write_text(noi_dung, encoding="utf-8")
    gui_zalo(bc, noi_dung)
    print(noi_dung)


TRANG_DANG_NHAP = {
    "fb": "https://www.facebook.com/",
    "rednote": None,  # lấy theo rednote.ten_mien
    "zalo": "https://chat.zalo.me/",
}


def lenh_dang_nhap(cfg, chon: str):
    """Chỉ mở những trang được chọn. Không bao giờ mở Shopee (link Sub_ID không cần đăng nhập Shopee)."""
    from aff.trinh_duyet import mo, mo_de_dang_nhap

    ds = [x.strip().lower() for x in chon.split(",") if x.strip().lower() in TRANG_DANG_NHAP] or ["fb", "rednote"]
    urls = [TRANG_DANG_NHAP[x] or cfg["rednote"].get("ten_mien", "https://www.xiaohongshu.com") for x in ds]
    print(f"Mở trình duyệt riêng của công cụ để đăng nhập: {', '.join(ds)}")
    print("Đăng nhập xong thì ĐÓNG cửa sổ trình duyệt đó để lưu phiên đăng nhập.")
    print("⏳ Đang chờ bạn đóng cửa sổ Cốc Cốc... (trong lúc chờ, các nút khác tạm khóa)", flush=True)
    if mo_de_dang_nhap(cfg, urls) >= 0:
        print("Đã đóng trình duyệt — phiên đăng nhập đã được lưu.")
        return
    with mo(cfg) as ctx:  # máy không có Cốc Cốc/Chrome: dùng Chromium dự phòng
        for url in urls:
            ctx.new_page().goto(url)
        input("Đăng nhập xong thì bấm Enter tại đây... ")


def lenh_doi_nick_fb(cfg):
    """Đăng xuất nick Facebook cũ khỏi hồ sơ trình duyệt của công cụ (giữ Rednote/Zalo), rồi mở Facebook để đăng nhập nick mới."""
    import re

    from aff.trinh_duyet import mo, mo_de_dang_nhap

    print("Đang đăng xuất nick Facebook cũ khỏi trình duyệt của công cụ (Rednote, Zalo giữ nguyên)...", flush=True)
    with mo(cfg) as ctx:
        ctx.clear_cookies(domain=re.compile(r"(^|\.)(facebook|messenger)\.com$"))
    print("✅ Đã đăng xuất nick cũ. Mở Facebook: đăng nhập NICK MỚI rồi ĐÓNG cửa sổ để lưu.")
    print("⏳ Đang chờ bạn đóng cửa sổ Cốc Cốc... (trong lúc chờ, các nút khác tạm khóa)", flush=True)
    if mo_de_dang_nhap(cfg, ["https://www.facebook.com/"]) >= 0:
        print("Đã lưu nick Facebook mới. Nhớ kiểm tra: nick mới phải quản lý được các Trang trong tab TRANG "
              "(Page ID đúng). Bấm 'Thử nhanh Rednote' với Page ID để đăng thử 1 Reel nếu cần.")
        return
    with mo(cfg) as ctx:
        ctx.new_page().goto("https://www.facebook.com/")
        input("Đăng nhập nick mới xong thì bấm Enter tại đây... ")


def lenh_cai_lich(cfg):
    if sys.platform != "win32":
        sys.exit("Lệnh này chỉ chạy trên Windows.")
    py = Path(sys.executable)
    run = GOC / "run.py"
    ld = cfg["lich_dang"]

    def tac_vu(ten, gio_list, lenh):
        trig = ",".join(f'(New-ScheduledTaskTrigger -Daily -At "{g}")' for g in gio_list)
        return (f'$a = New-ScheduledTaskAction -Execute "{py}" -Argument \'"{run}" {lenh}\' -WorkingDirectory "{GOC}"\n'
                f'Register-ScheduledTask -TaskName "{ten}" -Action $a -Trigger @({trig}) -Settings $s -Force | Out-Null\n'
                f'Write-Output "Đã tạo lịch {ten}: {", ".join(gio_list)}"\n')

    ps = ("$s = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable -MultipleInstances IgnoreNew "
          "-ExecutionTimeLimit (New-TimeSpan -Hours 5)\n")
    ps += tac_vu("AFF_ChayDem", [ld["gio_chay_dem"]], "chay-dem")
    ps += tac_vu("AFF_DangBai", ld["khung_gio"], "dang-bai")
    ps += tac_vu("AFF_TheoDoi", ld["gio_theo_doi"], "theo-doi")
    f = DU_LIEU / "cai_lich.ps1"
    DU_LIEU.mkdir(exist_ok=True)
    f.write_text(ps, encoding="utf-8-sig")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(f)], check=False)


def main():
    ap = argparse.ArgumentParser(description="Hệ thống Shopee Affiliate → Rednote → Reels Facebook")
    ap.add_argument("lenh", choices=[
        "khoi-tao", "dang-nhap", "nhap-san-pham", "chuan-bi", "dang-bai", "theo-doi", "chot-ca", "chay-dem",
        "dung-thu", "thu-nhanh", "xuat-link", "nhap-link", "tim-sp-api", "gom-chu-de", "doi-nick-fb", "cap-nhat", "mo-khoa", "trang-thai", "cai-lich"])
    ap.add_argument("tham_so", nargs="?", help="mo-khoa: tên bước | dung-thu: file video")
    ap.add_argument("--thu", action="store_true", help="chạy thử: không mở trình duyệt, không đăng, không gửi Zalo")
    ap.add_argument("--ngay", help="YYYY-MM-DD (mặc định: hôm nay / ca vừa kết thúc)")
    ap.add_argument("--khong-cho", action="store_true", help="dang-bai: bỏ qua thời gian chờ ngẫu nhiên")
    ap.add_argument("--trang", default="fb,rednote", help="dang-nhap: fb,rednote,zalo (mặc định fb,rednote)")
    ap.add_argument("--ngach", default="TE", help="thu-nhanh: mã ngách")
    ap.add_argument("--san-pham", default="", help="thu-nhanh: tên sản phẩm (trống = chỉ video)")
    ap.add_argument("--tu-khoa", default="", help="thu-nhanh: từ khóa Rednote, cách nhau dấu phẩy")
    ap.add_argument("--so", type=int, default=2, help="thu-nhanh: số video")
    ap.add_argument("--page-id", default="", help="thu-nhanh: Page ID để đăng thử 1 Reel (bỏ trống = không đăng)")
    ap.add_argument("--moi-chu-de", type=int, default=10, help="gom-chu-de: số video mỗi chủ đề")
    ap.add_argument("--so-ngay", type=int, default=60, help="gom-chu-de: chỉ lấy video đăng trong N ngày")
    ap.add_argument("--tim-min", type=int, default=100, help="gom-chu-de: số tim tối thiểu")
    ap.add_argument("--chu-de", default="", help="gom-chu-de: chỉ chạy các chủ đề này (vd: makeup,duong da)")
    ap.add_argument("--quet-lai", action="store_true", help="gom-chu-de: phân loại lại tất cả kênh")
    a = ap.parse_args()
    cfg = tai_cau_hinh()

    if a.lenh == "cap-nhat":
        from aff.cap_nhat import cap_nhat

        cap_nhat()
        return
    if a.lenh == "dang-nhap":
        return lenh_dang_nhap(cfg, a.trang)
    if a.lenh == "doi-nick-fb":
        return lenh_doi_nick_fb(cfg)
    if a.lenh == "cai-lich":
        return lenh_cai_lich(cfg)
    if a.lenh == "thu-nhanh":
        from aff import thu_nhanh

        thu_nhanh.chay(cfg, a.ngach.upper(), a.san_pham, a.tu_khoa, a.so, a.page_id.strip())
        return
    if a.lenh == "gom-chu-de":
        from aff import gom_chu_de

        f = gom_chu_de.chay(cfg, a.moi_chu_de, a.so_ngay, a.tim_min, quet_lai=a.quet_lai, chi_chu_de=a.chu_de)
        print("Xong. Báo cáo:", f)
        return
    if a.lenh == "dung-thu":
        from aff import dung_video
        from aff.noi_dung import tao_noi_dung

        nguon = Path(a.tham_so or "")
        if not nguon.exists():
            sys.exit("Cách dùng: python run.py dung-thu duong_dan_video.mp4")
        nd = tao_noi_dung("cây lau nhà 360 độ", "TT", nguon.name)
        ra = DU_LIEU / "video_dung" / f"thu_{nguon.stem}.mp4"
        ra.parent.mkdir(parents=True, exist_ok=True)
        print(dung_video.dung(nguon, ra, nd["Tiêu đề video"], nd["Lời bình"], cfg), "->", ra)
        return

    kho = mo_kho(cfg)
    bc = quy_trinh.BoiCanh(cfg, kho, thu=a.thu)
    hom_nay = date.fromisoformat(a.ngay) if a.ngay else bay_gio().date()

    if a.lenh == "khoi-tao":
        kho.khoi_tao()
        if not kho.doc("TRANG"):
            kho.them("TRANG", TRANG_MAU)
        print("Đã tạo/cập nhật các tab. Điền tab TRANG (Tên trang, Page ID, Ngách) và NGUON_THEO_DOI.")
    elif a.lenh == "mo-khoa":
        bc.cd.mo_khoa(a.tham_so or "tat-ca")
        print("Đã mở khóa:", a.tham_so or "tất cả các bước")
    elif a.lenh == "trang-thai":
        print("Bước đang khóa:", bc.cd.dang_khoa() or "không có")
        dem = {}
        for h in kho.doc("HANG_DOI"):
            if h["Ngày"] == hom_nay.isoformat():
                dem[h["Trạng thái"]] = dem.get(h["Trạng thái"], 0) + 1
        print(f"Hàng đợi {hom_nay}:", dem or "trống")
    elif a.lenh == "xuat-link":
        from aff.link_hang_loat import xuat_file

        f = xuat_file(kho, bc.nk)
        if f:
            print(f"FILE: {f}")
    elif a.lenh == "tim-sp-api":
        from aff import shopee_api

        if not shopee_api.ShopeeAPI.tu_cau_hinh(cfg):
            sys.exit("Chưa có App ID / Secret Shopee Open API trong cấu hình.")
        shopee_api.tim_theo_ngach(kho, cfg, bc.nk, ep=True)
        shopee_api.tao_link_con_thieu(kho, cfg, bc.nk)
    elif a.lenh == "nhap-link":
        from aff.link_hang_loat import nhap_ket_qua

        nhap_ket_qua(kho, cfg, bc.nk)
    elif a.lenh == "nhap-san-pham":
        from aff.shopee import nhap_san_pham

        nhap_san_pham(kho, cfg, bc.nk)
    elif a.lenh == "chuan-bi":
        nhap_link_neu_co(bc)
        print(quy_trinh.chuan_bi(bc, hom_nay))
        gui_zalo(bc, bao_cao.tin_cho_duyet(kho, hom_nay, bc.nk.canh_bao))
    elif a.lenh == "dang-bai":
        quy_trinh.dang_bai(bc, cho=not a.khong_cho)
    elif a.lenh == "theo-doi":
        kq = quy_trinh.theo_doi(bc)
        if kq["xu_huong_moi"]:
            gui_zalo(bc, "🔥 Video lên xu hướng, vào Sheet tick 'Duyệt gắn link':\n" + "\n".join(
                f"- {h['Mã bài']} | {h.get('Tên trang') or h['Mã trang']} | {h['Sub_ID']} | {h.get('View')} view | {h.get('Link bài')}"
                for h in kq["xu_huong_moi"]))
    elif a.lenh == "chot-ca":
        chot_ca(bc, date.fromisoformat(a.ngay) if a.ngay else ngay_ca())
    elif a.lenh == "chay-dem":
        chot_ca(bc, ngay_ca())
        bc.nk.canh_bao.clear()
        ngay_moi = bay_gio().date() if bay_gio().hour < 4 else bay_gio().date() + timedelta(days=1)
        nhap_link_neu_co(bc)
        print(quy_trinh.chuan_bi(bc, ngay_moi))
        gui_zalo(bc, bao_cao.tin_cho_duyet(kho, ngay_moi, bc.nk.canh_bao))


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:          # lỗi đã có hướng dẫn tiếng Việt: in gọn, không in traceback dài
        print(f"\n⚠ {e}", flush=True)
        sys.exit(1)
