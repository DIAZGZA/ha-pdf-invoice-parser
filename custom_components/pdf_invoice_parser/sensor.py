from __future__ import annotations

from datetime import timedelta
import logging
import os
import re
from typing import Any

from pypdf import PdfReader

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_FILE_PATH,
    CONF_MODE,
    CONF_NAME,
    CONF_REGEX,
    CONF_UNIT,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
    MODE_NATURGY,
    NATURGY_SENSORS,
)

_LOGGER = logging.getLogger(__name__)
SCAN_INTERVAL = timedelta(minutes=DEFAULT_SCAN_INTERVAL_MINUTES)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Crea las entidades sensor a partir del Config Entry."""
    mode = entry.data.get(CONF_MODE, MODE_NATURGY)
    device_name = entry.data[CONF_NAME]
    file_path = entry.data[CONF_FILE_PATH]

    entities: list[PdfInvoiceSensor] = []

    if mode == MODE_NATURGY:
        for sensor_def in NATURGY_SENSORS:
            entities.append(
                PdfInvoiceSensor(
                    hass=hass,
                    entry=entry,
                    device_name=device_name,
                    sensor_name=f"{device_name} - {sensor_def['name']}",
                    unique_suffix=sensor_def["key"],
                    file_path=file_path,
                    regex=sensor_def["regex"],
                    unit=sensor_def["unit_of_measurement"],
                    icon=sensor_def["icon"],
                )
            )
    else:
        entities.append(
            PdfInvoiceSensor(
                hass=hass,
                entry=entry,
                device_name=device_name,
                sensor_name=device_name,
                unique_suffix="custom",
                file_path=file_path,
                regex=entry.data[CONF_REGEX],
                unit=entry.data.get(CONF_UNIT) or None,
                icon="mdi:file-pdf-box",
            )
        )

    async_add_entities(entities, update_before_add=True)


class PdfInvoiceSensor(SensorEntity):
    """Representación de un dato extraído de una factura PDF."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        device_name: str,
        sensor_name: str,
        unique_suffix: str,
        file_path: str,
        regex: str,
        unit: str | None,
        icon: str,
    ) -> None:
        self.hass = hass
        self._entry = entry
        self._attr_name = sensor_name
        self._file_path = file_path
        self._regex = regex
        self._attr_native_unit_of_measurement = unit
        self._attr_unique_id = f"{entry.entry_id}_{unique_suffix}"
        self._attr_icon = icon
        self._attr_native_value = None
        self._extra_attrs: dict[str, Any] = {
            "file_path": self._file_path,
            "last_error": None,
        }
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=device_name,
            manufacturer="PDF Invoice Parser",
            model="Naturgy PDF"
            if entry.data.get(CONF_MODE) == MODE_NATURGY
            else "Custom PDF",
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return self._extra_attrs

    def _parse_pdf(self) -> tuple[float | str | None, str | None]:
        """Lee el PDF en un hilo secundario para no bloquear Home Assistant."""
        if not os.path.exists(self._file_path):
            _LOGGER.warning("Archivo PDF no encontrado: %s", self._file_path)
            return None, "Archivo no encontrado"

        try:
            reader = PdfReader(self._file_path)
            full_text = "\n".join(page.extract_text() or "" for page in reader.pages)

            match = re.search(self._regex, full_text, re.IGNORECASE | re.MULTILINE)
            if not match:
                _LOGGER.debug(
                    "Patrón '%s' no encontrado en %s", self._regex, self._file_path
                )
                return None, "Patrón no encontrado"

            raw_value = match.group(1).strip()
            # Convierte formato numérico español/europeo con soporte para negativos (-1.234,56 -> -1234.56)
            if re.match(r"^-?[0-9.,]+$", raw_value):
                if "," in raw_value and "." in raw_value:
                    clean_number = raw_value.replace(".", "").replace(",", ".")
                elif "," in raw_value:
                    clean_number = raw_value.replace(",", ".")
                else:
                    clean_number = raw_value
                try:
                    return float(clean_number), None
                except ValueError:
                    return raw_value, None

            return raw_value, None

        except Exception as err:
            _LOGGER.error("Error procesando el PDF %s: %s", self._file_path, err)
            return None, str(err)

    async def async_update(self) -> None:
        """Actualiza el estado del sensor de forma asíncrona."""
        value, error = await self.hass.async_add_executor_job(self._parse_pdf)
        self._attr_native_value = value
        self._extra_attrs["last_error"] = error
