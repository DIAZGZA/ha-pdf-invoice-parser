from __future__ import annotations

import csv
from datetime import datetime, timedelta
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
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
)

from .const import (
    CONF_DATE_REGEX,
    CONF_FILE_PATH,
    CONF_MODE,
    CONF_NAME,
    CONF_REGEX,
    CONF_UNIT,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
    MODE_NATURGY,
    NATURGY_SENSORS,
    STORAGE_VERSION,
)

_LOGGER = logging.getLogger(__name__)


def _parse_number(raw_value: str) -> float | str:
    raw_value = raw_value.strip()
    if re.match(r"^-?[0-9.,]+$", raw_value):
        if "," in raw_value and "." in raw_value:
            clean = raw_value.replace(".", "").replace(",", ".")
        elif "," in raw_value:
            clean = raw_value.replace(",", ".")
        else:
            clean = raw_value
        try:
            return float(clean)
        except ValueError:
            return raw_value
    return raw_value


def _extract_month_key(full_text: str, custom_date_regex: str | None = None) -> str:
    # 1. Custom date regex if provided (expects MM/YYYY or YYYY-MM)
    if custom_date_regex:
        m = re.search(custom_date_regex, full_text, re.IGNORECASE)
        if m:
            found = m.group(1).strip()
            m_my = re.match(r"^([0-9]{2})/([0-9]{4})$", found)
            if m_my:
                return f"{m_my.group(2)}-{m_my.group(1)}"
            m_dmy = re.match(r"^[0-9]{2}/([0-9]{2})/([0-9]{4})$", found)
            if m_dmy:
                return f"{m_dmy.group(2)}-{m_dmy.group(1)}"
            if re.match(r"^[0-9]{4}-[0-9]{2}$", found):
                return found

    # 2. Naturgy billing period: "del 01/10/2026 al 31/10/2026" -> "2026-10"
    m_period = re.search(
        r"del\s+[0-9]{2}/([0-9]{2})/([0-9]{4})\s+al\s+[0-9]{2}/([0-9]{2})/([0-9]{4})",
        full_text,
        re.IGNORECASE,
    )
    if m_period:
        return f"{m_period.group(2)}-{m_period.group(1)}"

    # 3. Fallback to issue date: "Fecha de emisión: 06/11/2026"
    m_issue = re.search(
        r"Fecha de emisión:\s*[0-9]{2}/([0-9]{2})/([0-9]{4})",
        full_text,
        re.IGNORECASE,
    )
    if m_issue:
        return f"{m_issue.group(2)}-{m_issue.group(1)}"

    # 4. Fallback to any DD/MM/YYYY
    m_any = re.search(r"[0-9]{2}/([0-9]{2})/([0-9]{4})", full_text)
    if m_any:
        return f"{m_any.group(2)}-{m_any.group(1)}"

    return datetime.now().strftime("%Y-%m")


class PdfInvoiceCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(minutes=DEFAULT_SCAN_INTERVAL_MINUTES),
        )
        self.entry = entry
        self.store: Store[dict[str, dict[str, Any]]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}_{entry.entry_id}"
        )
        self.history: dict[str, dict[str, Any]] = {}

    def _get_sensor_defs(self) -> list[dict[str, Any]]:
        if self.entry.data.get(CONF_MODE) == MODE_NATURGY:
            return NATURGY_SENSORS
        return [
            {
                "key": "valor",
                "name": self.entry.data[CONF_NAME],
                "regex": self.entry.data[CONF_REGEX],
                "unit": self.entry.data.get(CONF_UNIT) or None,
                "icon": "mdi:file-pdf-box",
            }
        ]

    def _scan_pdfs_sync(self, existing_history: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        target_path = self.entry.data[CONF_FILE_PATH]
        sensor_defs = self._get_sensor_defs()
        custom_date_regex = self.entry.data.get(CONF_DATE_REGEX)

        pdf_files: list[str] = []
        if os.path.isdir(target_path):
            for fname in sorted(os.listdir(target_path)):
                if fname.lower().endswith(".pdf"):
                    pdf_files.append(os.path.join(target_path, fname))
        elif os.path.isfile(target_path):
            pdf_files.append(target_path)
        else:
            _LOGGER.warning("Ruta PDF no encontrada: %s", target_path)
            return existing_history

        updated_history = dict(existing_history)

        for pdf_file in pdf_files:
            try:
                reader = PdfReader(pdf_file)
                full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
                month_key = _extract_month_key(full_text, custom_date_regex)

                month_record: dict[str, Any] = updated_history.get(month_key, {})
                month_record["archivo"] = os.path.basename(pdf_file)

                for sdef in sensor_defs:
                    match = re.search(sdef["regex"], full_text, re.IGNORECASE | re.MULTILINE)
                    if match:
                        month_record[sdef["key"]] = _parse_number(match.group(1))

                updated_history[month_key] = month_record
            except Exception as err:
                _LOGGER.error("Error procesando %s: %s", pdf_file, err)

        # Sort chronologically by YYYY-MM
        sorted_history = {k: updated_history[k] for k in sorted(updated_history.keys())}

        # Export automatic CSV ledger next to PDFs
        if sorted_history:
            base_dir = target_path if os.path.isdir(target_path) else os.path.dirname(target_path)
            csv_path = os.path.join(base_dir, f"registro_mensual_{self.entry.data[CONF_NAME].lower().replace(' ', '_')}.csv")
            try:
                fieldnames = ["mes", "archivo"] + [s["key"] for s in sensor_defs]
                with open(csv_path, "w", newline="", encoding="utf-8") as csvfile:
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames, extrasaction="ignore")
                    writer.writeheader()
                    for m_key, m_vals in sorted_history.items():
                        row = {"mes": m_key, **m_vals}
                        writer.writerow(row)
            except Exception as csv_err:
                _LOGGER.debug("No se pudo exportar CSV en %s: %s", csv_path, csv_err)

        return sorted_history

    async def _async_update_data(self) -> dict[str, Any]:
        if not self.history:
            loaded = await self.store.async_load()
            if isinstance(loaded, dict):
                self.history = loaded

        new_history = await self.hass.async_add_executor_job(
            self._scan_pdfs_sync, self.history
        )
        if new_history != self.history:
            self.history = new_history
            await self.store.async_save(self.history)

        latest_month = sorted(self.history.keys())[-1] if self.history else None
        latest_values = self.history.get(latest_month, {}) if latest_month else {}

        return {
            "latest_month": latest_month,
            "latest_values": latest_values,
            "history": self.history,
        }


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = PdfInvoiceCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    entities: list[SensorEntity] = []
    for sdef in coordinator._get_sensor_defs():
        entities.append(PdfMonthlyMetricSensor(coordinator, entry, sdef))

    entities.append(PdfMonthlyRegistrySensor(coordinator, entry))
    async_add_entities(entities)


class PdfMonthlyMetricSensor(CoordinatorEntity[PdfInvoiceCoordinator], SensorEntity):
    def __init__(
        self,
        coordinator: PdfInvoiceCoordinator,
        entry: ConfigEntry,
        sdef: dict[str, Any],
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._key = sdef["key"]
        base_name = entry.data[CONF_NAME]
        self._attr_name = (
            f"{base_name} {sdef['name']}"
            if entry.data.get(CONF_MODE) == MODE_NATURGY
            else sdef["name"]
        )
        self._attr_native_unit_of_measurement = sdef.get("unit")
        self._attr_icon = sdef.get("icon", "mdi:file-pdf-box")
        self._attr_unique_id = f"{entry.entry_id}_{self._key}"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._entry.data[CONF_NAME],
            manufacturer="PDF Invoice Parser",
            model="Factura PDF (Registro Mensual)",
        )

    @property
    def native_value(self) -> float | str | None:
        data = self.coordinator.data or {}
        return data.get("latest_values", {}).get(self._key)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        history = data.get("history", {})
        monthly_series = {
            month: vals.get(self._key)
            for month, vals in history.items()
            if self._key in vals
        }
        return {
            "mes_factura": data.get("latest_month"),
            "historial_mensual": monthly_series,
        }


class PdfMonthlyRegistrySensor(CoordinatorEntity[PdfInvoiceCoordinator], SensorEntity):
    def __init__(
        self,
        coordinator: PdfInvoiceCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        base_name = entry.data[CONF_NAME]
        self._attr_name = f"{base_name} Registro Mensual"
        self._attr_native_unit_of_measurement = "meses"
        self._attr_icon = "mdi:calendar-month"
        self._attr_unique_id = f"{entry.entry_id}_registro_mensual"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._entry.data[CONF_NAME],
            manufacturer="PDF Invoice Parser",
            model="Factura PDF (Registro Mensual)",
        )

    @property
    def native_value(self) -> int:
        data = self.coordinator.data or {}
        return len(data.get("history", {}))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        history = data.get("history", {})
        return {
            "ultimo_mes": data.get("latest_month"),
            "meses_registrados": list(history.keys()),
            "registro_por_meses": history,
        }
