# Hệ thống tự động Shopee Affiliate → Rednote → Reels Facebook

Chạy trên laptop Windows. Dữ liệu và việc duyệt bài nằm trên Google Sheet, báo cáo gửi vào nhóm Zalo, mỗi ngày chốt 1 ca lúc 0h.

```
00:00  chay-dem  ─┬─ CHỐT CA hôm qua: đo view → nhập báo cáo Shopee → sàng lọc trang → báo cáo Zalo
                  └─ CHUẨN BỊ hôm nay: nhập SP → lên lịch + Sub_ID → tìm/tải video Rednote → dựng video
07:00 … 20:30  dang-bai  : đăng Reels đúng trang, nghỉ ngẫu nhiên giữa các lần đăng
09:00 … 22:00  theo-doi  : đo view, báo video lên xu hướng, bình luận link cho bài đã được duyệt
```

## 0. Cách nhanh nhất: dùng công cụ bấm nút

1. Giải nén thư mục `he-thong-affiliate` vào máy, ví dụ `D:\affiliate\`.
2. Bấm đúp **`CAI_DAT.bat`**. Nó tự cài Python, ffmpeg, các thư viện và trình duyệt dự phòng, rồi tạo lối tắt **"Bang dieu khien Affiliate"** ngoài Desktop.
   - Nếu máy chưa có Python: cài xong, cửa sổ báo đóng lại. Bạn bấm đúp `CAI_DAT.bat` thêm lần nữa để cài tiếp.
   - Cài xong ffmpeg lần đầu thì nên khởi động lại máy.
3. Mở **Bảng điều khiển** từ lối tắt ngoài Desktop, vào tab **Cài đặt lần đầu**:
   - điền link Google Sheet, Shopee Affiliate ID, tên nhóm Zalo, ngày bắt đầu;
   - bấm **Chọn file…** để chọn file khóa Google. Email cần chia sẻ Sheet được tự chép sẵn vào bộ nhớ tạm;
   - bấm lần lượt các nút **1 → 5**: Lưu cấu hình, Kiểm tra máy, Tạo các tab trên Sheet, Đăng nhập tài khoản, Bật lịch tự động.
4. Tab **Vận hành hằng ngày** có sẵn nút cho từng việc:
   - thêm file sản phẩm, chuẩn bị video, dựng thử;
   - đăng bài, đo view và gắn link, chốt ca;
   - xem trạng thái, mở khóa, thêm báo cáo Shopee;
   - mở các thư mục video, báo cáo, ảnh lỗi.

   Tick ô **Chạy thử** để chạy mà không đăng thật.

5. **Cập nhật bản mới:** bấm nút **⬇ Cập nhật bản mới** (góc trên tab Vận hành) hoặc bấm đúp `CAP_NHAT.bat`, rồi đóng và mở lại bảng điều khiển.
   Công cụ tải bản mới nhất từ GitHub và **giữ nguyên** `config.yaml`, `du_lieu/` (gồm cả phiên đăng nhập), `nhap/`, `nhac_nen/`.
   Thanh tiêu đề bảng điều khiển ghi số bản, để biết máy đang chạy bản nào.

**Trình duyệt:** công cụ tự tìm Cốc Cốc ở `C:\Program Files\CocCoc`, `C:\Program Files (x86)\CocCoc` và `%LOCALAPPDATA%\CocCoc` (kiểu cài riêng cho người dùng). Nếu không thấy mới dùng Chrome.

Các mục bên dưới mô tả cùng các bước đó nhưng làm bằng dòng lệnh, dành cho khi cần làm tay.

### 0a. Kết nối Google Sheet KHÔNG cần file khóa (khuyên dùng, khoảng 3 phút)

1. Tab **Cài đặt lần đầu** → dán link Google Sheet vào ô đầu tiên → bấm **Lấy mã Apps Script…**. Công cụ chép sẵn đoạn mã vào bộ nhớ tạm và mở Google Sheet.
2. Trong Google Sheet: menu **Tiện ích mở rộng → Apps Script**. Xóa hết chữ có sẵn, **Ctrl+V** để dán, bấm **Lưu** (💾).
3. Bấm **Triển khai → Tùy chọn triển khai mới** → bánh răng ⚙ → **Ứng dụng web**.
   - *Thực thi với tư cách*: **Tôi**.
   - *Người có quyền truy cập*: **Bất kỳ ai**.
   - Bấm **Triển khai**.
4. Bấm **Cấp quyền truy cập** → chọn Gmail của bạn. Nếu hiện *"Google chưa xác minh ứng dụng này"*: **Nâng cao → Đi tới … (không an toàn) → Cho phép**. Đây là mã của chính bạn, chỉ ghi vào Sheet này.
5. Bấm **Sao chép** ở dòng *URL ứng dụng web* (link kết thúc bằng `/exec`), dán vào ô **Link Apps Script** → **1. Lưu cấu hình** → **2. Kiểm tra máy**. Thấy *"kết nối được Google Sheet … (qua Apps Script)"* là xong. Sau đó bấm **3. Tạo các tab trên Sheet**.

Giữ kín link `/exec`: ai có link này kèm mã bí mật mới ghi được vào Sheet. Mã bí mật nằm trong `config.yaml` (`ma_bi_mat`), đoạn mã vừa dán đã có sẵn mã đó.
Sửa đoạn mã sau này: phải **Triển khai → Quản lý các bản triển khai → ✏ → Phiên bản: Mới → Triển khai** thì mới có hiệu lực (link giữ nguyên).

### 0a-2. Cách cũ: tạo file khóa Google (khoảng 10 phút)

Chỉ cần khi không dùng Apps Script. Ô *Link Apps Script* phải để trống.

File khóa giúp công cụ được phép ghi vào Google Sheet của bạn. Nút **Thử nhanh Rednote** và **Gom video theo chủ đề** không cần file này.

1. Mở **console.cloud.google.com**, đăng nhập đúng Gmail đang sở hữu Google Sheet. Lần đầu sẽ phải đồng ý điều khoản.
2. Bấm ô chọn dự án ở thanh trên cùng → **New Project** → đặt tên, ví dụ `affiliate` → **Create**. Đợi vài giây rồi chọn đúng dự án vừa tạo.
3. Ô tìm kiếm trên cùng: gõ **Google Sheets API** → mở → **Enable**. Làm tương tự với **Google Drive API**.
4. Menu ☰ → **IAM & Admin → Service Accounts** → **+ Create service account** → đặt tên, ví dụ `affiliate-bot` → **Create and continue** → bỏ qua phần quyền → **Done**.
5. Bấm vào service account vừa tạo → tab **Keys** → **Add key → Create new key** → chọn **JSON** → **Create**. Máy tự tải về 1 file `.json`. Giữ kín file này, không gửi qua chat.
6. Mở **Bảng điều khiển** → tab **Cài đặt lần đầu** → dòng **File khóa Google** → **Chọn file…** → chọn file `.json` vừa tải. Công cụ tự chép file vào `du_lieu\google_key.json` và chép sẵn email dạng `affiliate-bot@...iam.gserviceaccount.com` vào bộ nhớ tạm.
7. Mở Google Sheet → **Chia sẻ (Share)** → dán (Ctrl+V) email đó → quyền **Người chỉnh sửa (Editor)** → **Gửi**. Bỏ tick "Thông báo" cũng được.
8. Dán link Google Sheet vào ô **Link Google Sheet** → bấm **1. Lưu cấu hình** → **2. Kiểm tra máy**. Nhật ký hiện dòng **"kết nối được Google Sheet"** là xong. Sau đó bấm **3. Tạo các tab**.

Lỗi thường gặp:
- *Chưa có file khóa Google*: chưa làm bước 6.
- *PERMISSION_DENIED / 403*: chưa chia sẻ Sheet cho email ở bước 7, hoặc chưa bật 2 API ở bước 3.
- *Không tạo được key* (báo bị chính sách tổ chức chặn): Gmail công ty/trường học thường bị khóa. Dùng Gmail cá nhân.

### 0c. Đổi sang nick Facebook khác

Tab **Cài đặt lần đầu** → **4. Đăng nhập tài khoản** → **👤 Đổi sang nick Facebook khác…** (hoặc `python run.py doi-nick-fb`):
1. Đóng mọi cửa sổ Cốc Cốc của công cụ đang mở.
2. Công cụ đăng xuất nick Facebook cũ khỏi trình duyệt của công cụ. Rednote và Zalo vẫn giữ đăng nhập.
3. Cửa sổ Facebook mở ra: đăng nhập nick mới, xong thì **đóng cửa sổ** để lưu.
4. Nick mới phải là quản trị viên (hoặc có quyền đăng bài) của các Trang trong tab TRANG. Trang khác thì sửa *Page ID* trong tab TRANG.

### 0b. Gom video theo chủ đề từ các kênh Rednote đang follow

Nút **📚 Gom video theo chủ đề…** (tab Vận hành → Chuẩn bị), hoặc lệnh `python run.py gom-chu-de`:
1. Đọc danh sách kênh bạn đang follow trên Rednote (hồ sơ của bạn → 关注). Nếu web Rednote không hiện danh sách này, dán link các kênh vào `nhap\kenh_rednote.txt`, mỗi dòng 1 link, có thể ghi thêm chủ đề: `link | Tip make up`.
2. Xếp mỗi kênh vào 1 trong 5 chủ đề: **Tip thời trang, Tip make up, Dưỡng da, Làm đồ ăn, Làm đồ decor**, dựa trên tên kênh, phần giới thiệu và tiêu đề bài đăng. Kết quả nằm ở `du_lieu\gom_chu_de\kenh.csv`.
   - Xếp sai: sửa cột *Chủ đề* (ghi đúng tên chủ đề như trên) và ghi `tay` vào cột *Cách xếp*. Lần sau máy giữ nguyên.
3. Mỗi chủ đề: chỉ lấy **video** đăng trong 60 ngày gần đây, đủ số tim tối thiểu, dài không quá 3 phút. Xếp theo **số tim giảm dần**, tải về top 10 (đổi được trong hộp thoại).
4. Dựng **giữ nguyên nội dung**: không cắt, không đảo cảnh. Công cụ **tự dò chỗ có chữ Trung** (tiêu đề, phụ đề) và chỉ làm mờ trắng **một ô nhỏ vừa khít chữ**, rồi đè chữ tiếng Việt cỡ gọn lên đúng ô đó, kèm giọng đọc tiếng Việt và nhạc nền. Video không có chữ thì không làm mờ gì. Muốn dùng vùng cố định thay vì tự dò: đặt `video.che_chu.tu_dong: false` trong `config.yaml`.
   - Đầu mỗi lần chạy, công cụ kiểm tra Rednote đã đăng nhập chưa. Nếu bị đăng xuất, nhật ký báo và **chờ 5 phút** để bạn quét QR ngay trong cửa sổ Cốc Cốc của công cụ, sau đó tự chạy tiếp.
5. Kết quả ở `du_lieu\gom_chu_de\<ngày>\<Chủ đề>\`:
   - `01_xxxx.mp4`, `02_xxxx.mp4`…: video đã dựng, số nhỏ = nhiều tim hơn;
   - file `.txt` cùng tên: link nguồn, số tim, ngày đăng gốc, lời đọc và **caption để đăng Page**;
   - `BAO_CAO.txt` ở thư mục ngày: tổng kết từng chủ đề.

Video đã tải ở lần trước được bỏ qua (`du_lieu\gom_chu_de\da_tai.csv`), nên chạy lại mỗi ngày sẽ chỉ lấy video mới. Chức năng này **chưa đăng** gì lên Page: xem video trước rồi mới đăng.

## 1. Cài đặt bằng dòng lệnh (làm 1 lần)

1. **Python 3.11 trở lên**: tải ở python.org. Khi cài, nhớ tick ô *Add python.exe to PATH*.
2. **ffmpeg**: mở PowerShell rồi chạy `winget install Gyan.FFmpeg`. Cài xong thì tắt PowerShell, mở lại.
3. **Tải thư mục `he-thong-affiliate`** về máy, ví dụ `D:\affiliate\`. Mở PowerShell trong thư mục đó rồi chạy:
   ```
   pip install -r requirements.txt
   playwright install chromium
   ```
   (Lệnh `playwright install chromium` chỉ để dự phòng. Hệ thống dùng Cốc Cốc là chính.)
4. **Google Sheet**:
   - Tạo 1 Google Sheet trống. Copy đoạn mã nằm giữa `/d/` và `/edit` trong link của sheet.
   - Vào console.cloud.google.com, tạo Project, rồi bật **Google Sheets API** và **Google Drive API**.
   - Vào *IAM & Admin → Service Accounts*, tạo service account, mở tab *Keys → Add key → JSON*. Lưu file tải về thành `du_lieu\google_key.json`.
   - Bấm Share Google Sheet cho email của service account (dạng `...@...iam.gserviceaccount.com`), chọn quyền **Editor**.
5. **Cấu hình**: copy `config.example.yaml` thành `config.yaml`, rồi sửa các dòng có chữ `SỬA`:
   - ID Google Sheet;
   - `affiliate_id` của Shopee;
   - tên nhóm Zalo;
   - ngày bắt đầu chạy thật.
6. **Tạo các tab trên Sheet**: `python run.py khoi-tao`. Sau đó điền tay 2 tab:
   - **TRANG**: điền đủ 5 trang. Mỗi trang cần *Tên trang*, *Page ID* và *Ngách*: GD (gia dụng & đồ bếp), MP (mỹ phẩm & chăm sóc cá nhân), TN (thời trang nữ), TE (thời trang trẻ em, Page mẹ & bé), TT (trang trí & dọn dẹp Tết) hoặc TP (thực phẩm & ăn vặt). Mã cũ DN/DD/EB vẫn dùng được, tự quy đổi thành TT/MP/TE. *Luồng* để `REUP`.
     - Page ID lấy ở: Trang → Giới thiệu → *Minh bạch về Trang*, hoặc số `asset_id=` trên link Meta Business Suite.
     - Cột `Sub_ID` hệ thống tự điền, ví dụ `REUP_GD_01`.
   - **NGUON_THEO_DOI**: dán link trang cá nhân Rednote của các tài khoản bạn đã follow, ghi *Ngách*, tick ô *Bật*.
7. **Đăng nhập 1 lần**: chạy `python run.py dang-nhap`. Lệnh này mở Cốc Cốc như bình thường, dùng hồ sơ riêng của công cụ, với 2 tab Facebook và Rednote.
   - Muốn nhận báo cáo qua Zalo thì chạy thêm `python run.py dang-nhap --trang zalo`.
   - Không mở Shopee: công cụ không cần đăng nhập Shopee.
   - Đăng nhập xong thì **đóng cửa sổ trình duyệt đó** để lưu. Hồ sơ riêng này không đụng vào Cốc Cốc bạn dùng hằng ngày.
8. **Giọng đọc**: vào *Settings → Time & Language → Speech → Add voices* và thêm **Tiếng Việt**. Nếu Windows không cho chương trình dùng giọng này, hệ thống tự chuyển sang giọng Microsoft online (cần mạng).
9. **Nhạc nền**: thả vài file `.mp3` miễn phí vào thư mục `nhac_nen\`. Nguồn gợi ý: YouTube Audio Library, Facebook Sound Collection.
10. **Hẹn giờ tự chạy**: `python run.py cai-lich`. Lệnh này tạo 3 lịch trong Task Scheduler: AFF_ChayDem, AFF_DangBai và AFF_TheoDoi.
    - Laptop phải **cắm sạc và để chế độ Sleep = Never**: *Settings → System → Power*.
    - Máy cần đăng nhập Windows và không tắt máy.

## 1b. Chế độ chỉ video (khi chưa có sản phẩm)

Ngách nào chưa có sản phẩm thì hệ thống **vẫn tìm video, dựng và đăng Page bình thường**:
- Tìm video Rednote theo từ khóa chủ đề của ngách, cấu hình ở `rednote.tu_khoa_ngach`. Ví dụ Thời trang trẻ em: 萌娃穿搭 (bé mặc đẹp), 童装 (đồ trẻ em), 人类幼崽 (em bé dễ thương). Video từ các tài khoản trong tab NGUON_THEO_DOI cùng ngách cũng được dùng.
- Lời bình không nhắc tới sản phẩm. Caption vẫn có hashtag ngách.
- Bài đăng chưa có link. Khi một video lên xu hướng, bạn có thể dán link vào cột *Link Sub_ID* rồi tick *Duyệt gắn link*.
- Khi có sản phẩm (từ API hoặc file), các suất đăng mới sẽ tự gắn sản phẩm và link.

## 2. Việc hằng ngày của người vận hành

| Khi nào | Việc cần làm |
|---|---|
| Khi có danh sách mới (≈ 3 ngày/lần) | Thả file Excel sản phẩm vào `nhap\san_pham\`. Tối đó hệ thống tự nhập. |
| Hằng ngày / hằng tuần | Thả file báo cáo click và đơn hàng xuất từ Shopee vào `nhap\bao_cao_shopee\`. Báo cáo sẽ có số liệu theo Sub_ID. |
| Sáng, trong **10 ngày đầu** | Tab **HANG_DOI**: xem file trong cột *File dựng* và đọc *Caption*, rồi tick **Duyệt đăng**. Bài không ưng thì đổi *Trạng thái* thành `BỎ`. |
| Khi Zalo báo "lên xu hướng" | Tick **Duyệt gắn link** ở bài đó. Lần theo dõi tiếp theo, hệ thống bình luận link Sub_ID dưới tên Trang. |
| 0h mỗi ngày | Đọc báo cáo ca trong nhóm Zalo. Bản lưu nằm ở tab BAO_CAO và thư mục `du_lieu\bao_cao\`. |

**File sản phẩm Excel** cần tối thiểu 3 cột: *Tên sản phẩm*, *Giá*, *Link sản phẩm*.

- Nên có thêm các cột: *Tỷ lệ hoa hồng*, *Hoa hồng Xtra*, *Đã bán*, *Còn hàng*.
- Có thể thêm cột *Ngách* và *Từ khóa Rednote* để tự quyết thay cho máy.
- Tên cột kiểu tiếng Anh của Shopee cũng đọc được.

**Bộ lọc tự động:**

- Giá 100k–300k, tổng hoa hồng ≥ 7%, còn hàng.
- Mỗi ngách giữ 10 sản phẩm điểm cao nhất. Điểm tính theo tiền hoa hồng/đơn, có cộng thêm cho độ bán chạy và mức Xtra.
- Sản phẩm được xoay vòng để mỗi trang không lặp lại cùng một món.

## 3. Quy tắc an toàn đã cài sẵn

- **Caption không bao giờ có link.** Trước khi đăng, hệ thống kiểm tra lại caption và link Sub_ID; sai là không đăng.
- **Mỗi video nguồn chỉ dùng cho 1 bài trên 1 trang.** Không đăng cùng một video lên nhiều trang.
- **Lỗi liên tiếp:** bước nào lỗi 3 lần liên tiếp thì tự khóa bước đó và báo trong Zalo. Sửa xong thì mở khóa bằng `python run.py mo-khoa <tên bước>`, ví dụ `mo-khoa dang_bai`.
- **Sàng lọc trang:** tính trên 10 video gần nhất trong 7 ngày, chỉ xếp loại khi trang có ít nhất 5 video.
  - Trung bình > 1.000 view/video: trang thành `ƯU TIÊN`, được thêm 1 suất đăng/ngày (tối đa 5).
  - Trung bình < 100 view/video: trang bị gắn `CẦN LOẠI BỎ` và **ngừng tự đăng**. Nếu muốn chạy tiếp, đổi lại `HOẠT ĐỘNG` trên Sheet.
- **Trang `TẠM DỪNG`:** hệ thống bỏ qua hoàn toàn.
- **Chống chạy chồng:** chỉ 1 tác vụ được dùng trình duyệt tại một thời điểm.

## 3b. Shopee Affiliate: chỉ dùng 1 phiên trên PC (giảm rủi ro tài khoản)

Công cụ **không bao giờ đăng nhập hay tự thao tác trên web Shopee**. Có 2 cách lấy sản phẩm và link Sub_ID:

**Cách A, tự động hoàn toàn: Shopee Affiliate Open API (khuyên dùng khi được duyệt).**
- Điền **App ID** và **Secret** vào tab Cài đặt của bảng điều khiển.
- Từ đó, mỗi đêm hệ thống tự làm:
  - tìm sản phẩm theo từ khóa của từng tệp (sửa trong `shopee.tu_khoa_tim` của `config.yaml`);
  - lọc giá và hoa hồng;
  - tạo link rút gọn có Sub_ID cho từng Trang, kể cả các Trang AI;
  - đưa link vào bình luận khi được duyệt.
- Không mở trang web, không đăng nhập, không ảnh hưởng phiên trên PC hay điện thoại.
- Nút **🤖 Tìm SP + tạo link qua API** dùng để chạy ngay, không chờ tới đêm.

**Cách B, bán tự động trong lúc chờ API: dùng phiên Shopee trên PC, vài ngày 1 lần, khoảng 10 phút:**

1. **Tìm sản phẩm** trên Shopee Affiliate như bạn vẫn làm. Tick các sản phẩm, bấm **Lấy link hàng loạt** để tải file CSV về, rồi bấm **🛒 Thêm file sản phẩm…** trên bảng điều khiển.
   - **Không cần mở file, không cần copy.** Công cụ đọc thẳng file CSV đó (cột Giá dạng `89,0k`, Tỉ lệ hoa hồng, Doanh thu, Link sản phẩm).
   - Công cụ tự lọc: **giá từ 50k, hoa hồng từ 5%** (đổi ở tab Cài đặt lần đầu → ô *Lọc sản phẩm*). Chỉ sản phẩm ĐẠT mới được đưa lên Google Sheet.
   - **Mỗi ngày 1 tab `SP_<ngày-tháng-năm>`**, luôn nằm đầu tiên trên Sheet. Nhập nhiều file trong ngày thì gộp vào cùng tab, không trùng.
   - Bố cục tab ngày, xếp theo ngách → hàng tái mua trước → hoa hồng/đơn × độ bán chạy:
     `STT | Ngách | Tên ngắn | Tái mua | Giá | HH % | HH/đơn | Link ưu đãi | ☐ Test live | ☐ Test video | ☐ Đã rải link | Ghi chú | ...chi tiết`
     Cột **Link ưu đãi** để copy đi rải. Ba ô tick để đánh dấu đã dùng; nhập thêm file thì các ô tick và ghi chú vẫn được giữ.
     Có sẵn bộ lọc ở dòng tiêu đề (lọc theo ngách, lọc các SP chưa tick…).
   - **6 ngách, theo thứ tự trên tab:** Gia dụng & đồ bếp → Mỹ phẩm & chăm sóc cá nhân → Thời trang nữ → Thời trang trẻ em → Trang trí & dọn dẹp Tết → Thực phẩm & ăn vặt → Khác. Mỗi ngách một màu nền.
   - **Ưu tiên hàng tái mua** (dùng hết phải mua lại: nước giặt, gia vị, sữa tắm, mỹ phẩm…): cột *Tái mua* ghi ♻, luôn đứng đầu mỗi ngách, và được cộng điểm khi chọn sản phẩm cho Page.
   - Sản phẩm đạt lọc nhưng không thuộc ngách nào ghi Ngách = *Khác*, cột *Dùng cho Page* bỏ trống: vẫn dùng để live/rải link, nhưng Page không tự đăng.
   - Kết quả lọc được lưu ở `du_lieu\loc_san_pham\LOC_<ngày giờ>.xlsx`, gồm 2 trang **ĐẠT** và **BỊ LOẠI** (có cột lý do). File này tự mở sau khi nhập xong.
   - Nếu mở file CSV gốc bằng Excel mà mọi thứ dồn vào cột A: chọn cột A, vào **Data → Text to Columns → Delimited → Comma → Finish**.
2. Bấm **🔗 Xuất file tạo link**. Công cụ tạo file `TAO_LINK_<ngày>.csv`, liệt kê mỗi sản phẩm × mỗi Sub_ID cần dùng (đủ cho mọi Trang REUP và AI cùng ngách).
3. Trên PC, vào Shopee Affiliate, mở mục **tạo link tùy chỉnh hàng loạt**, tải file đó lên rồi tải file kết quả về.
4. Bấm **📥 Nhập file link từ Shopee…** và chọn file kết quả. Link rút gọn chính chủ `s.shopee.vn/...` được lưu vào tab **LINK_SUBID** và tự thay vào các bài chưa gắn link.

Nếu tài khoản không có chức năng tạo hàng loạt: tạo link từng cái trên Shopee như bình thường, rồi dán vào cột *Link rút gọn* của tab LINK_SUBID (cột *Khóa* ghi theo dạng `Mã SP|Sub_ID`).

Khi chưa có link rút gọn, hệ thống tạm dùng link dài `s.shopee.vn/an_redir?...&sub_id=...`.

**Thói quen giúp giảm rủi ro cho tài khoản Shopee duy nhất:**
- Giữ cố định 1 máy cho Shopee Affiliate (PC) và vài điện thoại quen dùng để đăng video và Live. Không đăng nhập thêm ở máy hoặc trình duyệt lạ.
- Không đăng xuất rồi đăng nhập lại nhiều lần trong ngày. Bật xác minh 2 bước.
- Không mở nhiều tab Shopee Affiliate cùng tạo link một lúc. Tạo hàng loạt 1 lần thay cho bấm lấy link liên tục.
- Không dùng công cụ cào dữ liệu hay tự động bấm trên Shopee.
- Mỗi link đều có Sub_ID riêng theo Trang, nên báo cáo Shopee tách được hiệu quả từng Trang, từng nhóm, từng phiên Live. Có thể đặt Sub_ID riêng cho nhóm và Live, ví dụ `NHOM_EB_01`, `LIVE_01`.

## 4. Lệnh thủ công

```
python run.py chuan-bi            # chuẩn bị video cho hôm nay (lên lịch, tìm video, dựng)
python run.py dang-bai --khong-cho  # đăng ngay các bài đã tới giờ, không chờ ngẫu nhiên
python run.py theo-doi            # đo view + gắn link bài đã duyệt
python run.py chot-ca             # chốt ca + gửi báo cáo
python run.py trang-thai          # xem bước nào đang khóa, hàng đợi hôm nay
python run.py dung-thu video.mp4  # dựng thử 1 video để xem chất lượng
python run.py xuat-link          # xuất file tạo link hàng loạt cho Shopee
python run.py nhap-link          # nhập file link rút gọn trong nhap\\link_shopee
python run.py cap-nhat           # tải bản mới nhất từ GitHub, giữ nguyên cấu hình + dữ liệu
python run.py gom-chu-de --moi-chu-de 10 --so-ngay 60 --tim-min 500  # gom video theo chủ đề từ kênh đang follow
python run.py doi-nick-fb        # đăng xuất nick Facebook cũ, đăng nhập nick mới (giữ Rednote)
<lệnh> --thu                      # chạy thử: không mở trình duyệt, không đăng, không gửi Zalo
```

## 5. Lần chạy đầu: cần ngồi canh và hiệu chỉnh

Các phần điều khiển trình duyệt **chưa được chạy trên tài khoản thật**:

- tìm/tải video Rednote;
- đăng Reels qua Business Suite;
- đọc view;
- bình luận;
- gửi Zalo.

Giao diện các trang này thay đổi thường xuyên. Lần đầu nên làm theo thứ tự sau:

1. Chạy `python run.py chuan-bi` và nhìn cửa sổ Cốc Cốc. Video tải về nằm ở `du_lieu\video_goc\`, video đã dựng ở `du_lieu\video_dung\`.
2. Tick duyệt 1 bài, chạy `python run.py dang-bai --khong-cho`, rồi kiểm tra Reels trên Trang.
3. Mở **1 link Sub_ID** trên điện thoại. Hôm sau xem báo cáo click trên Shopee có ghi nhận Sub_ID đó không. Link dùng dạng chuyển hướng `s.shopee.vn/an_redir`. Nếu Shopee không ghi nhận, cần đổi cách tạo link trước khi chạy hàng loạt.
4. Bước nào lỗi thì có ảnh chụp màn hình trong `du_lieu\anh_loi\` và nhật ký trong `du_lieu\nhat_ky.log`. Gửi những file này để chỉnh các bộ chọn (đầu file `aff/rednote.py`, `aff/facebook.py`, `aff/zalo.py`).

## 6. Chưa làm trong bản này

- Luồng **AI**: bỏ qua theo yêu cầu. Trang có Luồng = AI sẽ không được lên lịch.
- Lấy sản phẩm và hoa hồng qua **API Shopee**: đang chờ duyệt API, tạm thời nhập file Excel.
- Logo/khung mẫu của Trang: khi có file `.png`, điền đường dẫn vào `video.logo` trong `config.yaml`.
- Gỡ chữ/nhãn trên video gốc: hiện chỉ có tùy chọn cắt mép trên/dưới (`cat_tren_phan_tram`, `cat_duoi_phan_tram`).

## 7. Lưu ý rủi ro

- Video lấy từ Rednote thuộc bản quyền của người đăng gốc. Bên gốc có thể báo vi phạm, khi đó Trang có thể bị gỡ bài hoặc bị hạn chế. Khâu dựng đã có lồng tiếng Việt, phụ đề, hook và nhạc, nên ưu tiên nguồn cho phép dùng lại hoặc đã xin phép.
- Facebook và Rednote có thể phát hiện thao tác tự động và yêu cầu xác minh tài khoản. Nên giữ tần suất vừa phải như cấu hình mặc định, không tăng số trang hoặc số bài đột ngột.
