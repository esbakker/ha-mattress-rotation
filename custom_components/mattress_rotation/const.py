"""Constants for Mattress Rotation."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "mattress_rotation"

CONF_NAME = "name"
CONF_TWO_SIDED = "two_sided"
CONF_INTERVAL = "interval_weeks"
CONF_POSITION = "position"
CONF_LAST_ROTATED = "last_rotated"
CONF_NFC_TAG = "nfc_tag"

DEFAULT_INTERVAL = 6
MIN_INTERVAL = 1
MAX_INTERVAL = 52

STORAGE_VERSION = 1

# Fired every time a mattress is marked as rotated (button, NFC tag or action).
EVENT_ROTATED = f"{DOMAIN}_rotated"

# Scanning the same NFC tag again within this window does nothing, so a
# double scan doesn't skip a position.
NFC_COOLDOWN = timedelta(hours=12)

ACTION_ROTATE = "rotate"
ACTION_FLIP = "flip"

# Two-sided mattress: 4 positions. Every step alternates rotating and
# flipping, so all four positions are visited once per cycle.
POSITIONS_TWO_SIDED: list[str] = [
    "side_a_head",
    "side_a_foot",
    "side_b_foot",
    "side_b_head",
]
# ACTIONS[i] = what to do to go from position i to position i + 1.
ACTIONS_TWO_SIDED: list[str] = [ACTION_ROTATE, ACTION_FLIP, ACTION_ROTATE, ACTION_FLIP]

# One-sided mattress (e.g. with a comfort layer): rotate only.
POSITIONS_ONE_SIDED: list[str] = ["head", "foot"]
ACTIONS_ONE_SIDED: list[str] = [ACTION_ROTATE, ACTION_ROTATE]

ALL_POSITIONS: list[str] = POSITIONS_TWO_SIDED + POSITIONS_ONE_SIDED


def positions(two_sided: bool) -> list[str]:
    """Return the positions for the mattress type."""
    return POSITIONS_TWO_SIDED if two_sided else POSITIONS_ONE_SIDED


def actions(two_sided: bool) -> list[str]:
    """Return the actions for the mattress type."""
    return ACTIONS_TWO_SIDED if two_sided else ACTIONS_ONE_SIDED
