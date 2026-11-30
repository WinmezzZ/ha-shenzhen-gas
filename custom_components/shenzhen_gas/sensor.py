"""Sensor platform for Shenzhen Gas."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ShenzhenGasCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors from a config entry."""
    coordinator: ShenzhenGasCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            ShenzhenGasBalanceSensor(coordinator, entry),
            ShenzhenGasFeeSensor(coordinator, entry),
            ShenzhenGasOweSensor(coordinator, entry),
            ShenzhenGasInfoSensor(coordinator, entry),
        ]
    )


class ShenzhenGasEntity(CoordinatorEntity[ShenzhenGasCoordinator], SensorEntity):
    """Base entity."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ShenzhenGasCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        data = coordinator.data or {}
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"深圳燃气 {data.get('address') or data.get('customer_no', '')}",
            manufacturer="深圳燃气集团",
            model=f"客户编号 {entry.data['cust_no']}",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and bool(self.coordinator.data)


class ShenzhenGasBalanceSensor(ShenzhenGasEntity):
    """账户余额（预存款）。"""

    _attr_translation_key = "balance"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_state_class = SensorStateClass.TOTAL

    def __init__(self, coordinator: ShenzhenGasCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_balance"

    @property
    def native_value(self) -> float | None:
        return (self.coordinator.data or {}).get("balance")

    @property
    def native_unit_of_measurement(self) -> str:
        return "CNY"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data or {}
        ar = d.get("arrears_detail") or {}
        return {
            "预存款": [
                f"{x.get('saType', '')} {x.get('remainAmt', '')}"
                for x in (ar.get("rmList") or [])
            ],
        }


class ShenzhenGasFeeSensor(ShenzhenGasEntity):
    """本期气费。"""

    _attr_translation_key = "current_fee"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_state_class = SensorStateClass.TOTAL

    def __init__(self, coordinator: ShenzhenGasCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_current_fee"

    @property
    def native_value(self) -> float | None:
        return (self.coordinator.data or {}).get("current_fee")

    @property
    def native_unit_of_measurement(self) -> str:
        return "CNY"


class ShenzhenGasOweSensor(ShenzhenGasEntity):
    """欠费状态。"""

    _attr_translation_key = "owe_status"

    def __init__(self, coordinator: ShenzhenGasCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_owe_status"

    @property
    def native_value(self) -> str | None:
        return (self.coordinator.data or {}).get("owe_status")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data or {}
        ar = d.get("arrears_detail") or {}
        return {"欠费明细": ar.get("arrearList") or []}


class ShenzhenGasInfoSensor(ShenzhenGasEntity):
    """账户信息。"""

    _attr_translation_key = "info"

    def __init__(self, coordinator: ShenzhenGasCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_info"

    @property
    def native_value(self) -> str | None:
        return (self.coordinator.data or {}).get("address")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data or {}
        return {
            "户名": d.get("entity"),
            "地址": d.get("address"),
            "客户编号": d.get("customer_no"),
            "手机号": d.get("phone"),
            "城市": d.get("city"),
        }
