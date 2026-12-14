# BÀN GIAO PHIÊN LÀM VIỆC — Hệ thống Affiliate (đọc file này trước khi làm gì)

Người dùng nói tiếng Việt, xưng "chị". Trả lời bằng tiếng Việt, ngắn gọn, nói thẳng việc nào đã chạy thật, việc nào chưa kiểm chứng.

## 1. Mục tiêu
Tự động hóa: tìm video chủ đề trên Rednote → tải → dựng (giữ nguyên nội dung, làm mờ nhỏ chữ Trung có sẵn, đè chữ Việt + giọng đọc + nhạc nền) → đăng Reels lên các Facebook Page. Song song: lọc sản phẩm Shopee Affiliate (giá ≥ 50k, hoa hồng ≥ 5%), xếp ngách, đẩy lên Google Sheet theo từng ngày để test live / test video / rải link.

- Chạy trên laptop Windows, trình duyệt **Cốc Cốc** (hồ sơ riêng của công cụ, `du_lieu/trinh_duyet`), điều khiển bằng Playwright.
- Mã nguồn: thư mục `he-thong-affiliate/` trong repo GitHub `sebasovichbeserra413-hue/so-san-pham`, nhánh `claude/hopeful-euler-txwgfd`. Chỉ đẩy lên nhánh này, không tạo PR nếu chưa được yêu cầu.
- Đóng gói gửi người dùng: `git archive --format=zip -o he-thong-affiliate.zip HEAD he-thong-affiliate`.
- Người dùng cập nhật bằng nút "⬇ Cập nhật bản mới" (tải nhánh trên từ GitHub, giữ `config.yaml`, `du_lieu/`, `nhap/`, `nhac_nen/`) hoặc giải nén zip đè. **Mọi sửa đổi phải commit + push lên nhánh thì nút cập nhật mới lấy được.** Số bản nằm ở `aff/phien_ban.py`, tăng mỗi lần phát hành.

## 2. Ràng buộc người dùng đã chốt (không được vi phạm)
1. **Không đăng nhập / không điều khiển Shopee web.** Shopee API không được duyệt. Người dùng tự tải file "Lấy link sản phẩm hàng loạt" (đã có sẵn cột "Link ưu đãi"). Không dùng tài khoản phụ để cào. Đã tư vấn không nên.
2. Caption không bao giờ chứa link Shopee. Sub_ID dạng `[LUỒNG]_[NGÁCH]_[SỐ_TRANG]`.
3. Không gửi App ID / Secret / mật khẩu qua chat. Nhập trong bảng điều khiển trên máy.
4. Chưa tự đăng lên Page khi chưa được duyệt: gom video chỉ xuất file để duyệt.
5. Không ghi tên/email người dùng vào commit, code, hay gọi dịch vụ ngoài.

## 3. Cấu trúc
| Phần | File |
|---|---|
| Giao diện bấm nút (tkinter) | `bang_dieu_khien.py` |
| Lệnh dòng lệnh | `run.py` (`gom-chu-de`, `nhap-san-pham`, `dang-bai`, `cap-nhat`, `doi-nick-fb`, `thu-nhanh`, …) |
| Lọc sản phẩm Shopee, tab theo ngày | `aff/shopee.py`, `aff/tu_khoa.py` (từ điển ngách + hàng mua lại) |
| Kho dữ liệu: CSV cục bộ / Google (file khóa) / **Apps Script** | `aff/kho.py`, `aff/apps_script.py` |
| Gom video theo chủ đề từ các kênh đang follow | `aff/gom_chu_de.py` |
| Rednote (đăng nhập, chi tiết bài, tải) | `aff/rednote.py` |
| Dựng video (ffmpeg, dò chữ, làm mờ) | `aff/dung_video.py`, `aff/giong_doc.py` |
| Đăng Reels Facebook | `aff/facebook.py` |
| Trình duyệt, khóa tiến trình, tiện ích | `aff/trinh_duyet.py`, `aff/tienich.py` |
| Kiểm thử | `tests/test_he_thong.py` (36 bài, chạy `python -m pytest -q tests`) |

Ngách: GD gia dụng & đồ bếp, MP mỹ phẩm & chăm sóc cá nhân, TN thời trang nữ, TE thời trang trẻ em (Page mẹ & bé "Hành trình làm mẹ"), TT trang trí & dọn dẹp Tết, TP thực phẩm & ăn vặt. Ưu tiên sản phẩm mua lại thường xuyên.
Chủ đề video: Tip thời trang, Tip make up, Dưỡng da, Làm đồ ăn, Làm đồ decor (`CHU_DE` trong `gom_chu_de.py`, mỗi chủ đề map sang 1 ngách sản phẩm).

## 4. Trạng thái (cập nhật 14/12/2026)
**Đã chạy thật trên máy người dùng:** bảng điều khiển, nút cập nhật, mở Cốc Cốc đã đăng nhập, vào Rednote (miền `rednote.com`), đọc danh sách **26 kênh đang theo dõi** (qua dữ liệu JSON khi cuộn hộp thoại), xếp 24/26 kênh vào chủ đề (`du_lieu/gom_chu_de/kenh.csv`), quét 24 kênh thấy ~450 bài.

**Đang vướng — ưu tiên số 1:** chưa ra video nào. Báo cáo 15:47 và 17:39 (bản cũ ≤ 15/12-f) cho thấy 186–189 bài mở chi tiết đều bị loại "không phải video / không lấy được link video". Đã sửa ở 15/12-g/h/i:
- 15/12-g: lấy link video từ nhiều nguồn (luồng h264/h265/av1, `originVideoKey`, thẻ `<video>`), bấm phát để bắt link mạng, ghi 3 bài mẫu lỗi.
- 15/12-h: đọc loại bài (video/ảnh) + số tim từ JSON `user_posted` của kênh, chỉ mở bài video (nghi nhiều bài là ảnh).
- 15/12-i: số bản hiện trong `BAO_CAO.txt`; nút cập nhật báo "bản cũ → bản mới".
**Chưa có báo cáo nào từ bản ≥ 15/12-g.** Người dùng có thể vẫn đang chạy bản cũ (có hai thư mục `he-thong-affiliate` lồng nhau trong `Downloads`). Việc đầu tiên: xem dòng "Bản công cụ:" trong `du_lieu/gom_chu_de/<ngày>/BAO_CAO.txt`, rồi đọc mục CHẨN ĐOÁN và "MẪU BÀI LỖI".

**Đã thử trên môi trường giả lập, chưa chạy thật:** ghi Google Sheet bằng Apps Script (người dùng chưa kết nối, đang nhập tay file xlsx), dựng video + dò chữ, đọc loại bài từ JSON, tải video.

**Chưa làm / chưa kiểm chứng:**
- Nối video theo chủ đề vào hàng đợi đăng Page (hiện chỉ xuất file `.mp4` + `.txt` caption).
- Đăng Reels Facebook bằng công cụ chưa từng chạy thật; người dùng vừa đổi nick Facebook (`run.py doi-nick-fb`).
- Đo view + gắn link bình luận, báo cáo Zalo, lịch Task Scheduler trên Windows.
- Lời bình/caption là mẫu theo chủ đề, chưa nhìn nội dung video. Dò chữ để làm mờ là heuristic, có thể sót.
- Rủi ro bản quyền khi dùng lại video người khác (đã nhắc người dùng).

## 5. Cách chạy / kiểm thử
```
python run.py gom-chu-de --moi-chu-de 10 --so-ngay 60 --tim-min 500   # hoặc nút "Gom video theo chủ đề…"
python run.py nhap-san-pham                                          # lọc file Shopee trong nhap/san_pham
python -m pytest -q tests
```
Nhật ký: `du_lieu/nhat_ky.log`. Ảnh lỗi: `du_lieu/anh_loi/`. Muốn thử trang Rednote giả lập: dùng `page.route(...)` của Playwright (không cần mạng).
Lưu ý khi chỉnh `gom_chu_de.py`: khóa tiến trình `KhoaTienTrinh` (`aff/tienich.py`) tự xóa khóa cũ; trước đây `__exit__` nuốt lỗi, đã sửa.

## 6. Việc tiếp theo (theo thứ tự)
1. Lấy báo cáo bản mới từ người dùng, sửa tới khi ra video (kiểm tra link video, tải bằng `rednote.tai`, dựng `dung_video.dung(..., giu_nguyen=True, che_chu=True)`).
2. Người dùng duyệt video → thử đăng 1 Reel lên Page "Hành trình làm mẹ" bằng nick Facebook mới.
3. Nối video theo chủ đề vào hàng đợi đăng + Google Sheet; kết nối Apps Script cho người dùng.
4. Hoàn thiện lời bình theo nội dung video; kiểm chứng đo view, Zalo, lịch tự chạy.
