from __future__ import annotations

import csv
from datetime import datetime, timedelta
import glob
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
STORAGE_VERSION = 1


def _parse_numeric_or_str(raw_value: str) -> float | str:
    clean = raw_value.strip()
    if re.match(r"^-?[0-9.,]+$", clean):
        if "," in clean and "." in clean:
            clean_num = clean.replace(".", "").replace(",", ".")
        elif "," in clean:
            clean_num = clean.replace(",", ".")
        else:
            clean_num = clean
        try:
            return float(clean_num)
        except ValueError:
            return clean
    return clean


def _detect_billing_month(text: str, filename: str) -> str:
    # 1. Buscar periodo de facturación dentro del texto del PDF
    match = re.search(
        r"Per[íi]odo\s+(?:electricidad|gas|facturaci[óo]n)[:\s]+del\s+\d{2}/\d{2}/\d{4}\s+al\s+\d{2}/(\d{2})/(\d{4})",
        text,
        re.IGNORECASE,
    )
    if match:
        return f"{match.group(2)}-{match.group(1)}"

    # 2. Buscar fecha en el nombre del archivo (ej. naturgy_2026_10.pdf)
    fn_match = re.search(r"(20\d{2})[_-](\d{2})", filename)
    if fn_match:
        return f"{fn_match.group(1)}-{fn_match.group(2)}"

    # 3. Buscar fecha de emisión
    em_match = re.search(r"Fecha de emisi[óo]n:\s*\d{2}/(\d{2})/(\d{4})", text, re.IGNORECASE)
    if em_match:
        return f"{em_match.group(2)}-{em_match.group(1)}"

    return datetime.now().strftime("%Y-%m")


def _extract_supply_metadata(text: str) -> dict[str, str]:
    meta: dict[str, str] = {}

    cups_m = re.search(r"CUPS[:\s]+(ES[0-9A-Z]{18,22})", text, re.IGNORECASE)
    if cups_m:
        meta["cups"] = cups_m.group(1).strip()

    dir_m = re.search(r"Direcci[óo]n(?:\s+de)?\s+suministro[:\s]+([^\n]+)", text, re.IGNORECASE)
    if dir_m:
        meta["direccion_suministro"] = dir_m.group(1).strip()

    dist_m = re.search(r"Distribuidora[:\s]+([^\n]+)", text, re.IGNORECASE)
    if dist_m:
        meta["distribuidora"] = dist_m.group(1).strip()
    elif "edistribuci" in text.lower() or "e-distribuci" in text.lower():
        meta["distribuidora"] = "e-distribución"

    tar_m = re.search(r"(?:Tarifa|Producto)[:\s]+([^\n]+)", text, re.IGNORECASE)
    if tar_m:
        meta["tarifa"] = tar_m.group(1).strip()

    return meta


class PdfInvoiceCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(minutes=DEFAULT_SCAN_INTERVAL_MINUTES),
        )
        self.entry = entry
        self.store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self.history: dict[str, dict[str, Any]] = {}

    async def _async_update_data(self) -> dict[str, Any]:
        if not self.history:
            stored = await self.store.async_load()
            if isinstance(stored, dict):
                self.history = stored

        result = await self.hass.async_add_executor_job(self._process_files)
        await self.store.async_save(self.history)
        return result

    def _get_pdf_files(self) -> list[str]:
        target = self.entry.data[CONF_FILE_PATH]
        if os.path.isdir(target):
            files = sorted(glob.glob(os.path.join(target, "*.pdf")))
            return [f for f in files if not os.path.basename(f).startswith("temp_")]
        if os.path.isfile(target):
            return [target]
        return []

    def _process_files(self) -> dict[str, Any]:
        pdf_files = self._get_pdf_files()
        mode = self.entry.data.get(CONF_MODE, MODE_NATURGY)
        latest_values: dict[str, Any] = {}
        latest_meta: dict[str, str] = {}
        latest_month: str | None = None

        if mode == MODE_NATURGY:
            sensors_def = NATURGY_SENSORS
        else:
            sensors_def = [
                {
                    "key": "custom_value",
                    "name": self.entry.data[CONF_NAME],
                    "regex": self.entry.data[CONF_REGEX],
                    "unit": self.entry.data.get(CONF_UNIT),
                }
            ]

        for pdf_path in pdf_files:
            try:
                reader = PdfReader(pdf_path)
                full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
                month_key = _detect_billing_month(full_text, os.path.basename(pdf_path))

                month_data = self.history.get(month_key, {})
                for s in sensors_def:
                    match = re.search(s["regex"], full_text, re.IGNORECASE | re.MULTILINE)
                    if match:
                        val = _parse_numeric_or_str(match.group(1))
                        month_data[s["key"]] = val

                meta = _extract_supply_metadata(full_text)
                month_data.update(meta)
                self.history[month_key] = month_data
            except Exception as err:
                _LOGGER.error("Error leyendo %s: %s", pdf_path, err)

        if self.history:
            latest_month = sorted(self.history.keys())[-1]
            latest_values = dict(self.history[latest_month])
            for k in ("cups", "direccion_suministro", "distribuidora", "tarifa"):
                if k in latest_values:
                    latest_meta[k] = str(latest_values[k])

        self._export_csv(sensors_def)

        return {
            "latest": latest_values,
            "latest_month": latest_month,
            "meta": latest_meta,
            "history": self.history,
        }

    def _export_csv(self, sensors_def: list[dict[str, Any]]) -> None:
        if not self.history:
            return
        target = self.entry.data[CONF_FILE_PATH]
        out_dir = target if os.path.isdir(target) else os.path.dirname(target)
        if not out_dir or not os.path.isdir(out_dir):
            return

        csv_path = os.path.join(out_dir, "registro_mensual_naturgy.csv")
        keys = [s["key"] for s in sensors_def]
        try:
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["mes"] + keys)
                for mes in sorted(self.history.keys(), reverse=True):
                    row = [mes] + [self.history[mes].get(k, "") for k in keys]
                    writer.writerow(row)
        except Exception as err:
            _LOGGER.debug("No se pudo exportar CSV: %s", err)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = PdfInvoiceCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    base_name = entry.data[CONF_NAME]
    mode = entry.data.get(CONF_MODE, MODE_NATURGY)
    entities: list[SensorEntity] = []

    if mode == MODE_NATURGY:
        for s in NATURGY_SENSORS:
            entities.append(
                PdfInvoiceFieldSensor(
                    coordinator=coordinator,
                    entry=entry,
                    base_name=base_name,
                    key=s["key"],
                    field_name=s["name"],
                    unit=s["unit"],
                    icon=s["icon"],
                )
            )
    else:
        entities.append(
            PdfInvoiceFieldSensor(
                coordinator=coordinator,
                entry=entry,
                base_name=base_name,
                key="custom_value",
                field_name=base_name,
                unit=entry.data.get(CONF_UNIT) or None,
                icon="mdi:file-pdf-box",
            )
        )

    entities.append(PdfInvoiceMonthlySummarySensor(coordinator, entry, base_name))
    async_add_entities(entities)


class PdfInvoiceBaseSensor(CoordinatorEntity[PdfInvoiceCoordinator], SensorEntity):
    def __init__(
        self,
        coordinator: PdfInvoiceCoordinator,
        entry: ConfigEntry,
        base_name: str,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._base_name = base_name

    @property
    def device_info(self) -> DeviceInfo:
        meta = (self.coordinator.data or {}).get("meta", {})
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._base_name,
            manufacturer="Naturgy" if self._entry.data.get(CONF_MODE) == MODE_NATURGY else "PDF Parser",
            model=meta.get("cups", "Factura PDF"),
        )


class PdfInvoiceFieldSensor(PdfInvoiceBaseSensor):
    def __init__(
        self,
        coordinator: PdfInvoiceCoordinator,
        entry: ConfigEntry,
        base_name: str,
        key: str,
        field_name: str,
        unit: str | None,
        icon: str,
    ) -> None:
        super().__init__(coordinator, entry, base_name)
        self._key = key
        self._attr_name = f"{base_name} {field_name}" if field_name != base_name else base_name
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon

    @property
    def native_value(self) -> Any:
        data = self.coordinator.data or {}
        return data.get("latest", {}).get(self._key)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        history = data.get("history", {})
        series = {
            mes: vals[self._key]
            for mes, vals in sorted(history.items(), reverse=True)
            if self._key in vals
        }
        return {
            "ultimo_mes": data.get("latest_month"),
            "historial_mensual": series,
        }


class PdfInvoiceMonthlySummarySensor(PdfInvoiceBaseSensor):
    def __init__(
        self,
        coordinator: PdfInvoiceCoordinator,
        entry: ConfigEntry,
        base_name: str,
    ) -> None:
        super().__init__(coordinator, entry, base_name)
        self._attr_name = f"{base_name} Registro Mensual"
        self._attr_unique_id = f"{entry.entry_id}_registro_mensual"
        self._attr_icon = "mdi:calendar-month"

    @property
    def native_value(self) -> str | None:
        data = self.coordinator.data or {}
        return data.get("latest_month")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        meta = data.get("meta", {})
        return {
            "cups": meta.get("cups", ""),
            "direccion_suministro": meta.get("direccion_suministro", ""),
            "distribuidora": meta.get("distribuidora", "e-distribución"),
            "tarifa": meta.get("tarifa", ""),
            "total_meses": len(data.get("history", {})),
            "registro_por_meses": data.get("history", {}),
        }
