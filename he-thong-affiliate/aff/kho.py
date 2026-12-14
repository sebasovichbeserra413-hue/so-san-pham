"""Kho dữ liệu: Google Sheet (chạy thật) hoặc CSV cục bộ (chạy thử). Cùng một giao diện."""
from __future__ import annotations

import csv
from pathlib import Path

from .tienich import DU_LIEU, duong_dan

# ---- Trạng thái dùng chung
TT_TRANG_HOAT_DONG = "HOẠT ĐỘNG"
TT_TRANG_UU_TIEN = "ƯU TIÊN"
TT_TRANG_LOAI = "CẦN LOẠI BỎ"
TT_TRANG_DUNG = "TẠM DỪNG"

TT_CHO_VIDEO = "CHỜ VIDEO"
TT_THIEU_VIDEO = "THIẾU VIDEO"
TT_CHO_DUNG = "CHỜ DỰNG"
TT_CHO_DUYET = "CHỜ DUYỆT"
TT_SAN_SANG = "SẴN SÀNG"
TT_DA_DANG = "ĐÃ ĐĂNG"
TT_LOI = "LỖI"
TT_QUA_HAN = "QUÁ HẠN"
TT_BO = "BỎ"

LINK_CHO_XU_HUONG = "CHỜ LÊN XU HƯỚNG"
LINK_CHO_DUYET = "CHỜ DUYỆT GẮN"
LINK_DA_GAN = "ĐÃ GẮN"

VID_MOI = "MỚI"
VID_DA_GAN = "ĐÃ GÁN"
VID_LOAI = "LOẠI"

# ---- Các tab và cột (cột thêm tay ở cuối tab vẫn được giữ nguyên)
TAB = {
    "TRANG": ["Mã trang", "Tên trang", "Page ID", "Link trang", "Luồng", "Ngách", "Sub_ID",
              "Số video/ngày", "Trạng thái", "View TB", "Số video tính", "Mốc sàng lọc", "Ghi chú"],
    "SAN_PHAM": ["Mã SP", "Tên sản phẩm", "Tên ngắn", "Ngách", "Giá", "HH gốc %", "HH Xtra %", "Tổng HH %",
                 "HH ước tính", "Đã bán", "Còn hàng", "Link gốc", "Điểm", "Từ khóa Rednote", "Ngày nhập",
                 "Lần dùng cuối", "Số lần dùng", "Trạng thái"],
    "NGUON_THEO_DOI": ["Link tài khoản Rednote", "Tên", "Ngách", "Bật", "Lần quét cuối", "Ghi chú"],
    "VIDEO_NGUON": ["Mã video", "Link Rednote", "Tiêu đề", "Tài khoản", "Ngách", "Mã SP", "Từ khóa",
                    "Lượt thích", "Ngày đăng gốc", "File gốc", "Thời lượng", "Trạng thái", "Ngày tìm"],
    "HANG_DOI": ["Mã bài", "Ngày", "Khung giờ", "Mã trang", "Tên trang", "Sub_ID", "Mã SP", "Sản phẩm",
                 "Giá", "Tổng HH %", "Mã video", "Nguồn", "Từ khóa", "File dựng", "Tiêu đề video",
                 "Lời bình", "Caption", "Link Sub_ID", "Bình luận link", "Duyệt đăng", "Trạng thái",
                 "Giờ đăng thực", "Link bài", "View", "Giờ đo view", "Duyệt gắn link", "Trạng thái link",
                 "Ghi chú"],
    "LINK_SUBID": ["Khóa", "Mã SP", "Sub_ID", "Link gốc", "Link rút gọn", "Ngày tạo"],
    "HIEU_QUA_SUBID": ["Khóa", "Ngày", "Sub_ID", "Click", "Đơn", "Doanh thu", "Hoa hồng", "Nguồn file"],
    "BAO_CAO": ["Ngày", "Kế hoạch", "Đã đăng", "Lỗi", "Thiếu video", "Click", "Đơn", "Hoa hồng ngày",
                "Hoa hồng tháng", "% mục tiêu", "Nội dung"],
    "NHAT_KY": ["Thời gian", "Bước", "Mức", "Nội dung"],
}
O_TICK = {"HANG_DOI": ["Duyệt đăng", "Duyệt gắn link"], "NGUON_THEO_DOI": ["Bật"]}


def _gia_tri(v):
    if isinstance(v, bool):
        return v
    if v is None:
        return ""
    return v


class KhoCucBo:
    """Mỗi tab là 1 file CSV (mở bằng Excel được) trong du_lieu/sheet_cuc_bo."""

    def __init__(self, thu_muc: Path | None = None):
        self.dir = thu_muc or DU_LIEU / "sheet_cuc_bo"
        self.dir.mkdir(parents=True, exist_ok=True)

    def _f(self, tab):
        return self.dir / f"{tab}.csv"

    def dam_bao_tab(self, tab, cot: list[str]):
        """Tạo tab (ví dụ tab theo ngày) nếu chưa có."""
        if not self._f(tab).exists():
            self._ghi(tab, cot, [])

    def ghi_lai(self, tab, cot: list[str], dong: list[dict], o_tick=(), rong=None, mau_nhom=()):
        """Ghi đè toàn bộ tab theo thứ tự mới (dùng cho tab sản phẩm theo ngày)."""
        self._ghi(tab, cot, dong)

    def _tieu_de(self, tab):
        f = self._f(tab)
        if not f.exists():
            return list(TAB[tab])
        with f.open(encoding="utf-8-sig", newline="") as fh:
            return next(csv.reader(fh), list(TAB[tab]))

    def khoi_tao(self):
        for tab, cot in TAB.items():
            if not self._f(tab).exists():
                self._ghi(tab, cot, [])
            else:
                cu = self._tieu_de(tab)
                thieu = [c for c in cot if c not in cu]
                if thieu:
                    self._ghi(tab, cu + thieu, self.doc(tab))

    def _ghi(self, tab, cot, dong):
        with self._f(tab).open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(cot)
            for d in dong:
                w.writerow([_chuoi(d.get(c, "")) for c in cot])

    def doc(self, tab) -> list[dict]:
        f = self._f(tab)
        if not f.exists():
            return []
        with f.open(encoding="utf-8-sig", newline="") as fh:
            kq = []
            for i, d in enumerate(csv.DictReader(fh)):
                d["_dong"] = i + 2
                kq.append(d)
            return kq

    def them(self, tab, dong: list[dict]):
        if not dong:
            return
        cot = self._tieu_de(tab)
        cu = self.doc(tab)
        self._ghi(tab, cot, cu + dong)

    def sua(self, tab, cot_khoa: str, thay_doi: dict):
        """thay_doi = {giá trị khóa: {cột: giá trị mới}}"""
        if not thay_doi:
            return
        cot = self._tieu_de(tab)
        dong = self.doc(tab)
        for d in dong:
            k = d.get(cot_khoa)
            if k in thay_doi:
                d.update(thay_doi[k])
        self._ghi(tab, cot, dong)


def _chuoi(v):
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    return v


class KhoGoogle:
    def __init__(self, sheet_id: str, file_khoa: Path):
        import gspread

        gc = gspread.service_account(filename=str(file_khoa))
        self.ss = gc.open_by_key(sheet_id)
        self._ws = {}
        self._td = {}

    def _bang(self, tab):
        if tab not in self._ws:
            self._ws[tab] = self.ss.worksheet(tab)
        return self._ws[tab]

    def _tieu_de(self, tab):
        if tab not in self._td:
            self._td[tab] = self._bang(tab).row_values(1)
        return self._td[tab]

    def khoi_tao(self):
        import gspread

        co_san = {w.title: w for w in self.ss.worksheets()}
        yeu_cau = []
        for tab, cot in TAB.items():
            if tab not in co_san:
                ws = self.ss.add_worksheet(title=tab, rows=2000, cols=max(len(cot), 26))
                ws.update(range_name="A1", values=[cot])
            else:
                ws = co_san[tab]
                cu = ws.row_values(1)
                thieu = [c for c in cot if c not in cu]
                if thieu:
                    ws.update(range_name=gspread.utils.rowcol_to_a1(1, len(cu) + 1), values=[thieu])
            self._ws[tab] = ws
            td = ws.row_values(1)
            self._td[tab] = td
            yeu_cau.append({"repeatCell": {
                "range": {"sheetId": ws.id, "startRowIndex": 0, "endRowIndex": 1},
                "cell": {"userEnteredFormat": {"textFormat": {"bold": True},
                                               "backgroundColor": {"red": 1, "green": 0.93, "blue": 0.8}}},
                "fields": "userEnteredFormat(textFormat,backgroundColor)"}})
            yeu_cau.append({"updateSheetProperties": {
                "properties": {"sheetId": ws.id, "gridProperties": {"frozenRowCount": 1}},
                "fields": "gridProperties.frozenRowCount"}})
            for c in O_TICK.get(tab, []):
                j = td.index(c)
                yeu_cau.append({"setDataValidation": {
                    "range": {"sheetId": ws.id, "startRowIndex": 1, "endRowIndex": 2000,
                              "startColumnIndex": j, "endColumnIndex": j + 1},
                    "rule": {"condition": {"type": "BOOLEAN"}}}})
        self.ss.batch_update({"requests": yeu_cau})

    def dam_bao_tab(self, tab, cot: list[str]):
        """Tạo tab (ví dụ tab theo ngày) nếu chưa có, đặt ở vị trí đầu tiên: mở Sheet là thấy ngay ngày mới nhất."""
        try:
            self._bang(tab)
            return
        except Exception:  # noqa: BLE001  (gspread.WorksheetNotFound)
            pass
        ws = self.ss.add_worksheet(title=tab, rows=1000, cols=max(len(cot), 12), index=0)
        ws.update(range_name="A1", values=[cot])
        self.ss.batch_update({"requests": [
            {"repeatCell": {"range": {"sheetId": ws.id, "startRowIndex": 0, "endRowIndex": 1},
                            "cell": {"userEnteredFormat": {"textFormat": {"bold": True},
                                                           "backgroundColor": {"red": 0.85, "green": 0.95, "blue": 0.85}}},
                            "fields": "userEnteredFormat(textFormat,backgroundColor)"}},
            {"updateSheetProperties": {"properties": {"sheetId": ws.id, "gridProperties": {"frozenRowCount": 1}},
                                       "fields": "gridProperties.frozenRowCount"}}]})
        self._ws[tab] = ws
        self._td[tab] = list(cot)

    def ghi_lai(self, tab, cot: list[str], dong: list[dict], o_tick=(), rong=None, mau_nhom=()):
        """Ghi đè toàn bộ tab theo thứ tự mới + ô tick, bộ lọc, độ rộng cột, cố định tiêu đề.
        mau_nhom: [(dòng đầu, dòng cuối, "RRGGBB")] tô nền 4 cột đầu theo nhóm ngách (dòng tính từ 0 = dòng dữ liệu đầu)."""
        ws = self._bang(tab)
        n = max(len(dong) + 50, 200)
        if ws.row_count < n + 1:
            ws.add_rows(n + 1 - ws.row_count)
        ws.clear()
        ws.update(range_name="A1", values=[cot] + [[_gia_tri(d.get(c, "")) for c in cot] for d in dong],
                  value_input_option="RAW")
        self._td[tab] = list(cot)
        yc = [{"clearBasicFilter": {"sheetId": ws.id}},
              {"setBasicFilter": {"filter": {"range": {"sheetId": ws.id, "startRowIndex": 0,
                                                       "endRowIndex": len(dong) + 1,
                                                       "startColumnIndex": 0, "endColumnIndex": len(cot)}}}},
              {"updateSheetProperties": {"properties": {"sheetId": ws.id, "gridProperties": {
                  "frozenRowCount": 1, "frozenColumnCount": 3}},
                  "fields": "gridProperties.frozenRowCount,gridProperties.frozenColumnCount"}}]
        def nen(r0, r1, hex6):
            return {"repeatCell": {"range": {"sheetId": ws.id, "startRowIndex": r0, "endRowIndex": r1,
                                             "startColumnIndex": 0, "endColumnIndex": 4},
                                   "cell": {"userEnteredFormat": {"backgroundColor": {
                                       "red": int(hex6[0:2], 16) / 255, "green": int(hex6[2:4], 16) / 255,
                                       "blue": int(hex6[4:6], 16) / 255}}},
                                   "fields": "userEnteredFormat.backgroundColor"}}
        yc.append(nen(1, n, "FFFFFF"))
        for c in ("Giá", "HH/đơn", "Đã bán"):
            if c in cot:
                j = cot.index(c)
                yc.append({"repeatCell": {"range": {"sheetId": ws.id, "startRowIndex": 1, "endRowIndex": n,
                                                    "startColumnIndex": j, "endColumnIndex": j + 1},
                                          "cell": {"userEnteredFormat": {"numberFormat": {"type": "NUMBER",
                                                                                          "pattern": "#,##0"}}},
                                          "fields": "userEnteredFormat.numberFormat"}})
        yc += [nen(a + 1, b + 1, m) for a, b, m in mau_nhom]
        for c in o_tick:
            j = cot.index(c)
            yc.append({"setDataValidation": {"range": {"sheetId": ws.id, "startRowIndex": 1, "endRowIndex": n,
                                                       "startColumnIndex": j, "endColumnIndex": j + 1},
                                             "rule": {"condition": {"type": "BOOLEAN"}}}})
        for c, w in (rong or {}).items():
            if c in cot:
                j = cot.index(c)
                yc.append({"updateDimensionProperties": {
                    "range": {"sheetId": ws.id, "dimension": "COLUMNS", "startIndex": j, "endIndex": j + 1},
                    "properties": {"pixelSize": w}, "fields": "pixelSize"}})
        self.ss.batch_update({"requests": yc})

    def doc(self, tab) -> list[dict]:
        gt = self._bang(tab).get_all_values()
        if not gt:
            return []
        td = gt[0]
        self._td[tab] = td
        kq = []
        for i, hang in enumerate(gt[1:]):
            if not any(str(x).strip() for x in hang):
                continue
            d = {c: (hang[j] if j < len(hang) else "") for j, c in enumerate(td) if c}
            d["_dong"] = i + 2
            kq.append(d)
        return kq

    def them(self, tab, dong: list[dict]):
        if not dong:
            return
        td = self._tieu_de(tab)
        self._bang(tab).append_rows([[_gia_tri(d.get(c, "")) for c in td] for d in dong],
                                    value_input_option="RAW", table_range="A1")

    def sua(self, tab, cot_khoa: str, thay_doi: dict):
        import gspread

        if not thay_doi:
            return
        # đọc lại để lấy đúng số dòng hiện tại (phòng khi người dùng chèn/xóa dòng)
        dong = self.doc(tab)
        td = self._td[tab]
        du_lieu = []
        for d in dong:
            k = d.get(cot_khoa)
            if k not in thay_doi:
                continue
            for c, v in thay_doi[k].items():
                if c in td:
                    du_lieu.append({"range": gspread.utils.rowcol_to_a1(d["_dong"], td.index(c) + 1),
                                    "values": [[_gia_tri(v)]]})
        for i in range(0, len(du_lieu), 400):
            self._bang(tab).batch_update(du_lieu[i:i + 400], value_input_option="RAW")


class KhoAppsScript:
    """Ghi Google Sheet qua Apps Script dán trong chính Sheet (không cần file khóa)."""

    def __init__(self, url: str, ma_bi_mat: str):
        from . import apps_script

        self._as = apps_script
        self.url, self.ma = url.strip(), ma_bi_mat
        self._td: dict[str, list[str]] = {}

    def _goi(self, lenh, **ts):
        return self._as.goi(self.url, self.ma, lenh, **ts)

    def _gt(self, v):
        return self._as.chu_an_toan(_gia_tri(v))

    def kiem_tra(self) -> str:
        return self._goi("kiem_tra")

    def khoi_tao(self):
        self._goi("khoi_tao", tab=TAB, o_tick=O_TICK)

    def dam_bao_tab(self, tab, cot: list[str]):
        self._goi("dam_bao_tab", tab=tab, cot=list(cot))
        self._td.setdefault(tab, list(cot))

    def ghi_lai(self, tab, cot: list[str], dong: list[dict], o_tick=(), rong=None, mau_nhom=()):
        self._goi("ghi_lai", tab=tab, cot=list(cot), dong=[[self._gt(d.get(c, "")) for c in cot] for d in dong],
                  o_tick=list(o_tick), rong=rong or {}, mau_nhom=[list(m) for m in mau_nhom])
        self._td[tab] = list(cot)

    def doc(self, tab) -> list[dict]:
        gt = self._goi("doc", tab=tab) or []
        if not gt:
            return []
        td = gt[0]
        self._td[tab] = td
        kq = []
        for i, hang in enumerate(gt[1:]):
            if not any(str(x).strip() for x in hang):
                continue
            d = {c: (hang[j] if j < len(hang) else "") for j, c in enumerate(td) if c}
            d["_dong"] = i + 2
            kq.append(d)
        return kq

    def them(self, tab, dong: list[dict]):
        if dong:
            self._goi("them", tab=tab, dong=[{c: self._gt(v) for c, v in d.items() if not c.startswith("_")}
                                             for d in dong])

    def sua(self, tab, cot_khoa: str, thay_doi: dict):
        if thay_doi:
            self._goi("sua", tab=tab, cot_khoa=cot_khoa,
                      thay_doi={str(k): {c: self._gt(v) for c, v in m.items()} for k, m in thay_doi.items()})


def mo_kho(cfg: dict):
    g = cfg["google_sheet"]
    if g.get("che_do_cuc_bo"):
        return KhoCucBo()
    if str(g.get("apps_script") or "").strip():
        if not g.get("ma_bi_mat"):
            raise RuntimeError("Thiếu mã bí mật Apps Script: bấm lại 'Lấy mã Apps Script' ở tab 'Cài đặt lần đầu'.")
        return KhoAppsScript(g["apps_script"], g["ma_bi_mat"])
    khoa = duong_dan(g["file_khoa"])
    if not khoa.exists():
        raise RuntimeError(
            "Chưa kết nối Google Sheet. Cách dễ nhất (không cần file khóa): tab 'Cài đặt lần đầu' → bấm "
            "'Lấy mã Apps Script' và làm theo hướng dẫn, rồi dán link Ứng dụng web vào ô 'Link Apps Script' → "
            "'1. Lưu cấu hình'. Nút 'Thử nhanh Rednote' và 'Gom video theo chủ đề' không cần Sheet.")
    if str(g.get("id", "")).startswith("SUA") or not str(g.get("id", "")).strip():
        raise RuntimeError("Chưa điền link Google Sheet ở tab 'Cài đặt lần đầu'.")
    return KhoGoogle(g["id"], khoa)
