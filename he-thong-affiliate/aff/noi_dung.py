"""Sinh tiêu đề trên video, lời bình đọc giọng, caption Facebook và bình luận gắn link.

Giọng văn: thuần Việt, gần gũi, ngắn gọn, vui vẻ. Muốn thêm mẫu: thêm câu vào các danh sách dưới,
giữ {ten} ở chỗ cần tên sản phẩm. Caption KHÔNG được chứa link (hệ thống tự kiểm tra).
"""
from __future__ import annotations

import random
import re

MAU = {
    "DN": {
        "loi_binh_chung": ['Dọn nhà đón Tết mà nhìn cái này là thấy đã mắt ghê. Sạch bong kin kít luôn!', 'Ai mê cảm giác nhà cửa gọn gàng sạch sẽ thì xem cái này nha, nhìn thôi cũng thấy nhẹ cả người.', 'Cuối năm rồi, dọn một góc nhà thôi mà thấy năm mới tới gần hơn hẳn. Bạn dọn tới đâu rồi?'],
        "tieu_de": ["Dọn nhà đón Tết kiểu người lười", "Tết này dọn nhà nhàn tênh", "Sạch bong mà không mỏi lưng"],
        "loi_binh": [
            "Tết tới nơi rồi mà nhà vẫn bề bộn hả? Thử {ten} này xem, làm vài đường là sạch bong, khỏi bị mẹ nhắc nha.",
            "Ai lười dọn nhà giống tui thì xem cái này nè. {ten}, dọn một lát là xong, Tết này rảnh tay đi chơi thôi.",
            "Nhìn trước với sau mà muốn xỉu luôn. {ten} xử lý gọn gàng, nhà sạch đón Tết, khách tới ai cũng khen.",
        ],
        "caption": [
            "Tết này nhà sạch bong mà lưng không mỏi 😆 Ai cũng lười dọn nhà giống mình thì điểm danh nha!",
            "Trước khi có món này: dọn cả ngày. Sau khi có: dọn 15 phút rồi nằm 😂 Nhà bạn dọn tới đâu rồi?",
            "Mẹ hỏi ai dọn mà sạch dữ vậy, mình chỉ cười thôi 🤭 Muốn biết bí kíp thì bình luận \"xin\" nha!",
        ],
        "hashtag": "#dondeptet #nhasachdontet #meovatnhacua #donnha",
    },
    "DD": {
        "loi_binh_chung": ['Da đẹp đón Tết đâu có khó, chăm đều mỗi ngày là thấy khác liền nha.', 'Cuối năm thức khuya nhiều, nhớ dành chút thời gian cho làn da nha mấy bà.', 'Nhìn làn da căng mọng này mà mê ghê. Tết này mình cũng phải chăm da kỹ hơn thôi.'],
        "tieu_de": ["Da đẹp đón Tết chưa nè?", "Tết này da căng mọng nha", "Chụp ảnh Tết không cần filter"],
        "loi_binh": [
            "Còn mấy tuần nữa là Tết, da mà xỉn màu thì chụp ảnh buồn lắm á. {ten} dùng đều đều, da mướt hẳn luôn.",
            "Đi chúc Tết ai cũng khen da đẹp, bí mật nằm ở {ten} này nè. Nhẹ nhàng, dễ dùng, lười cũng dùng được.",
            "Thức khuya cày việc cuối năm mà da vẫn ổn áp, nhờ có {ten}. Tết này tự tin chụp ảnh không cần chỉnh.",
        ],
        "caption": [
            "Tết này chụp ảnh không cần filter nữa nha 😌 Bạn đang dưỡng da kiểu gì, kể mình nghe với!",
            "Cuối năm thức khuya mà da vẫn ổn áp 🥰 Ai cần bí kíp thì bình luận \"xin\" nha!",
            "Da đẹp đón Tết, lì xì nhận gấp đôi 😂 Chấm một chấm nếu bạn cũng đang chăm da!",
        ],
        "hashtag": "#duongda #skincaretet #dadepdontet #lamdep",
    },
    "GD": {
        "loi_binh_chung": ['Tết sắp tới rồi, tranh thủ vận động chút xíu mỗi ngày là áo dài vẫn vừa in.', 'Không cần đi phòng tập, ở nhà mấy phút mỗi ngày là đủ rồi. Lười như tui còn làm được nè.', 'Bánh chưng mứt Tết đang chờ, mình tập trước một chút cho yên tâm nha.'],
        "tieu_de": ["Ăn Tết không lo tăng cân", "Giữ dáng tại nhà mỗi ngày", "Bánh chưng không làm gì được tui"],
        "loi_binh": [
            "Bánh chưng, mứt Tết đang chờ, mà dáng thì không chờ ai đâu nha. Mỗi ngày vài phút với {ten}, ăn Tết thả ga.",
            "Không có thời gian đi tập thì tập ở nhà luôn. {ten} gọn nhẹ, tranh thủ lúc xem phim cũng tập được.",
            "Tết này mặc áo dài vừa in, nhờ chăm chỉ với {ten} mỗi ngày. Lười như tui còn làm được là bạn làm được.",
        ],
        "caption": [
            "Ăn Tết thả ga mà áo dài vẫn vừa in 😎 Bạn đã chuẩn bị giữ dáng chưa?",
            "Tập ở nhà 10 phút mỗi ngày, lười cỡ nào cũng làm được 😂 Ai muốn thử thì bình luận \"xin\" nha!",
            "Bánh chưng ơi, năm nay chị không sợ em nữa đâu 🤣 Tag đứa bạn cần xem cái này!",
        ],
        "hashtag": "#giudang #antetkhongtangcan #taptainha #eogon",
    },
    "TT": {
        "loi_binh_chung": ['Nhìn góc nhà decor Tết này mà mê ghê, ai cũng muốn chụp hình liền.', 'Chưa treo gì thì chưa thấy Tết, treo lên cái là không khí Tết về liền.', 'Năm nay nhà mình cũng phải decor xinh như này mới được. Bạn thích góc nào nhất?'],
        "tieu_de": ["Góc nhà đón Tết xinh xỉu", "Decor Tết chưa tới 300 nghìn", "Nhà có không khí Tết liền"],
        "loi_binh": [
            "Nhà mình chưa có không khí Tết hả? Thêm {ten} vào là góc nào cũng lung linh, khách tới chụp ảnh mỏi tay.",
            "Không cần tốn nhiều tiền, chỉ cần {ten} là góc nhà đổi màu Tết liền. Nhìn là thấy muốn về quê ăn Tết.",
            "Mẹ bảo năm nay nhà mình đẹp nhất xóm, bí mật là {ten} này đây. Treo lên một cái là ra không khí Tết.",
        ],
        "caption": [
            "Góc nhà đón Tết xinh xỉu mà tốn có chút xíu 😍 Nhà bạn decor xong chưa?",
            "Năm nay nhà mình đẹp nhất xóm luôn 🧧 Ai muốn biết mua ở đâu thì bình luận \"xin\" nha!",
            "Chưa treo gì thì chưa thấy Tết, treo lên cái là Tết về liền 🌸 Thả tim nếu bạn mê kiểu này!",
        ],
        "hashtag": "#trangtritet #decortet #tet2027 #nhadeptet",
    },
    "EB": {
        "loi_binh_chung": ['Trời ơi em bé nhà ai mà cưng xỉu vậy nè! Xem xong tự nhiên thấy mệt mỏi bay đi đâu hết.', 'Mẹ bỉm nào cũng từng trải qua cảnh này đúng không? Nhìn bé ăn ngon lành mà mẹ vui cả ngày.', 'Bé con tập ăn dặm đáng yêu quá trời. Mẹ nào có bí kíp cho bé ăn ngoan thì chia sẻ với nhau nha.'],
        "tieu_de": ["Bé ăn ngoan mẹ nhàn tênh", "Cưng xỉu với em bé này", "Mẹ bỉm mê món này lắm nè"],
        "loi_binh": [
            "Bé nhà ai mà ăn ngoan dữ vậy nè! Bí kíp là {ten} đó các mẹ, mẹ nhàn mà bé cũng vui.",
            "Mẹ nào đang đau đầu vì con lười ăn thì xem cái này nha. Có {ten}, giờ ăn thành giờ chơi luôn.",
            "Nhìn em bé cưng xỉu chưa kìa. Sắm thêm {ten} là chăm con nhẹ hẳn, mẹ có thời gian nghỉ ngơi.",
        ],
        "caption": [
            "Bé ăn ngoan, mẹ rảnh tay đi pha trà sữa 😆 Mẹ nào cũng cần cái này không?",
            "Ai mà cưng vậy trời 🥰 Mẹ nào muốn biết bí kíp thì bình luận \"xin\" nha!",
            "Giờ ăn của con không còn là cuộc chiến nữa 😂 Tag ngay ông bố bà mẹ cần xem!",
        ],
        "hashtag": "#mevabe #andamchobe #embedethuong #mebim",
    },
}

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
        "Tiêu đề video": r.choice(m["tieu_de"]),
        "Lời bình": r.choice(m["loi_binh"]).format(ten=ten) if ten else r.choice(m["loi_binh_chung"]),
        "Caption": f"{r.choice(m['caption'])}\n\n{m['hashtag']}",
    }


def tao_binh_luan(link: str, khoa_ngau_nhien: str) -> str:
    return random.Random(khoa_ngau_nhien).choice(BINH_LUAN_LINK).format(link=link)


def caption_hop_le(caption: str) -> bool:
    """Caption tuyệt đối không có link / chữ shopee."""
    return not re.search(r"https?://|www\.|shopee|shp\.ee|s\.shopee", caption, flags=re.I)
