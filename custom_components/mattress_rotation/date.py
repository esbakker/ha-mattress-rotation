"""Date: last rotated (editable)."""

from __future__ import annotations

from datetime import date

from homeassistant.components.date import DateEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import MattressConfigEntry
from .entity import MattressEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MattressConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([LastRotated(entry)])


class LastRotated(MattressEntity, DateEntity):
    def __init__(self, entry: MattressConfigEntry) -> None:
        super().__init__(entry, "last_rotated")

    @property
    def native_value(self) -> date | None:
        return self.mattress.last_rotated

    async def async_set_value(self, value: date) -> None:
        await self.mattress.async_set_last_rotated(value)
