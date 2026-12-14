"""BẢNG ĐIỀU KHIỂN — bấm nút thay cho gõ lệnh. Mở bằng file MO_BANG_DIEU_KHIEN.bat"""
from __future__ import annotations

import os
import queue
import shutil
import subprocess
import sys
import threading
import webbrowser
from datetime import date
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk
import tkinter as tk

import yaml

GOC = Path(__file__).resolve().parent
DU_LIEU = GOC / "du_lieu"
CFG = GOC / "config.yaml"
sys.path.insert(0, str(GOC))
from aff.phien_ban import PHIEN_BAN  # noqa: E402
COC_COC = "C:/Program Files/CocCoc/Browser/Application/browser.exe"


def python_chay() -> str:
    """Dùng python.exe (có stdout) kể cả khi bảng điều khiển mở bằng pythonw.exe."""
    p = Path(sys.executable)
    ung_vien = p.with_name("python.exe")
    return str(ung_vien) if ung_vien.exists() else str(p)


def doc_cfg() -> dict:
    return (yaml.safe_load(CFG.read_text(encoding="utf-8")) or {}) if CFG.exists() else {}


def ghi_cfg(c: dict):
    CFG.write_text("# Do bảng điều khiển tạo. Các mục khác lấy mặc định trong config.example.yaml\n"
                   + yaml.safe_dump(c, allow_unicode=True, sort_keys=False), encoding="utf-8")


def mo_thu_muc(p: Path):
    p.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        os.startfile(p)  # noqa: S606
    else:
        subprocess.Popen(["xdg-open", str(p)])


def mo_file_loc_moi():
    """Mở file Excel kết quả lọc sản phẩm mới nhất (trang ĐẠT / BỊ LOẠI)."""
    fs = sorted((DU_LIEU / "loc_san_pham").glob("LOC_*.xlsx"))
    if fs and sys.platform == "win32":
        os.startfile(fs[-1])  # noqa: S606


class BangDieuKhien(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"Hệ thống Affiliate — Bảng điều khiển  (bản {PHIEN_BAN})")
        self.geometry("980x720")
        self.minsize(860, 600)
        self.hang_doi: queue.Queue = queue.Queue()
        self.dang_chay: subprocess.Popen | None = None
        self.nut: list[ttk.Button] = []
        self.ten_tac_vu = ""

        kieu = ttk.Style(self)
        if "vista" in kieu.theme_names():
            kieu.theme_use("vista")
        kieu.configure("TButton", padding=(10, 6))
        kieu.configure("Lon.TButton", padding=(10, 10), font=("Segoe UI", 10, "bold"))
        kieu.configure("TieuDe.TLabel", font=("Segoe UI", 11, "bold"))

        so = ttk.Notebook(self)
        so.pack(fill="both", expand=False, padx=10, pady=(10, 4))
        self.tab_cai = ttk.Frame(so, padding=12)
        self.tab_chay = ttk.Frame(so, padding=12)
        so.add(self.tab_chay, text="  ▶ Vận hành hằng ngày  ")
        so.add(self.tab_cai, text="  ⚙ Cài đặt lần đầu  ")
        self._ve_tab_cai()
        self._ve_tab_chay()

        khung_log = ttk.LabelFrame(self, text="Nhật ký đang chạy", padding=6)
        khung_log.pack(fill="both", expand=True, padx=10, pady=(4, 4))
        self.log = scrolledtext.ScrolledText(khung_log, height=12, font=("Consolas", 9), wrap="word")
        self.log.pack(fill="both", expand=True)
        dong = ttk.Frame(self)
        dong.pack(fill="x", padx=10, pady=(0, 8))
        self.trang_thai = ttk.Label(dong, text="Sẵn sàng")
        self.trang_thai.pack(side="left")
        ttk.Button(dong, text="Dừng tác vụ", command=self.dung).pack(side="right")
        ttk.Button(dong, text="Xóa nhật ký", command=lambda: self.log.delete("1.0", "end")).pack(side="right", padx=6)

        self.after(150, self._doc_hang_doi)
        if not CFG.exists():
            so.select(self.tab_cai)
            self.ghi("👋 Lần đầu dùng: điền tab 'Cài đặt lần đầu' rồi bấm lần lượt các nút 1 → 5.\n")

    # ------------------------------------------------------------------ tab cài đặt
    def _ve_tab_cai(self):
        f = self.tab_cai
        c = doc_cfg()
        g, s, z, ld = c.get("google_sheet", {}), c.get("shopee", {}), c.get("zalo", {}), c.get("lich_dang", {})
        td, v = c.get("trinh_duyet", {}), c.get("video", {})
        self.o = {}

        def o_nhap(hang, nhan, khoa, gia_tri, goi_y="", nut=None):
            ttk.Label(f, text=nhan).grid(row=hang, column=0, sticky="w", pady=4)
            bien = tk.StringVar(value=str(gia_tri or ""))
            ttk.Entry(f, textvariable=bien, width=58, show="•" if khoa == "secret" else "").grid(
                row=hang, column=1, sticky="we", pady=4)
            if nut:
                ttk.Button(f, text=nut[0], command=nut[1]).grid(row=hang, column=2, padx=6)
            if goi_y:
                ttk.Label(f, text=goi_y, foreground="#777").grid(row=hang, column=3, sticky="w")
            self.o[khoa] = bien

        ttk.Label(f, text="Thông tin cấu hình", style="TieuDe.TLabel").grid(row=0, column=0, columnspan=4, sticky="w")
        sid = str(g.get("id", ""))
        o_nhap(1, "Link hoặc ID Google Sheet", "sheet", "" if sid.startswith("SUA") else sid, "dán cả link cũng được")
        o_nhap(2, "Link Apps Script (kết nối Sheet)", "apps", g.get("apps_script", ""), "",
               ("Lấy mã Apps Script…", self.lay_ma_apps_script))
        o_ket_noi = ttk.Frame(f)
        o_ket_noi.grid(row=2, column=3, sticky="w")
        da_co_khoa = (DU_LIEU / "google_key.json").exists()
        co_apps = bool(str(g.get("apps_script", "")).strip())
        self.nhan_khoa = ttk.Label(o_ket_noi, text="✅ đã kết nối kiểu Apps Script" if co_apps else
                                   ("✅ đã có file khóa" if da_co_khoa else "⚠ chưa kết nối"),
                                   foreground="#0a7" if (co_apps or da_co_khoa) else "#c60")
        self.nhan_khoa.pack(side="left")
        ttk.Button(o_ket_noi, text="hoặc file khóa…", command=self.chon_khoa).pack(side="left", padx=6)
        aid = str(s.get("affiliate_id", ""))
        o_nhap(3, "Shopee Affiliate ID", "aff", "" if aid.startswith("SUA") else aid, "affiliate.shopee.vn > Tài khoản")
        nhom = str(z.get("ten_nhom", ""))
        o_nhap(4, "Tên nhóm Zalo nhận báo cáo", "zalo", "" if nhom.startswith("SUA") else nhom, "gõ đúng như trong Zalo")
        o_nhap(5, "Ngày bắt đầu chạy thật", "ngay", ld.get("ngay_bat_dau", date.today().isoformat()), "YYYY-MM-DD")
        o_nhap(6, "Đường dẫn Cốc Cốc", "coccoc", td.get("duong_dan", COC_COC), "", ("Chọn…", self.chon_coccoc))
        api = s.get("api") or {}
        o_nhap(8, "Shopee API – App ID (nếu có)", "app_id", api.get("app_id", ""), "có thì tự tìm SP + tạo link")
        o_nhap(9, "Shopee API – Secret", "secret", api.get("secret", ""), "giữ bí mật")
        ttk.Label(f, text="Giọng đọc").grid(row=7, column=0, sticky="w", pady=4)
        self.o["giong"] = tk.StringVar(value=v.get("giong_doc", "windows"))
        ttk.Combobox(f, textvariable=self.o["giong"], values=["windows", "edge"], state="readonly", width=12) \
            .grid(row=7, column=1, sticky="w")
        ttk.Label(f, text="edge = giọng online, hay hơn",
                  foreground="#777").grid(row=7, column=3, sticky="w")
        f.columnconfigure(1, weight=1)

        ttk.Label(f, text="Lọc sản phẩm").grid(row=10, column=0, sticky="w", pady=4)
        loc = ttk.Frame(f)
        loc.grid(row=10, column=1, columnspan=3, sticky="w")
        self.o["gia_min"] = tk.StringVar(value=str(int(s.get("gia_min", 50000)) // 1000))
        self.o["hh_min"] = tk.StringVar(value=str(s.get("hoa_hong_min", 5)))
        ttk.Label(loc, text="giá từ").pack(side="left")
        ttk.Entry(loc, textvariable=self.o["gia_min"], width=6).pack(side="left", padx=4)
        ttk.Label(loc, text="k   ·   hoa hồng từ").pack(side="left")
        ttk.Entry(loc, textvariable=self.o["hh_min"], width=5).pack(side="left", padx=4)
        ttk.Label(loc, text="%   (SP đạt → tab SP_<ngày> trên Sheet)", foreground="#777").pack(side="left")

        ttk.Separator(f).grid(row=11, column=0, columnspan=4, sticky="we", pady=10)
        ttk.Label(f, text="Làm lần lượt 1 → 5", style="TieuDe.TLabel").grid(row=12, column=0, columnspan=4, sticky="w")
        hang = ttk.Frame(f)
        hang.grid(row=13, column=0, columnspan=4, sticky="we", pady=6)
        for i, (chu, lenh) in enumerate([
            ("1. Lưu cấu hình", self.luu_cfg),
            ("2. Kiểm tra máy", self.kiem_tra),
            ("3. Tạo các tab trên Sheet", lambda: self.chay(["khoi-tao"], sau=self.mo_sheet)),
            ("4. Đăng nhập tài khoản", self.dang_nhap),
            ("5. Bật lịch tự động", self.bat_lich),
        ]):
            b = ttk.Button(hang, text=chu, command=lenh, style="Lon.TButton")
            b.grid(row=0, column=i, padx=4, sticky="we")
            hang.columnconfigure(i, weight=1)
            self.nut.append(b)
        ttk.Label(f, foreground="#555", justify="left", text=(
            "Sau bước 3: mở Google Sheet, điền tab TRANG (Tên trang, Page ID, Ngách GD/MP/TN/TE/TT/TP) "
            "và tab NGUON_THEO_DOI (link tài khoản Rednote đã follow, tick 'Bật').\n"
            "Bước 4 mở Cốc Cốc riêng cho máy tự chạy: đăng nhập Facebook, Rednote "
            "rồi đóng cửa sổ đó để lưu."), wraplength=900).grid(row=14, column=0, columnspan=4, sticky="w")

    # ------------------------------------------------------------------ tab vận hành
    def _ve_tab_chay(self):
        f = self.tab_chay
        self.thu = tk.BooleanVar(value=False)
        tren = ttk.Frame(f)
        tren.pack(fill="x")
        ttk.Checkbutton(tren, text="Chạy thử (không mở trình duyệt, không đăng, không gửi Zalo)",
                        variable=self.thu).pack(side="left")
        ttk.Button(tren, text="📄 Mở Google Sheet", command=self.mo_sheet).pack(side="right")
        # nút cập nhật KHÔNG bị khóa khi đang có tác vụ chạy
        ttk.Button(tren, text="⬇ Cập nhật bản mới", command=self.cap_nhat).pack(side="right", padx=6)

        nhom = [
            ("Chuẩn bị", [
                ("⚡ Nhập file Shopee mới tải về", self.nhap_tai_xuong,
                 "Tự tìm file 'Lấy link hàng loạt' trong Tải xuống → lọc → lên Sheet"),
                ("🛒 Thêm file sản phẩm…", self.them_sp, "Tự chọn file khác (Excel/CSV Shopee)"),
                ("🎬 Chuẩn bị video hôm nay", lambda: self.chay(["chuan-bi"]), "Lên lịch → tìm video Rednote → dựng"),
                ("🧪 Dựng thử 1 video…", self.dung_thu, "Chọn 1 file .mp4 để xem chất lượng dựng"),
                ("⚡ Thử nhanh Rednote…", self.thu_nhanh, "Tải video thật → dựng → (tùy chọn) đăng thử"),
                ("📚 Gom video theo chủ đề…", self.gom_chu_de, "Từ các kênh Rednote đang follow, video nhiều tim"),
            ]),
            ("Đăng & theo dõi", [
                ("📤 Đăng bài tới giờ ngay", lambda: self.chay(["dang-bai", "--khong-cho"]), "Đăng các bài đã duyệt/tới giờ"),
                ("👀 Đo view + gắn link", lambda: self.chay(["theo-doi"]), "Gắn link cho bài đã tick 'Duyệt gắn link'"),
                ("📊 Chốt ca + gửi Zalo", lambda: self.chay(["chot-ca"]), "Báo cáo ca + sàng lọc trang"),
            ]),
            ("Khi có sự cố", [
                ("ℹ️ Xem trạng thái", lambda: self.chay(["trang-thai"]), "Bước nào đang khóa, hàng đợi hôm nay"),
                ("🔓 Mở khóa các bước", lambda: self.chay(["mo-khoa", "tat-ca"]), "Sau khi đã sửa lỗi"),
                ("📈 Thêm báo cáo Shopee…", self.them_bao_cao, "File click/đơn hàng theo Sub_ID"),
                ("🔗 Xuất file tạo link", lambda: self.chay(["xuat-link"], sau=lambda: mo_thu_muc(DU_LIEU / "tao_link")),
                 "Tải file này lên Shopee AFF trên PC"),
                ("📥 Nhập file link từ Shopee…", self.them_link, "File kết quả tải về từ Shopee"),
                ("🤖 Tìm SP + tạo link qua API", lambda: self.chay(["tim-sp-api"]), "Cần App ID Shopee, không cần đăng nhập"),
            ]),
        ]
        luoi = ttk.Frame(f)
        luoi.pack(fill="x", pady=8)
        for cot, (ten, ds) in enumerate(nhom):
            k = ttk.LabelFrame(luoi, text=ten, padding=8)
            k.grid(row=0, column=cot, sticky="nsew", padx=4)
            luoi.columnconfigure(cot, weight=1)
            for chu, lenh, goi_y in ds:
                b = ttk.Button(k, text=chu, command=lenh)
                b.pack(fill="x", pady=(4, 0))
                self.nut.append(b)
                ttk.Label(k, text=goi_y, foreground="#777").pack(anchor="w")

        duoi = ttk.LabelFrame(f, text="Mở thư mục", padding=8)
        duoi.pack(fill="x", pady=(4, 0))
        for chu, p in [("Video theo chủ đề", DU_LIEU / "gom_chu_de"), ("Video đã dựng", DU_LIEU / "video_dung"), ("Video gốc", DU_LIEU / "video_goc"),
                       ("Báo cáo", DU_LIEU / "bao_cao"), ("Ảnh lỗi", DU_LIEU / "anh_loi"),
                       ("Nhạc nền", GOC / "nhac_nen"), ("Toàn bộ dữ liệu", DU_LIEU)]:
            ttk.Button(duoi, text=chu, command=lambda p=p: mo_thu_muc(p)).pack(side="left", padx=3)

    # ------------------------------------------------------------------ hành động
    def lay_ma_apps_script(self):
        """Tạo mã bí mật + đoạn Apps Script, chép vào bộ nhớ tạm, mở Google Sheet và hướng dẫn từng bước."""
        sys.path.insert(0, str(GOC))
        from aff import apps_script

        c = doc_cfg()
        g = c.setdefault("google_sheet", {})
        if not g.get("ma_bi_mat"):
            g["ma_bi_mat"] = apps_script.tao_ma_bi_mat()
            ghi_cfg(c)
        ma = apps_script.ma_nguon(g["ma_bi_mat"])
        DU_LIEU.mkdir(exist_ok=True)
        (DU_LIEU / "apps_script_cau_noi.gs").write_text(ma, encoding="utf-8")
        self.clipboard_clear()
        self.clipboard_append(ma)
        sheet = self.o["sheet"].get().strip()
        if "/d/" in sheet:
            sheet = sheet.split("/d/")[1].split("/")[0]
        if sheet and not sheet.startswith("SUA"):
            webbrowser.open(f"https://docs.google.com/spreadsheets/d/{sheet}/edit")
        messagebox.showinfo("Kết nối Google Sheet bằng Apps Script (không cần file khóa)", (
            "Đã CHÉP SẴN đoạn mã vào bộ nhớ tạm (bản lưu: du_lieu\\apps_script_cau_noi.gs).\n\n"
            "1. Mở Google Sheet của bạn → menu Tiện ích mở rộng → Apps Script.\n"
            "2. Xóa hết chữ có sẵn trong khung soạn, bấm Ctrl+V để dán, rồi bấm biểu tượng Lưu (💾).\n"
            "3. Bấm nút Triển khai (góc phải trên) → Tùy chọn triển khai mới → bấm bánh răng ⚙ → chọn Ứng dụng web.\n"
            "4. 'Thực thi với tư cách': Tôi. 'Người có quyền truy cập': Bất kỳ ai. → bấm Triển khai.\n"
            "5. Bấm Cấp quyền truy cập → chọn Gmail của bạn. Nếu hiện 'Google chưa xác minh ứng dụng này': "
            "bấm Nâng cao → Đi tới … (không an toàn) → Cho phép. (Đây là mã của chính bạn, chỉ ghi vào Sheet này.)\n"
            "6. Bấm Sao chép ở dòng 'URL ứng dụng web' (link kết thúc bằng /exec), dán vào ô 'Link Apps Script' "
            "→ bấm 1. Lưu cấu hình → 2. Kiểm tra máy.\n\n"
            "Giữ kín link này. Nếu lỡ lộ: bấm lại 'Lấy mã Apps Script' sau khi xóa dòng ma_bi_mat trong config.yaml."))

    def chon_khoa(self):
        f = filedialog.askopenfilename(title="Chọn file khóa JSON của Google", filetypes=[("JSON", "*.json")])
        if f:
            DU_LIEU.mkdir(exist_ok=True)
            shutil.copy(f, DU_LIEU / "google_key.json")
            self.nhan_khoa.configure(text="✅ đã có file khóa", foreground="#0a7")
            try:
                import json
                email = json.loads(Path(f).read_text(encoding="utf-8")).get("client_email", "")
                if email:
                    self.clipboard_clear()
                    self.clipboard_append(email)
                    messagebox.showinfo("Chia sẻ Google Sheet",
                                        f"Đã chép email này vào bộ nhớ tạm:\n\n{email}\n\n"
                                        "Mở Google Sheet → Chia sẻ → dán email → chọn quyền Người chỉnh sửa.")
            except Exception:
                pass

    def chon_coccoc(self):
        f = filedialog.askopenfilename(title="Chọn browser.exe của Cốc Cốc", filetypes=[("exe", "*.exe")])
        if f:
            self.o["coccoc"].set(f)

    def luu_cfg(self) -> bool:
        sheet = self.o["sheet"].get().strip()
        if "/d/" in sheet:
            sheet = sheet.split("/d/")[1].split("/")[0]
        ngay = self.o["ngay"].get().strip()
        try:
            date.fromisoformat(ngay)
        except ValueError:
            messagebox.showerror("Sai ngày", "Ngày bắt đầu phải dạng YYYY-MM-DD, ví dụ 2026-12-15")
            return False
        thieu = [t for t, k in [("Link Google Sheet", sheet), ("Shopee Affiliate ID", self.o["aff"].get().strip()),
                                ("Tên nhóm Zalo", self.o["zalo"].get().strip())] if not k]
        c = doc_cfg()
        c.setdefault("google_sheet", {})["id"] = sheet
        apps = self.o["apps"].get().strip()
        if apps and not (apps.startswith("https://script.google.com/") and apps.rstrip("/").endswith("/exec")):
            messagebox.showerror("Sai link Apps Script", "Link Apps Script phải dạng https://script.google.com/macros/s/…/exec "
                                 "(lấy ở dòng 'URL ứng dụng web' sau khi Triển khai).")
            return False
        c["google_sheet"]["apps_script"] = apps
        if apps:
            self.nhan_khoa.configure(text="✅ đã kết nối kiểu Apps Script", foreground="#0a7")
        c.setdefault("shopee", {})["affiliate_id"] = self.o["aff"].get().strip()
        c.setdefault("zalo", {})["ten_nhom"] = self.o["zalo"].get().strip()
        c.setdefault("lich_dang", {})["ngay_bat_dau"] = ngay
        c.setdefault("trinh_duyet", {})["duong_dan"] = self.o["coccoc"].get().strip()
        c.setdefault("video", {})["giong_doc"] = self.o["giong"].get()
        try:
            c["shopee"]["gia_min"] = int(float(self.o["gia_min"].get().replace(",", ".")) * 1000)
            c["shopee"]["hoa_hong_min"] = float(self.o["hh_min"].get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Sai số", "Ô lọc sản phẩm: giá (nghìn đồng) và hoa hồng (%) phải là số, ví dụ 50 và 5")
            return False
        c["shopee"]["api"] = {**(c["shopee"].get("api") or {}), "app_id": self.o["app_id"].get().strip(),
                              "secret": self.o["secret"].get().strip()}
        ghi_cfg(c)
        self.o["sheet"].set(sheet)
        self.ghi("✅ Đã lưu cấu hình vào config.yaml\n")
        if thieu:
            messagebox.showwarning("Còn thiếu", "Đã lưu, nhưng còn thiếu: " + ", ".join(thieu))
        return True

    def kiem_tra(self):
        def viec():
            kq = []

            def dong(ok, chu):
                kq.append(("✅ " if ok else "❌ ") + chu)

            dong(sys.version_info >= (3, 10), f"Python {sys.version.split()[0]}")
            dong(bool(shutil.which("ffmpeg")), "ffmpeg (dựng video)" + ("" if shutil.which("ffmpeg") else
                 " — chạy lại CAI_DAT.bat hoặc khởi động lại máy"))
            for mod, ten in [("gspread", "thư viện Google Sheet"), ("playwright", "thư viện điều khiển trình duyệt"),
                             ("openpyxl", "thư viện đọc Excel")]:
                try:
                    __import__(mod)
                    dong(True, ten)
                except ImportError:
                    dong(False, f"{ten} — chạy lại CAI_DAT.bat")
            c = doc_cfg()
            dong(CFG.exists(), "file cấu hình (bấm '1. Lưu cấu hình')")
            gs = c.get("google_sheet") or {}
            co_apps = bool(str(gs.get("apps_script") or "").strip())
            dong(co_apps or (DU_LIEU / "google_key.json").exists(),
                 "kết nối Sheet: " + ("Apps Script" if co_apps else "file khóa Google"
                                      if (DU_LIEU / "google_key.json").exists() else
                                      "chưa có — bấm 'Lấy mã Apps Script…'"))
            cc = (c.get("trinh_duyet") or {}).get("duong_dan", "")
            dong(not cc or Path(cc).exists(), f"Cốc Cốc: {cc or 'dùng Chromium dự phòng'}")
            if sys.platform == "win32":
                ps = ("Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer)"
                      ".GetInstalledVoices() | % { $_.VoiceInfo.Culture.Name }")
                r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                                   creationflags=0x08000000)
                dong("vi-VN" in r.stdout, "giọng đọc tiếng Việt trong Windows"
                     + ("" if "vi-VN" in r.stdout else " — chưa có, sẽ dùng giọng edge online"))
            if co_apps:
                try:
                    sys.path.insert(0, str(GOC))
                    from aff.kho import KhoAppsScript
                    ten = KhoAppsScript(gs["apps_script"], gs.get("ma_bi_mat", "")).kiem_tra()
                    dong(True, f"kết nối được Google Sheet '{ten}' (qua Apps Script)")
                except Exception as e:
                    dong(False, f"kết nối Google Sheet lỗi: {str(e)[:250]}")
            elif (DU_LIEU / "google_key.json").exists() and (c.get("google_sheet") or {}).get("id"):
                try:
                    sys.path.insert(0, str(GOC))
                    from aff.kho import KhoGoogle
                    KhoGoogle(c["google_sheet"]["id"], DU_LIEU / "google_key.json")
                    dong(True, "kết nối được Google Sheet")
                except Exception as e:
                    dong(False, f"kết nối Google Sheet lỗi: {str(e)[:150]} — đã chia sẻ Sheet cho email trong file khóa chưa?")
            self.hang_doi.put("\n".join(["── KIỂM TRA MÁY ──", *kq, ""]) + "\n")

        threading.Thread(target=viec, daemon=True).start()

    def cap_nhat(self):
        if self.dang_chay and self.dang_chay.poll() is None:
            if not messagebox.askyesno("Đang có tác vụ chạy", f"Đang chạy: {self.ten_tac_vu}.\n"
                                       "Dừng tác vụ đó để cập nhật? (Nếu đang mở cửa sổ đăng nhập, phiên đăng nhập "
                                       "vẫn được lưu khi bạn đóng cửa sổ Cốc Cốc.)"):
                return
            self.dung()
            self.dang_chay.wait(timeout=10)
        if messagebox.askyesno("Cập nhật", "Tải bản mới nhất từ GitHub?\n"
                                           "Cấu hình, dữ liệu, file nhập và nhạc nền được GIỮ NGUYÊN."):
            self.chay(["cap-nhat"], sau=lambda: messagebox.showinfo(
                "Cập nhật xong", "Đã cập nhật. Hãy ĐÓNG bảng điều khiển rồi MỞ LẠI để dùng bản mới."))

    def mo_sheet(self):
        sid = str((doc_cfg().get("google_sheet") or {}).get("id", ""))
        if sid and not sid.startswith("SUA"):
            webbrowser.open(f"https://docs.google.com/spreadsheets/d/{sid}/edit")
        else:
            messagebox.showinfo("Chưa có Sheet", "Điền link Google Sheet ở tab Cài đặt rồi bấm Lưu cấu hình.")

    def dang_nhap(self):
        if not self.luu_cfg():
            return
        hop = tk.Toplevel(self)
        hop.title("Đăng nhập tài khoản")
        hop.transient(self)
        hop.grab_set()
        k = ttk.Frame(hop, padding=16)
        k.pack(fill="both", expand=True)
        ttk.Label(k, text="Mở trình duyệt riêng của công cụ để đăng nhập:", style="TieuDe.TLabel").pack(anchor="w")
        chon = {"fb": tk.BooleanVar(value=True), "rednote": tk.BooleanVar(value=True), "zalo": tk.BooleanVar(value=False)}
        for khoa, chu in [("fb", "Facebook (tài khoản quản lý các Trang)"), ("rednote", "Rednote"),
                          ("zalo", "Zalo — chỉ cần khi muốn nhận báo cáo qua Zalo")]:
            ttk.Checkbutton(k, text=chu, variable=chon[khoa]).pack(anchor="w", pady=2)
        ttk.Label(k, foreground="#555", wraplength=420, justify="left", text=(
            "Không mở Shopee: công cụ không cần đăng nhập Shopee.\n"
            "Đăng nhập xong hãy ĐÓNG cửa sổ trình duyệt đó để lưu lại.")).pack(anchor="w", pady=(8, 10))

        def mo():
            ds = [x for x, v in chon.items() if v.get()]
            hop.destroy()
            if ds:
                self.chay(["dang-nhap", "--trang", ",".join(ds)])

        ttk.Button(k, text="Mở trình duyệt", style="Lon.TButton", command=mo).pack(fill="x")

        def doi_nick():
            if not messagebox.askyesno("Đổi nick Facebook", (
                    "Công cụ sẽ ĐĂNG XUẤT nick Facebook hiện tại khỏi trình duyệt của công cụ (Rednote, Zalo giữ nguyên), "
                    "rồi mở trang Facebook để bạn đăng nhập nick mới.\n\n"
                    "• Nick mới phải là quản trị viên (hoặc có quyền đăng bài) của các Trang trong tab TRANG.\n"
                    "• Đăng nhập xong hãy ĐÓNG cửa sổ đó để lưu.\n\nTiếp tục?"), parent=hop):
                return
            hop.destroy()
            self.chay(["doi-nick-fb"])

        ttk.Button(k, text="👤 Đổi sang nick Facebook khác…", command=doi_nick).pack(fill="x", pady=(8, 0))

    def bat_lich(self):
        if sys.platform != "win32":
            messagebox.showinfo("Chỉ trên Windows", "Bật lịch chỉ làm được trên Windows.")
            return
        if messagebox.askyesno("Bật lịch tự động", "Máy sẽ tự chạy:\n• 0h: chốt ca + chuẩn bị video\n"
                               "• 07:00, 11:30, 14:30, 17:30, 20:30: đăng bài\n• 9h, 13h, 16h, 19h, 22h: đo view, gắn link\n\n"
                               "Laptop cần cắm sạc, để Sleep = Never. Bật ngay?"):
            self.chay(["cai-lich"])

    def nhap_tai_xuong(self):
        """Tìm file Shopee mới nhất trong thư mục Tải xuống, nhập luôn (không cần chọn file)."""
        sys.path.insert(0, str(GOC))
        from aff import shopee

        ds_da = DU_LIEU / "da_nhap_tai_xuong.txt"
        da = set(ds_da.read_text(encoding="utf-8").splitlines()) if ds_da.exists() else set()
        fs = shopee.tim_file_moi_tai_ve(Path.home() / "Downloads", da)
        if not fs:
            if messagebox.askyesno("Chưa thấy file mới", (
                    "Không thấy file 'Lấy link sản phẩm hàng loạt…' mới nào trong thư mục Tải xuống "
                    "(7 ngày gần đây, chưa nhập).\n\nBạn muốn tự chọn file?")):
                self.them_sp()
            return
        d = GOC / "nhap/san_pham"
        d.mkdir(parents=True, exist_ok=True)
        for f in fs:
            shutil.copy(f, d / f.name)
        DU_LIEU.mkdir(exist_ok=True)
        ds_da.write_text("\n".join(sorted(da | {f.name for f in fs})), encoding="utf-8")
        self.ghi(f"📥 Tìm thấy {len(fs)} file mới trong Tải xuống: " + ", ".join(f.name[:40] for f in fs) + "\n")
        self.chay(["nhap-san-pham"], sau=mo_file_loc_moi)

    def them_sp(self):
        self._them_file("nhap/san_pham", "Chọn file sản phẩm Shopee (file 'Lấy link hàng loạt' dùng được luôn)",
                        ["nhap-san-pham"], sau=mo_file_loc_moi)

    def them_link(self):
        self._them_file("nhap/link_shopee", "Chọn file link rút gọn tải về từ Shopee", ["nhap-link"])

    def them_bao_cao(self):
        self._them_file("nhap/bao_cao_shopee", "Chọn file báo cáo Shopee (click/đơn hàng)", None)

    def _them_file(self, dich, tieu_de, lenh, sau=None):
        tai_xuong = Path.home() / "Downloads"
        fs = filedialog.askopenfilenames(title=tieu_de, filetypes=[("Excel/CSV", "*.xlsx *.csv")],
                                         initialdir=str(tai_xuong) if tai_xuong.exists() else None)
        if not fs:
            return
        d = GOC / dich
        d.mkdir(parents=True, exist_ok=True)
        for f in fs:
            shutil.copy(f, d / Path(f).name)
        self.ghi(f"📥 Đã thêm {len(fs)} file vào {dich}\n")
        if lenh:
            self.chay(lenh, sau=sau)
        else:
            self.ghi("   File báo cáo sẽ được nhập khi chốt ca (hoặc bấm 'Chốt ca' ngay).\n")

    def thu_nhanh(self):
        hop = tk.Toplevel(self)
        hop.title("Thử nhanh: Rednote → dựng video")
        hop.transient(self)
        hop.grab_set()
        khung = ttk.Frame(hop, padding=14)
        khung.pack(fill="both", expand=True)
        ngach = {"TE – Thời trang trẻ em": "TE", "GD – Gia dụng & đồ bếp": "GD", "MP – Mỹ phẩm & chăm sóc": "MP",
                 "TN – Thời trang nữ": "TN", "TT – Trang trí & dọn dẹp Tết": "TT", "TP – Thực phẩm & ăn vặt": "TP"}
        bien = {"ngach": tk.StringVar(value="TE – Thời trang trẻ em"), "sp": tk.StringVar(value=""),
                "tk": tk.StringVar(value="萌娃, 人类幼崽, 宝宝日常"), "so": tk.StringVar(value="2"),
                "page": tk.StringVar(value="")}
        dong = [("Ngách", "ngach", None), ("Tên sản phẩm (đọc trong lời bình)", "sp", "để trống = video thường, không nhắc sản phẩm"),
                ("Từ khóa Rednote (tiếng Trung, dấu phẩy)", "tk", "để trống = máy tự sinh từ tên sản phẩm"),
                ("Số video", "so", None), ("Page ID để đăng thử 1 Reel", "page", "để trống = chỉ dựng, KHÔNG đăng")]
        for i, (nhan, k, goi_y) in enumerate(dong):
            ttk.Label(khung, text=nhan).grid(row=i * 2, column=0, sticky="w", pady=(6, 0))
            if k == "ngach":
                ttk.Combobox(khung, textvariable=bien[k], values=list(ngach), state="readonly", width=40) \
                    .grid(row=i * 2, column=1, sticky="we", pady=(6, 0))
            else:
                ttk.Entry(khung, textvariable=bien[k], width=44).grid(row=i * 2, column=1, sticky="we", pady=(6, 0))
            if goi_y:
                ttk.Label(khung, text=goi_y, foreground="#777").grid(row=i * 2 + 1, column=1, sticky="w")
        ttk.Label(khung, foreground="#555", wraplength=460, justify="left", text=(
            "Gợi ý từ khóa em bé: 萌娃 (em bé dễ thương) · 宝宝辅食 (ăn dặm) · 辅食碗 (bát ăn dặm) · "
            "宝宝餐椅 (ghế ăn) · 婴儿 (trẻ sơ sinh). Lần đầu: cửa sổ trình duyệt của công cụ mở ra — nếu Rednote "
            "đòi đăng nhập thì quét mã QR bằng app Rednote trên điện thoại.")).grid(row=11, column=0, columnspan=2,
                                                                                      sticky="w", pady=10)

        def bat_dau():
            try:
                so = max(1, min(5, int(bien["so"].get())))
            except ValueError:
                so = 2
            page = bien["page"].get().strip()
            if page and not messagebox.askyesno("Đăng thử", f"Sẽ ĐĂNG THẬT 1 Reel lên Trang có ID {page}. Tiếp tục?",
                                                parent=hop):
                return
            hop.destroy()
            ts = ["thu-nhanh", "--ngach", ngach[bien["ngach"].get()], "--san-pham", bien["sp"].get().strip(),
                  "--tu-khoa", bien["tk"].get().strip(), "--so", str(so)]
            if page:
                ts += ["--page-id", page]
            self.chay(ts, sau=lambda: mo_thu_muc(DU_LIEU / "thu_nhanh"))

        ttk.Button(khung, text="▶ Bắt đầu thử", style="Lon.TButton", command=bat_dau) \
            .grid(row=12, column=0, columnspan=2, sticky="we")

    def gom_chu_de(self):
        hop = tk.Toplevel(self)
        hop.title("Gom video theo chủ đề (kênh Rednote đang follow)")
        hop.transient(self)
        hop.grab_set()
        khung = ttk.Frame(hop, padding=14)
        khung.pack(fill="both", expand=True)
        chu_de = ["Tip thời trang", "Tip make up", "Dưỡng da", "Làm đồ ăn", "Làm đồ decor"]
        chon = {c: tk.BooleanVar(value=True) for c in chu_de}
        ttk.Label(khung, text="Chủ đề cần gom:").grid(row=0, column=0, sticky="w")
        o = ttk.Frame(khung)
        o.grid(row=0, column=1, sticky="w")
        for i, c in enumerate(chu_de):
            ttk.Checkbutton(o, text=c, variable=chon[c]).grid(row=i // 3, column=i % 3, sticky="w", padx=(0, 10))
        bien = {"so": tk.StringVar(value="10"), "ngay": tk.StringVar(value="60"), "tim": tk.StringVar(value="500")}
        quet_lai = tk.BooleanVar(value=False)
        for i, (nhan, k) in enumerate([("Số video mỗi chủ đề", "so"), ("Chỉ lấy video đăng trong (ngày)", "ngay"),
                                       ("Số tim tối thiểu", "tim")], start=1):
            ttk.Label(khung, text=nhan).grid(row=i, column=0, sticky="w", pady=(6, 0))
            ttk.Entry(khung, textvariable=bien[k], width=10).grid(row=i, column=1, sticky="w", pady=(6, 0))
        ttk.Checkbutton(khung, text="Phân loại lại tất cả kênh (bỏ qua kết quả cũ, trừ kênh đã sửa tay)",
                        variable=quet_lai).grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Label(khung, foreground="#555", wraplength=520, justify="left", text=(
            "Máy tự đọc danh sách kênh bạn đang follow trên Rednote, xếp từng kênh vào 1 chủ đề, lấy các video "
            "nhiều tim nhất, tải về và dựng GIỮ NGUYÊN nội dung (làm mờ chữ Trung, đè chữ Việt + giọng đọc). "
            "Chạy lâu (có thể 1–2 tiếng), để máy chạy qua đêm. CHƯA đăng gì lên Page.\n"
            "• Nếu máy không đọc được danh sách follow: dán link các kênh vào nhap\\kenh_rednote.txt "
            "(mỗi dòng 1 link, có thể thêm ' | Tip make up').\n"
            "• Xếp sai chủ đề: sửa cột 'Chủ đề' trong du_lieu\\gom_chu_de\\kenh.csv, cột 'Cách xếp' ghi 'tay'.")) \
            .grid(row=5, column=0, columnspan=2, sticky="w", pady=10)

        def so(k, mac_dinh):
            try:
                return str(max(1, int(bien[k].get())))
            except ValueError:
                return str(mac_dinh)

        def bat_dau():
            ds = [c for c in chu_de if chon[c].get()]
            if not ds:
                return
            hop.destroy()
            ts = ["gom-chu-de", "--moi-chu-de", so("so", 10), "--so-ngay", so("ngay", 60), "--tim-min", so("tim", 500),
                  "--chu-de", ",".join(ds)]
            if quet_lai.get():
                ts.append("--quet-lai")
            self.chay(ts, sau=lambda: mo_thu_muc(DU_LIEU / "gom_chu_de"))

        ttk.Button(khung, text="▶ Bắt đầu gom", style="Lon.TButton", command=bat_dau) \
            .grid(row=6, column=0, columnspan=2, sticky="we")

    def dung_thu(self):
        f = filedialog.askopenfilename(title="Chọn video để dựng thử", filetypes=[("Video", "*.mp4 *.mov")])
        if f:
            self.chay(["dung-thu", f], sau=lambda: mo_thu_muc(DU_LIEU / "video_dung"))

    # ------------------------------------------------------------------ chạy lệnh nền
    def chay(self, tham_so: list[str], stdin: bool = False, sau=None):
        if self.dang_chay and self.dang_chay.poll() is None:
            them = ("\n\nCông cụ đang chờ bạn ĐÓNG cửa sổ Cốc Cốc đăng nhập. Đóng cửa sổ đó là xong."
                    if self.ten_tac_vu in ("dang-nhap", "doi-nick-fb") else "")
            messagebox.showwarning("Đang bận", f"Đang chạy: {self.ten_tac_vu}. Đợi xong hoặc bấm 'Dừng tác vụ' "
                                               f"ở góc dưới.{them}")
            return None
        if not CFG.exists() and tham_so[0] not in ("dung-thu", "thu-nhanh", "cap-nhat"):
            messagebox.showwarning("Chưa cấu hình", "Vào tab 'Cài đặt lần đầu' và bấm '1. Lưu cấu hình' trước.")
            return None
        lenh = [python_chay(), "-u", str(GOC / "run.py"), *tham_so]
        if self.thu.get() and tham_so[0] in ("chuan-bi", "dang-bai", "theo-doi", "chot-ca"):
            lenh.append("--thu")
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        self.ghi(f"\n▶ {' '.join(tham_so)}{'  (chạy thử)' if '--thu' in lenh else ''}\n")
        self.trang_thai.configure(text=f"Đang chạy: {tham_so[0]} …")
        for b in self.nut:
            b.state(["disabled"])
        p = subprocess.Popen(lenh, cwd=GOC, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             stdin=subprocess.PIPE if stdin else subprocess.DEVNULL,
                             creationflags=0x08000000 if sys.platform == "win32" else 0)
        self.dang_chay = p
        self.ten_tac_vu = tham_so[0]

        def doc():
            for dong in iter(p.stdout.readline, b""):
                self.hang_doi.put(dong.decode("utf-8", errors="replace"))
            p.wait()
            self.hang_doi.put(("XONG", p.returncode, sau))

        threading.Thread(target=doc, daemon=True).start()
        return p

    def dung(self):
        if self.dang_chay and self.dang_chay.poll() is None:
            self.dang_chay.terminate()
            self.ghi("⏹ Đã dừng tác vụ.\n")

    def ghi(self, s: str):
        self.log.insert("end", s)
        self.log.see("end")

    def _doc_hang_doi(self):
        try:
            while True:
                m = self.hang_doi.get_nowait()
                if isinstance(m, tuple) and m[0] == "XONG":
                    _, ma, sau = m
                    self.ghi("✅ Xong.\n" if ma == 0 else f"❌ Kết thúc với lỗi (mã {ma}). Xem các dòng ở trên.\n")
                    self.trang_thai.configure(text="Sẵn sàng")
                    for b in self.nut:
                        b.state(["!disabled"])
                    if sau and ma == 0:
                        sau()
                else:
                    self.ghi(m)
        except queue.Empty:
            pass
        self.after(150, self._doc_hang_doi)


if __name__ == "__main__":
    BangDieuKhien().mainloop()
