from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import CONF_MODE, CONF_NAME, DOMAIN, MODE_NATURGY


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    if entry.data.get(CONF_MODE, MODE_NATURGY) != MODE_NATURGY:
        return
    base_name = entry.data[CONF_NAME]
    async_add_entities([PdfInvoiceContractAlertSwitch(entry, base_name)])


class PdfInvoiceContractAlertSwitch(SwitchEntity, RestoreEntity):
    def __init__(self, entry: ConfigEntry, base_name: str) -> None:
        self._entry = entry
        self._base_name = base_name
        self._attr_name = f"{base_name} Aviso fin de contrato"
        self._attr_unique_id = f"{entry.entry_id}_aviso_fin_contrato"
        self._attr_icon = "mdi:bell-ring-outline"
        self._is_on = True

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
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None:
            self._is_on = last_state.state == "on"

    async def async_turn_on(self, **kwargs) -> None:
        self._is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        self._is_on = False
        self.async_write_ha_state()
