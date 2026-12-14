"""Bước 2a: nhận diện ngách từ tên sản phẩm và sinh từ khóa tìm video trên Rednote (tiếng Trung).

Từ điển dưới đây là bản khởi đầu. Muốn chính xác hơn cho từng sản phẩm, sửa trực tiếp cột
"Từ khóa Rednote" trên tab SAN_PHAM (cách nhau bằng dấu phẩy) — hệ thống sẽ ưu tiên cột đó.
"""
from __future__ import annotations

from .tienich import bo_dau

# Ngách: GD gia dụng & đồ bếp · MP mỹ phẩm & chăm sóc cá nhân · TN thời trang nữ · TE thời trang trẻ em
#        TT trang trí & dọn dẹp nhà cửa dịp Tết · TP thực phẩm & ăn vặt
# Mã cũ (bản trước) được quy đổi tự động
CU_SANG_MOI = {"DN": "TT", "DD": "MP", "EB": "TE"}


def chuan_ngach(ma: str) -> str:
    ma = str(ma or "").strip().upper()
    return CU_SANG_MOI.get(ma, ma)


# (cụm tiếng Việt không dấu, từ khóa tiếng Trung để tìm video Rednote, ngách)
TU_DIEN = [
    # ---- GD: gia dụng & đồ bếp
    ("bo coc", "玻璃杯", "GD"), ("coc thuy tinh", "玻璃杯", "GD"), ("binh thuy tinh", "玻璃水壶", "GD"),
    ("binh nuoc", "水壶", "GD"), ("bo ly", "玻璃杯", "GD"),
    ("bot rang muoi", "调味料", "TP"), ("gia vi", "调味料", "TP"), ("cot mia", "甘蔗汁", "TP"),
    ("nuoc cot", "饮品", "TP"), ("tra thao moc", "花草茶", "TP"),
    ("dau dua", "椰子油", "MP"),
    ("sap giu am", "宝宝护肤", "TE"), ("dau tram", "宝宝护理", "TE"), ("kem chong ham", "护臀膏", "TE"),
    ("noi chien khong dau", "空气炸锅", "GD"), ("noi chien", "空气炸锅", "GD"), ("noi lau", "电火锅", "GD"),
    ("noi com dien", "电饭煲", "GD"), ("noi com", "电饭煲", "GD"), ("noi ap suat", "高压锅", "GD"),
    ("noi chong dinh", "不粘锅", "GD"), ("chao chong dinh", "不粘锅", "GD"), ("chao", "炒锅", "GD"),
    ("bo noi", "锅具套装", "GD"), ("may xay", "料理机", "GD"), ("may xay sinh to", "破壁机", "GD"),
    ("may ep", "榨汁机", "GD"), ("am sieu toc", "电热水壶", "GD"), ("binh giu nhiet", "保温杯", "GD"),
    ("coc giu nhiet", "保温杯", "GD"), ("hop com", "便当盒", "GD"), ("hop dung thuc pham", "保鲜盒", "GD"),
    ("hop thuc pham", "保鲜盒", "GD"), ("mang boc", "保鲜膜", "GD"),
    ("ke gia vi", "调料收纳架", "GD"), ("ke de gia vi", "调料收纳架", "GD"), ("lo gia vi", "调料罐", "GD"),
    ("hu gia vi", "调料罐", "GD"), ("ro inox", "沥水篮", "GD"), ("ro nhua", "沥水篮", "GD"), ("thot", "砧板", "GD"),
    ("dao bep", "菜刀", "GD"), ("bo dao", "刀具套装", "GD"), ("bat dia", "碗盘", "GD"), ("bo bat", "碗具", "GD"),
    ("coc thuy tinh", "玻璃杯", "GD"), ("nuoc rua chen", "洗洁精", "GD"), ("nuoc rua bat", "洗洁精", "GD"),
    ("mieng rua", "洗碗海绵", "GD"), ("giay lau bep", "厨房纸巾", "GD"), ("khan lau bep", "厨房抹布", "GD"),
    ("nha bep", "厨房好物", "GD"), ("do dung bep", "厨房好物", "GD"), ("bep tu", "电磁炉", "GD"),
    ("lo vi song", "微波炉", "GD"), ("lo nuong", "烤箱", "GD"), ("may lam sua hat", "豆浆机", "GD"),
    ("may loc nuoc", "净水器", "GD"), ("voi loc nuoc", "净水龙头", "GD"), ("may loc khong khi", "空气净化器", "GD"),
    ("quat dien", "电风扇", "GD"), ("quat sac", "充电风扇", "GD"), ("ban ui", "挂烫机", "GD"), ("ban la", "熨斗", "GD"),
    ("can suc khoe", "体重秤", "GD"), ("can dien tu", "体重秤", "GD"),
    ("nuoc giat", "洗衣液", "GD"), ("nuoc xa vai", "柔顺剂", "GD"), ("nuoc giat xa", "洗衣液", "GD"),
    ("vien giat", "洗衣凝珠", "GD"), ("ke gia vi", "调料收纳架", "GD"),
    ("bat an dam", "辅食碗", "GD"), ("an dam", "辅食", "GD"), ("ghe an dam", "宝宝餐椅", "GD"),
    ("binh sua", "奶瓶", "GD"), ("may ham sua", "温奶器", "GD"),
    # ---- TP: thực phẩm & ăn vặt
    ("gia vi", "调料", "TP"), ("nuoc mam", "鱼露", "TP"), ("mam nem", "蘸料", "TP"), ("mam tom", "虾酱", "TP"),
    ("nuoc cham", "蘸料", "TP"), ("hat nem", "鸡精", "TP"), ("dau an", "食用油", "TP"), ("muoi tom", "蘸料", "TP"),
    ("muoi ot", "蘸料", "TP"), ("muoi hong", "玫瑰盐", "TP"), ("muoi tieu", "蘸料", "TP"), ("sa te", "辣椒酱", "TP"),
    ("tuong ot", "辣椒酱", "TP"), ("an vat", "零食", "TP"), ("snack", "零食", "TP"), ("banh trang", "米纸零食", "TP"),
    ("com chay", "锅巴", "TP"), ("kho ga", "鸡肉干", "TP"), ("kho bo", "牛肉干", "TP"), ("kho heo", "猪肉脯", "TP"),
    ("kho muc", "鱿鱼丝", "TP"), ("banh keo", "零食", "TP"), ("keo ", "糖果", "TP"), ("banh quy", "饼干", "TP"),
    ("banh tet", "年货", "TP"), ("mut tet", "年货", "TP"), ("hat dinh duong", "坚果", "TP"), ("hat dieu", "坚果", "TP"),
    ("hat macca", "夏威夷果", "TP"), ("hanh nhan", "巴旦木", "TP"), ("oc cho", "核桃", "TP"), ("ngu coc", "燕麦片", "TP"),
    ("yen mach", "燕麦", "TP"), ("tra ", "养生茶", "TP"), ("ca phe", "咖啡", "TP"), ("tao do", "红枣", "TP"),
    ("mat ong", "蜂蜜", "TP"), ("bun ", "米粉", "TP"), ("mi tom", "方便面", "TP"), ("lap xuong", "腊肠", "TP"),
    ("gio cha", "年货", "TP"), ("dac san", "特产", "TP"), ("thuc pham", "美食", "TP"), ("do an", "美食", "TP"),
    # ---- MP: mỹ phẩm, dưỡng da, chăm sóc cá nhân
    ("serum", "精华", "MP"), ("tinh chat", "精华", "MP"), ("kem duong", "面霜", "MP"), ("duong da", "护肤", "MP"),
    ("duong am", "保湿", "MP"), ("kem chong nang", "防晒霜", "MP"), ("chong nang", "防晒", "MP"),
    ("sua rua mat", "洗面奶", "MP"), ("toner", "爽肤水", "MP"), ("nuoc hoa hong", "爽肤水", "MP"),
    ("mat na", "面膜", "MP"), ("tay trang", "卸妆", "MP"), ("bong tay trang", "化妆棉", "MP"),
    ("tay te bao chet", "去角质", "MP"), ("tay da chet", "去角质", "MP"), ("tri mun", "祛痘", "MP"),
    ("mun dau den", "黑头", "MP"), ("duong moi", "润唇膏", "MP"), ("son duong", "润唇膏", "MP"),
    ("son moi", "口红", "MP"), ("son kem", "唇釉", "MP"), ("son tint", "唇釉", "MP"), ("lipstick", "口红", "MP"),
    ("phan nuoc", "气垫", "MP"), ("phan phu", "散粉", "MP"), ("phan ma", "腮红", "MP"), ("kem nen", "粉底液", "MP"),
    ("tao khoi", "修容盘", "MP"), ("bat sang", "高光", "MP"), ("mascara", "睫毛膏", "MP"), ("ke mat", "眼线", "MP"),
    ("chi ke may", "眉笔", "MP"), ("nuoc hoa", "香水", "MP"), ("duong the", "身体乳", "MP"), ("kem body", "身体乳", "MP"),
    ("sua tam", "沐浴露", "MP"), ("dau goi", "洗发水", "MP"), ("dau xa", "护发素", "MP"), ("u toc", "发膜", "MP"),
    ("duong toc", "护发", "MP"), ("may say toc", "吹风机", "MP"), ("may uon toc", "卷发棒", "MP"),
    ("may duoi toc", "直发夹", "MP"), ("kem danh rang", "牙膏", "MP"), ("ban chai danh rang", "牙刷", "MP"),
    ("ban chai dien", "电动牙刷", "MP"), ("nuoc suc mieng", "漱口水", "MP"), ("lan khu mui", "止汗露", "MP"),
    ("xit khu mui co the", "止汗喷雾", "MP"), ("dao cao", "剃须刀", "MP"), ("may cao rau", "剃须刀", "MP"),
    ("tay long", "脱毛", "MP"), ("bang ve sinh", "卫生巾", "MP"), ("dung dich ve sinh", "私处护理", "MP"),
    ("khan lau mat", "洗脸巾", "MP"), ("khan mat", "洗脸巾", "MP"), ("khan uot", "湿巾", "MP"),
    ("xit khoang", "喷雾", "MP"), ("xit duong", "保湿喷雾", "MP"), ("may rua mat", "洗脸仪", "MP"),
    ("may xong mat", "蒸脸器", "MP"), ("kem mat", "眼霜", "MP"), ("retinol", "视黄醇", "MP"),
    ("vitamin c", "维C精华", "MP"), ("lam trang", "美白", "MP"), ("cap am", "补水", "MP"),
    ("tam be", "宝宝洗澡", "MP"), ("ngam chan", "泡脚", "MP"), ("may massage", "按摩仪", "MP"), ("sung massage", "筋膜枪", "MP"), ("my pham", "好物分享", "MP"),
    ("skincare", "护肤", "MP"), ("cham soc da", "护肤", "MP"),
    # ---- TN: thời trang nữ
    ("ao khoac", "外套", "TN"), ("ao phao", "羽绒服", "TN"), ("ao len", "毛衣", "TN"), ("cardigan", "开衫", "TN"),
    ("ao thun", "T恤", "TN"), ("ao so mi", "衬衫", "TN"), ("ao kieu", "上衣", "TN"), ("ao ni", "卫衣", "TN"),
    ("sweater", "卫衣", "TN"), ("hoodie", "卫衣", "TN"), ("ao gile", "马甲", "TN"), ("ao giu nhiet", "保暖内衣", "TN"),
    ("ao croptop", "短上衣", "TN"), ("ao 2 day", "吊带", "TN"), ("blazer", "西装外套", "TN"),
    ("vay dam", "连衣裙", "TN"), ("dam nu", "连衣裙", "TN"), ("dam xoe", "连衣裙", "TN"), ("dam suong", "连衣裙", "TN"),
    ("dam body", "包臀裙", "TN"), ("dam maxi", "长裙", "TN"), ("dam gam", "新中式连衣裙", "TN"),
    ("dam du tiec", "礼服裙", "TN"), ("dam cong so", "通勤连衣裙", "TN"), ("chan vay", "半身裙", "TN"),
    ("vay nu", "半身裙", "TN"), ("quan jean", "牛仔裤", "TN"), ("quan bo", "牛仔裤", "TN"), ("quan tay", "西裤", "TN"),
    ("quan ong rong", "阔腿裤", "TN"), ("quan ong suong", "直筒裤", "TN"), ("quan legging", "打底裤", "TN"),
    ("set do", "套装", "TN"), ("set bo", "套装", "TN"), ("do bo", "家居服", "TN"), ("bo do", "套装", "TN"),
    ("ao dai", "新中式穿搭", "TN"), ("tui xach", "包包", "TN"), ("tui deo cheo", "斜挎包", "TN"), ("vi nu", "钱包", "TN"),
    ("kep toc", "发夹", "TN"), ("buoc toc", "发圈", "TN"), ("mu non", "帽子", "TN"), ("mu beret", "贝雷帽", "TN"),
    ("mu len", "毛线帽", "TN"), ("khan choang", "围巾", "TN"), ("giay nu", "女鞋", "TN"), ("bot nu", "靴子", "TN"),
    ("boot", "靴子", "TN"), ("sandal", "凉鞋", "TN"), ("dep nu", "拖鞋", "TN"), ("giay the thao", "运动鞋", "TN"),
    ("do lot", "内衣", "TN"), ("ao nguc", "文胸", "TN"), ("quan lot", "内裤", "TN"), ("tat nu", "袜子", "TN"),
    ("doi tat", "袜子", "TN"), ("vo co", "袜子", "TN"), ("thoi trang", "穿搭", "TN"), ("trang suc", "饰品", "TN"),
    ("bong tai", "耳环", "TN"), ("vong tay", "手链", "TN"), ("day chuyen", "项链", "TN"),
    # ---- TE: thời trang trẻ em (quần áo, giày dép, phụ kiện cho bé)
    ("quan ao tre em", "童装", "TE"), ("quan ao cho be", "童装", "TE"), ("do cho be", "童装", "TE"),
    ("set be gai", "女童套装", "TE"), ("set be trai", "男童套装", "TE"), ("be gai", "女童穿搭", "TE"),
    ("be trai", "男童穿搭", "TE"), ("vay be gai", "女童连衣裙", "TE"), ("dam be gai", "女童连衣裙", "TE"),
    ("ao dai cho be", "宝宝新年服", "TE"), ("ao dai be", "宝宝新年服", "TE"), ("bodysuit", "婴儿连体衣", "TE"),
    ("quan ao so sinh", "婴儿衣服", "TE"), ("do so sinh", "婴儿衣服", "TE"), ("giay tre em", "童鞋", "TE"),
    ("giay cho be", "童鞋", "TE"), ("dep cho be", "童鞋", "TE"), ("mu cho be", "儿童帽子", "TE"),
    ("tat tre em", "儿童袜子", "TE"), ("do bo cho be", "儿童家居服", "TE"), ("me va be", "亲子装", "TE"),
    ("me be", "亲子装", "TE"), ("ao khoac cho be", "儿童外套", "TE"), ("kids", "童装", "TE"),
    # ---- TT: trang trí & dọn dẹp nhà cửa dịp Tết
    ("den led", "LED灯串", "TT"), ("day den", "灯串", "TT"), ("den nhay", "灯串", "TT"), ("den long", "灯笼", "TT"),
    ("cau doi", "春联", "TT"), ("lixi", "红包", "TT"), ("li xi", "红包", "TT"), ("bao li xi", "红包", "TT"),
    ("hoa dao", "桃花", "TT"), ("hoa mai", "迎春花", "TT"), ("canh dao", "桃花枝", "TT"), ("hoa gia", "仿真花", "TT"),
    ("cay quat", "金桔", "TT"), ("tranh tet", "新年挂画", "TT"), ("phao gia", "鞭炮挂饰", "TT"),
    ("day treo", "挂饰", "TT"), ("decor tet", "新年布置", "TT"), ("trang tri tet", "新年装饰", "TT"),
    ("trang tri", "装饰", "TT"), ("khay mut", "果盘", "TT"), ("hop mut", "糖果盒", "TT"), ("lich tet", "新年日历", "TT"),
    ("lich treo", "挂历", "TT"), ("lich 202", "日历", "TT"), ("nhang than tai", "财神香", "TT"), (" nhang ", "香", "TT"),
    ("lau ban tho", "擦拭", "TT"), ("tui dung rac", "垃圾袋", "TT"), ("dung rac", "垃圾袋", "TT"),
    ("cay lau nha", "拖把", "TT"), ("choi lau", "拖把", "TT"), ("lau nha", "拖把", "TT"), ("lau kinh", "擦玻璃神器", "TT"),
    ("may hut bui", "吸尘器", "TT"), ("hut bui", "吸尘器", "TT"), ("robot hut", "扫地机器人", "TT"),
    ("nuoc lau san", "地板清洁剂", "TT"), ("chai xit", "清洁喷雾", "TT"), ("tay rua", "清洁剂", "TT"),
    ("tay dau mo", "去油污", "TT"), ("tay can", "除水垢", "TT"), ("tay kinh", "擦玻璃神器", "TT"),
    ("ve sinh may giat", "洗衣机清洁", "TT"), ("tay bon cau", "马桶清洁", "TT"), ("ban chai", "清洁刷", "TT"),
    ("khan lau", "抹布", "TT"), ("gang tay", "清洁手套", "TT"), ("giay lau", "懒人抹布", "TT"),
    ("ke de do", "收纳架", "TT"), ("hop dung", "收纳盒", "TT"), ("tu vai", "收纳柜", "TT"),
    ("moc dan tuong", "挂钩", "TT"), ("tui hut chan khong", "真空压缩袋", "TT"), ("sap thom", "香薰", "TT"),
    ("tinh dau", "香薰", "TT"), ("khu mui", "除味", "TT"), ("chong nam moc", "除霉", "TT"), ("may hut am", "除湿", "TT"),
    ("cay lan bui", "粘毛器", "TT"), ("thung rac", "垃圾桶", "TT"), ("tui rac", "垃圾袋", "TT"), ("cay phui", "晾衣架", "TT"),
    ("don nha", "大扫除", "TT"), ("don dep", "大扫除", "TT"), ("ve sinh nha", "大扫除", "TT"),
]

# từ khóa đuôi theo ngách: ưu tiên video test / review / trước-sau / phối đồ
DUOI = {
    "GD": ["测评", "厨房好物", "好用"],
    "MP": ["测评", "前后对比", "好物推荐"],
    "TN": ["穿搭", "显瘦", "搭配"],
    "TE": ["萌娃", "童装穿搭", "宝宝"],
    "TT": ["布置", "大扫除", "前后对比"],
    "TP": ["好吃", "测评", "零食推荐"],
}
CHUNG = {
    "GD": ["厨房好物", "家居好物"],
    "MP": ["护肤好物", "好物分享"],
    "TN": ["女装穿搭", "秋冬穿搭"],
    "TE": ["萌娃穿搭", "人类幼崽"],
    "TT": ["新年布置", "大扫除"],
    "TP": ["零食推荐", "美食"],
}

# cụm chung chung: chỉ dùng khi không có cụm nào cụ thể hơn
CHUNG_CHUNG = {"trang tri tet", "trang tri", "decor tet", "lam trang", "cap am", "hoa gia", "nha bep", "do dung bep",
               "duong da", "duong am", "my pham", "skincare", "cham soc da", "thoi trang", "set do", "bo do", "kids",
               "don nha", "don dep", "ve sinh nha", "gia vi", "thuc pham", "do an", "dac san", "an vat"}

# Có các cụm này thì không xếp vào ngách nào (tránh "sạc dự phòng có đèn led" thành Trang trí Tết)
KHONG_NGACH = ("sac du phong", "pin du phong", "nang luong mat troi", "loa bluetooth", "cu sac", "coc sac",
               "op lung", "tai nghe", "gay chup anh", "gay selfie", "gia do dien thoai")

# dấu hiệu hàng cho trẻ em: thời trang có dấu hiệu này chuyển sang TE
DAU_HIEU_TRE_EM = ("cho be ", "be gai", "be trai", "tre em", "so sinh", "baby ", "kids", "em be", " be 1", " be 2")

# Hàng tiêu dùng hết phải mua lại (tái mua) -> luôn ưu tiên
TAI_MUA = ("nuoc giat", "nuoc xa", "vien giat", "nuoc rua chen", "nuoc rua bat", "nuoc lau san", "tay rua",
           "tay can", "tay dau mo", "tay bon cau", "tay kinh", "khu mui", "tui rac", "mang boc", "giay lau",
           "khan giay", "khan uot", "khan lau mat", "khan mat", "bong tay trang", "gia vi", "nuoc mam", "mam nem",
           "mam tom", "nuoc cham", "muoi tom", "muoi ot", "muoi hong", "muoi tieu", "hat nem", "dau an",
           "sua tam", "dau goi", "dau xa", "u toc", "kem danh rang", "nuoc suc mieng", "serum", "kem duong",
           "kem chong nang", "toner", "nuoc hoa hong", "sua rua mat", "tay trang", "mat na", "son moi", "son kem",
           "son tint", "son duong", "lipstick", "phan nuoc", "phan phu", "tao khoi", "bat sang", "mascara", "kem nen",
           "xit khoang", "xit duong", "duong the", "kem body", "tay te bao chet", "tay da chet", "bang ve sinh",
           "dung dich ve sinh", "ta dan", "bim ", "doi tat", "tat nam", "tat nu", "vo co", "tinh dau", " nhang ",
           "nhang than tai", "dung rac", "lau ban tho",
           "sap thom", "lan khu mui", "dao cao", "an vat", "snack", "banh trang", "com chay", "kho ga", "kho bo",
           "hat dinh duong", "ngu coc", "tra ", "ca phe", "mat ong", "sa te", "tuong ot")


def la_tai_mua(ten: str) -> bool:
    s = bo_dau(ten).lower() + " "
    return any(k in s for k in TAI_MUA)


def nhan_ngach(ten: str) -> str | None:
    s = bo_dau(ten).lower()
    if any(k in s for k in KHONG_NGACH):
        return None
    s = f" {s} "
    diem: dict[str, int] = {}
    for vn, _, ng in TU_DIEN:
        if vn in s:
            diem[ng] = diem.get(ng, 0) + len(vn) * (1 if vn in CHUNG_CHUNG else 2)
    if not diem:
        return None
    ngach = max(diem, key=diem.get)
    tre_em = any(k in s for k in DAU_HIEU_TRE_EM)
    if ngach == "TN" and tre_em:
        return "TE"
    if ngach == "TN" and " nam " in s.replace("viet nam", "") and " nu " not in s:
        return None            # thời trang nam: không thuộc ngách nào
    return ngach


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
