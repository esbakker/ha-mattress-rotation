"""Config flow: every mattress is its own config entry."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    DateSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from .const import (
    CONF_INTERVAL,
    CONF_LAST_ROTATED,
    CONF_NAME,
    CONF_NFC_TAG,
    CONF_POSITION,
    CONF_TWO_SIDED,
    DEFAULT_INTERVAL,
    DOMAIN,
    MAX_INTERVAL,
    MIN_INTERVAL,
    positions,
)

NFC_TAG_SELECTOR = EntitySelector(EntitySelectorConfig(domain="tag"))


class MattressRotationConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a mattress."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return MattressRotationOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            if not name:
                errors[CONF_NAME] = "name_empty"
            else:
                await self.async_set_unique_id(slugify(name))
                self._abort_if_unique_id_configured()
                self._data = {
                    CONF_NAME: name,
                    CONF_TWO_SIDED: user_input[CONF_TWO_SIDED],
                    CONF_INTERVAL: int(user_input[CONF_INTERVAL]),
                }
                return await self.async_step_current()

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME): TextSelector(),
                vol.Required(CONF_TWO_SIDED, default=True): BooleanSelector(),
                vol.Required(CONF_INTERVAL, default=DEFAULT_INTERVAL): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_INTERVAL,
                        max=MAX_INTERVAL,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                    )
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_current(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        options = positions(self._data[CONF_TWO_SIDED])
        if user_input is not None:
            self._data[CONF_POSITION] = options.index(user_input[CONF_POSITION])
            self._data[CONF_LAST_ROTATED] = user_input[CONF_LAST_ROTATED]
            entry_options = {}
            if user_input.get(CONF_NFC_TAG):
                entry_options[CONF_NFC_TAG] = user_input[CONF_NFC_TAG]
            return self.async_create_entry(
                title=self._data[CONF_NAME], data=self._data, options=entry_options
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_POSITION, default=options[0]): SelectSelector(
                    SelectSelectorConfig(
                        options=options,
                        mode=SelectSelectorMode.LIST,
                        translation_key="position",
                    )
                ),
                vol.Required(
                    CONF_LAST_ROTATED, default=dt_util.now().date().isoformat()
                ): DateSelector(),
                vol.Optional(CONF_NFC_TAG): NFC_TAG_SELECTOR,
            }
        )
        return self.async_show_form(step_id="current", data_schema=schema)


class MattressRotationOptionsFlow(OptionsFlow):
    """Change the NFC tag of a mattress."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            data = {}
            if user_input.get(CONF_NFC_TAG):
                data[CONF_NFC_TAG] = user_input[CONF_NFC_TAG]
            return self.async_create_entry(data=data)

        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_NFC_TAG,
                    description={
                        "suggested_value": self.config_entry.options.get(CONF_NFC_TAG)
                    },
                ): NFC_TAG_SELECTOR,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
