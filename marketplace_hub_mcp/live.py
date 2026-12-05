"""Read-only direct marketplace adapters. Token renewal remains an operator task."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from datetime import datetime, timezone

import requests

from .core import ProviderError


class LiveProvider:
    def __init__(self, channel: str):
        self.channel = channel
        keys = {"shopee": ["SHOPEE_PARTNER_ID","SHOPEE_PARTNER_KEY","SHOPEE_SHOP_ID","SHOPEE_ACCESS_TOKEN"], "tiktok_shop": ["TIKTOK_APP_KEY","TIKTOK_APP_SECRET","TIKTOK_SHOP_CIPHER","TIKTOK_ACCESS_TOKEN"]}[channel]
        missing = [k for k in keys if not os.getenv(k) or os.getenv(k, "").startswith("<")]
        if missing: raise ValueError("Missing LIVE variables: " + ", ".join(missing))
        self.config = {k: os.environ[k] for k in keys}

    def _request(self, method: str, path: str, params: dict, body: dict | None = None) -> dict:
        timestamp = int(time.time())
        body_bytes = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode("utf-8") if body is not None else None
        if self.channel == "shopee":
            c = self.config; base = f"{c['SHOPEE_PARTNER_ID']}{path}{timestamp}{c['SHOPEE_ACCESS_TOKEN']}{c['SHOPEE_SHOP_ID']}"
            sign = hmac.new(c["SHOPEE_PARTNER_KEY"].encode(), base.encode(), hashlib.sha256).hexdigest()
            params = {**params, "partner_id": c["SHOPEE_PARTNER_ID"], "shop_id": c["SHOPEE_SHOP_ID"], "timestamp": timestamp, "access_token": c["SHOPEE_ACCESS_TOKEN"], "sign": sign}
            host = "https://partner.shopeemobile.com"; headers = {}
        else:
            c = self.config; params = {**params, "app_key": c["TIKTOK_APP_KEY"], "shop_cipher": c["TIKTOK_SHOP_CIPHER"], "timestamp": timestamp}
            encoded_body = body_bytes.decode("utf-8") if body_bytes is not None else ""
            base = path + "".join(k + str(v) for k, v in sorted(params.items())) + encoded_body
            secret = c["TIKTOK_APP_SECRET"]
            params["sign"] = hmac.new(secret.encode(), (secret + base + secret).encode(), hashlib.sha256).hexdigest()
            host = "https://open-api.tiktokglobalshop.com"; headers = {"x-tts-access-token": c["TIKTOK_ACCESS_TOKEN"], "Content-Type": "application/json"}
        for attempt in range(3):
            try:
                response = requests.request(method, host + path, params=params, data=body_bytes,
                    headers=headers, timeout=(5, 20), allow_redirects=False)
                if response.status_code in (401, 403): raise ProviderError("LIVE authentication failed; renew the configured store token")
                if 300 <= response.status_code < 400: raise ProviderError("LIVE provider redirect rejected")
                if response.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(.25 * (2 ** attempt)); continue
                if not response.ok: raise ProviderError(f"LIVE {self.channel} API failed (HTTP {response.status_code})")
                try: data = response.json()
                except ValueError as exc: raise ProviderError(f"LIVE {self.channel} returned invalid JSON") from exc
                break
            except requests.RequestException as exc:
                if attempt < 2:
                    time.sleep(.25 * (2 ** attempt)); continue
                raise ProviderError(f"LIVE {self.channel} network request failed") from exc
        if not isinstance(data, dict): raise ProviderError(f"LIVE {self.channel} returned an unexpected response")
        if data.get("error") or (self.channel == "tiktok_shop" and data.get("code") not in (None, 0)):
            raise ProviderError(f"LIVE {self.channel} API rejected the request; check authorization and scopes")
        return data

    def _section(self, data: dict, name: str, required: str) -> dict:
        """Reject incomplete provider envelopes before normalization."""
        section = data.get(name)
        if not isinstance(section, dict) or not isinstance(section.get(required), list):
            raise ProviderError(f"LIVE {self.channel} returned an incomplete {name} response")
        return section

    def orders(self, start: str | None, end: str | None, cursor: str | None, limit: int) -> dict:
        now = int(time.time())
        ending = int(datetime.fromisoformat(end).replace(hour=23, minute=59, second=59, tzinfo=timezone.utc).timestamp()) if end else now
        beginning = int(datetime.fromisoformat(start).replace(tzinfo=timezone.utc).timestamp()) if start else ending - 14*86400
        if self.channel == "shopee":
            try:
                state = json.loads(cursor) if cursor else {"from": beginning, "page": ""}
                window_from = int(state["from"])
                page_cursor = str(state["page"])
                if window_from < beginning or window_from > ending: raise ValueError()
            except (ValueError, TypeError, KeyError) as exc: raise ProviderError("invalid Shopee order cursor") from exc
            window_to = min(window_from + 15*86400 - 1, ending)
            params = {"time_range_field":"create_time","time_from":window_from,"time_to":window_to,"page_size":min(limit,50)}
            if page_cursor: params["cursor"] = page_cursor
            data = self._section(self._request("GET", "/api/v2/order/get_order_list", params), "response", "order_list")
            raw = data.get("order_list", [])
            if data.get("more"):
                if not data.get("next_cursor"): raise ProviderError("Shopee order page has no continuation cursor")
                next_cursor = json.dumps({"from": window_from, "page": data["next_cursor"]})
            elif window_to < ending:
                next_cursor = json.dumps({"from": window_to + 1, "page": ""})
            else: next_cursor = None
            ids = [str(o["order_sn"]) for o in raw if o.get("order_sn")]
            if ids:
                detail = self._section(self._request("GET", "/api/v2/order/get_order_detail", {"order_sn_list": ",".join(ids), "response_optional_fields": "total_amount,currency,order_status"}), "response", "order_list")
                details = {str(o.get("order_sn")):o for o in detail.get("order_list", [])}
            else: details = {}
            items = []
            for o in raw:
                d = details.get(str(o.get("order_sn")), {})
                amount = d.get("total_amount", o.get("total_amount"))
                items.append({"channel":self.channel,"id":str(o.get("order_sn", "")),"status":normalize(d.get("order_status") or o.get("order_status")),"date":datetime.fromtimestamp(o.get("create_time",0),timezone.utc).date().isoformat(),"currency":d.get("currency") or o.get("currency"),"amount":str(amount) if amount is not None else None})
        else:
            data = self._section(self._request("POST", "/order/202309/orders/search", {"page_size":min(limit,50),"page_token":cursor or ""}, {"create_time_ge":beginning,"create_time_lt":ending+1}), "data", "orders")
            raw = data.get("orders", []); next_cursor = data.get("next_page_token") or None
            items = [{"channel":self.channel,"id":str(o.get("id", "")),"status":normalize(o.get("status")),"date":datetime.fromtimestamp(o.get("create_time",0),timezone.utc).date().isoformat(),"currency":(o.get("payment") or {}).get("currency"),"amount":str((o.get("payment") or {}).get("total_amount")) if (o.get("payment") or {}).get("total_amount") is not None else None} for o in raw]
        return {"items":items,"next_cursor":next_cursor}

    def inventory(self, sku: str | None, cursor: str | None, limit: int) -> dict:
        if self.channel == "shopee":
            try:
                state = json.loads(cursor) if cursor else {"offset":0,"skip":0}
                offset, skip = int(state["offset"]), int(state["skip"])
                if offset < 0 or skip < 0: raise ValueError()
            except (ValueError, TypeError, KeyError) as exc: raise ProviderError("invalid Shopee inventory cursor") from exc
            items = []; next_cursor = None
            for _ in range(1000):
                data = self._section(self._request("GET", "/api/v2/product/get_item_list", {"offset":offset,"page_size":1,"item_status":"NORMAL"}), "response", "item")
                products = data["item"]
                if not products: break
                item_id = products[0].get("item_id")
                if item_id is None: raise ProviderError("LIVE shopee returned product without item ID")
                models = self._section(self._request("GET", "/api/v2/product/get_model_list", {"item_id":item_id}), "response", "model")["model"]
                variants = []
                for model in models:
                    seller_sku = model.get("model_sku") or str(model.get("model_id", ""))
                    for stock in model.get("seller_stock") or [{}]:
                        variants.append({"channel":self.channel,"sku":str(seller_sku),"warehouse":str(stock["location_id"]) if stock.get("location_id") is not None else None,"quantity":stock.get("stock")})
                variants = [v for v in variants if not sku or v["sku"] == sku]
                if skip > len(variants): raise ProviderError("stale Shopee inventory cursor")
                available = variants[skip:]
                take = min(limit - len(items), len(available))
                items.extend(available[:take])
                if skip + take < len(variants):
                    next_cursor = json.dumps({"offset":offset,"skip":skip+take}); break
                offset = int(data.get("next_offset", offset+1))
                skip = 0
                if not data.get("has_next_page"): break
                if len(items) == limit:
                    next_cursor = json.dumps({"offset":offset,"skip":0}); break
            else: raise ProviderError("Shopee inventory scan exceeded safety bound")
        else:
            try:
                state = json.loads(cursor) if cursor else {"page":"","skip":0}
                page_token, skip = str(state["page"]), int(state["skip"])
                if skip < 0: raise ValueError()
            except (ValueError, TypeError, KeyError) as exc: raise ProviderError("invalid TikTok inventory cursor") from exc
            items = []; next_cursor = None
            for _ in range(1000):
                params = {"page_size":1}
                if page_token: params["page_token"] = page_token
                data = self._section(self._request("POST", "/product/202309/products/search", params, {}), "data", "products")
                products = data["products"]
                variants = []
                for product in products:
                    for variant in product.get("skus", []):
                        for stock in variant.get("inventory") or [{}]:
                            variants.append({"channel":self.channel,"sku":str(variant.get("seller_sku") or variant.get("id")),"warehouse":stock.get("warehouse_id"),"quantity":stock.get("quantity")})
                variants = [v for v in variants if not sku or v["sku"] == sku]
                if skip > len(variants): raise ProviderError("stale TikTok inventory cursor")
                available = variants[skip:]
                take = min(limit - len(items), len(available))
                items.extend(available[:take])
                if skip + take < len(variants):
                    next_cursor = json.dumps({"page":page_token,"skip":skip+take}); break
                following = data.get("next_page_token") or None
                if not following: break
                if following == page_token: raise ProviderError("TikTok inventory page token repeated")
                page_token, skip = following, 0
                if len(items) == limit:
                    next_cursor = json.dumps({"page":page_token,"skip":0}); break
            else: raise ProviderError("TikTok inventory scan exceeded safety bound")
        return {"items":items,"next_cursor":next_cursor}

def normalize(status: str | None) -> str:
    s = (status or "").upper()
    if s in ("CANCELLED", "IN_CANCEL"): return "cancelled"
    if "REFUND" in s: return "refunded"
    if s in ("UNPAID", "TO_PAY"): return "unpaid"
    if s in ("COMPLETED", "DELIVERED"): return "completed"
    return "paid" if s in ("READY_TO_SHIP", "AWAITING_SHIPMENT", "SHIPPED", "IN_TRANSIT", "PROCESSED") else "unknown"

class ShopeeProvider(LiveProvider):
    """Shopee read adapter."""

class TikTokProvider(LiveProvider):
    """TikTok Shop read adapter."""
