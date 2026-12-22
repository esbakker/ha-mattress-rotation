"""State of a single mattress, persisted to storage."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.components.tag import EVENT_TAG_SCANNED
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_INTERVAL,
    CONF_LAST_ROTATED,
    CONF_NFC_TAG,
    CONF_POSITION,
    CONF_TWO_SIDED,
    DEFAULT_INTERVAL,
    DOMAIN,
    EVENT_ROTATED,
    NFC_COOLDOWN,
    STORAGE_VERSION,
    actions,
    legacy_position,
    positions,
)

_LOGGER = logging.getLogger(__name__)


class Mattress:
    """Tracks position, last rotation date and interval of one mattress."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.two_sided: bool = entry.data.get(CONF_TWO_SIDED, True)
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self._listeners: list[Callable[[], None]] = []
        self.position_index: int = 0
        self.last_rotated: date | None = None
        self.rotated_at: datetime | None = None
        self.interval_weeks: int = DEFAULT_INTERVAL

    # ----------------------------------------------------------------- storage
    async def async_load(self) -> None:
        """Load stored state, or the initial values from the config flow."""
        data = await self._store.async_load()
        if data is None:
            data = {
                "position": self.entry.data.get(CONF_POSITION, 0),
                "last_rotated": self.entry.data.get(CONF_LAST_ROTATED),
                "interval_weeks": self.entry.data.get(CONF_INTERVAL, DEFAULT_INTERVAL),
            }
        position = data.get("position", data.get("position_index", 0))
        if not isinstance(position, str):
            # Version 1.0.0 stored an index into a different order.
            position = legacy_position(self.two_sided, int(position))
        self.position_index = self.positions.index(position)
        last = data.get("last_rotated")
        self.last_rotated = date.fromisoformat(last) if last else None
        rotated_at = data.get("rotated_at")
        self.rotated_at = dt_util.parse_datetime(rotated_at) if rotated_at else None
        self.interval_weeks = int(data.get("interval_weeks", DEFAULT_INTERVAL))
        await self._async_save()

        # Recalculate just after midnight (days until rotation / rotation due).
        self.entry.async_on_unload(
            async_track_time_change(
                self.hass, self._handle_midnight, hour=0, minute=0, second=5
            )
        )
        self.entry.async_on_unload(
            self.hass.bus.async_listen(EVENT_TAG_SCANNED, self._handle_tag_scanned)
        )

    async def _async_save(self) -> None:
        await self._store.async_save(
            {
                "position": self.position,
                "last_rotated": self.last_rotated.isoformat()
                if self.last_rotated
                else None,
                "rotated_at": self.rotated_at.isoformat() if self.rotated_at else None,
                "interval_weeks": self.interval_weeks,
            }
        )

    async def async_remove(self) -> None:
        """Delete stored data (when the mattress is removed)."""
        await self._store.async_remove()

    # --------------------------------------------------------------- listeners
    @callback
    def add_listener(self, update_callback: Callable[[], None]) -> Callable[[], None]:
        """Register a callback for state changes; returns an unsubscribe."""
        self._listeners.append(update_callback)

        @callback
        def remove() -> None:
            self._listeners.remove(update_callback)

        return remove

    @callback
    def _notify(self) -> None:
        for update_callback in list(self._listeners):
            update_callback()

    @callback
    def _handle_midnight(self, _now: datetime) -> None:
        self._notify()

    # --------------------------------------------------------------------- NFC
    @property
    def nfc_tag_id(self) -> str | None:
        """Return the tag ID of the configured tag entity, if any."""
        entity_id = self.entry.options.get(CONF_NFC_TAG)
        if not entity_id:
            return None
        entry = er.async_get(self.hass).async_get(entity_id)
        # A tag entity's unique ID is the tag ID.
        return entry.unique_id if entry else None

    async def _handle_tag_scanned(self, event: Event) -> None:
        tag_id = self.nfc_tag_id
        if tag_id is None or event.data.get("tag_id") != tag_id:
            return
        now = dt_util.utcnow()
        if self.rotated_at is not None and now - self.rotated_at < NFC_COOLDOWN:
            _LOGGER.debug(
                "Ignoring NFC scan for %s: already rotated at %s",
                self.entry.title,
                self.rotated_at,
            )
            return
        await self.async_rotated(source="nfc_tag")

    # ----------------------------------------------------------------- derived
    @property
    def positions(self) -> list[str]:
        return positions(self.two_sided)

    @property
    def position(self) -> str:
        return self.positions[self.position_index]

    @property
    def next_index(self) -> int:
        return (self.position_index + 1) % len(self.positions)

    @property
    def next_position(self) -> str:
        return self.positions[self.next_index]

    @property
    def next_action(self) -> str:
        return actions(self.two_sided)[self.position_index]

    @property
    def next_rotation(self) -> date | None:
        if self.last_rotated is None:
            return None
        return self.last_rotated + timedelta(weeks=self.interval_weeks)

    @property
    def days_until_rotation(self) -> int | None:
        next_rotation = self.next_rotation
        if next_rotation is None:
            return None
        return (next_rotation - dt_util.now().date()).days

    @property
    def rotation_due(self) -> bool:
        days = self.days_until_rotation
        # Never rotated → due right away.
        return True if days is None else days <= 0

    # ----------------------------------------------------------------- actions
    async def async_rotated(self, source: str = "button") -> None:
        """Mattress has been rotated: advance position, record today."""
        previous = self.position
        action = self.next_action
        self.position_index = self.next_index
        self.last_rotated = dt_util.now().date()
        self.rotated_at = dt_util.utcnow()
        await self._async_save()
        self._notify()
        self.hass.bus.async_fire(
            EVENT_ROTATED,
            {
                "entry_id": self.entry.entry_id,
                "name": self.entry.title,
                "previous_position": previous,
                "position": self.position,
                "action": action,
                "source": source,
            },
        )

    async def async_set_position(self, position: str) -> None:
        self.position_index = self.positions.index(position)
        await self._async_save()
        self._notify()

    async def async_set_last_rotated(self, value: date) -> None:
        self.last_rotated = value
        await self._async_save()
        self._notify()

    async def async_set_interval(self, weeks: int) -> None:
        self.interval_weeks = weeks
        await self._async_save()
        self._notify()
