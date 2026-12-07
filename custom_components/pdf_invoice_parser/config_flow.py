from __future__ import annotations

import os
import re
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import (
    CONF_FILE_PATH,
    CONF_MODE,
    CONF_NAME,
    CONF_REGEX,
    CONF_UNIT,
    DOMAIN,
    MODE_CUSTOM,
    MODE_NATURGY,
)


class PdfInvoiceParserConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Gestiona el flujo de configuración por interfaz gráfica."""

    VERSION = 1

    def __init__(self) -> None:
        self._mode: str = MODE_NATURGY

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            self._mode = user_input[CONF_MODE]
            if self._mode == MODE_NATURGY:
                return await self.async_step_naturgy()
            return await self.async_step_custom()

        schema = vol.Schema(
            {
                vol.Required(CONF_MODE, default=MODE_NATURGY): vol.In(
                    {
                        MODE_NATURGY: "Naturgy Luz (15 sensores + Registro Mensual)",
                        MODE_CUSTOM: "Personalizado (1 sensor con Regex)",
                    }
                )
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_naturgy(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            file_path = user_input[CONF_FILE_PATH].strip()
            exists = await self.hass.async_add_executor_job(os.path.exists, file_path)
            if not exists:
                errors["base"] = "file_not_found"
            else:
                data = {
                    CONF_MODE: MODE_NATURGY,
                    CONF_NAME: user_input[CONF_NAME].strip(),
                    CONF_FILE_PATH: file_path,
                }
                return self.async_create_entry(title=data[CONF_NAME], data=data)

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default="Naturgy"): str,
                vol.Required(
                    CONF_FILE_PATH, default="/config/www/facturas"
                ): str,
            }
        )
        return self.async_show_form(
            step_id="naturgy", data_schema=schema, errors=errors
        )

    async def async_step_custom(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            file_path = user_input[CONF_FILE_PATH].strip()
            regex_pattern = user_input[CONF_REGEX]

            try:
                compiled = re.compile(regex_pattern)
                if compiled.groups < 1:
                    errors["base"] = "no_capture_group"
            except re.error:
                errors["base"] = "invalid_regex"

            if not errors and not await self.hass.async_add_executor_job(
                os.path.exists, file_path
            ):
                errors["base"] = "file_not_found"

            if not errors:
                data = {
                    CONF_MODE: MODE_CUSTOM,
                    CONF_NAME: user_input[CONF_NAME].strip(),
                    CONF_FILE_PATH: file_path,
                    CONF_REGEX: regex_pattern,
                    CONF_UNIT: user_input.get(CONF_UNIT, ""),
                }
                return self.async_create_entry(title=data[CONF_NAME], data=data)

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default="Importe Factura"): str,
                vol.Required(
                    CONF_FILE_PATH, default="/config/www/facturas/factura.pdf"
                ): str,
                vol.Required(
                    CONF_REGEX, default=r"Total a pagar[:\s]+(-?[0-9.,]+)"
                ): str,
                vol.Optional(CONF_UNIT, default="EUR"): str,
            }
        )
        return self.async_show_form(
            step_id="custom", data_schema=schema, errors=errors
        )
