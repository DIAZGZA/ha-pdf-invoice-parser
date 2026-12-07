from __future__ import annotations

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
                        MODE_NATURGY: "Naturgy Luz (15 sensores + aviso contrato)",
                        MODE_CUSTOM: "Personalizado (Expresión Regular / Regex)",
                    }
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_naturgy(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            file_path = user_input[CONF_FILE_PATH].strip()
            if not file_path:
                errors[CONF_FILE_PATH] = "invalid_path"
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
                vol.Required(CONF_FILE_PATH, default="/config/www/facturas"): str,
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
            regex = user_input[CONF_REGEX]
            try:
                re.compile(regex)
            except re.error:
                errors[CONF_REGEX] = "invalid_regex"

            if not errors:
                data = {
                    CONF_MODE: MODE_CUSTOM,
                    CONF_NAME: user_input[CONF_NAME].strip(),
                    CONF_FILE_PATH: user_input[CONF_FILE_PATH].strip(),
                    CONF_REGEX: regex,
                    CONF_UNIT: user_input.get(CONF_UNIT, "").strip(),
                }
                return self.async_create_entry(title=data[CONF_NAME], data=data)

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME): str,
                vol.Required(CONF_FILE_PATH, default="/config/www/facturas"): str,
                vol.Required(CONF_REGEX): str,
                vol.Optional(CONF_UNIT, default=""): str,
            }
        )
        return self.async_show_form(
            step_id="custom", data_schema=schema, errors=errors
        )
