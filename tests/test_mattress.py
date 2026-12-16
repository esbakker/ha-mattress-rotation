"""Tests for the Mattress Rotation integration."""

import os
import shutil
from pathlib import Path
import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed, async_mock_service, async_capture_events)

DOMAIN = "mattress_rotation"
REPO = str(Path(__file__).resolve().parents[1])


@pytest.fixture(autouse=True)
def auto_enable(enable_custom_integrations):
    yield


async def add(hass, name, two, interval, pos, last, tag=None):
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"name": name, "two_sided": two, "interval_weeks": interval})
    if r["type"] is FlowResultType.ABORT:
        return r
    assert r["step_id"] == "current"
    data = {"position": pos, "last_rotated": last}
    if tag: data["nfc_tag"] = tag
    r = await hass.config_entries.flow.async_configure(r["flow_id"], data)
    await hass.async_block_till_done()
    return r


def st(hass, e):
    s = hass.states.get(e)
    assert s is not None, f"missing {e}: " + ", ".join(x.entity_id for x in hass.states.async_all())
    return s.state


async def test_english(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    freezer.move_to("2026-12-16 12:00:00+01:00")
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    r = await add(hass, "Master bedroom", True, 6, "side_a_head", "2026-11-01")
    assert r["type"] is FlowResultType.CREATE_ENTRY
    r = await add(hass, "master bedroom", True, 6, "side_a_head", "2026-11-01")
    assert r["type"] is FlowResultType.ABORT
    await add(hass, "Kids", False, 8, "foot", "2026-12-10")
    for s in sorted(hass.states.async_all(), key=lambda s: s.entity_id):
        print(s.entity_id, "=", s.state, s.attributes.get("friendly_name"))
    assert st(hass, "sensor.master_bedroom_next_rotation") == "2026-12-13"
    assert st(hass, "sensor.master_bedroom_days_until_rotation") == "-3"
    assert st(hass, "binary_sensor.master_bedroom_rotation_due") == "on"
    assert st(hass, "select.master_bedroom_position") == "side_a_head"
    assert st(hass, "sensor.master_bedroom_next_position") == "side_a_foot"
    assert st(hass, "sensor.master_bedroom_next_action") == "rotate"
    assert st(hass, "sensor.kids_next_position") == "head"
    assert hass.states.get("select.kids_position").attributes["options"] == ["head", "foot"]
    events = async_capture_events(hass, "mattress_rotation_rotated")
    await hass.services.async_call("button", "press", {"entity_id": "button.master_bedroom_mark_as_rotated"}, blocking=True)
    assert st(hass, "select.master_bedroom_position") == "side_a_foot"
    assert st(hass, "sensor.master_bedroom_next_action") == "flip"
    assert st(hass, "sensor.master_bedroom_days_until_rotation") == "42"
    assert events[0].data["source"] == "button" and events[0].data["action"] == "rotate"
    # midnight rollover
    await hass.services.async_call("date", "set_value", {"entity_id": "date.master_bedroom_last_rotated", "date": "2026-11-05"}, blocking=True)
    assert st(hass, "sensor.master_bedroom_days_until_rotation") == "1"
    freezer.move_to("2026-12-17 00:00:06+01:00"); async_fire_time_changed(hass); await hass.async_block_till_done()
    assert st(hass, "binary_sensor.master_bedroom_rotation_due") == "on"
    # reload keeps state
    entry = next(e for e in hass.config_entries.async_entries(DOMAIN) if e.title == "Master bedroom")
    await hass.config_entries.async_reload(entry.entry_id); await hass.async_block_till_done()
    assert st(hass, "select.master_bedroom_position") == "side_a_foot"
    assert st(hass, "date.master_bedroom_last_rotated") == "2026-11-05"
    assert await hass.config_entries.async_remove(entry.entry_id)


async def test_dutch(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    freezer.move_to("2026-12-16 12:00:00+01:00")
    hass.config.language = "nl"
    await add(hass, "Slaapkamer", True, 6, "side_b_head", "2026-11-01")
    assert st(hass, "select.slaapkamer_positie") == "side_b_head"
    assert st(hass, "binary_sensor.slaapkamer_moet_gedraaid_worden") == "on"
    from homeassistant.helpers.template import Template
    t = Template("{{ state_translated('sensor.slaapkamer_volgende_handeling') }} → {{ state_translated('sensor.slaapkamer_volgende_positie') }}", hass)
    out = t.async_render()
    print(out)
    assert out == "Omkeren (andere kant boven) → Kant A boven, label bij hoofdeinde"


async def test_nfc(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    freezer.move_to("2026-12-16 21:00:00+01:00")
    assert await async_setup_component(hass, "tag", {})
    from homeassistant.components.tag import async_scan_tag
    await async_scan_tag(hass, "abc-123", None); await async_scan_tag(hass, "other", None)
    await hass.async_block_till_done()
    reg = er.async_get(hass)
    tag_entity = reg.async_get_entity_id("tag", "tag", "abc-123")
    other_entity = reg.async_get_entity_id("tag", "tag", "other")
    print("tag entity", tag_entity)
    await add(hass, "Guest", True, 6, "side_a_head", "2026-11-01", tag=tag_entity)
    events = async_capture_events(hass, "mattress_rotation_rotated")
    await async_scan_tag(hass, "other", None); await hass.async_block_till_done()
    assert st(hass, "select.guest_position") == "side_a_head"
    await async_scan_tag(hass, "abc-123", None); await hass.async_block_till_done()
    assert st(hass, "select.guest_position") == "side_a_foot"
    assert events[-1].data["source"] == "nfc_tag"
    # double scan within cooldown is ignored
    await async_scan_tag(hass, "abc-123", None); await hass.async_block_till_done()
    assert st(hass, "select.guest_position") == "side_a_foot"
    freezer.move_to("2026-12-17 10:00:00+01:00")
    await async_scan_tag(hass, "abc-123", None); await hass.async_block_till_done()
    assert st(hass, "select.guest_position") == "side_b_foot"
    # options flow: switch tag, then clear it
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    r = await hass.config_entries.options.async_init(entry.entry_id)
    assert r["type"] is FlowResultType.FORM
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"nfc_tag": other_entity})
    assert entry.options == {"nfc_tag": other_entity}
    freezer.move_to("2026-12-18 10:00:00+01:00")
    await async_scan_tag(hass, "other", None); await hass.async_block_till_done()
    assert st(hass, "select.guest_position") == "side_b_head"
    r = await hass.config_entries.options.async_init(entry.entry_id)
    r = await hass.config_entries.options.async_configure(r["flow_id"], {})
    assert entry.options == {}
    freezer.move_to("2026-12-19 10:00:00+01:00")
    await async_scan_tag(hass, "other", None); await hass.async_block_till_done()
    assert st(hass, "select.guest_position") == "side_b_head"


@pytest.mark.parametrize("lang", ["en", "nl"])
async def test_blueprint(hass: HomeAssistant, freezer: FrozenDateTimeFactory, lang):
    freezer.move_to("2026-12-16 09:59:58+01:00")
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    hass.config.language = lang
    dst = hass.config.path("blueprints/automation/mattress_rotation")
    os.makedirs(dst, exist_ok=True)
    shutil.copy(f"{REPO}/blueprints/automation/mattress_rotation/rotation_reminder.yaml", dst)
    await add(hass, "Bedroom", True, 6, "side_a_head", "2026-11-01")
    await add(hass, "Kids", False, 6, "head", "2026-11-01")
    calls = async_mock_service(hass, "notify", "mobile_app_pixel")
    from homeassistant.helpers import device_registry as dr
    devs = {d.name: d.id for d in dr.async_get(hass).devices.values()}
    def bp(n): return {"use_blueprint": {"path": "mattress_rotation/rotation_reminder.yaml", "input": {
        "mattress": devs[n], "notify_action": "notify.mobile_app_pixel"}}}
    assert await async_setup_component(hass, "automation", {"automation": [bp("Bedroom"), bp("Kids")]})
    await hass.async_block_till_done()
    assert all(a.state == "on" for a in hass.states.async_all("automation"))
    freezer.move_to("2026-12-16 10:00:01+01:00"); async_fire_time_changed(hass); await hass.async_block_till_done()
    assert len(calls) == 2
    c = next(c for c in calls if "Bedroom" in c.data["title"])
    print(lang, c.data)
    exp = {"en": "Rotate 180° (head ↔ foot) → Side A up, label at foot end",
           "nl": "Draai 180° (hoofdeinde ↔ voeteneinde) → Kant A boven, label bij voeteneinde"}[lang]
    assert c.data["message"] == exp
    hass.bus.async_fire("mobile_app_notification_action", {"action": c.data["data"]["actions"][0]["action"]})
    await hass.async_block_till_done()
    sel = [s for s in hass.states.async_all("select")]
    states = {s.attributes["friendly_name"]: s.state for s in sel}
    print(states)
    assert sorted(states.values()) == ["head", "side_a_foot"]
    assert calls[-1].data["message"] == "clear_notification" and len(calls) == 3
    freezer.move_to("2026-12-17 10:00:01+01:00"); async_fire_time_changed(hass); await hass.async_block_till_done()
    assert len(calls) == 4 and "Kids" in calls[-1].data["title"]
