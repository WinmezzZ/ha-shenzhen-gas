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
    """Validate by fetching account data."""
    session = async_get_clientsession(hass)
    client = ShenzhenGasClient(
        session,
        data["code_id"],
        data.get("cust_no", DEFAULT_CUST_NO),
        data.get("account_channel_id", DEFAULT_ACCOUNT_CHANNEL_ID),
    )
    info = await client.fetch_all()
    return {"title": f"深圳燃气 {info.get('address') or info.get('customer_no')}", "info": info}


def _schema() -> vol.Schema:
    return vol.Schema(
        {
            vol.Required("code_id", default=DEFAULT_CODE_ID): str,
            vol.Optional("cust_no", default=DEFAULT_CUST_NO): str,
            vol.Optional("account_channel_id", default=DEFAULT_ACCOUNT_CHANNEL_ID): str,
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
                errors["base"] = "invalid_code"
            except ShenzhenGasError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error validating Shenzhen Gas")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(user_input.get("cust_no", DEFAULT_CUST_NO))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=result["title"], data=user_input)

        return self.async_show_form(
            step_id="user", data_schema=_schema(), errors=errors,
            description_placeholders={
                "hint": "填入深圳燃气小程序抓包请求头里的 CodeId；token 会自动获取并刷新",
            },
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> FlowResult:
        """Handle reauth when CodeId/token expires."""
        self._reauth_entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}
        entry = self._reauth_entry
        if user_input is not None:
            new_data = {
                "code_id": user_input["code_id"],
                "cust_no": entry.data.get("cust_no", DEFAULT_CUST_NO),
                "account_channel_id": entry.data.get("account_channel_id", DEFAULT_ACCOUNT_CHANNEL_ID),
            }
            try:
                await validate_input(self.hass, new_data)
            except ShenzhenGasAuthError:
                errors["base"] = "invalid_code"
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
            data_schema=vol.Schema({vol.Required("code_id", default=entry.data.get("code_id", "")): str}),
            errors=errors,
            description_placeholders={"hint": "CodeId 已失效，请重新抓包获取新的 CodeId"},
        )
