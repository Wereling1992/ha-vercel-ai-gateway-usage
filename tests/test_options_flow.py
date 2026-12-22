"""Options flow tests for changing scan_interval."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.vercel_ai_gateway_usage.const import (
    CONF_API_KEY,
    CONF_NAME,
    CONF_SCAN_INTERVAL,
    CREDITS_URL,
    DOMAIN,
)


async def _setup_entry(hass: HomeAssistant, aioclient_mock) -> MockConfigEntry:
    aioclient_mock.get(
        CREDITS_URL, json={"balance": "3.0", "total_used": "10.0", "token_pass": None}
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Test Gateway",
        data={
            CONF_NAME: "Test Gateway",
            CONF_API_KEY: "test-key",
            CONF_SCAN_INTERVAL: 300,
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_options_flow_changes_interval_and_reloads_coordinator(
    hass: HomeAssistant, aioclient_mock
) -> None:
    """Saving a new interval updates options and the live coordinator interval."""
    entry = await _setup_entry(hass, aioclient_mock)
    old_coordinator = hass.data[DOMAIN][entry.entry_id]
    assert old_coordinator.update_interval == timedelta(seconds=300)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input={CONF_SCAN_INTERVAL: 60}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    assert entry.options[CONF_SCAN_INTERVAL] == 60
    coordinator = hass.data[DOMAIN][entry.entry_id]
    assert coordinator is not old_coordinator
    assert coordinator.update_interval == timedelta(seconds=60)
    # API key survives an options change untouched.
    assert entry.data[CONF_API_KEY] == "test-key"
    assert float(hass.states.get("sensor.test_gateway_balance").state) == 3.0

    # Change back 60 -> 300.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input={CONF_SCAN_INTERVAL: 300}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert hass.data[DOMAIN][entry.entry_id].update_interval == timedelta(seconds=300)


async def test_options_flow_shows_current_interval(hass: HomeAssistant, aioclient_mock) -> None:
    """The options form is prefilled with the current effective interval."""
    entry = await _setup_entry(hass, aioclient_mock)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    schema = result["data_schema"].schema
    key = next(k for k in schema if getattr(k, "schema", k) == CONF_SCAN_INTERVAL)
    assert key.default() == 300


async def test_options_flow_rejects_interval_below_60(
    hass: HomeAssistant, aioclient_mock
) -> None:
    """A value below 60 shows an error and leaves options/coordinator unchanged."""
    entry = await _setup_entry(hass, aioclient_mock)
    coordinator = hass.data[DOMAIN][entry.entry_id]

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input={CONF_SCAN_INTERVAL: 59}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_SCAN_INTERVAL: "scan_interval_too_low"}
    assert not entry.options
    assert hass.data[DOMAIN][entry.entry_id] is coordinator
    assert coordinator.update_interval == timedelta(seconds=300)
