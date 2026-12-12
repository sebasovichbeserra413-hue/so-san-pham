"""Shopee Affiliate Open API — tìm sản phẩm & tạo link rút gọn có Sub_ID mà KHÔNG cần đăng nhập web.

Cần App ID + Secret (đăng ký Open API trong Shopee Affiliate). Điền vào config.yaml:
    shopee:
      api: {app_id: "...", secret: "..."}
Ký mỗi yêu cầu bằng SHA256(app_id + timestamp + payload + secret) theo tài liệu Open API.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from datetime import date

from .shopee import cap_nhat_san_pham, lam_sach_link, rut_gon_ten
from .tu_khoa import sinh_tu_khoa

URL = "https://open-api.affiliate.shopee.vn/graphql"
SORT = {"lien_quan": 1, "ban_chay": 2, "hoa_hong": 5}

TRUONG_SP = ("itemId productName commissionRate sellerCommissionRate shopeeCommissionRate sales "
             "priceMin priceMax productLink offerLink shopName ratingStar imageUrl")


class LoiAPI(RuntimeError):
    pass


def chu_ky(app_id: str, ts: int, payload: str, secret: str) -> str:
    return hashlib.sha256(f"{app_id}{ts}{payload}{secret}".encode("utf-8")).hexdigest()


def _chuoi(s: str) -> str:
    """Chuỗi GraphQL an toàn (cùng quy tắc thoát ký tự với JSON)."""
    return json.dumps(str(s), ensure_ascii=True)


class ShopeeAPI:
    def __init__(self, app_id: str, secret: str, cho_giua_lan_goi: float = 0.6):
        self.app_id, self.secret = str(app_id).strip(), str(secret).strip()
        self.cho = cho_giua_lan_goi

    @classmethod
    def tu_cau_hinh(cls, cfg: dict) -> "ShopeeAPI | None":
        a = (cfg.get("shopee") or {}).get("api") or {}
        if a.get("app_id") and a.get("secret"):
            return cls(a["app_id"], a["secret"])
        return None

    def goi(self, query: str) -> dict:
        payload = json.dumps({"query": query}, separators=(",", ":"))
        ts = int(time.time())
        req = urllib.request.Request(URL, data=payload.encode("utf-8"), method="POST", headers={
            "Content-Type": "application/json",
            "Authorization": f"SHA256 Credential={self.app_id}, Timestamp={ts}, "
                             f"Signature={chu_ky(self.app_id, ts, payload, self.secret)}"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                j = json.loads(r.read().decode("utf-8"))
        except Exception as e:
            raise LoiAPI(f"không gọi được Shopee API: {e}") from e
        finally:
            time.sleep(self.cho)
        if j.get("errors"):
            raise LoiAPI(f"Shopee API báo lỗi: {j['errors'][0].get('message', j['errors'])}")
        return j.get("data") or {}

    def tim_san_pham(self, tu_khoa: str, sap_xep: str = "hoa_hong", trang: int = 1, so_luong: int = 50,
                     chi_xtra: bool = False) -> list[dict]:
        tham_so = f"keyword: {_chuoi(tu_khoa)}, sortType: {SORT[sap_xep]}, page: {int(trang)}, limit: {int(so_luong)}"
        if chi_xtra:
            tham_so += ", isAMSOffer: true"
        d = self.goi(f"{{ productOfferV2({tham_so}) {{ nodes {{ {TRUONG_SP} }} pageInfo {{ hasNextPage }} }} }}")
        return (d.get("productOfferV2") or {}).get("nodes") or []

    def link_ngan(self, link_goc: str, sub_ids: list[str]) -> str:
        subs = ", ".join(_chuoi(s) for s in sub_ids[:5])
        d = self.goi(f"mutation {{ generateShortLink(input: {{ originUrl: {_chuoi(link_goc)}, "
                     f"subIds: [{subs}] }}) {{ shortLink }} }}")
        link = (d.get("generateShortLink") or {}).get("shortLink") or ""
        if not link:
            raise LoiAPI("Shopee API không trả về link rút gọn")
        return link


def _so(v, mac_dinh=0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return mac_dinh


def _pt(v) -> float:
    """API trả tỷ lệ dạng '0.12' -> 12.0"""
    x = _so(v)
    return round(x * 100, 2) if 0 < x < 1 else round(x, 2)


def sang_dong_san_pham(n: dict, ngach: str) -> dict:
    tong = _pt(n.get("commissionRate"))
    xtra = _pt(n.get("sellerCommissionRate"))
    goc = _pt(n.get("shopeeCommissionRate")) or max(tong - xtra, 0)
    link = lam_sach_link(n.get("productLink") or "")
    ten = str(n.get("productName") or "").strip()
    return {
        "Mã SP": str(n.get("itemId") or ""), "Tên sản phẩm": ten, "Tên ngắn": rut_gon_ten(ten), "Ngách": ngach,
        "Giá": int(_so(n.get("priceMin"))), "HH gốc %": goc, "HH Xtra %": xtra, "Tổng HH %": tong or round(goc + xtra, 2),
        "Đã bán": int(_so(n.get("sales"))), "Còn hàng": True, "Link gốc": link,
        "Từ khóa Rednote": ", ".join(sinh_tu_khoa(ten, ngach)),
    }


def tim_theo_ngach(kho, cfg, nk, api: ShopeeAPI | None = None, ep: bool = False) -> int:
    """Tìm sản phẩm cho mọi ngách đang có Trang, theo bộ từ khóa trong cấu hình. Vài ngày làm mới 1 lần."""
    api = api or ShopeeAPI.tu_cau_hinh(cfg)
    if not api:
        return 0
    s = cfg["shopee"]
    gan_nhat = max((str(r.get("Ngày nhập", "")) for r in kho.doc("SAN_PHAM")), default="")
    if not ep and gan_nhat and (date.today() - date.fromisoformat(gan_nhat[:10])).days < int(s["nhac_cap_nhat_sau_ngay"]):
        return 0
    ngach_dung = {str(t.get("Ngách", "")).strip().upper() for t in kho.doc("TRANG")} & set(cfg["ngach"])
    moi: dict[str, dict] = {}
    for ngach in sorted(ngach_dung):
        for tk in (s.get("tu_khoa_tim") or {}).get(ngach, []):
            for sap_xep in ("hoa_hong", "ban_chay"):
                try:
                    ds = api.tim_san_pham(tk, sap_xep, so_luong=50, chi_xtra=bool((s.get("api") or {}).get("chi_lay_xtra")))
                except LoiAPI as e:
                    nk.loi("shopee_api", f"tìm '{tk}': {e}")
                    return cap_nhat_san_pham(kho, cfg, nk, moi)
                for n in ds:
                    sp = sang_dong_san_pham(n, ngach)
                    if sp["Mã SP"] and sp["Link gốc"]:
                        moi.setdefault(sp["Mã SP"], sp)
    nk.tin("shopee_api", f"Tìm qua API: {len(moi)} sản phẩm cho các ngách {', '.join(sorted(ngach_dung))}")
    return cap_nhat_san_pham(kho, cfg, nk, moi)


def tao_link_con_thieu(kho, cfg, nk, api: ShopeeAPI | None = None) -> int:
    """Tạo link rút gọn có Sub_ID cho mọi cặp sản phẩm đang dùng x Trang cùng ngách còn thiếu link."""
    from .link_hang_loat import _khoa
    from .shopee import tao_sub_id
    from .tienich import chuoi_gio

    api = api or ShopeeAPI.tu_cau_hinh(cfg)
    if not api:
        return 0
    co = {r["Khóa"] for r in kho.doc("LINK_SUBID") if r.get("Link rút gọn")}
    sp = [x for x in kho.doc("SAN_PHAM") if x.get("Trạng thái") == "ĐANG DÙNG"]
    them = []
    for t in kho.doc("TRANG"):
        luong, ngach = str(t.get("Luồng", "")).strip().upper(), str(t.get("Ngách", "")).strip().upper()
        if not str(t.get("Mã trang", "")).strip() or not luong or not ngach:
            continue
        sub = tao_sub_id(luong, ngach, t["Mã trang"])
        for x in sp:
            k = _khoa(x["Mã SP"], sub)
            if x.get("Ngách") != ngach or k in co:
                continue
            try:
                ln = api.link_ngan(x["Link gốc"], [sub])
            except LoiAPI as e:
                nk.loi("shopee_api", f"tạo link {x['Mã SP']} / {sub}: {e}")
                kho.them("LINK_SUBID", them)
                return len(them)
            co.add(k)
            them.append({"Khóa": k, "Mã SP": x["Mã SP"], "Sub_ID": sub, "Link gốc": x["Link gốc"],
                         "Link rút gọn": ln, "Ngày tạo": chuoi_gio()})
    kho.them("LINK_SUBID", them)
    if them:
        nk.tin("shopee_api", f"Tạo {len(them)} link rút gọn có Sub_ID qua API")
    return len(them)
