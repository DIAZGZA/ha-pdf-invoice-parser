"""Config flow for PDF Invoice Parser integration."""
from __future__ import annotations

import os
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


class PdfInvoiceConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for PDF Invoice Parser."""

    VERSION = 1

    def __init__(self) -> None:
        self._mode: str = MODE_NATURGY

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Step 1: Choose preset mode (Naturgy Luz or Custom Regex)."""
        if user_input is not None:
            self._mode = user_input[CONF_MODE]
            if self._mode == MODE_NATURGY:
                return await self.async_step_naturgy()
            return await self.async_step_custom()

        schema = vol.Schema(
            {
                vol.Required(CONF_MODE, default=MODE_NATURGY): vol.In(
                    {
                        MODE_NATURGY: "Naturgy Luz (16 sensores + recordatorio contrato)",
                        MODE_CUSTOM: "Personalizado (1 sensor con Regex)",
                    }
                )
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_naturgy(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Step 2a: Configure Naturgy folder/file path."""
        errors: dict[str, str] = {}
        if user_input is not None:
            file_path = user_input[CONF_FILE_PATH].strip()
            if not os.path.exists(file_path):
                errors[CONF_FILE_PATH] = "file_not_found"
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
        """Step 2b: Configure Custom single sensor."""
        errors: dict[str, str] = {}
        if user_input is not None:
            file_path = user_input[CONF_FILE_PATH].strip()
            if not os.path.exists(file_path):
                errors[CONF_FILE_PATH] = "file_not_found"
            else:
                data = {
                    CONF_MODE: MODE_CUSTOM,
                    CONF_NAME: user_input[CONF_NAME].strip(),
                    CONF_FILE_PATH: file_path,
                    CONF_REGEX: user_input[CONF_REGEX],
                    CONF_UNIT: user_input.get(CONF_UNIT, ""),
                }
                return self.async_create_entry(title=data[CONF_NAME], data=data)

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default="Factura PDF"): str,
                vol.Required(
                    CONF_FILE_PATH, default="/config/www/facturas/factura.pdf"
                ): str,
                vol.Required(
                    CONF_REGEX, default=r"Total a pagar\s+(-?[0-9.,]+)\s*€"
                ): str,
                vol.Optional(CONF_UNIT, default="EUR"): str,
            }
        )
        return self.async_show_form(
            step_id="custom", data_schema=schema, errors=errors
        )
