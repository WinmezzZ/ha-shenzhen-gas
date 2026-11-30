"""Config flow (with reauth) for Shenzhen Gas."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import ShenzhenGasAuthError, ShenzhenGasClient, ShenzhenGasError
from .const import (
    DEFAULT_ACCOUNT_CHANNEL_ID,
    DEFAULT_CODE_ID,
    DEFAULT_CUST_NO,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


async def validate_input(hass: HomeAssistant, data: dict[str, Any]) -> dict[str, Any]:
    """Validate token by fetching account data."""
    session = async_get_clientsession(hass)
    client = ShenzhenGasClient(
        session,
        data["token"],
        data["cust_no"],
        data["account_channel_id"],
        data["code_id"],
    )
    info = await client.fetch_all()
    return {"title": f"深圳燃气 {info.get('address') or info.get('customer_no')}", "info": info}


DATA_SCHEMA = vol.Schema(
    {
        vol.Required("token"): str,
        vol.Required("cust_no", default=DEFAULT_CUST_NO): str,
        vol.Optional("account_channel_id", default=DEFAULT_ACCOUNT_CHANNEL_ID): str,
        vol.Optional("code_id", default=DEFAULT_CODE_ID): str,
    }
)


class ShenzhenGasConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for Shenzhen Gas."""

    VERSION = 1
    _reauth_entry: config_entries.ConfigEntry | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                result = await validate_input(self.hass, user_input)
            except ShenzhenGasAuthError:
                errors["base"] = "invalid_token"
            except ShenzhenGasError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error validating Shenzhen Gas")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(user_input["cust_no"])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=result["title"], data=user_input)

        return self.async_show_form(
            step_id="user", data_schema=DATA_SCHEMA, errors=errors,
            description_placeholders={
                "hint": "在微信深圳燃气小程序抓包获取 Authorization bearer token",
            },
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> FlowResult:
        """Handle reauth when token expires."""
        self._reauth_entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}
        entry = self._reauth_entry
        if user_input is not None:
            new_data = {
                "token": user_input["token"],
                "cust_no": entry.data["cust_no"],
                "account_channel_id": entry.data.get("account_channel_id", DEFAULT_ACCOUNT_CHANNEL_ID),
                "code_id": entry.data.get("code_id", DEFAULT_CODE_ID),
            }
            try:
                await validate_input(self.hass, new_data)
            except ShenzhenGasAuthError:
                errors["base"] = "invalid_token"
            except ShenzhenGasError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error in reauth")
                errors["base"] = "unknown"
            else:
                self.hass.config_entries.async_update_entry(entry, data=new_data)
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reauth_successful")

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required("token"): str}),
            errors=errors,
            description_placeholders={"hint": "token 已失效，请重新抓包获取新的 bearer token"},
        )
