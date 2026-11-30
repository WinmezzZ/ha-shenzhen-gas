"""Async API client for Shenzhen Gas WeChat mini-program."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import aiohttp

from .const import BASE_URL, USER_AGENT, WX_APPID


class ShenzhenGasError(Exception):
    """Base error."""


class ShenzhenGasAuthError(ShenzhenGasError):
    """Token expired / invalid (401)."""


class ShenzhenGasClient:
    """Async client over the mini-program bearer-token API."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        token: str,
        cust_no: str,
        account_channel_id: str,
        code_id: str,
    ) -> None:
        self._session = session
        self.token = token
        self.cust_no = cust_no
        self.account_channel_id = account_channel_id
        self.code_id = code_id

    def _headers(self, header_num: int, body_len: int) -> dict[str, str]:
        return {
            "Host": "wechat.szgas.com.cn",
            "Connection": "keep-alive",
            "Content-Length": str(body_len),
            "HeaderNum": str(header_num),
            "ChannelTye": "WX_XCX",
            "content-type": "application/json",
            "Authorization": f"bearer {self.token}",
            "accountChannelId": self.account_channel_id,
            "CodeId": self.code_id,
            "Accept-Encoding": "gzip,compress,br,deflate",
            "User-Agent": USER_AGENT,
            "Referer": f"https://servicewechat.com/{WX_APPID}/355/page-frame.html",
        }

    async def _post(self, path: str, payload: dict[str, Any], header_num: int) -> dict[str, Any]:
        url = f"{BASE_URL}{path}"
        body = json.dumps(payload, separators=(",", ":"))
        headers = self._headers(header_num, len(body))
        for attempt in range(3):
            try:
                async with self._session.post(
                    url, data=body.encode(), headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as resp:
                    data = await resp.json(content_type=None)
                break
            except (aiohttp.ClientError, asyncio.TimeoutError) as err:
                if attempt == 2:
                    raise ShenzhenGasError(f"Request failed: {err}") from err
                await asyncio.sleep(2)

        if not isinstance(data, dict) or "code" not in data:
            raise ShenzhenGasError(f"Unexpected response from {path}: {str(data)[:200]}")
        code = data["code"]
        if code in (401, 403) or "authenticate" in str(data.get("msg", "")).lower():
            raise ShenzhenGasAuthError("Token expired or invalid")
        if code != 0:
            raise ShenzhenGasError(f"API error {path}: code={code} msg={data.get('msg')}")
        return data.get("data")

    async def fetch_all(self) -> dict[str, Any]:
        """Fetch arrears + bill info in one go."""
        ar = await self._post(
            "/api/newcis/gasBill/getArrearsDetails",
            {"ccbCustNo": self.cust_no, "isPrepaid": "true"},
            6,
        )
        bi = await self._post(
            "/api/newcis/gasBill/getGasBillInfo",
            {"ccbCustNo": self.cust_no, "type": 1},
            5,
        )
        ar = ar or {}
        out = (bi or {}).get("output") or {}

        balance = 0.0
        for rm in ar.get("rmList") or []:
            try:
                balance += float(rm.get("remainAmt", 0) or 0)
            except (TypeError, ValueError):
                pass

        arrears = ar.get("arrearList") or []
        owe = len(arrears) > 0

        current_fee = 0.0
        for b in out.get("billList") or []:
            try:
                current_fee += float(b.get("curAmt", 0) or 0)
            except (TypeError, ValueError):
                pass

        return {
            "entity": out.get("entityName", ""),
            "address": out.get("address", ""),
            "customer_no": self.cust_no,
            "phone": out.get("phoneNbr", ""),
            "balance": round(balance, 2),
            "current_fee": round(current_fee, 2),
            "owe_status": "欠费" if owe else "未欠费",
            "city": "九江",
            "arrears_detail": ar,
            "bill_detail": out,
        }
