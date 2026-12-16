"""Mattress Rotation – keep track of when and how to rotate your mattresses."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .mattress import Mattress

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.DATE,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
]

type MattressConfigEntry = ConfigEntry[Mattress]


async def async_setup_entry(hass: HomeAssistant, entry: MattressConfigEntry) -> bool:
    """Set up one mattress."""
    mattress = Mattress(hass, entry)
    await mattress.async_load()
    entry.runtime_data = mattress
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: MattressConfigEntry) -> bool:
    """Unload one mattress."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: MattressConfigEntry) -> None:
    """Remove stored data when a mattress is deleted."""
    await Mattress(hass, entry).async_remove()
