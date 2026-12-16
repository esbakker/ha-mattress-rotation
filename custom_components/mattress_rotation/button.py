"""Button: mark the mattress as rotated."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import MattressConfigEntry
from .entity import MattressEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MattressConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([MarkRotated(entry)])


class MarkRotated(MattressEntity, ButtonEntity):
    def __init__(self, entry: MattressConfigEntry) -> None:
        super().__init__(entry, "mark_rotated")

    async def async_press(self) -> None:
        await self.mattress.async_rotated(source="button")
