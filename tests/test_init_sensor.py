"""Integration tests: setup, sensors, coordinator errors, reload, identity."""

from __future__ import annotations

import logging
from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.vercel_ai_gateway_usage.const import (
    CONF_API_KEY,
    CONF_NAME,
    CONF_SCAN_INTERVAL,
    CREDITS_URL,
    DOMAIN,
)

BALANCE_ID = "sensor.test_gateway_balance"
USED_ID = "sensor.test_gateway_total_used"
OK_PAYLOAD = {"balance": "3.224678569", "token_pass": None, "total_used": "15.0622703138"}


async def _setup_entry(
    hass: HomeAssistant,
    aioclient_mock,
    *,
    title: str = "Test Gateway",
    key: str = "test-key-abc",
    payload: dict | None = None,
    scan_interval: int = 300,
    entry_id: str | None = None,
) -> tuple[MockConfigEntry, object]:
    aioclient_mock.get(CREDITS_URL, json=payload or OK_PAYLOAD)
    kwargs = {"entry_id": entry_id} if entry_id else {}
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=title,
        data={
            CONF_NAME: title,
            CONF_API_KEY: key,
            CONF_SCAN_INTERVAL: scan_interval,
        },
        **kwargs,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry, hass.data[DOMAIN][entry.entry_id]


async def test_setup_creates_two_sensors_with_correct_attributes(
    hass: HomeAssistant, aioclient_mock
) -> None:
    """Sensors exist with the D7 attributes and converted float states."""
    mock_entry, coordinator = await _setup_entry(hass, aioclient_mock)

    assert coordinator.update_interval == timedelta(seconds=300)
    assert coordinator.api_key == "test-key-abc"
    assert coordinator.data == pytest.approx(
        {"balance": 3.224678569, "total_used": 15.0622703138}
    )

    balance = hass.states.get(BALANCE_ID)
    used = hass.states.get(USED_ID)
    assert balance is not None and used is not None
    assert float(balance.state) == pytest.approx(3.224678569)
    assert float(used.state) == pytest.approx(15.0622703138)

    assert balance.attributes["device_class"] == "monetary"
    assert balance.attributes["state_class"] == "total"
    assert balance.attributes["unit_of_measurement"] == "USD"
    assert balance.attributes["friendly_name"] == "Test Gateway Balance"
    assert used.attributes["device_class"] == "monetary"
    assert used.attributes["state_class"] == "total"
    assert used.attributes["unit_of_measurement"] == "USD"
    assert used.attributes["friendly_name"] == "Test Gateway Total Used"

    registry = er.async_get(hass)
    balance_entry = registry.async_get(BALANCE_ID)
    used_entry = registry.async_get(USED_ID)
    assert balance_entry is not None and used_entry is not None
    assert balance_entry.unique_id == f"{mock_entry.entry_id}_balance"
    assert used_entry.unique_id == f"{mock_entry.entry_id}_total_used"
    assert balance_entry.device_id == used_entry.device_id
    assert balance_entry.unique_id != used_entry.unique_id

    device = dr.async_get(hass).async_get(balance_entry.device_id)
    assert device is not None
    assert device.name == "Test Gateway"
    assert device.manufacturer == "Vercel"
    assert device.model == "AI Gateway"


async def test_numeric_json_values_are_accepted(
    hass: HomeAssistant, aioclient_mock
) -> None:
    """Plain JSON numbers work the same as numeric strings."""
    await _setup_entry(
        hass, aioclient_mock, payload={"balance": 1.5, "total_used": 2, "token_pass": None}
    )
    assert float(hass.states.get(BALANCE_ID).state) == pytest.approx(1.5)
    assert float(hass.states.get(USED_ID).state) == pytest.approx(2.0)


async def test_invalid_key_at_runtime_marks_unavailable(
    hass: HomeAssistant, aioclient_mock, caplog: pytest.LogCaptureFixture
) -> None:
    """401/403 during polling makes sensors unavailable without crashing."""
    entry, coordinator = await _setup_entry(hass, aioclient_mock)
    aioclient_mock.clear_requests()
    aioclient_mock.get(CREDITS_URL, status=401, text="denied")

    with caplog.at_level(logging.WARNING):
        await coordinator.async_refresh()
        await hass.async_block_till_done()

    assert coordinator.last_update_success is False
    assert hass.states.get(BALANCE_ID).state == "unavailable"
    assert hass.states.get(USED_ID).state == "unavailable"
    assert entry.state is not None  # entry remains loaded
    assert "test-key-abc" not in caplog.text

    # Next successful scan recovers automatically.
    aioclient_mock.clear_requests()
    aioclient_mock.get(CREDITS_URL, json={"balance": "4.0", "total_used": "16.0"})
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert coordinator.last_update_success is True
    assert float(hass.states.get(BALANCE_ID).state) == pytest.approx(4.0)
    assert float(hass.states.get(USED_ID).state) == pytest.approx(16.0)


@pytest.mark.parametrize("status", [500, 503])
async def test_5xx_at_runtime_marks_unavailable(
    hass: HomeAssistant, aioclient_mock, status: int
) -> None:
    """5xx during polling makes sensors unavailable without crashing."""
    _, coordinator = await _setup_entry(hass, aioclient_mock)
    aioclient_mock.clear_requests()
    aioclient_mock.get(CREDITS_URL, status=status, text="oops")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert coordinator.last_update_success is False
    assert hass.states.get(BALANCE_ID).state == "unavailable"
    assert hass.states.get(USED_ID).state == "unavailable"


async def test_timeout_at_runtime_marks_unavailable(
    hass: HomeAssistant, aioclient_mock
) -> None:
    """Timeout during polling makes sensors unavailable without crashing."""
    _, coordinator = await _setup_entry(hass, aioclient_mock)
    aioclient_mock.clear_requests()
    aioclient_mock.get(CREDITS_URL, exc=TimeoutError())
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert coordinator.last_update_success is False
    assert hass.states.get(BALANCE_ID).state == "unavailable"


@pytest.mark.parametrize(
    "payload",
    [
        {"balance": "1.0"},
        {"balance": "oops", "total_used": "2.0"},
        {"balance": None, "total_used": "2.0"},
    ],
)
async def test_missing_or_bad_fields_make_unavailable_and_warn_with_keys(
    hass: HomeAssistant,
    aioclient_mock,
    caplog: pytest.LogCaptureFixture,
    payload: dict,
) -> None:
    """Bad schema -> sensors unavailable, warning lists actually received keys."""
    _, coordinator = await _setup_entry(hass, aioclient_mock)
    aioclient_mock.clear_requests()
    aioclient_mock.get(CREDITS_URL, json=payload)

    with caplog.at_level(logging.WARNING, logger="custom_components.vercel_ai_gateway_usage"):
        await coordinator.async_refresh()
        await hass.async_block_till_done()

    assert coordinator.last_update_success is False
    assert hass.states.get(BALANCE_ID).state == "unavailable"
    assert hass.states.get(USED_ID).state == "unavailable"
    warning = caplog.text
    assert "received keys" in warning
    for key in payload:
        assert key in warning
    assert "Unexpected credits response" in warning


async def test_unknown_fields_ignored_and_debug_logged(
    hass: HomeAssistant, aioclient_mock, caplog: pytest.LogCaptureFixture
) -> None:
    """Unknown fields like token_pass do not block known sensors."""
    payload = {"balance": "2.0", "total_used": "3.0", "token_pass": None, "new_field": 1}
    with caplog.at_level(logging.DEBUG, logger="custom_components.vercel_ai_gateway_usage"):
        await _setup_entry(hass, aioclient_mock, payload=payload)
    assert float(hass.states.get(BALANCE_ID).state) == pytest.approx(2.0)
    assert "token_pass" in caplog.text
    assert "new_field" in caplog.text


async def test_reload_keeps_entities_and_continues_updating(
    hass: HomeAssistant, aioclient_mock
) -> None:
    """Reload preserves entity_ids/unique_ids and polling still updates."""
    entry, coordinator = await _setup_entry(hass, aioclient_mock)
    registry = er.async_get(hass)
    before_ids = {BALANCE_ID: registry.async_get(BALANCE_ID).unique_id}
    before_ids[USED_ID] = registry.async_get(USED_ID).unique_id

    aioclient_mock.clear_requests()
    aioclient_mock.get(CREDITS_URL, json={"balance": "5.0", "total_used": "17.0"})
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    for entity_id, unique_id in before_ids.items():
        assert hass.states.get(entity_id) is not None
        assert registry.async_get(entity_id).unique_id == unique_id
    assert float(hass.states.get(BALANCE_ID).state) == pytest.approx(5.0)
    assert float(hass.states.get(USED_ID).state) == pytest.approx(17.0)

    new_coordinator = hass.data[DOMAIN][entry.entry_id]
    assert new_coordinator is not coordinator
    aioclient_mock.clear_requests()
    aioclient_mock.get(CREDITS_URL, json={"balance": "6.0", "total_used": "18.0"})
    await new_coordinator.async_refresh()
    await hass.async_block_till_done()
    assert float(hass.states.get(BALANCE_ID).state) == pytest.approx(6.0)


async def test_restart_restores_entities(hass: HomeAssistant, aioclient_mock) -> None:
    """Unload + set up again (HA restart equivalent) keeps the entity registry ids."""
    entry, _ = await _setup_entry(hass, aioclient_mock)
    registry = er.async_get(hass)
    balance_unique_id = registry.async_get(BALANCE_ID).unique_id
    used_unique_id = registry.async_get(USED_ID).unique_id

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.entry_id not in hass.data.get(DOMAIN, {})
    assert entry.state is not None

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert registry.async_get(BALANCE_ID).unique_id == balance_unique_id
    assert registry.async_get(USED_ID).unique_id == used_unique_id
    assert float(hass.states.get(BALANCE_ID).state) == pytest.approx(3.224678569)


async def test_rename_entry_keeps_unique_id_and_entity_id(
    hass: HomeAssistant, aioclient_mock
) -> None:
    """Renaming the entry changes the display name but not unique_id or history."""
    entry, _ = await _setup_entry(hass, aioclient_mock)
    registry = er.async_get(hass)
    before = {
        BALANCE_ID: registry.async_get(BALANCE_ID).unique_id,
        USED_ID: registry.async_get(USED_ID).unique_id,
    }

    hass.config_entries.async_update_entry(entry, title="Renamed Gateway")
    await hass.async_block_till_done()

    for entity_id, unique_id in before.items():
        entry_after = registry.async_get(entity_id)
        assert entry_after is not None
        assert entry_after.unique_id == unique_id
    assert hass.states.get(BALANCE_ID).attributes["friendly_name"] == "Renamed Gateway Balance"
    assert float(hass.states.get(BALANCE_ID).state) == pytest.approx(3.224678569)


async def test_rename_entity_id_keeps_unique_id(
    hass: HomeAssistant, aioclient_mock
) -> None:
    """Renaming an entity_id in the registry keeps its unique_id and state."""
    entry, _ = await _setup_entry(hass, aioclient_mock)
    registry = er.async_get(hass)
    unique_id = registry.async_get(BALANCE_ID).unique_id

    registry.async_update_entity(BALANCE_ID, new_entity_id="sensor.my_credit_balance")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.my_credit_balance") is not None
    assert registry.async_get("sensor.my_credit_balance").unique_id == unique_id

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.my_credit_balance") is not None
    assert registry.async_get("sensor.my_credit_balance").unique_id == unique_id
    assert float(hass.states.get("sensor.my_credit_balance").state) == pytest.approx(
        3.224678569
    )


async def test_two_entries_have_separate_coordinators_and_keys(
    hass: HomeAssistant, aioclient_mock
) -> None:
    """Each entry owns a coordinator and its own pair of sensors."""
    entry_a, coord_a = await _setup_entry(
        hass, aioclient_mock, title="Gateway A", key="key-a"
    )
    aioclient_mock.clear_requests()
    entry_b, coord_b = await _setup_entry(
        hass, aioclient_mock, title="Gateway B", key="key-b"
    )
    assert coord_a is not coord_b
    assert coord_a.api_key == "key-a"
    assert coord_b.api_key == "key-b"
    assert entry_a.entry_id != entry_b.entry_id
    for slug in ("gateway_a", "gateway_b"):
        assert hass.states.get(f"sensor.{slug}_balance") is not None
        assert hass.states.get(f"sensor.{slug}_total_used") is not None
