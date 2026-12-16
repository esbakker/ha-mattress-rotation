"""Select: current position of the mattress (correctable)."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import MattressConfigEntry
from .entity import MattressEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MattressConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([Position(entry)])


class Position(MattressEntity, SelectEntity):
    def __init__(self, entry: MattressConfigEntry) -> None:
        super().__init__(entry, "position")
        self._attr_options = self.mattress.positions

    @property
    def current_option(self) -> str:
        return self.mattress.position

    async def async_select_option(self, option: str) -> None:
        await self.mattress.async_set_position(option)
