"""Data update coordinator for Shenzhen Gas."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ShenzhenGasAuthError, ShenzhenGasClient, ShenzhenGasError
from .const import UPDATE_INTERVAL_HOURS

_LOGGER = logging.getLogger(__name__)


class ShenzhenGasCoordinator(DataUpdateCoordinator[dict]):
    """Poll Shenzhen Gas mini-program API."""

    def __init__(self, hass: HomeAssistant, config: dict) -> None:
        session = async_get_clientsession(hass)
        self.client = ShenzhenGasClient(
            session,
            config["token"],
            config["cust_no"],
            config["account_channel_id"],
            config["code_id"],
        )
        super().__init__(
            hass,
            _LOGGER,
            name="shenzhen_gas",
            update_interval=timedelta(hours=UPDATE_INTERVAL_HOURS),
        )

    async def _async_update_data(self) -> dict:
        try:
            return await self.client.fetch_all()
        except ShenzhenGasAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ShenzhenGasError as err:
            raise UpdateFailed(str(err)) from err
