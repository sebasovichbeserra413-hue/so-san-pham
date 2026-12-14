"""Gom video từ các kênh Rednote đang follow, phân loại theo chủ đề, tải video hot -> dựng sẵn để đăng Page.

Luồng:
  1. Lấy danh sách kênh: tự đọc mục "关注" (đang follow) trong hồ sơ Rednote của bạn
     + các link bạn dán thêm vào nhap/kenh_rednote.txt (mỗi dòng 1 link, có thể thêm " | Chủ đề").
  2. Phân loại từng kênh theo tên, giới thiệu và tiêu đề bài đăng (sửa tay được trong du_lieu/gom_chu_de/kenh.csv).
  3. Mỗi chủ đề: lấy video đăng trong N ngày gần nhất, xếp theo số tim giảm dần, tải top K.
  4. Dựng giữ nguyên nội dung: không cắt, không đảo cảnh; làm mờ dải chữ gốc, đè chữ tiếng Việt + giọng đọc.

Kết quả: du_lieu/gom_chu_de/<ngày>/<Chủ đề>/  (video + file .txt caption) và BAO_CAO.txt.
Chạy lại được: video đã tải trước đó sẽ được bỏ qua.
"""
from __future__ import annotations

import collections
import csv
import random
import re
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from . import dung_video, rednote
from .phien_ban import PHIEN_BAN
from .tienich import DU_LIEU, GOC, KhoaTienTrinh, NhatKy, bo_dau, nghi, so_luot
from .trinh_duyet import chup_loi, mo, trang_moi

# ---------------------------------------------------------------- chủ đề
CHU_DE = {
    "THOI_TRANG": {
        "ten": "Tip thời trang", "ngach": "TN",
        "tu_khoa": ["穿搭", "ootd", "搭配", "女装", "显瘦", "时尚", "通勤", "衣服", "裙", "外套", "毛衣", "大衣",
                    "身材", "梨形", "小个子", "微胖", "outfit", "fashion", "thoi trang", "phoi do"],
        "tieu_de": ["Tip phối đồ cực xinh", "Mặc vậy là tôn dáng liền", "Phối đồ đi chơi Tết", "Lên đồ xinh mỗi ngày"],
        "loi_binh": [
            "Mặc đẹp đâu cần nhiều tiền, phối đúng một chút là lên hình xinh liền. Lưu lại để mai thử nha.",
            "Tủ đồ cả đống mà sáng nào cũng không biết mặc gì? Xem tip này là có ý tưởng liền nè.",
            "Dáng nào mặc kiểu này cũng gọn, che khuyết điểm cực đỉnh. Chị em thử ngay nha.",
            "Mùa này phối vậy là vừa ấm vừa xinh, đi chơi Tết hay đi làm đều hợp.",
        ],
        "caption": ["Lưu lại để mai mặc thử nha 😍 Bạn thích set nào nhất?",
                    "Phối vậy ai nhìn cũng khen 🤭 Tag đứa bạn hay rủ đi chơi!",
                    "Tủ đồ không thiếu, chỉ thiếu cách phối thôi 😆 Thả tim nếu bạn thấy hữu ích!"],
        "hashtag": "#phoido #thoitrangnu #ootd #tipthoitrang",
    },
    "MAKEUP": {
        "ten": "Tip make up", "ngach": "MP",
        "tu_khoa": ["化妆", "妆容", "美妆", "眼妆", "口红", "唇", "底妆", "腮红", "仿妆", "妆", "眉", "修容", "高光",
                    "睫毛", "粉底", "makeup", "make up", "trang diem"],
        "tieu_de": ["Tip make up siêu dễ", "Trang điểm 5 phút xinh liền", "Make up đi chơi Tết", "Lớp nền mỏng nhẹ"],
        "loi_binh": [
            "Make up kiểu này nhẹ nhàng mà lên hình xinh xỉu, người mới tập cũng làm được nha.",
            "Chỉ vài bước đơn giản thôi mà gương mặt tươi tắn hẳn. Lưu lại để đi chơi Tết dùng nè.",
            "Ai hay vội buổi sáng thì xem tip này, năm phút là xong mà vẫn xinh như thường.",
            "Lớp nền mỏng nhẹ, tự nhiên, đi cả ngày không lo xuống tông. Chị em thử liền nha.",
        ],
        "caption": ["Lưu lại để đi chơi Tết dùng nha 💄 Bạn thích kiểu nào?",
                    "Make up 5 phút mà xinh xỉu 😍 Tag cô bạn mê làm đẹp!",
                    "Người mới tập cũng làm được nè 🥰 Thả tim nếu bạn thấy hữu ích!"],
        "hashtag": "#trangdiem #makeup #tiplamdep #makeuptet",
    },
    "DUONG_DA": {
        "ten": "Dưỡng da", "ngach": "MP",
        "tu_khoa": ["护肤", "皮肤", "精华", "面霜", "面膜", "防晒", "祛痘", "痘", "敏感肌", "补水", "美白", "抗老",
                    "毛孔", "洁面", "卸妆", "水乳", "皮肤管理", "skincare", "duong da"],
        "tieu_de": ["Da đẹp đón Tết", "Tip dưỡng da đơn giản", "Chăm da mỗi tối", "Da căng mọng không khó"],
        "loi_binh": [
            "Da đẹp đón Tết đâu có khó, chăm đều mỗi ngày theo cách này là thấy khác liền nha.",
            "Cuối năm thức khuya nhiều, nhớ dành chút thời gian chăm da buổi tối như vầy nè.",
            "Các bước đơn giản mà hiệu quả, lười cỡ nào cũng làm được. Lưu lại để làm theo nha.",
            "Da căng mọng tự nhiên, chụp ảnh Tết khỏi cần filter. Chị em thử ngay đi.",
        ],
        "caption": ["Tết này chụp ảnh không cần filter nha 😌 Bạn đang dưỡng da kiểu gì?",
                    "Lưu lại để tối nay làm theo nè 🥰 Tag cô bạn đang lo da xấu!",
                    "Chăm da đều đặn là thấy khác liền 😍 Thả tim nếu bạn thấy hữu ích!"],
        "hashtag": "#duongda #skincare #dadepdontet #chamsocda",
    },
    "NAU_AN": {
        "ten": "Làm đồ ăn", "ngach": "GD",
        "tu_khoa": ["美食", "做饭", "食谱", "家常菜", "早餐", "烘焙", "下饭", "快手菜", "减脂餐", "菜谱", "厨房",
                    "甜品", "零食", "便当", "做法", "好吃", "汤", "面条", "炒饭", "nau an", "mon ngon"],
        "tieu_de": ["Nấu món này dễ ợt", "Món ngon cả nhà mê", "Vào bếp 15 phút", "Thực đơn hôm nay"],
        "loi_binh": [
            "Món này làm dễ ợt mà ngon dữ thần, cả nhà ai cũng mê. Lưu lại cuối tuần làm thử nha.",
            "Vào bếp mười lăm phút là có món ngon, ai bận rộn thì xem ngay cách này nè.",
            "Nhìn thôi đã thấy thèm rồi. Nguyên liệu đơn giản, ngoài chợ mua đâu cũng có.",
            "Tết này đổi món cho cả nhà bằng công thức này, đảm bảo ai ăn cũng khen.",
        ],
        "caption": ["Lưu lại cuối tuần làm thử nha 🤤 Nhà bạn hay nấu món gì?",
                    "Đang đói thì đừng xem nha 😆 Tag người hay nấu ăn nhà bạn!",
                    "Món ngon dễ làm, ai cũng làm được 😋 Thả tim nếu muốn xem thêm!"],
        "hashtag": "#monngon #nauan #monngonmoingay #vaobep",
    },
    "DECOR": {
        "ten": "Làm đồ decor", "ngach": "TT",
        "tu_khoa": ["家居", "装饰", "布置", "改造", "收纳", "软装", "diy", "手工", "氛围感", "ins风", "房间", "桌面",
                    "出租屋", "卧室", "客厅", "新年", "春节", "灯", "decor", "trang tri"],
        "tieu_de": ["Decor nhà xinh xỉu", "Góc nhà đổi mới đón Tết", "Tự làm đồ decor", "Nhà nhỏ mà xinh"],
        "loi_binh": [
            "Không cần tốn nhiều tiền, decor vầy là góc nhà đổi mới liền. Nhìn là muốn làm theo.",
            "Tự tay làm đồ decor vừa vui vừa xinh, Tết này nhà mình cũng phải có một góc như vầy.",
            "Nhà nhỏ cũng xinh được nè, sắp xếp lại một chút là thấy rộng và ấm cúng hẳn.",
            "Chưa trang trí thì chưa thấy Tết, làm xong góc này là không khí Tết về liền.",
        ],
        "caption": ["Góc nhà xinh xỉu mà tốn có chút xíu 😍 Bạn thích góc nào nhất?",
                    "Tết này phải làm một góc như vầy 🧧 Tag người ở chung nhà với bạn!",
                    "Lưu lại để cuối tuần làm theo nha 🌸 Thả tim nếu bạn mê kiểu này!"],
        "hashtag": "#decor #trangtrinha #decortet #nhaxinh",
    },
}
CHUA_RO = "CHUA_RO"


def ten_chu_de(ma: str) -> str:
    return CHU_DE[ma]["ten"] if ma in CHU_DE else "Chưa rõ chủ đề"


def ma_tu_ten(chuoi: str) -> str:
    """'Tip make up' / 'makeup' / 'MAKEUP' -> MAKEUP."""
    s = bo_dau(str(chuoi or "")).lower().replace(" ", "").replace("_", "")
    for ma, cd in CHU_DE.items():
        if s and (s == ma.lower().replace("_", "") or s == bo_dau(cd["ten"]).lower().replace(" ", "")):
            return ma
    goi = {"thoitrang": "THOI_TRANG", "phoido": "THOI_TRANG", "makeup": "MAKEUP", "trangdiem": "MAKEUP",
           "duongda": "DUONG_DA", "skincare": "DUONG_DA", "nauan": "NAU_AN", "doan": "NAU_AN", "lamdoan": "NAU_AN",
           "decor": "DECOR", "trangtri": "DECOR"}
    return next((v for k, v in goi.items() if k in s), "")


def phan_loai(van_ban: str) -> tuple[str, dict]:
    """Chấm điểm theo từ khóa -> (mã chủ đề | CHUA_RO, điểm từng chủ đề)."""
    s = str(van_ban or "").lower()
    s_khong_dau = bo_dau(s)   # từ khóa chữ Latinh so trên bản bỏ dấu ("thời trang" = "thoi trang")
    diem = {ma: sum((s_khong_dau if k.isascii() else s).count(k.lower()) for k in cd["tu_khoa"])
            for ma, cd in CHU_DE.items()}
    tot = max(diem, key=diem.get)
    return (tot if diem[tot] > 0 else CHUA_RO), diem


def noi_dung(ma: str, khoa: str) -> dict:
    r = random.Random(khoa)
    cd = CHU_DE[ma]
    return {"Tiêu đề video": r.choice(cd["tieu_de"]), "Lời bình": r.choice(cd["loi_binh"]),
            "Caption": f"{r.choice(cd['caption'])}\n\n{cd['hashtag']}"}


# ---------------------------------------------------------------- danh sách kênh
THU_MUC = DU_LIEU / "gom_chu_de"
FILE_KENH = THU_MUC / "kenh.csv"
FILE_DA_TAI = THU_MUC / "da_tai.csv"
FILE_DAN_TAY = GOC / "nhap" / "kenh_rednote.txt"
COT_KENH = ["Link kênh", "Tên kênh", "Chủ đề", "Cách xếp", "Điểm", "Lần quét", "Link mở"]

JS_LINK_HO_SO_MINH = """() => {
  const ds = [...document.querySelectorAll('a[href*="/user/profile/"]')];
  const a = ds.find(x => x.closest('.side-bar, .channel-list, li.user'))
         || ds.find(x => /^\\s*(我|Me|Tôi)\\s*$/.test(x.innerText || ''));
  return a ? a.href : '';
}"""
JS_DS_KENH = """() => [...document.querySelectorAll('a[href*="/user/profile/"]')].map(a => ({
  href: a.href.split('?')[0], ten: (a.innerText || a.getAttribute('title') || '').trim().split('\\n')[0]
}))"""
JS_THONG_TIN_KENH = """() => {
  const s = window.__INITIAL_STATE__ || {}; let u = (s.user || {}).userPageData;
  u = (u && (u._rawValue || u._value)) || u || {};
  const b = u.basicInfo || {};
  const tieu_de = [...document.querySelectorAll('section.note-item, div.note-item')]
     .map(x => (x.querySelector('.title, .footer .title, a.title') || {}).innerText || '').filter(Boolean);
  const ten = b.nickname || (document.querySelector('.user-name, .user-nickname') || {}).innerText || '';
  const gt = b.desc || (document.querySelector('.user-desc') || {}).innerText || '';
  return {ten, gt, tieu_de};
}"""
JS_THE_BAI = """() => [...document.querySelectorAll('section.note-item, div.note-item')].map(s => {
  const a = [...s.querySelectorAll('a[href]')].find(x => /xsec_token|\\/explore\\//.test(x.getAttribute('href')));
  const tim = (s.querySelector('.like-wrapper .count, .count') || {}).innerText || '0';
  return a ? {href: a.href, video: !!s.querySelector('.play-icon, [class*="play-icon"], [class*="video-icon"]'), tim} : null;
}).filter(Boolean)"""


def _doc_csv(f: Path) -> list[dict]:
    if not f.exists():
        return []
    with f.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _ghi_csv(f: Path, cot: list[str], dong: list[dict]):
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cot, extrasaction="ignore")
        w.writeheader()
        w.writerows(dong)


def doc_dan_tay() -> dict[str, str]:
    """nhap/kenh_rednote.txt: mỗi dòng 'link' hoặc 'link | chủ đề'."""
    kq = {}
    if not FILE_DAN_TAY.exists():
        FILE_DAN_TAY.parent.mkdir(parents=True, exist_ok=True)
        FILE_DAN_TAY.write_text(
            "# Dán link kênh Rednote, mỗi dòng 1 kênh. Có thể ghi chủ đề sau dấu |\n"
            "# Chủ đề: Tip thời trang / Tip make up / Dưỡng da / Làm đồ ăn / Làm đồ decor\n"
            "# Ví dụ:  (link kênh copy từ trình duyệt) | Tip make up\n", encoding="utf-8")
    if FILE_DAN_TAY.exists():
        for dong in FILE_DAN_TAY.read_text(encoding="utf-8-sig").splitlines():
            m = re.search(r"https?://\S*/user/profile/[0-9a-zA-Z]+", dong)
            if m:
                chu_de = dong.split("|", 1)[1].strip() if "|" in dong else ""
                kq[m.group(0)] = ma_tu_ten(chu_de)
    return kq


def tim_nguoi_dung_json(j, kq: dict, sau=0):
    """Tìm trong dữ liệu JSON mọi đối tượng giống 1 tài khoản (có user_id + nickname) -> kq[user_id] = {...}."""
    if sau > 8:
        return
    if isinstance(j, dict):
        uid = j.get("user_id") or j.get("userid") or j.get("userId")
        ten = j.get("nickname") or j.get("nick_name") or j.get("nickName")
        if isinstance(uid, str) and re.fullmatch(r"[0-9a-f]{20,32}", uid) and isinstance(ten, str) and ten:
            kq.setdefault(uid, {"ten": ten, "token": j.get("xsec_token") or j.get("xsecToken") or ""})
        for v in j.values():
            tim_nguoi_dung_json(v, kq, sau + 1)
    elif isinstance(j, list):
        for v in j:
            tim_nguoi_dung_json(v, kq, sau + 1)


def loc_theo_ten_tren_man_hinh(nguoi: dict, van_ban: str) -> dict:
    """Chỉ giữ tài khoản có tên thật sự hiện trong danh sách trên màn hình (loại dữ liệu lẫn từ nơi khác)."""
    return {u: v for u, v in nguoi.items() if v["ten"] in van_ban}


def lay_kenh_dang_follow(page, trang_chu: str, nk) -> list[dict]:
    """Mở hồ sơ của chính mình -> bấm 'Đang theo dõi' -> cuộn danh sách -> lấy kênh.
    Các dòng trong hộp thoại KHÔNG phải link <a>, nên đọc từ dữ liệu mà web Rednote tải về khi cuộn danh sách."""
    ma_minh = rednote.cho_dang_nhap(page, trang_chu, nk) or ""
    link_minh = f"{trang_chu}/user/profile/{ma_minh}" if ma_minh else page.evaluate(JS_LINK_HO_SO_MINH)
    if not link_minh:
        nk.canh("gom_chu_de", "Đã vào Rednote nhưng không tìm thấy trang cá nhân của bạn để đọc danh sách follow. "
                              f"Hãy dán link các kênh vào {FILE_DAN_TAY}. {chup_loi(page, 'rednote_ho_so')}")
        return []
    nguoi: dict[str, dict] = {}
    cho_bat = [False]

    def nghe(resp):
        if not cho_bat[0]:
            return
        try:
            if "json" not in (resp.headers.get("content-type") or "") or re.search(
                    r"homefeed|search|comment|/note|feed", resp.url):
                return
            tim_nguoi_dung_json(resp.json(), nguoi)
        except Exception:  # noqa: BLE001
            pass

    page.on("response", nghe)
    try:
        page.goto(link_minh, wait_until="domcontentloaded")
        time.sleep(4)
        ma_minh = ma_minh or link_minh.split("/user/profile/")[1].split("?")[0]
        cho_bat[0] = True
        da_bam = False
        for chu in ("Đang theo dõi", "关注", "Following"):
            for nut in (page.locator(".user-interactions").get_by_text(chu, exact=True).first,
                        page.get_by_text(chu, exact=True).first):
                try:
                    if nut.count():
                        nut.click(timeout=5000)
                        da_bam = True
                        break
                except Exception:  # noqa: BLE001
                    continue
            if da_bam:
                break
        time.sleep(3)
        rong, cao = page.evaluate("[window.innerWidth, window.innerHeight]")
        khong_moi = 0
        for _ in range(80):                         # cuộn danh sách tới khi không ra thêm ai
            truoc = len(nguoi)
            page.mouse.move(rong / 2, cao * 0.62)   # lăn chuột đúng trên hộp thoại
            page.mouse.wheel(0, 1800)
            time.sleep(1.3)
            khong_moi = khong_moi + 1 if len(nguoi) == truoc else 0
            if khong_moi >= 4 and nguoi:
                break
            if khong_moi >= 8:
                break
        van_ban = page.evaluate("document.body.innerText")
    finally:
        cho_bat[0] = False
        page.remove_listener("response", nghe)
    nguoi.pop(ma_minh, None)
    nguoi = loc_theo_ten_tren_man_hinh(nguoi, van_ban)
    kenh: dict[str, dict] = {}
    for uid, v in nguoi.items():
        href = f"{trang_chu}/user/profile/{uid}"
        mo = href + (f"?xsec_token={v['token']}&xsec_source=pc_user" if v["token"] else "")
        kenh[href] = {"href": href, "mo": mo, "ten": v["ten"]}
    for k in page.evaluate(JS_DS_KENH):             # phòng khi có dòng là link thật
        h = k["href"].split("?")[0]
        if ma_minh not in h and h not in kenh:
            kenh[h] = {"href": h, "mo": k["href"], "ten": k.get("ten", "")}
    nk.tin("gom_chu_de", f"Đọc được {len(kenh)} kênh đang theo dõi.")
    if len(kenh) < 2:
        nk.canh("gom_chu_de", "Không đọc được danh sách đang theo dõi. Hãy dán link các kênh vào "
                              f"{FILE_DAN_TAY} (mỗi dòng 1 link, có thể thêm ' | Tip make up'). "
                              f"{chup_loi(page, 'rednote_follow_list')}")
    return list(kenh.values())


def doc_bai_kenh(page, link: str, trang_chu: str, so_lan_cuon: int = 4) -> tuple[list[dict], str]:
    """Mở trang 1 kênh, trả về ([{href, tim, video}], nguồn). Ưu tiên dữ liệu danh sách bài mà Rednote tải về
    (có sẵn loại bài video/ảnh + số tim, không cần mở từng bài); không có thì đọc các thẻ bài trên màn hình."""
    bai: dict[str, dict] = {}

    def nghe(resp):
        try:
            if "user_posted" not in resp.url:
                return
            for n in ((resp.json().get("data") or {}).get("notes")) or []:
                c = n.get("note_card") or {}
                nid = n.get("note_id") or c.get("note_id") or n.get("id")
                if not nid:
                    continue
                token = n.get("xsec_token") or c.get("xsec_token") or ""
                bai[nid] = {"href": f"{trang_chu}/explore/{nid}" + (f"?xsec_token={token}&xsec_source=pc_user" if token else ""),
                            "tim": str((c.get("interact_info") or {}).get("liked_count") or "0"),
                            "video": (c.get("type") or n.get("type")) == "video"}
        except Exception:  # noqa: BLE001
            pass

    page.on("response", nghe)
    try:
        page.goto(link, wait_until="domcontentloaded")
        time.sleep(4)
        rednote._cuon(page, so_lan_cuon)
        the_dom = page.evaluate(JS_THE_BAI)
    finally:
        page.remove_listener("response", nghe)
    if bai:
        return list(bai.values()), "dữ liệu Rednote"
    return the_dom, "thẻ bài trên màn hình"


def cap_nhat_kenh(page, trang_chu: str, nk, quet_lai: bool = False) -> list[dict]:
    cu = {k["Link kênh"]: k for k in _doc_csv(FILE_KENH)}
    dan = doc_dan_tay()
    lay = lay_kenh_dang_follow(page, trang_chu, nk)
    moi = {k["href"]: k.get("ten", "") for k in lay}
    link_mo = {k["href"]: k.get("mo", "") for k in lay}
    for link in dan:
        moi.setdefault(link, "")
    for link, ten in moi.items():
        k = cu.setdefault(link, {"Link kênh": link, "Tên kênh": ten, "Chủ đề": "", "Cách xếp": "", "Điểm": "",
                                 "Lần quét": ""})
        if link_mo.get(link):
            k["Link mở"] = link_mo[link]
        if ten and not k.get("Tên kênh"):
            k["Tên kênh"] = ten
        if dan.get(link):                                      # chủ đề ghi trong file dán tay
            k["Chủ đề"], k["Cách xếp"] = ten_chu_de(dan[link]), "tay"
    for k in cu.values():
        if k.get("Cách xếp") == "tay" and k.get("Chủ đề"):
            continue                                           # người dùng đã sửa tay -> giữ
        if k.get("Chủ đề") and not quet_lai:
            continue
        try:
            nghi([3, 6])
            page.goto(k.get("Link mở") or k["Link kênh"], wait_until="domcontentloaded")
            time.sleep(4)
            tt = page.evaluate(JS_THONG_TIN_KENH)
            ma, diem = phan_loai(" ".join([tt.get("ten", ""), tt.get("gt", ""), *tt.get("tieu_de", [])]))
            k.update({"Tên kênh": tt.get("ten") or k["Tên kênh"], "Chủ đề": ten_chu_de(ma), "Cách xếp": "tự động",
                      "Điểm": ", ".join(f"{ten_chu_de(m)}:{d}" for m, d in diem.items() if d),
                      "Lần quét": datetime.now().strftime("%Y-%m-%d %H:%M")})
        except Exception as e:  # noqa: BLE001
            nk.canh("gom_chu_de", f"đọc kênh {k['Link kênh']} lỗi: {e}")
    ds = sorted(cu.values(), key=lambda k: (k["Chủ đề"], k["Tên kênh"]))
    _ghi_csv(FILE_KENH, COT_KENH, ds)
    dem: dict[str, int] = {}
    for k in ds:
        dem[k["Chủ đề"] or "Chưa rõ chủ đề"] = dem.get(k["Chủ đề"] or "Chưa rõ chủ đề", 0) + 1
    nk.tin("gom_chu_de", f"{len(ds)} kênh: " + "; ".join(f"{t} {n}" for t, n in dem.items())
           + f". Sửa tay chủ đề trong {FILE_KENH} (cột 'Chủ đề', đổi 'Cách xếp' thành 'tay').")
    return ds


# ---------------------------------------------------------------- tìm, tải, dựng
def chay(cfg: dict, so_moi_chu_de: int = 10, so_ngay: int = 60, tim_min: int = 100, so_bai_moi_kenh: int = 8,
         quet_lai: bool = False, chi_chu_de: str = "", dai_toi_da: int = 180) -> Path:
    nk = NhatKy()
    hom_nay = date.today().isoformat()
    ra_goc = THU_MUC / hom_nay
    trang_chu = str(cfg["rednote"].get("ten_mien") or rednote.TRANG_CHU).rstrip("/")
    da_tai = {d["Mã video"]: d for d in _doc_csv(FILE_DA_TAI)}
    moc = datetime.now() - timedelta(days=so_ngay)
    chon = {ma_tu_ten(x) for x in chi_chu_de.split(",") if ma_tu_ten(x)} or set(CHU_DE)
    ung_vien: dict[str, list[dict]] = {ma: [] for ma in chon}
    ket_qua: dict[str, list[dict]] = {ma: [] for ma in chon}
    tk = collections.Counter()      # số liệu chẩn đoán: cho biết công cụ dừng ở bước nào
    mau: list[str] = []             # vài bài mẫu lỗi, ghi thẳng vào báo cáo

    nk.tin("gom_chu_de", f"Bản công cụ: {PHIEN_BAN} · thư mục {GOC}")
    print("▶ Bắt đầu: mở trình duyệt của công cụ (nếu đứng yên lâu, xem dòng báo ⏳ phía dưới)...", flush=True)
    try:
        with KhoaTienTrinh(), mo(cfg) as ctx:
            page = trang_moi(ctx)
            kenh = cap_nhat_kenh(page, trang_chu, nk, quet_lai)
            tk["kênh đọc được"] = len(kenh)
            for k in kenh:
                ma = ma_tu_ten(k.get("Chủ đề"))
                if ma not in chon:
                    tk["kênh chưa xếp được chủ đề (bỏ qua)"] += 1
                    continue
                tk["kênh được quét"] += 1
                try:
                    nghi([3, 7])
                    tat_ca, nguon_bai = doc_bai_kenh(page, k.get("Link mở") or k["Link kênh"], trang_chu)
                except Exception as e:  # noqa: BLE001
                    nk.canh("gom_chu_de", f"mở kênh {k['Tên kênh']} lỗi: {e} {chup_loi(page, 'kenh')}")
                    continue
                the = [b for b in tat_ca if b["video"]]
                if nguon_bai != "dữ liệu Rednote" and tat_ca and not the:
                    the = tat_ca   # không nhận ra biểu tượng play: thử mở hết, bước sau tự loại bài ảnh
                tk[f"kênh đọc bài bằng: {nguon_bai}"] += 1
                if nguon_bai != "dữ liệu Rednote" and tat_ca and len(the) > 0.9 * len(tat_ca):
                    tk["⚠ biểu tượng video không đáng tin (gần như bài nào cũng báo video)"] += 1
                tk["bài thấy trên các kênh"] += len(tat_ca)
                tk["bài video (theo dữ liệu kênh)"] += len(the)
                tk["bài ảnh (bỏ, không mở)"] += len(tat_ca) - len(the)
                if not tat_ca:
                    nk.canh("gom_chu_de", f"Kênh {k['Tên kênh'] or k['Link kênh']}: không thấy bài nào "
                                          f"(Rednote chưa tải hoặc đổi giao diện). {chup_loi(page, 'kenh_trong')}")
                the.sort(key=lambda b: -(so_luot(b["tim"]) or 0))   # mở chi tiết các bài nhiều tim nhất trước
                for b in the[:so_bai_moi_kenh]:
                    m = rednote.ma_bai(b["href"])
                    if not m or m in da_tai:
                        tk["bài đã tải ở lần trước"] += 1
                        continue
                    nghi(cfg["rednote"]["nghi_giua_trang_giay"])
                    try:
                        d = rednote.chi_tiet(page, b["href"])
                    except Exception as e:  # noqa: BLE001
                        nk.canh("gom_chu_de", f"đọc bài {b['href']} lỗi: {e}")
                        tk["lỗi mở bài"] += 1
                        continue
                    if not d:
                        tk["không đọc được dữ liệu bài (Rednote đổi giao diện?)"] += 1
                        continue
                    if d.get("type") != "video" and not d.get("co_video"):
                        tk["bỏ: bài ảnh (không phải video)"] += 1
                        continue
                    if not d.get("url"):
                        tk["bỏ: là video nhưng không lấy được link tải"] += 1
                        if tk["bỏ: là video nhưng không lấy được link tải"] <= 3:   # ghi mẫu để biết Rednote đổi gì
                            ghi = (f"{b['href'][:110]} · type={d.get('type')} · số luồng video={d.get('cac_luong')} · "
                                   f"các khóa={d.get('cac_khoa')}")
                            mau.append(ghi)
                            nk.canh("gom_chu_de", f"Mẫu bài không lấy được link video: {ghi} "
                                                  f"{chup_loi(page, 'bai_khong_co_link')}")
                        continue
                    ngay = datetime.fromtimestamp(int(d["time"]) / 1000) if d.get("time") else None
                    if ngay and ngay < moc:
                        tk[f"bỏ: đăng quá {so_ngay} ngày"] += 1
                        continue
                    if d["likes_so"] < tim_min:
                        tk[f"bỏ: dưới {tim_min} tim"] += 1
                        continue
                    if dai_toi_da and d.get("dur") and float(d["dur"]) > dai_toi_da:
                        tk["bỏ: video quá dài"] += 1
                        continue
                    tk["video đạt lọc"] += 1
                    d.update(ma=m, kenh=k["Tên kênh"] or d.get("user", ""), ngay=ngay.strftime("%Y-%m-%d") if ngay else "")
                    ung_vien[ma].append(d)
            # mỗi chủ đề: nhiều tim nhất trước, tải & dựng top K
            for ma, ds in ung_vien.items():
                ds.sort(key=lambda d: -d["likes_so"])
                thu_muc = ra_goc / CHU_DE[ma]["ten"]
                for d in ds:
                    if len(ket_qua[ma]) >= so_moi_chu_de:
                        break
                    stt = len(ket_qua[ma]) + 1
                    goc = DU_LIEU / "video_goc" / f"{d['ma']}.mp4"
                    goc.parent.mkdir(parents=True, exist_ok=True)
                    try:
                        if not goc.exists():
                            rednote.tai(ctx, d["url"], goc, trang_chu)
                        nd = noi_dung(ma, d["ma"])
                        thu_muc.mkdir(parents=True, exist_ok=True)
                        ra = thu_muc / f"{stt:02d}_{d['ma'][:10]}.mp4"
                        dung_video.dung(goc, ra, nd["Tiêu đề video"], nd["Lời bình"], cfg, giu_nguyen=True, che_chu=True)
                    except Exception as e:  # noqa: BLE001
                        nk.canh("gom_chu_de", f"{ten_chu_de(ma)}: video {d['link']} lỗi: {str(e)[:200]}")
                        continue
                    ra.with_suffix(".txt").write_text(
                        f"CHỦ ĐỀ: {ten_chu_de(ma)}\nNGUỒN: {d['link']}\nKÊNH: {d['kenh']}\n"
                        f"TIM: {d['likes_so']:,}\nNGÀY ĐĂNG GỐC: {d['ngay']}\nTIÊU ĐỀ GỐC: {d.get('title', '')}\n\n"
                        f"CHỮ TRÊN VIDEO: {nd['Tiêu đề video']}\nLỜI ĐỌC: {nd['Lời bình']}\n\nCAPTION ĐĂNG PAGE:\n{nd['Caption']}\n",
                        encoding="utf-8")
                    ket_qua[ma].append({**d, "file": ra, "nd": nd})
                    da_tai[d["ma"]] = {"Mã video": d["ma"], "Chủ đề": ten_chu_de(ma), "Link": d["link"],
                                       "Tim": d["likes_so"], "Ngày tải": hom_nay, "File": str(ra)}
                    _ghi_csv(FILE_DA_TAI, ["Mã video", "Chủ đề", "Link", "Tim", "Ngày tải", "File"], list(da_tai.values()))
                    nk.tin("gom_chu_de", f"✅ {ten_chu_de(ma)} #{stt}: {d['likes_so']:,} tim · {d['kenh']} → {ra.name}")
    except Exception as e:  # noqa: BLE001  (vẫn ghi báo cáo để biết dừng ở đâu)
        nk.loi("gom_chu_de", f"Dừng giữa chừng: {e}")
        tk[f"LỖI làm dừng: {str(e)[:200]}"] += 1
    return ghi_bao_cao(ra_goc, ket_qua, ung_vien, nk, tk, mau)


def ghi_bao_cao(ra_goc: Path, ket_qua: dict, ung_vien: dict, nk, tk=None, mau=None) -> Path:
    ra_goc.mkdir(parents=True, exist_ok=True)
    dong = [f"BÁO CÁO GOM VIDEO THEO CHỦ ĐỀ — {datetime.now():%d/%m/%Y %H:%M}", f"Bản công cụ: {PHIEN_BAN}", ""]
    for ma, ds in ket_qua.items():
        cd = CHU_DE[ma]
        dong.append(f"■ {cd['ten']} (ngách sản phẩm {cd['ngach']}): {len(ds)} video sẵn sàng "
                    f"/ {len(ung_vien.get(ma, []))} video đạt lọc")
        for i, d in enumerate(ds, 1):
            dong.append(f"   {i:02d}. {d['likes_so']:>9,} tim · {d['ngay']} · {d['kenh'][:24]} · {d['file'].name}")
        if not ds:
            dong.append("   (chưa có — kiểm tra kênh của chủ đề này trong kenh.csv)")
        dong.append("")
    if tk is not None:
        dong += ["CHẨN ĐOÁN (cho biết công cụ dừng ở bước nào):"]
        dong += [f"   {k}: {v}" for k, v in tk.items()] or ["   (không có số liệu)"]
        if not tk.get("kênh đọc được"):
            dong += ["   → Không đọc được kênh nào: Rednote chưa đăng nhập, hoặc web không hiện danh sách đang follow.",
                     f"     Cách xử lý: dán link kênh vào {FILE_DAN_TAY} (mỗi dòng 1 link) rồi chạy lại."]
        if mau:
            dong += ["   MẪU BÀI LỖI (gửi phần này cho người hỗ trợ):"] + [f"     - {m}" for m in mau]
        dong += [""]
    dong += ["Thư mục: " + str(ra_goc), "Mỗi video có file .txt cùng tên: nguồn, lời đọc, CAPTION để đăng Page.",
             "Chưa đăng gì: duyệt video rồi mới đăng lên Page theo từng chủ đề."]
    f = ra_goc / "BAO_CAO.txt"
    f.write_text("\n".join(dong), encoding="utf-8")
    nk.tin("gom_chu_de", "\n" + "\n".join(dong))
    return f
