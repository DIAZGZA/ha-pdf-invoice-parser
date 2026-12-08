from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import CONF_MODE, CONF_NAME, DOMAIN, MODE_NATURGY

SWITCH_TYPES = [
    {
        "key": "aviso_fin_contrato",
        "name": "Aviso fin de contrato",
        "icon": "mdi:bell-ring-outline",
        "default": True,
    },
    {
        "key": "notificar_whatsapp",
        "name": "Avisar por WhatsApp",
        "icon": "mdi:whatsapp",
        "default": True,
    },
    {
        "key": "notificar_push",
        "name": "Avisar por Push móvil",
        "icon": "mdi:cellphone-message",
        "default": True,
    },
    {
        "key": "notificar_email",
        "name": "Avisar por Email",
        "icon": "mdi:email-alert",
        "default": False,
    },
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    if entry.data.get(CONF_MODE, MODE_NATURGY) != MODE_NATURGY:
        return

    base_name = entry.data[CONF_NAME]
    entities = [
        PdfInvoiceNotificationSwitch(entry, base_name, sw_def)
        for sw_def in SWITCH_TYPES
    ]
    async_add_entities(entities)


class PdfInvoiceNotificationSwitch(RestoreEntity, SwitchEntity):
    def __init__(
        self,
        entry: ConfigEntry,
        base_name: str,
        sw_def: dict[str, Any],
    ) -> None:
        self._entry = entry
        self._base_name = base_name
        self._key = sw_def["key"]
        self._attr_name = f"{base_name} {sw_def['name']}"
        self._attr_icon = sw_def["icon"]
        self._attr_unique_id = f"{entry.entry_id}_{self._key}"
        self._attr_is_on = sw_def["default"]

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._base_name,
            manufacturer="Naturgy / PDF Parser",
            model="Factura PDF Mensual",
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None:
            self._attr_is_on = last_state.state == "on"

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._attr_is_on = False
        self.async_write_ha_state()
