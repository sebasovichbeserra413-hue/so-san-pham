"""Kết nối Google Sheet KHÔNG cần file khóa: dán 1 đoạn Apps Script vào chính Google Sheet của bạn.

Công cụ gửi dữ liệu tới "Ứng dụng web" của đoạn mã đó (kèm mã bí mật riêng), đoạn mã ghi vào Sheet.
"""
from __future__ import annotations

import json
import secrets
import urllib.error
import urllib.request

MA_NGUON = r"""// ===== Cầu nối Hệ thống Affiliate -> Google Sheet (dán nguyên đoạn này, không sửa) =====
const MA = '__MA_BI_MAT__';

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(60000);
  try {
    const y = JSON.parse(e.postData.contents);
    if (y.ma !== MA) return tra({loi: 'Sai mã bí mật: hãy bấm lại "Lấy mã Apps Script" và dán lại đoạn mã mới.'});
    const lenh = {kiem_tra, khoi_tao, dam_bao_tab, ghi_lai, doc, them, sua}[y.lenh];
    if (!lenh) return tra({loi: 'Lệnh không hỗ trợ: ' + y.lenh});
    const kq = lenh(SpreadsheetApp.getActiveSpreadsheet(), y);
    SpreadsheetApp.flush();
    return tra({kq: kq === undefined ? null : kq});
  } catch (err) {
    return tra({loi: String((err && err.message) || err)});
  } finally {
    lock.releaseLock();
  }
}

function doGet() { return tra({kq: 'Cầu nối đang chạy'}); }

function tra(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

function tieuDe(sh) {
  const n = sh.getLastColumn();
  return n ? sh.getRange(1, 1, 1, n).getDisplayValues()[0] : [];
}

function hopTick(sh, cot1, soDong) {
  const quy = SpreadsheetApp.newDataValidation().requireCheckbox().build();
  sh.getRange(2, cot1, soDong, 1).setDataValidation(quy);
}

function duDong(sh, n) {
  if (sh.getMaxRows() < n) sh.insertRowsAfter(sh.getMaxRows(), n - sh.getMaxRows());
}

function kiem_tra(ss) { return ss.getName(); }

function khoi_tao(ss, y) {
  Object.keys(y.tab).forEach(function (tab) {
    const cot = y.tab[tab];
    let sh = ss.getSheetByName(tab);
    if (!sh) {
      sh = ss.insertSheet(tab);
      sh.getRange(1, 1, 1, cot.length).setValues([cot]);
    } else {
      const cu = tieuDe(sh);
      const thieu = cot.filter(function (c) { return cu.indexOf(c) < 0; });
      if (thieu.length) sh.getRange(1, cu.length + 1, 1, thieu.length).setValues([thieu]);
    }
    const td = tieuDe(sh);
    sh.getRange(1, 1, 1, td.length).setFontWeight('bold').setBackground('#ffedcc');
    sh.setFrozenRows(1);
    duDong(sh, 2000);
    (y.o_tick[tab] || []).forEach(function (c) {
      const j = td.indexOf(c);
      if (j >= 0) hopTick(sh, j + 1, 1999);
    });
  });
}

function dam_bao_tab(ss, y) {
  if (ss.getSheetByName(y.tab)) return;
  const sh = ss.insertSheet(y.tab, 0);
  sh.getRange(1, 1, 1, y.cot.length).setValues([y.cot]).setFontWeight('bold').setBackground('#d9f2d9');
  sh.setFrozenRows(1);
}

function ghi_lai(ss, y) {
  let sh = ss.getSheetByName(y.tab);
  if (!sh) sh = ss.insertSheet(y.tab, 0);
  const cot = y.cot, dong = y.dong, n = Math.max(dong.length + 50, 200);
  if (sh.getFilter()) sh.getFilter().remove();
  sh.clear();
  sh.getRange(1, 1, sh.getMaxRows(), sh.getMaxColumns()).clearDataValidations();
  duDong(sh, n + 1);
  if (sh.getMaxColumns() < cot.length) sh.insertColumnsAfter(sh.getMaxColumns(), cot.length - sh.getMaxColumns());
  sh.getRange(1, 1, dong.length + 1, cot.length).setValues([cot].concat(dong));
  sh.getRange(1, 1, 1, cot.length).setFontWeight('bold').setBackground('#d9f2d9');
  sh.getRange(1, 1, dong.length + 1, cot.length).createFilter();
  sh.setFrozenRows(1);
  sh.setFrozenColumns(3);
  ['Giá', 'HH/đơn', 'Đã bán'].forEach(function (c) {
    const j = cot.indexOf(c);
    if (j >= 0) sh.getRange(2, j + 1, n, 1).setNumberFormat('#,##0');
  });
  (y.mau_nhom || []).forEach(function (m) {
    sh.getRange(m[0] + 2, 1, m[1] - m[0], 4).setBackground('#' + m[2]);
  });
  (y.o_tick || []).forEach(function (c) {
    const j = cot.indexOf(c);
    if (j >= 0) hopTick(sh, j + 1, n);
  });
  Object.keys(y.rong || {}).forEach(function (c) {
    const j = cot.indexOf(c);
    if (j >= 0) sh.setColumnWidth(j + 1, y.rong[c]);
  });
}

function doc(ss, y) {
  const sh = ss.getSheetByName(y.tab);
  if (!sh) throw new Error('Không có tab ' + y.tab + ' (bấm "3. Tạo các tab trên Sheet")');
  if (!sh.getLastRow() || !sh.getLastColumn()) return [];
  return sh.getRange(1, 1, sh.getLastRow(), sh.getLastColumn()).getDisplayValues();
}

function them(ss, y) {
  const sh = ss.getSheetByName(y.tab);
  const td = tieuDe(sh);
  const hang = y.dong.map(function (d) { return td.map(function (c) { return c in d ? d[c] : ''; }); });
  if (!hang.length) return;
  duDong(sh, sh.getLastRow() + hang.length);
  sh.getRange(sh.getLastRow() + 1, 1, hang.length, td.length).setValues(hang);
}

function sua(ss, y) {
  const sh = ss.getSheetByName(y.tab);
  if (!sh.getLastRow()) return 0;
  const gt = sh.getRange(1, 1, sh.getLastRow(), sh.getLastColumn()).getDisplayValues();
  const td = gt[0], k = td.indexOf(y.cot_khoa);
  if (k < 0) return 0;
  let dem = 0;
  for (let r = 1; r < gt.length; r++) {
    const doi = y.thay_doi[gt[r][k]];
    if (!doi) continue;
    Object.keys(doi).forEach(function (c) {
      const j = td.indexOf(c);
      if (j >= 0) { sh.getRange(r + 1, j + 1).setValue(doi[c]); dem++; }
    });
  }
  return dem;
}
"""


def tao_ma_bi_mat() -> str:
    return secrets.token_urlsafe(18)


def ma_nguon(ma_bi_mat: str) -> str:
    return MA_NGUON.replace("__MA_BI_MAT__", ma_bi_mat)


def chu_an_toan(v):
    """Google Sheet tự đổi chữ thành số/ngày/công thức ("01" -> 1, "2026-12-14" -> ngày, "=..." -> công thức).
    Thêm dấu ' phía trước (không hiện trên Sheet) để giữ nguyên chữ như khi ghi bằng file khóa."""
    if isinstance(v, bool) or v is None:
        return "" if v is None else v
    if isinstance(v, (int, float)):
        return v
    s = str(v)
    if s.upper() in ("TRUE", "FALSE"):
        return s.upper() == "TRUE"
    if s and s[0] in "=+-'0123456789.,/:@ \t":
        return "'" + s
    return s


class LoiAppsScript(RuntimeError):
    pass


def goi(url: str, ma_bi_mat: str, lenh: str, thoi_gian: int = 180, **tham_so):
    than = json.dumps({"ma": ma_bi_mat, "lenh": lenh, **tham_so}, ensure_ascii=False).encode("utf-8")
    yc = urllib.request.Request(url, data=than, method="POST",
                                headers={"Content-Type": "text/plain;charset=utf-8"})
    try:
        with urllib.request.urlopen(yc, timeout=thoi_gian) as r:
            chu = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raise LoiAppsScript(f"Apps Script trả lỗi HTTP {e.code}. Kiểm tra lại link Ứng dụng web (phải kết thúc bằng /exec).") from e
    except urllib.error.URLError as e:
        raise LoiAppsScript(f"Không gọi được Apps Script (mạng?): {e.reason}") from e
    try:
        j = json.loads(chu)
    except ValueError:
        raise LoiAppsScript("Apps Script không trả dữ liệu đúng. Thường do lúc Triển khai chưa chọn "
                            "'Người có quyền truy cập: Bất kỳ ai', hoặc dán nhầm link. Làm lại bước Triển khai.") from None
    if j.get("loi"):
        raise LoiAppsScript("Apps Script báo lỗi: " + str(j["loi"])[:300])
    return j.get("kq")
