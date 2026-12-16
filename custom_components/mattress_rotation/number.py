"""Number: rotation interval in weeks."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import MattressConfigEntry
from .const import MAX_INTERVAL, MIN_INTERVAL
from .entity import MattressEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MattressConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([RotationInterval(entry)])


class RotationInterval(MattressEntity, NumberEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = MIN_INTERVAL
    _attr_native_max_value = MAX_INTERVAL
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfTime.WEEKS

    def __init__(self, entry: MattressConfigEntry) -> None:
        super().__init__(entry, "rotation_interval")

    @property
    def native_value(self) -> int:
        return self.mattress.interval_weeks

    async def async_set_native_value(self, value: float) -> None:
        await self.mattress.async_set_interval(int(value))
