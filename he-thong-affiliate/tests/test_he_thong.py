"""Kiểm thử các phần chạy được không cần mạng: lọc sản phẩm, Sub_ID, link, lên lịch, dựng video, báo cáo."""
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import openpyxl
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aff import bao_cao, quy_trinh, shopee, tienich  # noqa: E402
from aff.kho import KhoCucBo, TT_CHO_DUYET, TT_DA_DANG, TT_SAN_SANG, TT_THIEU_VIDEO, VID_MOI  # noqa: E402
from aff.noi_dung import caption_hop_le, tao_noi_dung  # noqa: E402
from aff.tu_khoa import nhan_ngach, sinh_tu_khoa  # noqa: E402


@pytest.mark.parametrize("vao,ra", [("1,2K", 1200), ("3,4 N", 3400), ("1.5 Tr", 1500000), ("1.2万", 12000),
                                     ("10w", 100000), ("523", 523), ("1.234", 1234), ("12K lượt xem", 12000),
                                     ("abc", None)])
def test_so_luot(vao, ra):
    assert tienich.so_luot(vao) == ra


@pytest.mark.parametrize("vao,ra", [("₫150.000", 150000), ("150,000", 150000), (189000, 189000),
                                     ("120.000 - 180.000", 120000), ("99000", 99000)])
def test_so_tien(vao, ra):
    assert tienich.so_tien(vao) == ra


@pytest.mark.parametrize("vao,ra", [("10%", 10), ("7,5%", 7.5), (0.12, 12), ("8", 8)])
def test_phan_tram(vao, ra):
    assert tienich.phan_tram(vao) == ra


def test_sub_id_va_link():
    sub = shopee.tao_sub_id("reup", "tt", "1")
    assert sub == "REUP_TT_01"
    link = shopee.tao_link("https://shopee.vn/Cay-lau-nha-i.123.456?sp_atk=abc", "17300000000", sub)
    assert "sub_id=REUP_TT_01" in link and "sp_atk" not in link and "affiliate_id=17300000000" in link
    assert shopee.link_hop_le(link, sub)
    assert shopee.ma_sp_tu_link("https://shopee.vn/Cay-lau-nha-i.123.456") == "123_456"


def test_ngach_va_tu_khoa():
    assert nhan_ngach("Cây lau nhà 360 độ thông minh tự vắt") == "TT"
    assert nhan_ngach("Serum vitamin C dưỡng trắng da") == "MP"
    assert nhan_ngach("Nồi chiên không dầu 5L chống dính") == "GD"
    assert nhan_ngach("Áo khoác phao nữ dáng ngắn") == "TN" and nhan_ngach("Set đồ bộ cho bé gái 8-20kg") == "TE"
    assert nhan_ngach("Áo giữ nhiệt nam cổ cao") is None and nhan_ngach("Sạc dự phòng có đèn led") is None
    assert nhan_ngach("Dây đèn led trang trí Tết nháy 7 màu") == "TT"
    tk = sinh_tu_khoa("Cây lau nhà 360 độ", "TT")
    assert tk[0] == "拖把" and any("大扫除" in k for k in tk)


def test_caption_khong_co_link():
    for ng in ("GD", "MP", "TN", "TE", "TT", "TP", "DN", "EB"):   # mã cũ vẫn dùng được
        assert caption_hop_le(tao_noi_dung("abc", ng, "x")["Caption"])
    assert not caption_hop_le("mua ngay https://s.shopee.vn/abc")


def test_chon_khung():
    k = ["07:00", "11:30", "14:30", "17:30", "20:30"]
    assert quy_trinh.chon_khung(4, k) == ["07:00", "11:30", "17:30", "20:30"]
    assert quy_trinh.chon_khung(3, k) == ["07:00", "14:30", "20:30"]
    assert quy_trinh.chon_khung(5, k) == k


# ---------------------------------------------------------------- luồng đầy đủ trên kho cục bộ
@pytest.fixture
def moi_truong(tmp_path, monkeypatch):
    monkeypatch.setattr(tienich, "DU_LIEU", tmp_path / "du_lieu")
    monkeypatch.setattr(quy_trinh, "DU_LIEU", tmp_path / "du_lieu")
    monkeypatch.setattr(shopee, "DU_LIEU", tmp_path / "du_lieu")
    cfg = tienich.tai_cau_hinh(tmp_path / "khong_co.yaml")
    cfg["shopee"]["affiliate_id"] = "17300000000"
    # các bài thử cũ kiểm cơ chế loại theo ngưỡng chặt (100k–300k, >= 7%); bài thử file hàng loạt dùng ngưỡng mặc định
    cfg["shopee"].update(gia_min=100000, gia_max=300000, hoa_hong_min=7)
    cfg["shopee"]["thu_muc_nhap"] = str(tmp_path / "nhap" / "san_pham")
    cfg["shopee"]["thu_muc_bao_cao"] = str(tmp_path / "nhap" / "bao_cao")
    cfg["video"]["giong_doc"] = "thu"
    cfg["video"]["thu_muc_nhac"] = str(tmp_path / "nhac")
    cfg["lich_dang"]["ngay_bat_dau"] = date.today().isoformat()
    kho = KhoCucBo(tmp_path / "sheet")
    kho.khoi_tao()
    kho.them("TRANG", [
        {"Mã trang": "01", "Tên trang": "Nhà Sạch", "Page ID": "111", "Luồng": "REUP", "Ngách": "TT", "Số video/ngày": 4},
        {"Mã trang": "02", "Tên trang": "Da Xinh", "Page ID": "222", "Luồng": "REUP", "Ngách": "MP", "Số video/ngày": 3},
    ])
    # file Excel kiểu Shopee
    Path(cfg["shopee"]["thu_muc_nhap"]).mkdir(parents=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Danh sách sản phẩm xuất từ Shopee"])
    ws.append(["Tên sản phẩm", "Giá", "Tỷ lệ hoa hồng", "Hoa hồng Xtra", "Đã bán", "Link sản phẩm"])
    ws.append(["[HCM] Cây lau nhà 360 độ tự vắt - tặng 2 bông", "189.000", "3%", "10%", "2,5k", "https://shopee.vn/a-i.1.11"])
    ws.append(["Chai xịt tẩy dầu mỡ nhà bếp", "125000", "2%", "8%", "900", "https://shopee.vn/b-i.1.12"])
    ws.append(["Máy hút bụi cầm tay mini", "450000", "3%", "12%", "100", "https://shopee.vn/c-i.1.13"])   # giá cao
    ws.append(["Serum vitamin C sáng da", "210000", "2%", "4%", "300", "https://shopee.vn/d-i.1.14"])    # HH 6% < 7
    ws.append(["Mặt nạ ngủ cấp ẩm", "159000", "3%", "9%", "5000", "https://shopee.vn/e-i.1.15"])
    wb.save(Path(cfg["shopee"]["thu_muc_nhap"]) / "sp.xlsx")
    bc = quy_trinh.BoiCanh(cfg, kho, thu=True)
    return cfg, kho, bc, tmp_path


def _video_mau(f: Path, giay=10):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=size=720x1280:rate=30:duration={giay}",
                    "-f", "lavfi", "-i", f"sine=frequency=400:duration={giay}", "-c:v", "libx264", "-c:a", "aac", str(f)],
                   check=True)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="cần ffmpeg")
def test_luong_day_du(moi_truong):
    cfg, kho, bc, tmp = moi_truong
    hom_nay = date.today()

    shopee.nhap_san_pham(kho, cfg, bc.nk)
    sp = {s["Mã SP"]: s for s in kho.doc("SAN_PHAM")}
    assert sp["1_11"]["Trạng thái"] == "ĐANG DÙNG" and sp["1_11"]["Ngách"] == "TT"
    assert "1_13" not in sp and "1_14" not in sp          # bị loại -> không đưa lên Sheet
    assert sp["1_11"]["Từ khóa Rednote"].startswith("拖把")

    assert quy_trinh.len_lich(bc, hom_nay) == 7
    assert quy_trinh.len_lich(bc, hom_nay) == 0          # chạy lại không tạo trùng
    hang = kho.doc("HANG_DOI")
    assert {h["Sub_ID"] for h in hang} == {"REUP_TT_01", "REUP_MP_02"}
    assert all("sub_id=" + h["Sub_ID"] in h["Link Sub_ID"] for h in hang)

    # giả lập video nguồn đã tải cho 1 sản phẩm TT và 1 sản phẩm MP
    f1, f2 = tmp / "v1.mp4", tmp / "v2.mp4"
    _video_mau(f1)
    _video_mau(f2)
    kho.them("VIDEO_NGUON", [
        {"Mã video": "a" * 24, "Mã SP": "1_11", "Ngách": "TT", "File gốc": str(f1), "Trạng thái": VID_MOI, "Từ khóa": "拖把"},
        {"Mã video": "b" * 24, "Mã SP": "1_15", "Ngách": "MP", "File gốc": str(f2), "Trạng thái": VID_MOI, "Từ khóa": "面膜"},
    ])
    assert quy_trinh.gan_video(bc, hom_nay) == 2
    assert quy_trinh.dung_cac_video(bc, hom_nay) == 2
    hang = {h["Mã bài"]: h for h in kho.doc("HANG_DOI")}
    da_dung = [h for h in hang.values() if h["File dựng"]]
    assert len(da_dung) == 2 and all(h["Trạng thái"] == TT_CHO_DUYET for h in da_dung)   # 10 ngày đầu: chờ duyệt
    assert all(Path(h["File dựng"]).exists() for h in da_dung)
    assert sum(h["Trạng thái"] == TT_THIEU_VIDEO for h in hang.values()) == 5

    # chưa tick duyệt -> không có gì để đăng; tick 1 bài -> có 1 bài
    luc = datetime.combine(hom_nay, datetime.strptime("23:00", "%H:%M").time())
    assert quy_trinh.hang_can_dang(bc, luc) == []
    kho.sua("HANG_DOI", "Mã bài", {da_dung[0]["Mã bài"]: {"Duyệt đăng": "TRUE"}})
    can = quy_trinh.hang_can_dang(bc, luc)
    assert len(can) == 1 and quy_trinh.kiem_tra_truoc_khi_dang(can[0]) == ""


def test_bao_cao_va_sang_loc(moi_truong):
    cfg, kho, bc, tmp = moi_truong
    hom_nay = date.today()
    gio = (datetime.now() - timedelta(hours=3)).strftime("%Y-%m-%d %H:%M")
    hang = []
    for i in range(6):
        hang.append({"Mã bài": f"x{i}", "Ngày": hom_nay.isoformat(), "Mã trang": "01", "Sub_ID": "REUP_TT_01",
                     "Sản phẩm": "Cây lau nhà", "Giá": 189000, "Tổng HH %": 13, "Trạng thái": TT_DA_DANG,
                     "Giờ đăng thực": gio, "View": "1,5K", "Trạng thái link": "CHỜ LÊN XU HƯỚNG"})
        hang.append({"Mã bài": f"y{i}", "Ngày": hom_nay.isoformat(), "Mã trang": "02", "Sub_ID": "REUP_MP_02",
                     "Sản phẩm": "Mặt nạ", "Giá": 159000, "Tổng HH %": 12, "Trạng thái": TT_DA_DANG,
                     "Giờ đăng thực": gio, "View": "40"})
    kho.them("HANG_DOI", hang)
    ghi = bao_cao.sang_loc(kho, cfg, bc.nk)
    tt = {t["Mã trang"]: t["Trạng thái"] for t in kho.doc("TRANG")}
    assert tt["01"] == "ƯU TIÊN" and tt["02"] == "CẦN LOẠI BỎ" and len(ghi) == 2
    # trang bị loại không được tự đăng nữa
    assert not quy_trinh.trang_duoc_tu_dang({"Trạng thái": "CẦN LOẠI BỎ"})

    # báo cáo Shopee theo Sub_ID (file đơn hàng)
    d = Path(cfg["shopee"]["thu_muc_bao_cao"])
    d.mkdir(parents=True)
    (d / "don_hang.csv").write_text(
        "ID đơn hàng,Thời gian đặt hàng,Sub_id1,Giá trị đơn hàng(₫),Hoa hồng ròng tiếp thị liên kết(₫)\n"
        f"A1,{hom_nay} 10:00:00,REUP_TT_01----,189000,24570\n"
        f"A1,{hom_nay} 10:00:00,REUP_TT_01----,50000,6500\n"
        f"A2,{hom_nay} 12:00:00,REUP_MP_02----,159000,19080\n", encoding="utf-8")
    assert bao_cao.nhap_bao_cao_shopee(kho, cfg, bc.nk) == 2
    hq = {r["Sub_ID"]: r for r in kho.doc("HIEU_QUA_SUBID")}
    assert hq["REUP_TT_01"]["Đơn"] == "1" and hq["REUP_TT_01"]["Hoa hồng"] == "31070"

    noi_dung, dong = bao_cao.tong_hop(kho, cfg, hom_nay, [], ghi, {})
    assert "Đã đăng: 12/12" in noi_dung and "REUP_TT_01" in noi_dung and dong["Hoa hồng ngày"] == 31070 + 19080
    print(noi_dung)


def test_ngach_moi_va_tai_mua():
    from aff.noi_dung import MAU
    from aff.tu_khoa import chuan_ngach, la_tai_mua
    assert nhan_ngach("Bát ăn dặm silicon cho bé có đế hút") == "GD"
    assert sinh_tu_khoa("Bát ăn dặm silicon cho bé", "GD")[0] == "辅食碗"
    assert sinh_tu_khoa("Quà Tết", "TE")[0] == "萌娃穿搭"          # không có cụm nào -> từ khóa chung của ngách
    nd = tao_noi_dung("set đồ bé gái", "TE", "x")
    assert "set đồ bé gái" in nd["Lời bình"] and caption_hop_le(nd["Caption"]) and "#embedethuong" in nd["Caption"]
    assert {"GD", "MP", "TN", "TE", "TT", "TP"} <= set(MAU)
    assert nhan_ngach("Muối tôm Tây Ninh hũ 500g") == "TP" and nhan_ngach("Bánh tráng trộn ăn vặt") == "TP"
    nd = tao_noi_dung("", "TE", "y")                  # Page mẹ bé, chỉ video: không nhắc sản phẩm, không bán hàng
    assert nd["Lời bình"] in MAU["TE"]["loi_binh_chung"] and nd["Tiêu đề video"] in MAU["TE"]["tieu_de_chung"]
    assert chuan_ngach("dn") == "TT" and chuan_ngach("DD") == "MP" and chuan_ngach("EB") == "TE"
    assert la_tai_mua("Nước giặt xả TopGia túi 2L") and la_tai_mua("Muối tôm Tây Ninh")
    assert not la_tai_mua("Áo dài Nhã An tay loe") and not la_tai_mua("Gậy chụp ảnh phân loại màu")


def test_link_hang_loat(moi_truong, monkeypatch):
    import csv as _csv
    from aff import link_hang_loat as lh
    cfg, kho, bc, tmp = moi_truong
    monkeypatch.setattr(lh, "DU_LIEU", tmp / "du_lieu")
    monkeypatch.setattr(lh, "THU_MUC_KQ", tmp / "nhap" / "link_shopee")
    shopee.nhap_san_pham(kho, cfg, bc.nk)
    quy_trinh.len_lich(bc, date.today())
    f = lh.xuat_file(kho, bc.nk)
    hang_xuat = list(_csv.DictReader(f.open(encoding="utf-8-sig")))
    assert {r["Sub_id1"] for r in hang_xuat} == {"REUP_TT_01", "REUP_MP_02"} and len(hang_xuat) == 3

    # (a) file kết quả có cột link gốc + sub_id
    lh.THU_MUC_KQ.mkdir(parents=True)
    with (lh.THU_MUC_KQ / "kq1.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = _csv.writer(fh)
        w.writerow(["Link gốc", "Sub_id1", "Link ưu đãi"])
        w.writerow([hang_xuat[0]["Link gốc"], hang_xuat[0]["Sub_id1"], "https://s.shopee.vn/AbC123"])
    assert lh.nhap_ket_qua(kho, cfg, bc.nk) == 1
    # (b) file kết quả chỉ có link rút gọn -> ghép theo thứ tự file đã xuất
    with (lh.THU_MUC_KQ / "kq2.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = _csv.writer(fh)
        w.writerow(["STT", "Link rút gọn"])
        for i, _ in enumerate(hang_xuat):
            w.writerow([i + 1, f"https://s.shopee.vn/X{i}"])
    assert lh.nhap_ket_qua(kho, cfg, bc.nk) == 3

    hang = kho.doc("HANG_DOI")
    assert all(h["Link Sub_ID"].startswith("https://s.shopee.vn/X") for h in hang)
    assert all(h["Link Sub_ID"] in h["Bình luận link"] for h in hang)
    assert all(shopee.link_hop_le(h["Link Sub_ID"], h["Sub_ID"]) for h in hang)
    assert lh.xuat_file(kho, bc.nk) is None  # đủ link rồi, không cần xuất nữa
    assert not shopee.link_hop_le("https://evil.example/s.shopee.vn/x", "REUP_TT_01")


class _APIGia:
    """Giả lập Shopee Open API để kiểm thử (không gọi mạng)."""
    def __init__(self):
        self.link_da_tao = []

    def tim_san_pham(self, tu_khoa, sap_xep="hoa_hong", trang=1, so_luong=50, chi_xtra=False):
        return [
            {"itemId": 9001, "productName": "Bát ăn dặm silicon có đế hút cho bé", "commissionRate": "0.12",
             "sellerCommissionRate": "0.09", "shopeeCommissionRate": "0.03", "sales": 3200, "priceMin": "159000",
             "productLink": "https://shopee.vn/product/1/9001?x=1"},
            {"itemId": 9002, "productName": "Ghế ăn dặm gấp gọn", "commissionRate": "0.05", "sellerCommissionRate": "0",
             "sales": 10, "priceMin": "250000", "productLink": "https://shopee.vn/product/1/9002"},   # HH 5% -> loại
        ]

    def link_ngan(self, link_goc, sub_ids):
        self.link_da_tao.append((link_goc, tuple(sub_ids)))
        return f"https://s.shopee.vn/API{len(self.link_da_tao)}"


def test_shopee_api(moi_truong):
    from aff import shopee_api
    cfg, kho, bc, tmp = moi_truong
    assert shopee_api.chu_ky("123", 1700000000, '{"query":"x"}', "abc") == __import__("hashlib").sha256(
        b'1231700000000{"query":"x"}abc').hexdigest()
    kho.them("TRANG", [{"Mã trang": "03", "Tên trang": "Bếp Nhà Mình", "Page ID": "333", "Luồng": "AI", "Ngách": "GD"}])
    api = _APIGia()
    cfg["shopee"]["tu_khoa_tim"] = {"GD": ["bát ăn dặm"]}
    assert shopee_api.tim_theo_ngach(kho, cfg, bc.nk, api=api, ep=True) == 1   # 1 đạt, 1 bị loại
    sp = {s["Mã SP"]: s for s in kho.doc("SAN_PHAM")}
    assert sp["9001"]["Trạng thái"] == "ĐANG DÙNG" and sp["9001"]["Tổng HH %"] == "12.0" and sp["9001"]["HH Xtra %"] == "9.0"
    assert sp["9001"]["Link gốc"] == "https://shopee.vn/product/1/9001" and "9002" not in sp
    assert shopee_api.tao_link_con_thieu(kho, cfg, bc.nk, api=api) == 1
    assert api.link_da_tao == [("https://shopee.vn/product/1/9001", ("AI_GD_03",))]
    assert shopee_api.tao_link_con_thieu(kho, cfg, bc.nk, api=api) == 0      # đã có, không tạo lại
    # GraphQL an toàn với ký tự đặc biệt trong từ khóa
    assert shopee_api._chuoi('bát "ăn" dặm') == '"b\\u00e1t \\"\\u0103n\\" d\\u1eb7m"'


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="cần ffmpeg")
def test_che_do_chi_video(moi_truong):
    cfg, kho, bc, tmp = moi_truong
    hom_nay = date.today()
    kho.them("TRANG", [{"Mã trang": "03", "Tên trang": "Hành trình làm mẹ", "Page ID": "333", "Luồng": "REUP",
                        "Ngách": "TE", "Số video/ngày": 3}])
    # chưa nhập sản phẩm nào -> mọi trang đều chạy chế độ chỉ video
    assert quy_trinh.len_lich(bc, hom_nay) == 4 + 3 + 3
    hang = [h for h in kho.doc("HANG_DOI") if h["Mã trang"] == "03"]
    assert {h["Mã SP"] for h in hang} == {"CHU_DE_TE"} and not any(h["Link Sub_ID"] for h in hang)
    can = {n["Mã SP"]: n for n in quy_trinh.nhu_cau_video(bc, hom_nay)}
    assert can["CHU_DE_TE"]["tu_khoa"][0] == "萌娃" and can["CHU_DE_TE"]["can"] == 3

    f = tmp / "be.mp4"
    _video_mau(f, 8)
    kho.them("VIDEO_NGUON", [{"Mã video": "c" * 24, "Mã SP": "CHU_DE_TE", "Ngách": "TE", "File gốc": str(f),
                              "Trạng thái": VID_MOI, "Từ khóa": "萌娃"}])
    assert quy_trinh.gan_video(bc, hom_nay) == 1
    assert quy_trinh.dung_cac_video(bc, hom_nay) == 1
    h = next(h for h in kho.doc("HANG_DOI") if h["File dựng"])
    from aff.noi_dung import MAU
    assert h["Lời bình"] in MAU["TE"]["loi_binh_chung"] and caption_hop_le(h["Caption"])
    kho.sua("HANG_DOI", "Mã bài", {h["Mã bài"]: {"Duyệt đăng": "TRUE"}})
    can_dang = quy_trinh.hang_can_dang(bc, datetime.combine(hom_nay, datetime.strptime("23:00", "%H:%M").time()))
    assert len(can_dang) == 1 and quy_trinh.kiem_tra_truoc_khi_dang(can_dang[0]) == ""   # đăng được khi chưa có link
    noi_dung, _ = bao_cao.tong_hop(kho, cfg, hom_nay, [], [], {})
    assert "Đã đăng: 0/10" in noi_dung


def test_file_lay_link_hang_loat(moi_truong, tmp_path):
    """File CSV 'Lấy link sản phẩm hàng loạt' của Shopee Affiliate: thả nguyên file vào là đọc được."""
    import openpyxl
    cfg, kho, bc, tmp = moi_truong
    cfg["shopee"].update(gia_min=50000, gia_max=0, hoa_hong_min=5)          # ngưỡng mặc định hiện tại
    thu_muc = tienich.duong_dan(cfg["shopee"]["thu_muc_nhap"])
    for f in thu_muc.iterdir():
        f.unlink()
    (thu_muc / "Lay link san pham hang loat.csv").write_text(
        "Mã sản phẩm,Tên sản phẩm,Giá,Doanh thu,Tên cửa hàng,Tỉ lệ hoa hồng,Hoa hồng,Link sản phẩm,Link ưu đãi\n"
        "9281905841,\"Bộ Cây Lau Nhà Xoay 360 Độ, Chổi Lau Nhà Tự Vắt\",\"229,0k\",2k+,VClean,13%,₫29.770,"
        "https://shopee.vn/product/11212739/9281905841,https://s.shopee.vn/AbCdEf\n"
        "4919536795,Pin Sạc Dự Phòng 5000mAh,\"50,8k\",20k+,Hạnh Gà,18%,₫9.149,"
        "https://shopee.vn/product/50421059/4919536795,https://s.shopee.vn/5Aumxsaozv\n"
        "27756989145,Nước xả vải siêu đậm đặc,\"89,0k\",600k+,Sạch Tinh Tươm,12%,₫10.680,"
        "https://shopee.vn/product/716353758/27756989145,https://s.shopee.vn/4fyWMxcj0m\n", encoding="utf-8-sig")
    assert shopee.nhap_san_pham(kho, cfg, bc.nk) == 3          # giá >= 50k, hoa hồng >= 5%
    sp = {s["Mã SP"]: s for s in kho.doc("SAN_PHAM")}
    lau = sp["11212739_9281905841"]
    assert lau["Giá"] in (229000, "229000") and float(lau["Tổng HH %"]) == 13.0 and lau["Ngách"] == "TT"
    assert int(lau["Đã bán"]) == 2000
    assert "50421059_4919536795" not in sp                    # đạt lọc nhưng không thuộc ngách -> không cho Page
    ngay = kho.doc(shopee.ten_tab_ngay())
    # thứ tự ngách: Gia dụng (nước xả - tái mua) -> Trang trí & dọn dẹp Tết (cây lau nhà) -> Khác
    assert [d["Tên ngắn"][:6] for d in ngay] == ["Nước x", "Bộ Cây", "Pin Sạ"]
    assert [d["STT"] for d in ngay] == ["1", "2", "3"] and ngay[2]["Ngách"] == "Khác"
    assert ngay[0]["Tái mua"].startswith("♻") and not ngay[1]["Tái mua"]
    assert ngay[1]["Link ưu đãi"] == "https://s.shopee.vn/AbCdEf" and ngay[1]["Test live"] == "FALSE"
    # nhập lại cùng ngày: không trùng, giữ ô tick người dùng đã đánh
    kho.ghi_lai(shopee.ten_tab_ngay(), shopee.COT_TAB_NGAY,
                [dict(d, **{"Đã rải link": "TRUE"}) if d["STT"] == "1" else d for d in ngay])
    (thu_muc / "lan2.csv").write_text(
        "Tên sản phẩm,Giá,Tỉ lệ hoa hồng,Link sản phẩm\n"
        "Cây lau kính 2 mặt,\"150,0k\",20%,https://shopee.vn/product/1/777\n", encoding="utf-8-sig")
    shopee.nhap_san_pham(kho, cfg, bc.nk)
    ngay = kho.doc(shopee.ten_tab_ngay())
    assert len(ngay) == 4 and [d["Mã SP"] for d in ngay][1:3] == ["11212739_9281905841", "1_777"]
    assert next(d for d in ngay if d["Tên ngắn"].startswith("Nước x"))["Đã rải link"] == "TRUE"
    f = sorted((shopee.DU_LIEU / "loc_san_pham").glob("LOC_*.xlsx"))[0]
    wb = openpyxl.load_workbook(f)
    assert wb["ĐẠT"].max_row == 4 and wb["BỊ LOẠI"].max_row == 1


def test_gom_chu_de_phan_loai(tmp_path, monkeypatch):
    from aff import gom_chu_de as g

    assert g.phan_loai("小个子穿搭 | 显瘦ootd 秋冬外套")[0] == "THOI_TRANG"
    assert g.phan_loai("新手化妆教程 眼妆 口红试色")[0] == "MAKEUP"
    assert g.phan_loai("敏感肌护肤 精华 面霜 防晒")[0] == "DUONG_DA"
    assert g.phan_loai("家常菜做法 快手菜 早餐食谱")[0] == "NAU_AN"
    assert g.phan_loai("出租屋改造 房间布置 氛围感 diy")[0] == "DECOR"
    assert g.phan_loai("xin chào")[0] == g.CHUA_RO
    for ten, ma in [("Tip thời trang", "THOI_TRANG"), ("Tip make up", "MAKEUP"), ("dưỡng da", "DUONG_DA"),
                    ("Làm đồ ăn", "NAU_AN"), ("Làm đồ Decor", "DECOR"), ("linh tinh", "")]:
        assert g.ma_tu_ten(ten) == ma
    # nội dung chữ Việt, caption không có link
    nd = g.noi_dung("MAKEUP", "abc")
    assert nd == g.noi_dung("MAKEUP", "abc") and "http" not in nd["Caption"] and "#" in nd["Caption"]

    f = tmp_path / "kenh_rednote.txt"
    monkeypatch.setattr(g, "FILE_DAN_TAY", f)
    assert g.doc_dan_tay() == {} and f.exists()           # tự tạo file mẫu, dòng mẫu không bị đọc nhầm
    f.write_text(f.read_text(encoding="utf-8") +
                 "https://www.xiaohongshu.com/user/profile/5f0a1b2c3d4e5f6a7b8c9d0e?xsec=1 | Dưỡng da\n"
                 "https://www.xiaohongshu.com/user/profile/60aabbccddeeff0011223344\n", encoding="utf-8")
    assert g.doc_dan_tay() == {"https://www.xiaohongshu.com/user/profile/5f0a1b2c3d4e5f6a7b8c9d0e": "DUONG_DA",
                               "https://www.xiaohongshu.com/user/profile/60aabbccddeeff0011223344": ""}

    class NK:
        def tin(self, *a):
            pass
    kq = {"MAKEUP": [{"likes_so": 12345, "ngay": "2026-12-01", "kenh": "Kênh A", "file": tmp_path / "01_x.mp4"}],
          "DECOR": []}
    bc = g.ghi_bao_cao(tmp_path / "ra", kq, {"MAKEUP": kq["MAKEUP"] * 3, "DECOR": []}, NK())
    chu = bc.read_text(encoding="utf-8")
    assert "Tip make up" in chu and "12,345 tim" in chu and "1 video sẵn sàng / 3" in chu and "chưa có" in chu


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="cần ffmpeg")
def test_dung_giu_nguyen_che_chu(tmp_path):
    from aff import dung_video

    cfg = tienich.tai_cau_hinh(Path(__file__).resolve().parent.parent / "config.example.yaml")
    cfg["video"]["giong_doc"] = "thu"
    cfg["video"]["thu_muc_nhac"] = str(tmp_path / "nhac")
    goc, ra = tmp_path / "goc.mp4", tmp_path / "ra.mp4"
    _video_mau(goc, giay=12)
    dung_video.dung(goc, ra, "Tip make up siêu dễ", "Make up kiểu này nhẹ nhàng mà lên hình xinh xỉu.", cfg,
                    giu_nguyen=True, che_chu=True)
    dai = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ra)],
                               capture_output=True, text=True, check=True).stdout)
    assert abs(dai - 12) < 1.0                            # giữ nguyên độ dài, không cắt


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="cần ffmpeg")
def test_do_vi_tri_chu(tmp_path):
    """Chỉ làm mờ ô nhỏ quanh chữ có sẵn, không phủ cả bề ngang/dải lớn."""
    from aff import dung_video as dv

    font = next((p for p in ["/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
                             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"] if Path(p).exists()), None)
    if not font:
        pytest.skip("không có font để vẽ chữ")
    f = tmp_path / "chu.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "mandelbrot=size=720x1280:rate=30,trim=duration=6", "-vf",
                    f"drawtext=fontfile={font}:text='ABCDEFGHIJ abcdefg':fontsize=60:fontcolor=white:borderw=4:"
                    f"bordercolor=black:x=(w-tw)/2:y=150,drawtext=fontfile={font}:text='Subtitle line here':"
                    f"fontsize=40:fontcolor=white:borderw=3:bordercolor=black:x=(w-tw)/2:y=1020",
                    "-c:v", "libx264", "-t", "6", str(f)], check=True)
    o = dv.tim_vung_chu(dv._khung_xam(f, 6))
    assert len(o) == 2
    (x1, y1, w1, h1), (x2, y2, w2, h2) = sorted(o, key=lambda v: v[1])
    assert 150 < y1 < 260 and h1 < 200 and w1 < 1000       # tiêu đề ~ y=225 trên khung 1080x1920
    assert 1450 < y2 < 1560 and h2 < 150 and w2 < 1000     # phụ đề ~ y=1530


def test_apps_script_giu_nguyen_chu():
    from aff import apps_script as a

    assert a.chu_an_toan("01") == "'01" and a.chu_an_toan("2026-12-14") == "'2026-12-14"
    assert a.chu_an_toan("=1+1") == "'=1+1" and a.chu_an_toan("Áo dài") == "Áo dài"
    assert a.chu_an_toan(89000) == 89000 and a.chu_an_toan("TRUE") is True and a.chu_an_toan(None) == ""
    ma = a.tao_ma_bi_mat()
    nguon = a.ma_nguon(ma)
    assert f"const MA = '{ma}';" in nguon and "__MA_BI_MAT__" not in nguon
    for ham in ("khoi_tao", "dam_bao_tab", "ghi_lai", "doc", "them", "sua"):
        assert f"function {ham}(" in nguon


def test_tim_file_shopee_moi_tai_ve(tmp_path):
    import os, time

    (tmp_path / "Lấy_link_sản_phẩm_hàng_loạt20261214.csv").write_text("a", encoding="utf-8")
    (tmp_path / "Lay link san pham hang loat (1).xlsx").write_text("a", encoding="utf-8")
    (tmp_path / "bao_cao_khac.csv").write_text("a", encoding="utf-8")
    cu = tmp_path / "Lấy_link_sản_phẩm_hàng_loạt_cu.csv"
    cu.write_text("a", encoding="utf-8")
    os.utime(cu, (time.time() - 30 * 86400,) * 2)
    ten = {p.name for p in shopee.tim_file_moi_tai_ve(tmp_path, set())}
    assert ten == {"Lấy_link_sản_phẩm_hàng_loạt20261214.csv", "Lay link san pham hang loat (1).xlsx"}
    assert {p.name for p in shopee.tim_file_moi_tai_ve(tmp_path, {"Lay link san pham hang loat (1).xlsx"})} == \
        {"Lấy_link_sản_phẩm_hàng_loạt20261214.csv"}


def test_gom_chu_de_doc_danh_sach_follow_tu_json():
    from aff import gom_chu_de as g

    j = {"data": {"users": [
        {"user_id": "5f0a1b2c3d4e5f6a7b8c9d0e", "nickname": "一只姚", "xsec_token": "TK1", "desc": "x"},
        {"userid": "60aabbccddeeff0011223344", "nick_name": "日食记"},
        {"user_id": "abc", "nickname": "id sai"}]},
         "other": [{"note": {"user": {"user_id": "70aabbccddeeff0011223399", "nickname": "Người lạ"}}}]}
    kq = {}
    g.tim_nguoi_dung_json(j, kq)
    assert set(kq) == {"5f0a1b2c3d4e5f6a7b8c9d0e", "60aabbccddeeff0011223344", "70aabbccddeeff0011223399"}
    giu = g.loc_theo_ten_tren_man_hinh(kq, "Đang theo dõi\n一只姚\n日食记\n")
    assert set(giu) == {"5f0a1b2c3d4e5f6a7b8c9d0e", "60aabbccddeeff0011223344"} and giu["5f0a1b2c3d4e5f6a7b8c9d0e"]["token"] == "TK1"


def test_khoa_tien_trinh_tu_xoa_khoa_cu(tmp_path, monkeypatch):
    monkeypatch.setattr(tienich, "DU_LIEU", tmp_path)
    khoa = tmp_path / "dang_chay.lock"
    khoa.write_text("999999999")                      # tiến trình không tồn tại = lần chạy trước bị tắt ngang
    with tienich.KhoaTienTrinh():
        assert khoa.read_text() == str(__import__("os").getpid())
    assert not khoa.exists()
    # lỗi trong khối with phải truyền ra ngoài (trước đây bị nuốt mất)
    with pytest.raises(ValueError):
        with tienich.KhoaTienTrinh():
            raise ValueError("x")
    assert not khoa.exists()
