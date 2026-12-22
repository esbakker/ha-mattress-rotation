"""Sensors: next rotation, days until rotation, next position, next action."""

from __future__ import annotations

from datetime import date

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import MattressConfigEntry
from .const import ACTION_FLIP, ACTION_FLIP_AND_ROTATE, ACTION_ROTATE
from .entity import MattressEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MattressConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities(
        [
            NextRotation(entry),
            DaysUntilRotation(entry),
            NextPosition(entry),
            NextAction(entry),
        ]
    )


class NextRotation(MattressEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.DATE

    def __init__(self, entry: MattressConfigEntry) -> None:
        super().__init__(entry, "next_rotation")

    @property
    def native_value(self) -> date | None:
        return self.mattress.next_rotation


class DaysUntilRotation(MattressEntity, SensorEntity):
    _attr_native_unit_of_measurement = UnitOfTime.DAYS

    def __init__(self, entry: MattressConfigEntry) -> None:
        super().__init__(entry, "days_until_rotation")

    @property
    def native_value(self) -> int | None:
        return self.mattress.days_until_rotation


class NextPosition(MattressEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM

    def __init__(self, entry: MattressConfigEntry) -> None:
        super().__init__(entry, "next_position")
        self._attr_options = self.mattress.positions

    @property
    def native_value(self) -> str:
        return self.mattress.next_position


class NextAction(MattressEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [ACTION_ROTATE, ACTION_FLIP, ACTION_FLIP_AND_ROTATE]

    def __init__(self, entry: MattressConfigEntry) -> None:
        super().__init__(entry, "next_action")

    @property
    def native_value(self) -> str:
        return self.mattress.next_action
