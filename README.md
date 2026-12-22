# Mattress Rotation for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)

Keep track of when, and how, to rotate your mattresses. Add as many mattresses as you like; each one becomes a device with its own entities and a fixed rotation schedule.

## Rotation schedule

**Two-sided mattress** – 4 positions. You flip the mattress every time, and every other time you also swap the head and foot ends, so each position is used once per cycle:

| From | Action | To |
|---|---|---|
| Side A up, label at head end | Flip over and swap head ↔ foot | Side B up, label at foot end |
| Side B up, label at foot end | Flip over | Side A up, label at foot end |
| Side A up, label at foot end | Flip over and swap head ↔ foot | Side B up, label at head end |
| Side B up, label at head end | Flip over | Side A up, label at head end |

**One-sided mattress** (for example with a comfort layer) – 2 positions, rotate only.

The "label" is any fixed mark on the mattress: the brand label, or a sticker you put in one corner of side A.

## Installation

### HACS
1. HACS → ⋮ → **Custom repositories** → add `https://github.com/esbakker/ha-mattress-rotation`, category **Integration**.
2. Install **Mattress Rotation** and restart Home Assistant.

### Manual
Copy `custom_components/mattress_rotation` to your `config/custom_components/` folder and restart Home Assistant.

## Setup

**Settings → Devices & services → Add integration → Mattress Rotation.** Repeat for every mattress.

1. Name, two-sided or not, interval in weeks (default 6).
2. Current position, date of last rotation and (optionally) an NFC tag.

The NFC tag can be changed later via **Configure** on the mattress.

## Entities (per mattress)

| Entity | Description |
|---|---|
| Button **Mark as rotated** | Advances to the next position and sets today as last rotated |
| Select **Position** | Current position (correct it here if needed) |
| Date **Last rotated** | Date of the last rotation (editable) |
| Number **Rotation interval** | Weeks between rotations |
| Sensor **Next rotation** | Date of the next rotation |
| Sensor **Days until rotation** | Negative when overdue |
| Sensor **Next action** | `flip` or `flip_and_rotate` (two-sided), `rotate` (one-sided) |
| Sensor **Next position** | Position after the next rotation |
| Binary sensor **Rotation due** | On when the mattress should be rotated |

All texts are translated (English and Dutch included).

## NFC tag

Stick an NFC tag on the mattress (or the bed frame) and select it during setup or via **Configure**. Scanning the tag with the Home Assistant companion app marks the mattress as rotated. A second scan within 12 hours is ignored, so an accidental double scan never skips a position.

Write and name tags under **Settings → Tags**.

## Reminder blueprint

[![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fesbakker%2Fha-mattress-rotation%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fmattress_rotation%2Frotation_reminder.yaml)

Sends a daily notification while a mattress is due, for example:

> 🛏️ Time to rotate the mattress: Master bedroom
> Flip over and swap head ↔ foot → Side B up, label at foot end
> **[Rotated ✔]**

Pick the mattress and your notify action (for example `notify.mobile_app_my_phone`). Create one automation per mattress. The notification text follows your Home Assistant language.

## Event

Every rotation fires `mattress_rotation_rotated` with `entry_id`, `name`, `previous_position`, `position`, `action` and `source` (`button` or `nfc_tag`), so you can trigger your own automations (a confirmation message, a TTS announcement, …).

## Dashboard example

```yaml
type: entities
title: Master bedroom mattress
entities:
  - select.master_bedroom_position
  - sensor.master_bedroom_next_rotation
  - sensor.master_bedroom_days_until_rotation
  - sensor.master_bedroom_next_action
  - button.master_bedroom_mark_as_rotated
```

Entity IDs follow the language of your Home Assistant at the moment the mattress is added.
