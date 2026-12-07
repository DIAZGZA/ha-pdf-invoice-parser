"""Switch platform for PDF Invoice Parser (contract expiration reminder toggle)."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import (
    ATTR_REMINDER_ENABLED,
    CONF_MODE,
    CONF_NAME,
    DOMAIN,
    MODE_NATURGY,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the contract reminder switch entity."""
    if entry.data.get(CONF_MODE, MODE_NATURGY) != MODE_NATURGY:
        return

    base_name = entry.data[CONF_NAME]
    async_add_entities([PdfInvoiceContractReminderSwitch(hass, entry, base_name)])


class PdfInvoiceContractReminderSwitch(RestoreEntity, SwitchEntity):
    """Switch to enable or disable 30-day contract expiration alerts."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        base_name: str,
    ) -> None:
        self.hass = hass
        self._entry = entry
        self._base_name = base_name
        self._attr_name = f"{base_name} Aviso fin de contrato"
        self._attr_unique_id = f"{entry.entry_id}_aviso_fin_contrato"
        self._attr_icon = "mdi:bell-ring-outline"
        self._is_on: bool = True

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._base_name,
            manufacturer="Naturgy / PDF Parser",
            model="Factura PDF Mensual",
        )

    @property
    def is_on(self) -> bool:
        return self._is_on

    async def async_added_to_hass(self) -> None:
        """Restore previous toggle state on startup."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None:
            self._is_on = last_state.state == "on"
        self._sync_to_hass_data()

    def _sync_to_hass_data(self) -> None:
        self.hass.data.setdefault(DOMAIN, {})
        entry_data = self.hass.data[DOMAIN].setdefault(self._entry.entry_id, {})
        entry_data[ATTR_REMINDER_ENABLED] = self._is_on

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable contract expiration alerts."""
        self._is_on = True
        self._sync_to_hass_data()
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable contract expiration alerts."""
        self._is_on = False
        self._sync_to_hass_data()
        self.async_write_ha_state()
