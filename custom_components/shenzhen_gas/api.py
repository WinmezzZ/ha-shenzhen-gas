"""Async API client for Shenzhen Gas WeChat mini-program (newcis endpoints).

适配九江/都昌使用深圳燃气系统的账户：
- token 通过公开的 client_credentials 自动获取并刷新（无需抓 token）
- 查询用 /api/newcis/gasBill/... 接口（深圳本部 /api/handle/... 接口对九江账户无效）
- CodeId 必填（小程序 openid），从抓包获取
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import json
from typing import Any

import aiohttp

from .const import BASE_URL, USER_AGENT, WX_APPID


class ShenzhenGasError(Exception):
    """Base error."""


class ShenzhenGasAuthError(ShenzhenGasError):
    """Token / CodeId problem."""


class ShenzhenGasClient:
    """Async client over the mini-program bearer-token API."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        code_id: str,
        cust_no: str,
        account_channel_id: str,
    ) -> None:
        self._session = session
        self.code_id = code_id
        self.cust_no = cust_no
        self.account_channel_id = account_channel_id
        self._token: str | None = None
        self._token_expires_at: datetime | None = None

    async def _get_token(self) -> str:
        """Fetch OAuth token via public client_credentials grant."""
        if self._token and self._token_expires_at and datetime.now() < self._token_expires_at:
            return self._token
        url = f"{BASE_URL}/api/auth/oauth/token"
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "ChannelTye": "WX_XCX",
            "accountChannelId": self.account_channel_id,
            "Referer": f"https://servicewechat.com/{WX_APPID}/355/page-frame.html",
            "User-Agent": USER_AGENT,
        }
        try:
            async with self._session.post(
                url,
                headers=headers,
                auth=aiohttp.BasicAuth("test", "test"),
                data={"grant_type": "client_credentials", "scope": "server"},
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                data = await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise ShenzhenGasError(f"Token request failed: {err}") from err
        token = data.get("access_token")
        if not token:
            raise ShenzhenGasAuthError(f"No access_token: {str(data)[:200]}")
        expires_in = int(data.get("expires_in") or 7200)
        self._token = token
        self._token_expires_at = datetime.now() + timedelta(seconds=max(expires_in - 300, 60))
        return token

    def _headers(self, token: str, header_num: int, body_len: int) -> dict[str, str]:
        return {
            "Host": "wechat.szgas.com.cn",
            "Connection": "keep-alive",
            "Content-Length": str(body_len),
            "HeaderNum": str(header_num),
            "ChannelTye": "WX_XCX",
            "content-type": "application/json",
            "Authorization": f"bearer {token}",
            "accountChannelId": self.account_channel_id,
            "CodeId": self.code_id,
            "Accept-Encoding": "gzip,compress,br,deflate",
            "User-Agent": USER_AGENT,
            "Referer": f"https://servicewechat.com/{WX_APPID}/355/page-frame.html",
        }

    async def _post(self, path: str, payload: dict[str, Any], header_num: int, retry: bool = True) -> dict[str, Any]:
        token = await self._get_token()
        url = f"{BASE_URL}{path}"
        body = json.dumps(payload, separators=(",", ":"))
        headers = self._headers(token, header_num, len(body))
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
        if code in (401, 403):
            if retry:
                self._token = None
                return await self._post(path, payload, header_num, retry=False)
            raise ShenzhenGasAuthError("Token expired")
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
