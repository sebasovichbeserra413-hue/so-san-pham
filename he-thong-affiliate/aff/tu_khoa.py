"""Bước 2a: nhận diện ngách từ tên sản phẩm và sinh từ khóa tìm video trên Rednote (tiếng Trung).

Từ điển dưới đây là bản khởi đầu. Muốn chính xác hơn cho từng sản phẩm, sửa trực tiếp cột
"Từ khóa Rednote" trên tab SAN_PHAM (cách nhau bằng dấu phẩy) — hệ thống sẽ ưu tiên cột đó.
"""
from __future__ import annotations

from .tienich import bo_dau

# (cụm tiếng Việt không dấu, từ khóa tiếng Trung, ngách)
TU_DIEN = [
    # ---- DN: dọn nhà
    ("cay lau nha", "拖把", "DN"), ("choi lau", "拖把", "DN"), ("lau kinh", "擦玻璃神器", "DN"),
    ("may hut bui", "吸尘器", "DN"), ("hut bui", "吸尘器", "DN"), ("robot hut", "扫地机器人", "DN"),
    ("chai xit", "清洁喷雾", "DN"), ("tay rua", "清洁剂", "DN"), ("tay nha bep", "厨房去油污", "DN"),
    ("tay dau mo", "去油污", "DN"), ("ve sinh may giat", "洗衣机清洁", "DN"), ("tay bon cau", "马桶清洁", "DN"),
    ("ban chai", "清洁刷", "DN"), ("khan lau", "抹布", "DN"), ("gang tay", "清洁手套", "DN"),
    ("ke de do", "收纳架", "DN"), ("hop dung", "收纳盒", "DN"), ("tu vai", "收纳柜", "DN"),
    ("moc dan tuong", "挂钩", "DN"), ("tui hut chan khong", "真空压缩袋", "DN"), ("sap thom", "香薰", "DN"),
    ("khu mui", "除味", "DN"), ("chong nam moc", "除霉", "DN"), ("may hut am", "除湿", "DN"),
    ("cay lan bui", "粘毛器", "DN"), ("thung rac", "垃圾桶", "DN"), ("cay phui", "晾衣架", "DN"),
    ("nuoc xa vai", "留香珠", "DN"), ("nuoc giat", "洗衣液", "DN"), ("vien giat", "洗衣凝珠", "DN"),
    ("nuoc lau san", "地板清洁剂", "DN"), ("tui rac", "垃圾袋", "DN"),
    # ---- DD: dưỡng da
    ("serum", "精华", "DD"), ("tinh chat", "精华", "DD"), ("kem duong", "面霜", "DD"),
    ("kem chong nang", "防晒霜", "DD"), ("chong nang", "防晒", "DD"), ("sua rua mat", "洗面奶", "DD"),
    ("toner", "爽肤水", "DD"), ("nuoc hoa hong", "爽肤水", "DD"), ("mat na", "面膜", "DD"),
    ("tay trang", "卸妆", "DD"), ("tay te bao chet", "去角质", "DD"), ("tri mun", "祛痘", "DD"),
    ("mun dau den", "黑头", "DD"), ("duong moi", "润唇膏", "DD"), ("duong the", "身体乳", "DD"),
    ("may rua mat", "洗脸仪", "DD"), ("may xong mat", "蒸脸器", "DD"), ("con lan da", "滚轮按摩", "DD"),
    ("kem mat", "眼霜", "DD"), ("retinol", "视黄醇", "DD"), ("vitamin c", "维C精华", "DD"),
    ("lam trang", "美白", "DD"), ("cap am", "补水", "DD"),
    ("son duong", "润唇膏", "DD"), ("dau dua", "椰子油", "DD"), ("sua tam", "沐浴露", "DD"),
    ("kem body", "身体乳", "DD"), ("xit khoang", "喷雾", "DD"),
    # ---- GD: giữ dáng
    ("tham yoga", "瑜伽垫", "GD"), ("day khang luc", "弹力带", "GD"), ("day nhay", "跳绳", "GD"),
    ("ta tay", "哑铃", "GD"), ("con lan bung", "健腹轮", "GD"), ("may massage", "按摩仪", "GD"),
    ("sung massage", "筋膜枪", "GD"), ("dai nit bung", "收腹带", "GD"), ("dai giam mo", "燃脂带", "GD"),
    ("vong lac", "呼啦圈", "GD"), ("can dien tu", "体脂秤", "GD"), ("can suc khoe", "体脂秤", "GD"),
    ("binh nuoc", "大容量水杯", "GD"), ("bot protein", "蛋白粉", "GD"), ("ngu coc", "燕麦", "GD"),
    ("tra giam can", "减脂茶", "GD"), ("may chay bo", "跑步机", "GD"), ("xe dap tap", "动感单车", "GD"),
    ("bong tap", "瑜伽球", "GD"), ("dung cu tap", "健身器材", "GD"), ("eo thon", "瘦腰", "GD"),
    # ---- TT: trang trí Tết
    ("den led", "LED灯串", "TT"), ("day den", "灯串", "TT"), ("den nhay", "灯串", "TT"),
    ("den long", "灯笼", "TT"), ("cau doi", "春联", "TT"), ("lixi", "红包", "TT"), ("li xi", "红包", "TT"),
    ("bao li xi", "红包", "TT"), ("hoa dao", "桃花", "TT"), ("hoa mai", "迎春花", "TT"), ("canh dao", "桃花枝", "TT"),
    ("hoa gia", "仿真花", "TT"), ("cay quat", "金桔", "TT"), ("tranh tet", "新年挂画", "TT"),
    ("phao gia", "鞭炮挂饰", "TT"), ("day treo", "挂饰", "TT"), ("decor tet", "新年布置", "TT"),
    ("trang tri tet", "新年装饰", "TT"), ("lich tet", "新年日历", "TT"), ("lich treo", "挂历", "TT"),
    ("lich 202", "日历", "TT"), ("khay mut", "果盘", "TT"), ("hop mut", "糖果盒", "TT"),
    ("binh hoa", "花瓶", "TT"), ("sticker dan", "窗花", "TT"), ("decal", "墙贴", "TT"), ("chu phuc", "福字", "TT"),
    ("den ngu", "氛围灯", "TT"), ("ru bang", "窗帘", "TT"), ("tham trai san", "地毯", "TT"),
    # ---- EB: mẹ & bé (ăn dặm, đồ dùng, em bé dễ thương)
    ("an dam", "辅食", "EB"), ("bat an dam", "辅食碗", "EB"), ("chen an dam", "辅食碗", "EB"),
    ("may xay an dam", "辅食机", "EB"), ("noi nau chao", "辅食锅", "EB"), ("noi an dam", "辅食锅", "EB"),
    ("thia an dam", "宝宝勺子", "EB"), ("dia an", "宝宝餐盘", "EB"), ("khay an", "宝宝餐盘", "EB"),
    ("ghe an", "宝宝餐椅", "EB"), ("yem", "围兜", "EB"), ("binh sua", "奶瓶", "EB"),
    ("coc tap uong", "学饮杯", "EB"), ("may hut sua", "吸奶器", "EB"), ("may tiet trung", "奶瓶消毒器", "EB"),
    ("may ham sua", "温奶器", "EB"), ("khan sua", "口水巾", "EB"), ("ta dan", "纸尿裤", "EB"),
    ("bim quan", "拉拉裤", "EB"), ("do choi", "益智玩具", "EB"), ("tham choi", "爬行垫", "EB"),
    ("xe day", "婴儿推车", "EB"), ("dia ru", "安抚奶嘴", "EB"), ("ti gia", "安抚奶嘴", "EB"),
    ("quan ao so sinh", "婴儿衣服", "EB"), ("bodysuit", "婴儿连体衣", "EB"), ("noi cho be", "宝宝", "EB"),
    ("em be", "萌娃", "EB"), ("so sinh", "新生儿", "EB"), ("cho be", "宝宝", "EB"),
]

# từ khóa đuôi theo ngách: ưu tiên video test / review / trước-sau / biến hình
DUOI = {
    "DN": ["测评", "大扫除", "清洁前后对比"],
    "DD": ["测评", "前后对比", "好物推荐"],
    "GD": ["居家", "效果", "测评"],
    "TT": ["布置", "改造", "氛围感"],
    "EB": ["宝宝", "测评", "萌娃"],
}
CHUNG = {
    "DN": ["清洁神器", "大扫除好物"],
    "DD": ["护肤好物", "春节护肤"],
    "GD": ["居家瘦身", "瘦腰"],
    "TT": ["新年布置", "春节装饰"],
    "EB": ["宝宝辅食", "萌娃日常"],
}


# cụm chung chung: chỉ dùng khi không có cụm nào cụ thể hơn
CHUNG_CHUNG = {"trang tri tet", "decor tet", "lam trang", "cap am", "eo thon", "dung cu tap", "hoa gia",
               "em be", "so sinh", "cho be", "noi cho be"}


def nhan_ngach(ten: str) -> str | None:
    s = bo_dau(ten).lower()
    diem: dict[str, int] = {}
    for vn, _, ng in TU_DIEN:
        if vn in s:
            diem[ng] = diem.get(ng, 0) + len(vn)
    return max(diem, key=diem.get) if diem else None


def sinh_tu_khoa(ten: str, ngach: str, toi_da: int = 4) -> list[str]:
    s = bo_dau(ten).lower()
    goc = []
    for vn, cn, _ in sorted(TU_DIEN, key=lambda x: (x[0] in CHUNG_CHUNG, -len(x[0]))):
        if vn in s and cn not in goc:
            goc.append(cn)
    kq = []
    for cn in goc[:2]:
        kq.append(cn)
        for d in DUOI.get(ngach, []):
            kq.append(f"{cn} {d}")
    if not kq:
        kq = list(CHUNG.get(ngach, []))
    # bỏ trùng, giữ thứ tự
    da = set()
    return [k for k in kq if not (k in da or da.add(k))][:toi_da]


def tach_tu_khoa(chuoi: str) -> list[str]:
    return [k.strip() for k in str(chuoi or "").replace("，", ",").replace(";", ",").split(",") if k.strip()]


def khop_tu_khoa(van_ban: str, tu_khoa: list[str]) -> bool:
    """Tiêu đề/mô tả video có chứa từ khóa gốc (phần trước dấu cách) không."""
    van_ban = str(van_ban or "")
    return any(k.split()[0] in van_ban for k in tu_khoa if k.split())
