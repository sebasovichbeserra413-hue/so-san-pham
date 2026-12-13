"""Sinh tiêu đề trên video, lời bình đọc giọng, caption Facebook và bình luận gắn link.

Giọng văn: thuần Việt, gần gũi, ngắn gọn, vui vẻ. Muốn thêm mẫu: thêm câu vào các danh sách dưới,
giữ {ten} ở chỗ cần tên sản phẩm. Caption KHÔNG được chứa link (hệ thống tự kiểm tra).
"""
from __future__ import annotations

import random
import re

MAU = {
    "GD": {
        "loi_binh_chung": ["Căn bếp gọn gàng là nấu ăn cũng vui hẳn lên. Nhìn cái này mà muốn vào bếp liền.",
                           "Mấy món đồ bếp nhỏ xíu mà tiện dữ thần, chị em nội trợ xem là mê.",
                           "Cuối năm bếp núc bận rộn, có đồ xịn trong tay là nhàn được một nửa rồi."],
        "tieu_de": ["Đồ bếp xịn, nội trợ nhàn", "Bếp gọn, nấu nhanh, ăn ngon", "Chị em nội trợ phải có"],
        "loi_binh": [
            "Ai mê nấu ăn mà lười dọn giống tui thì xem cái này nè. Có {ten} rồi, nấu nhanh mà bếp vẫn gọn.",
            "Nhà nào cũng nên có một món như {ten}. Dùng hết lại mua, mua rồi là không bỏ được luôn.",
            "Mẹ chồng còn khen khéo, bí mật là {ten} này nè. Nấu nướng nhẹ tênh, có thời gian nằm lướt điện thoại.",
        ],
        "caption": [
            "Vào bếp mà nhàn như đi chơi 😆 Nhà bạn đã có món này chưa?",
            "Dùng một lần là ghiền, hết lại phải mua tiếp 🤭 Ai cần thì bình luận \"xin\" nha!",
            "Nội trợ thông thái là đây chứ đâu 😎 Tag ngay người hay vào bếp nhà bạn!",
        ],
        "hashtag": "#giadung #dobep #noitro #meovatnhabep",
    },
    "MP": {
        "loi_binh_chung": ["Da đẹp đón Tết đâu có khó, chăm đều mỗi ngày là thấy khác liền nha.",
                           "Cuối năm thức khuya nhiều, nhớ dành chút thời gian chăm mình nha mấy bà.",
                           "Nhìn làn da căng mọng này mà mê ghê. Tết này phải chăm mình kỹ hơn thôi."],
        "tieu_de": ["Đẹp đón Tết chưa nè?", "Tết này da căng mọng nha", "Chụp ảnh Tết không cần filter"],
        "loi_binh": [
            "Còn mấy tuần nữa là Tết, da mà xỉn màu thì chụp ảnh buồn lắm á. {ten} dùng đều đều, da mướt hẳn luôn.",
            "Đi chúc Tết ai cũng khen, bí mật nằm ở {ten} này nè. Nhẹ nhàng, dễ dùng, lười cũng dùng được.",
            "Dùng hết một lọ là phải mua lọ thứ hai liền. {ten} này ai thử rồi đều hiểu cảm giác đó.",
        ],
        "caption": [
            "Tết này chụp ảnh không cần filter nữa nha 😌 Bạn đang dùng gì, kể mình nghe với!",
            "Hết lọ là đi mua lại liền, ghiền thiệt sự 🥰 Ai cần bí kíp thì bình luận \"xin\" nha!",
            "Đẹp đón Tết, lì xì nhận gấp đôi 😂 Chấm một chấm nếu bạn cũng đang chăm mình!",
        ],
        "hashtag": "#mypham #duongda #chamsoccanhan #dadepdontet",
    },
    "TN": {
        "loi_binh_chung": ["Mặc đẹp đâu cần nhiều tiền, phối đúng một chút là lên hình xinh liền.",
                           "Tủ đồ cả đống mà sáng nào cũng không biết mặc gì, ai giống tui không?",
                           "Mùa này mặc vậy là vừa ấm vừa xinh, đi đâu cũng tự tin."],
        "tieu_de": ["Mặc gì đi chơi Tết đây?", "Phối đồ xinh mà dễ", "Lên đồ một phát xinh liền"],
        "loi_binh": [
            "Sáng nào cũng đứng trước tủ đồ không biết mặc gì hả? Thử {ten} này đi, phối gì cũng xinh.",
            "Mặc {ten} này đi chơi Tết, bạn bè hỏi mua ở đâu suốt luôn. Giá thì nhẹ nhàng mà lên hình sang.",
            "Dáng nào mặc cũng đẹp, che khuyết điểm cực đỉnh. {ten} là món nên có trong tủ đồ mùa này.",
        ],
        "caption": [
            "Tết này lên đồ xinh xỉu mà ví vẫn còn tiền 😍 Bạn thích màu nào?",
            "Mặc một lần là được hỏi link liền 🤭 Ai muốn thì bình luận \"xin\" nha!",
            "Tủ đồ thiếu đúng món này thôi 😆 Tag ngay đứa bạn hay rủ đi chơi!",
        ],
        "hashtag": "#thoitrangnu #phoido #ootd #mactetxinh",
    },
    "TE": {
        "loi_binh_chung": ["Trời ơi em bé nhà ai mà cưng xỉu vậy nè! Xem xong tự nhiên thấy mệt mỏi bay hết.",
                           "Làm mẹ mệt thiệt, nhưng nhìn con cười một cái là quên hết luôn. Mẹ nào cũng hiểu cảm giác này ha.",
                           "Em bé này đáng yêu quá trời, xem hoài không chán. Bé nhà bạn có lém lỉnh vậy không?",
                           "Mỗi ngày bên con là một ngày vui. Mẹ bỉm nào thấy giống nhà mình thì điểm danh nha."],
        "tieu_de_chung": ["Cưng xỉu với em bé này", "Hành trình làm mẹ", "Xem là hết mệt", "Bé nhà ai mà dễ thương vậy"],
        "caption_chung": [
            "Xem xong là hết mệt luôn á 🥰 Bé nhà bạn mấy tháng rồi, kể nghe với!",
            "Làm mẹ là vậy đó, mệt mà vui 😆 Mẹ nào thấy giống nhà mình thì thả tim nha!",
            "Ai mà cưng vậy trời 😍 Tag ngay ông bố bà mẹ cần xem cái này!",
        ],
        "tieu_de": ["Bé diện Tết cưng xỉu", "Đồ xinh cho bé yêu", "Cả xóm khen bé mặc đẹp"],
        "loi_binh": [
            "Bé nhà ai mà mặc xinh dữ vậy nè! {ten} vải mềm, bé mặc thoải mái chạy nhảy cả ngày.",
            "Tết này mẹ sắm {ten} cho con là cả xóm khen. Bé thích mà mẹ cũng vui.",
            "Nhìn em bé cưng xỉu chưa kìa. {ten} vừa xinh vừa dễ giặt, mẹ bỉm nào cũng mê.",
        ],
        "caption": [
            "Diện đồ này đi chúc Tết, lì xì nhận mỏi tay luôn 😆 Mẹ nào sắm cho con chưa?",
            "Ai mà cưng vậy trời 🥰 Mẹ nào muốn biết mua ở đâu thì bình luận \"xin\" nha!",
            "Con mặc xinh là mẹ vui cả ngày 😍 Tag ngay ông bố bà mẹ cần xem!",
        ],
        "hashtag": "#embedethuong #hanhtrinhlamme #mebim #thoitrangtreem",
    },
    "TP": {
        "loi_binh_chung": ["Nhìn thôi mà chảy nước miếng luôn rồi nè. Ai đang đói thì đừng xem nha!",
                           "Món này mà nhâm nhi buổi tối coi phim thì hết sảy. Ăn một lần là ghiền.",
                           "Tết tới nơi rồi, nhà mình sắm đồ ăn vặt chưa? Khách tới là có cái mời liền."],
        "tieu_de": ["Ăn một lần là ghiền", "Đồ ăn vặt mê say", "Đói bụng đừng xem nha"],
        "loi_binh": [
            "Nói thiệt, {ten} này ăn một lần là ghiền luôn. Hết bịch là phải đặt bịch mới liền.",
            "Tối coi phim mà có {ten} bên cạnh là hết sảy. Ngon, rẻ, cả nhà ai cũng mê.",
            "Tết này nhà mình sắm {ten} để mời khách, ai ăn cũng hỏi mua ở đâu.",
        ],
        "caption": [
            "Ai đang đói thì lướt qua liền nha 🤤 Bạn mê vị nào nhất?",
            "Ăn một lần là ghiền, hết là mua lại liền 😋 Ai muốn thử thì bình luận \"xin\" nha!",
            "Tag ngay đứa bạn hay rủ đi ăn vặt 😆",
        ],
        "hashtag": "#anvat #doanvat #monngon #dacsan",
    },
    "TT": {
        "loi_binh_chung": ["Dọn nhà đón Tết mà nhìn cái này là thấy đã mắt ghê. Sạch bong kin kít luôn!",
                           "Chưa treo gì thì chưa thấy Tết, treo lên cái là không khí Tết về liền.",
                           "Cuối năm rồi, dọn một góc nhà thôi mà thấy năm mới tới gần hơn hẳn. Bạn dọn tới đâu rồi?"],
        "tieu_de": ["Dọn nhà đón Tết kiểu người lười", "Góc nhà đón Tết xinh xỉu", "Nhà sạch, nhà xinh, Tết về"],
        "loi_binh": [
            "Tết tới nơi rồi mà nhà vẫn bề bộn hả? Thử {ten} này xem, làm vài đường là sạch bong, khỏi bị mẹ nhắc nha.",
            "Không cần tốn nhiều tiền, chỉ cần {ten} là góc nhà đổi màu Tết liền. Nhìn là thấy muốn về quê ăn Tết.",
            "Nhìn trước với sau mà muốn xỉu luôn. {ten} xử lý gọn gàng, nhà sạch đẹp đón Tết, khách tới ai cũng khen.",
        ],
        "caption": [
            "Tết này nhà sạch bong mà lưng không mỏi 😆 Ai cũng lười dọn nhà giống mình thì điểm danh nha!",
            "Năm nay nhà mình đẹp nhất xóm luôn 🧧 Ai muốn biết mua ở đâu thì bình luận \"xin\" nha!",
            "Mẹ hỏi ai dọn mà sạch dữ vậy, mình chỉ cười thôi 🤭 Nhà bạn dọn tới đâu rồi?",
        ],
        "hashtag": "#dondeptet #trangtritet #nhasachdontet #decortet",
    },
}
# mã ngách bản cũ
MAU["DN"], MAU["DD"], MAU["EB"] = MAU["TT"], MAU["MP"], MAU["TE"]

BINH_LUAN_LINK = [
    "Link cho cả nhà nè 👉 {link}\nGiá có thể thay đổi theo chương trình của shop nha.",
    "Nhiều bạn hỏi quá nên mình để link ở đây nha 👉 {link}",
    "Ai cần thì ghé đây xem nè 👉 {link}",
]


def tao_noi_dung(ten_ngan: str, ngach: str, khoa_ngau_nhien: str) -> dict:
    """ten_ngan rỗng = chế độ chỉ video: lời bình không nhắc tới sản phẩm."""
    r = random.Random(khoa_ngau_nhien)
    m = MAU[ngach]
    ten = str(ten_ngan or "").strip()
    return {
        "Tiêu đề video": r.choice(m["tieu_de"] if ten else m.get("tieu_de_chung", m["tieu_de"])),
        "Lời bình": r.choice(m["loi_binh"]).format(ten=ten) if ten else r.choice(m["loi_binh_chung"]),
        "Caption": f"{r.choice(m['caption'] if ten else m.get('caption_chung', m['caption']))}\n\n{m['hashtag']}",
    }


def tao_binh_luan(link: str, khoa_ngau_nhien: str) -> str:
    return random.Random(khoa_ngau_nhien).choice(BINH_LUAN_LINK).format(link=link)


def caption_hop_le(caption: str) -> bool:
    """Caption tuyệt đối không có link / chữ shopee."""
    return not re.search(r"https?://|www\.|shopee|shp\.ee|s\.shopee", caption, flags=re.I)
