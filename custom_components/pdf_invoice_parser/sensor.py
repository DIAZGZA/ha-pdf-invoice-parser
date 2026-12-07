from __future__ import annotations

import csv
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

def _parse_number(raw_value: str) -> float | str:
    clean = raw_value.strip()
    if re.match(r"^-?[0-9.,]+$", clean):
        if "," in clean and "." in clean:
            normalized = clean.replace(".", "").replace(",", ".")
        elif "," in clean:
            normalized = clean.replace(",", ".")
        else:
            normalized = clean
        try:
            return float(normalized)
        except ValueError:
            return clean
    return clean

def _extract_month_key(text: str, filename: str) -> str:
    match = re.search(
        r"Per[íi]odo\s+(?:electricidad|gas|facturaci[óo]n)[:\s]+del\s+\d{2}/\d{2}/\d{4}\s+al\s+\d{2}/(\d{2})/(\d{4})",
        text,
        re.IGNORECASE,
    )
    if match:
        return f"{match.group(2)}-{match.group(1)}"

    match_date = re.search(
        r"Fecha de emisi[óo]n:\s*\d{2}/(\d{2})/(\d{4})", text, re.IGNORECASE
    )
    if match_date:
        return f"{match_date.group(2)}-{match_date.group(1)}"

    match_file = re.search(r"(20\d{2})[_-](\d{2})", filename)
    if match_file:
        return f"{match_file.group(1)}-{match_file.group(2)}"

    return "desconocido"

def _extract_supply_metadata(text: str) -> dict[str, str]:
    meta: dict[str, str] = {}

    cups_match = re.search(r"CUPS:\s*(ES[0-9A-Z]{18,22})", text, re.IGNORECASE)
    if cups_match:
        meta["cups"] = cups_match.group(1).strip()

    dir_match = re.search(
        r"Direcci[óo]n de suministro:\s*(.+?)(?:\n|CUPS:|Referencia|Contrato:|Fecha|$)",
        text,
        re.IGNORECASE,
    )
    if dir_match:
        meta["direccion_suministro"] = " ".join(dir_match.group(1).split())

    dist_match = re.search(
        r"Empresa distribuidora:\s*(.+?)(?:\n|CUPS:|Peaje|$)",
        text,
        re.IGNORECASE,
    )
    if dist_match:
        meta["distribuidora"] = " ".join(dist_match.group(1).split())

    tarifa_match = re.search(
        r"(?:Nombre del producto|Tarifa|Producto contratado)[:\s]+(.+?)(?:\n|Contrato:|Periodo|$)",
        text,
        re.IGNORECASE,
    )
    if tarifa_match:
        meta["tarifa"] = " ".join(tarifa_match.group(1).split())

    return meta

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = PdfInvoiceCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    mode = entry.data.get(CONF_MODE, MODE_NATURGY)
    entities: list[SensorEntity] = []

    if mode == MODE_NATURGY:
        for sensor_def in NATURGY_SENSORS:
            entities.append(
                PdfInvoiceSensor(
                    coordinator=coordinator,
                    entry=entry,
                    key=sensor_def["key"],
                    name=sensor_def["name"],
                    unit=sensor_def["unit"],
                    icon=sensor_def["icon"],
                )
            )
        entities.append(PdfMonthlySummarySensor(coordinator=coordinator, entry=entry))
    else:
        entities.append(
            PdfInvoiceSensor(
                coordinator=coordinator,
                entry=entry,
                key="custom_value",
                name=entry.data[CONF_NAME],
                unit=entry.data.get(CONF_UNIT) or None,
                icon="mdi:file-pdf-box",
                is_single_custom=True,
            )
        )

    async_add_entities(entities)

class PdfInvoiceCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(minutes=DEFAULT_SCAN_INTERVAL_MINUTES),
        )
        self.entry = entry
        self.file_path = entry.data[CONF_FILE_PATH]
        self.mode = entry.data.get(CONF_MODE, MODE_NATURGY)
        self._store = Store(hass, STORAGE_VERSION, f"{DOMAIN}_{entry.entry_id}_history")

    def _get_pdf_files(self) -> list[str]:
        if os.path.isdir(self.file_path):
            pdfs = [
                os.path.join(self.file_path, f)
                for f in sorted(os.listdir(self.file_path))
                if f.lower().endswith(".pdf") and not f.startswith("temp_")
            ]
            return pdfs
        if os.path.isfile(self.file_path):
            return [self.file_path]
        return []

    def _parse_all_pdfs(self, existing_history: dict[str, dict[str, Any]]) -> dict[str, Any]:
        pdf_files = self._get_pdf_files()
        history = dict(existing_history)
        latest_values: dict[str, Any] = {}
        latest_month = ""
        supply_meta: dict[str, str] = {}

        if self.mode == MODE_NATURGY:
            defs = NATURGY_SENSORS
        else:
            defs = [
                {
                    "key": "custom_value",
                    "regex": self.entry.data[CONF_REGEX],
                }
            ]

        for pdf_file in pdf_files:
            try:
                reader = PdfReader(pdf_file)
                full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
                month_key = _extract_month_key(full_text, os.path.basename(pdf_file))

                extracted: dict[str, Any] = {}
                for item in defs:
                    match = re.search(item["regex"], full_text, re.IGNORECASE | re.MULTILINE)
                    if match:
                        extracted[item["key"]] = _parse_number(match.group(1))

                if extracted:
                    if month_key != "desconocido":
                        history[month_key] = extracted
                    if month_key >= latest_month:
                        latest_month = month_key
                        latest_values = extracted
                        meta = _extract_supply_metadata(full_text)
                        if meta:
                            supply_meta.update(meta)
            except Exception as err:
                _LOGGER.error("Error procesando %s: %s", pdf_file, err)

        if not latest_values and history:
            latest_month = sorted(history.keys())[-1]
            latest_values = history[latest_month]

        if not supply_meta.get("cups") and latest_values.get("cups"):
            supply_meta["cups"] = str(latest_values["cups"])
        if not supply_meta.get("direccion_suministro") and latest_values.get("direccion_suministro"):
            supply_meta["direccion_suministro"] = str(latest_values["direccion_suministro"])

        # Exportar CSV si es carpeta
        if history and os.path.isdir(self.file_path):
            csv_path = os.path.join(self.file_path, "registro_mensual_naturgy.csv")
            try:
                all_keys = list(dict.fromkeys(k for m in history.values() for k in m.keys()))
                with open(csv_path, "w", newline="", encoding="utf-8") as csvfile:
                    writer = csv.writer(csvfile, delimiter=";")
                    writer.writerow(["Mes"] + all_keys)
                    for mes in sorted(history.keys(), reverse=True):
                        row = [mes] + [history[mes].get(k, "") for k in all_keys]
                        writer.writerow(row)
            except Exception as csv_err:
                _LOGGER.debug("No se pudo escribir CSV: %s", csv_err)

        return {
            "latest": latest_values,
            "latest_month": latest_month,
            "history": history,
            "meta": supply_meta,
        }

    async def _async_update_data(self) -> dict[str, Any]:
        stored = await self._store.async_load() or {"history": {}, "meta": {}}
        existing_history = stored.get("history", {})
        existing_meta = stored.get("meta", {})

        result = await self.hass.async_add_executor_job(
            self._parse_all_pdfs, existing_history
        )

        merged_meta = dict(existing_meta)
        merged_meta.update(result.get("meta", {}))
        result["meta"] = merged_meta

        await self._store.async_save(
            {"history": result["history"], "meta": merged_meta}
        )
        return result

class PdfInvoiceSensor(CoordinatorEntity[PdfInvoiceCoordinator], SensorEntity):
    def __init__(
        self,
        coordinator: PdfInvoiceCoordinator,
        entry: ConfigEntry,
        key: str,
        name: str,
        unit: str | None,
        icon: str,
        is_single_custom: bool = False,
    ) -> None:
        super().__init__(coordinator)
        self._key = key
        self._entry = entry
        device_name = entry.data[CONF_NAME]
        self._attr_name = name if is_single_custom else f"{device_name} {name}"
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._entry.data[CONF_NAME],
            manufacturer="PDF Invoice Parser",
            model="Naturgy / PDF",
        )

    @property
    def native_value(self) -> Any:
        data = self.coordinator.data or {}
        return data.get("latest", {}).get(self._key)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        history = data.get("history", {})
        monthly_series = {
            mes: vals[self._key]
            for mes, vals in sorted(history.items(), reverse=True)
            if self._key in vals
        }
        return {
            "ultimo_mes": data.get("latest_month"),
            "historial_mensual": monthly_series,
        }

class PdfMonthlySummarySensor(CoordinatorEntity[PdfInvoiceCoordinator], SensorEntity):
    def __init__(self, coordinator: PdfInvoiceCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        device_name = entry.data[CONF_NAME]
        self._attr_name = f"{device_name} Registro Mensual"
        self._attr_unique_id = f"{entry.entry_id}_registro_mensual"
        self._attr_icon = "mdi:table-clock"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._entry.data[CONF_NAME],
            manufacturer="PDF Invoice Parser",
            model="Naturgy / PDF",
        )

    @property
    def native_value(self) -> int:
        data = self.coordinator.data or {}
        return len(data.get("history", {}))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        meta = data.get("meta", {})
        return {
            "ultimo_mes": data.get("latest_month"),
            "cups": meta.get("cups"),
            "direccion_suministro": meta.get("direccion_suministro"),
            "distribuidora": meta.get("distribuidora", "e-distribución"),
            "tarifa": meta.get("tarifa"),
            "registro_por_meses": data.get("history", {}),
        }
