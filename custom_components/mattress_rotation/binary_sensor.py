"""Binary sensor: is the mattress due for rotation?"""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import MattressConfigEntry
from .entity import MattressEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MattressConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([RotationDue(entry)])


class RotationDue(MattressEntity, BinarySensorEntity):
    def __init__(self, entry: MattressConfigEntry) -> None:
        super().__init__(entry, "rotation_due")

    @property
    def is_on(self) -> bool:
        return self.mattress.rotation_due
