from __future__ import annotations

import os
import re
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import (
    CONF_DATE_REGEX,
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
    VERSION = 1

    def __init__(self) -> None:
        self._init_data: dict[str, Any] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            file_path = user_input[CONF_FILE_PATH].strip()
            exists = await self.hass.async_add_executor_job(os.path.exists, file_path)
            if not exists:
                errors["base"] = "file_not_found"
            else:
                self._init_data = {
                    CONF_NAME: user_input[CONF_NAME].strip(),
                    CONF_FILE_PATH: file_path,
                    CONF_MODE: user_input[CONF_MODE],
                }
                if user_input[CONF_MODE] == MODE_NATURGY:
                    return self.async_create_entry(
                        title=self._init_data[CONF_NAME],
                        data=self._init_data,
                    )
                return await self.async_step_custom()

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default="Naturgy"): str,
                vol.Required(
                    CONF_FILE_PATH, default="/config/www/facturas/"
                ): str,
                vol.Required(CONF_MODE, default=MODE_NATURGY): vol.In(
                    {
                        MODE_NATURGY: "Naturgy Luz (12 sensores + registro mensual)",
                        MODE_CUSTOM: "Personalizado (Regex + registro mensual)",
                    }
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_custom(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            regex_pattern = user_input[CONF_REGEX]
            date_regex = user_input.get(CONF_DATE_REGEX, "").strip()
            try:
                compiled = re.compile(regex_pattern)
                if compiled.groups < 1:
                    errors["base"] = "no_capture_group"
                if date_regex:
                    re.compile(date_regex)
            except re.error:
                errors["base"] = "invalid_regex"

            if not errors:
                full_data = {**self._init_data, **user_input}
                return self.async_create_entry(
                    title=self._init_data[CONF_NAME],
                    data=full_data,
                )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_REGEX, default=r"Total a pagar[:\s]+(-?[0-9.,]+)"
                ): str,
                vol.Optional(
                    CONF_DATE_REGEX,
                    default=r"del\s+[0-9]{2}/([0-9]{2}/[0-9]{4})",
                ): str,
                vol.Optional(CONF_UNIT, default="EUR"): str,
            }
        )
        return self.async_show_form(step_id="custom", data_schema=schema, errors=errors)
