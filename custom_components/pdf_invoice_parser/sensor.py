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
SCAN_INTERVAL = timedelta(minutes=DEFAULT_SCAN_INTERVAL_MINUTES)
STORAGE_VERSION = 1


def _clean_whitespace(val: str) -> str:
    return re.sub(r"\s+", " ", val).strip()


def _parse_number(raw_value: str) -> float | str:
    cleaned = _clean_whitespace(raw_value)
    if re.match(r"^-?[0-9.,]+$", cleaned):
        if "," in cleaned and "." in cleaned:
            num_str = cleaned.replace(".", "").replace(",", ".")
        elif "," in cleaned:
            num_str = cleaned.replace(",", ".")
        else:
            num_str = cleaned
        try:
            return float(num_str)
        except ValueError:
            return cleaned
    return cleaned


def _extract_month_key(text: str, filename: str) -> str:
    match_period = re.search(
        r"Per[íi]odo\s+(?:electricidad|gas|facturaci[óo]n)[:\s]+del\s+\d{2}/\d{2}/\d{4}\s+al\s+\d{2}/(\d{2})/(\d{4})",
        text,
        re.IGNORECASE,
    )
    if match_period:
        return f"{match_period.group(2)}-{match_period.group(1)}"

    match_issue = re.search(
        r"Fecha de emisi[óo]n[:\s]+\d{2}/(\d{2})/(\d{4})",
        text,
        re.IGNORECASE,
    )
    if match_issue:
        return f"{match_issue.group(2)}-{match_issue.group(1)}"

    match_file = re.search(r"(20\d{2})[_-](\d{2})", os.path.basename(filename))
    if match_file:
        return f"{match_file.group(1)}-{match_file.group(2)}"

    return "desconocido"


def _extract_metadata(text: str) -> dict[str, str]:
    meta: dict[str, str] = {}

    match_cups = re.search(
        r"(?:C[óo]digo\s+(?:unificado\s+de\s+punto\s+de\s+suministro\s*\()?CUPS\)?)[:\s]+([A-Z0-9]{20,22})",
        text,
        re.IGNORECASE,
    )
    if not match_cups:
        match_cups = re.search(r"\b(ES[0-9]{16}[A-Z0-9]{2,4})\b", text)
    if match_cups:
        meta["cups"] = match_cups.group(1).strip()

    match_dir = re.search(
        r"Direcci[óo]n de suministro[:\s]+([\s\S]+?)(?=\nN\.º de factura:)",
        text,
        re.IGNORECASE,
    )
    if not match_dir:
        match_dir = re.search(
            r"Direcci[óo]n de suministro[:\s]+([^\n]+)",
            text,
            re.IGNORECASE,
        )
    if match_dir:
        meta["direccion_suministro"] = _clean_whitespace(match_dir.group(1))

    match_dist = re.search(
        r"Distribuidora[:\s]+([^\n]+)",
        text,
        re.IGNORECASE,
    )
    if match_dist:
        meta["distribuidora"] = _clean_whitespace(match_dist.group(1))
    elif "edistribuci" in text.lower() or "e-distribuci" in text.lower():
        meta["distribuidora"] = "e-distribución"

    match_tarifa = re.search(
        r"Tarifa\s+([^\n]+)",
        text,
        re.IGNORECASE,
    )
    if match_tarifa:
        meta["tarifa"] = _clean_whitespace(match_tarifa.group(1))

    match_fin = re.search(
        r"(?:Fecha\s+(?:de\s+)?)?[Ff]in(?:al)?\s+(?:de(?:l)?\s+)?contrato[:\s]+([0-9]{2}/[0-9]{2}/[0-9]{4})",
        text,
        re.IGNORECASE,
    )
    if match_fin:
        meta["fin_contrato"] = match_fin.group(1).strip()

    return meta


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    mode = entry.data.get(CONF_MODE, MODE_NATURGY)
    base_name = entry.data[CONF_NAME]
    file_path = entry.data[CONF_FILE_PATH]

    if mode == MODE_NATURGY:
        sensors_def = NATURGY_SENSORS
    else:
        sensors_def = [
            {
                "key": "valor",
                "name": base_name,
                "regex": entry.data[CONF_REGEX],
                "unit": entry.data.get(CONF_UNIT) or None,
                "icon": "mdi:file-pdf-box",
            }
        ]

    coordinator = PdfInvoiceCoordinator(
        hass=hass,
        entry=entry,
        file_path=file_path,
        sensors_def=sensors_def,
        is_naturgy=(mode == MODE_NATURGY),
    )
    await coordinator.async_config_entry_first_refresh()

    entities: list[SensorEntity] = []
    for s_def in sensors_def:
        sensor_name = (
            f"{base_name} {s_def['name']}"
            if mode == MODE_NATURGY
            else s_def["name"]
        )
        entities.append(
            PdfInvoiceDataSensor(
                coordinator=coordinator,
                entry=entry,
                base_name=base_name,
                sensor_def=s_def,
                sensor_name=sensor_name,
            )
        )

    if mode == MODE_NATURGY:
        entities.append(
            PdfInvoiceContractDaysSensor(
                coordinator=coordinator,
                entry=entry,
                base_name=base_name,
            )
        )

    entities.append(
        PdfInvoiceMonthlySummarySensor(
            coordinator=coordinator,
            entry=entry,
            base_name=base_name,
        )
    )

    async_add_entities(entities)


class PdfInvoiceCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        file_path: str,
        sensors_def: list[dict[str, Any]],
        is_naturgy: bool,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=SCAN_INTERVAL,
        )
        self.entry = entry
        self.file_path = file_path
        self.sensors_def = sensors_def
        self.is_naturgy = is_naturgy
        self._store: Store = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.history"
        )
        self._history: dict[str, dict[str, Any]] = {}
        self._metadata: dict[str, str] = {}
        self._loaded = False

    def _get_pdf_files(self) -> list[str]:
        if os.path.isdir(self.file_path):
            files = sorted(glob.glob(os.path.join(self.file_path, "*.pdf")))
            return [
                f for f in files
                if not os.path.basename(f).startswith("temp_")
            ]
        if os.path.isfile(self.file_path):
            return [self.file_path]
        return []

    def _read_and_parse_files(self) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
        pdf_files = self._get_pdf_files()
        parsed_by_month: dict[str, dict[str, Any]] = {}
        latest_meta: dict[str, str] = {}

        for pdf in pdf_files:
            try:
                reader = PdfReader(pdf)
                full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
                month_key = _extract_month_key(full_text, pdf)
                meta = _extract_metadata(full_text)
                if meta:
                    latest_meta.update(meta)

                month_values: dict[str, Any] = {"archivo": os.path.basename(pdf)}
                for s_def in self.sensors_def:
                    match = re.search(
                        s_def["regex"], full_text, re.IGNORECASE | re.MULTILINE
                    )
                    if match:
                        month_values[s_def["key"]] = _parse_number(match.group(1))
                    else:
                        month_values[s_def["key"]] = None

                parsed_by_month[month_key] = month_values
            except Exception as err:
                _LOGGER.error("Error leyendo PDF %s: %s", pdf, err)

        return parsed_by_month, latest_meta

    def _export_csv(self, history: dict[str, dict[str, Any]]) -> None:
        if not history:
            return
        target_dir = (
            self.file_path
            if os.path.isdir(self.file_path)
            else os.path.dirname(self.file_path)
        )
        if not target_dir or not os.path.isdir(target_dir):
            return

        csv_path = os.path.join(target_dir, "registro_mensual_naturgy.csv")
        keys = ["mes"] + [s["key"] for s in self.sensors_def] + ["archivo"]
        try:
            with open(csv_path, "w", newline="", encoding="utf-8") as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=keys, extrasaction="ignore")
                writer.writeheader()
                for mes in sorted(history.keys()):
                    row = {"mes": mes}
                    row.update(history[mes])
                    writer.writerow(row)
        except Exception as err:
            _LOGGER.warning("No se pudo escribir el CSV %s: %s", csv_path, err)

    async def _async_update_data(self) -> dict[str, Any]:
        if not self._loaded:
            stored = await self._store.async_load()
            if isinstance(stored, dict):
                self._history = stored.get("history", {})
                self._metadata = stored.get("metadata", {})
            self._loaded = True

        new_records, new_meta = await self.hass.async_add_executor_job(
            self._read_and_parse_files
        )

        if new_meta:
            self._metadata.update(new_meta)

        if new_records:
            for month_key, values in new_records.items():
                if month_key != "desconocido" or not self._history:
                    self._history[month_key] = values

            await self._store.async_save(
                {"history": self._history, "metadata": self._metadata}
            )
            await self.hass.async_add_executor_job(self._export_csv, self._history)

        latest_month = sorted(self._history.keys())[-1] if self._history else None
        latest_values = self._history.get(latest_month, {}) if latest_month else {}

        return {
            "latest_month": latest_month,
            "latest_values": latest_values,
            "history": self._history,
            "metadata": self._metadata,
        }


class PdfInvoiceDataSensor(CoordinatorEntity[PdfInvoiceCoordinator], SensorEntity):
    def __init__(
        self,
        coordinator: PdfInvoiceCoordinator,
        entry: ConfigEntry,
        base_name: str,
        sensor_def: dict[str, Any],
        sensor_name: str,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._base_name = base_name
        self._sensor_def = sensor_def
        self._key = sensor_def["key"]
        self._attr_name = sensor_name
        self._attr_native_unit_of_measurement = sensor_def.get("unit")
        self._attr_icon = sensor_def.get("icon", "mdi:file-pdf-box")
        self._attr_unique_id = f"{entry.entry_id}_{self._key}"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._base_name,
            manufacturer="Naturgy / PDF Parser",
            model="Factura PDF Mensual",
        )

    @property
    def native_value(self) -> Any:
        data = self.coordinator.data or {}
        return data.get("latest_values", {}).get(self._key)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        history = data.get("history", {})
        monthly_series = {
            mes: vals.get(self._key)
            for mes, vals in sorted(history.items(), reverse=True)
            if vals.get(self._key) is not None
        }
        return {
            "ultimo_mes": data.get("latest_month"),
            "historial_mensual": monthly_series,
        }


class PdfInvoiceContractDaysSensor(
    CoordinatorEntity[PdfInvoiceCoordinator], SensorEntity
):
    def __init__(
        self,
        coordinator: PdfInvoiceCoordinator,
        entry: ConfigEntry,
        base_name: str,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._base_name = base_name
        self._attr_name = f"{base_name} Días hasta fin de contrato"
        self._attr_native_unit_of_measurement = "d"
        self._attr_icon = "mdi:calendar-alert"
        self._attr_unique_id = f"{entry.entry_id}_dias_fin_contrato"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._base_name,
            manufacturer="Naturgy / PDF Parser",
            model="Factura PDF Mensual",
        )

    @property
    def native_value(self) -> int | None:
        data = self.coordinator.data or {}
        meta = data.get("metadata", {})
        latest_vals = data.get("latest_values", {})
        fin_str = meta.get("fin_contrato") or latest_vals.get("fin_contrato")
        if not fin_str:
            return None
        try:
            fin_date = datetime.strptime(str(fin_str).strip(), "%d/%m/%Y").date()
            today = datetime.now().date()
            return (fin_date - today).days
        except ValueError:
            return None


class PdfInvoiceMonthlySummarySensor(
    CoordinatorEntity[PdfInvoiceCoordinator], SensorEntity
):
    def __init__(
        self,
        coordinator: PdfInvoiceCoordinator,
        entry: ConfigEntry,
        base_name: str,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._base_name = base_name
        self._attr_name = f"{base_name} Registro Mensual"
        self._attr_icon = "mdi:table-clock"
        self._attr_unique_id = f"{entry.entry_id}_registro_mensual"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._base_name,
            manufacturer="Naturgy / PDF Parser",
            model="Factura PDF Mensual",
        )

    @property
    def native_value(self) -> str | None:
        data = self.coordinator.data or {}
        return data.get("latest_month")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        history = data.get("history", {})
        meta = data.get("metadata", {})
        latest_vals = data.get("latest_values", {})
        return {
            "total_meses_registrados": len(history),
            "cups": meta.get("cups") or latest_vals.get("cups"),
            "direccion_suministro": meta.get("direccion_suministro")
            or latest_vals.get("direccion_suministro"),
            "distribuidora": meta.get("distribuidora", "e-distribución"),
            "tarifa": meta.get("tarifa"),
            "fin_contrato": meta.get("fin_contrato") or latest_vals.get("fin_contrato"),
            "registro_por_meses": dict(sorted(history.items(), reverse=True)),
        }
