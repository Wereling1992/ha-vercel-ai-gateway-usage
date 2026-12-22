"""Config flow tests."""

from __future__ import annotations

import pytest
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType

from custom_components.vercel_ai_gateway_usage.const import (
    CONF_API_KEY,
    CONF_NAME,
    CONF_SCAN_INTERVAL,
    CREDITS_URL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)

USER_INPUT = {
    CONF_NAME: "Test Gateway",
    CONF_API_KEY: "test-key-abc",
    CONF_SCAN_INTERVAL: 300,
}
CREDITS_JSON = {"balance": "3.50", "total_used": "10.25", "token_pass": None}


async def _start_flow(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    return result


async def test_user_flow_creates_entry_and_sensors(hass, aioclient_mock) -> None:
    """A valid key creates one entry with both sensors."""
    aioclient_mock.get(CREDITS_URL, json=CREDITS_JSON)
    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Test Gateway"
    await hass.async_block_till_done()

    entries = hass.config_entries.async_entries(DOMAIN)
    assert len(entries) == 1
    entry = entries[0]
    assert entry.data == USER_INPUT
    assert hass.states.get("sensor.test_gateway_balance") is not None
    assert hass.states.get("sensor.test_gateway_total_used") is not None
    # The key was verified with a real request.
    assert any(CREDITS_URL in str(call[1]) for call in aioclient_mock.mock_calls)


async def test_user_flow_defaults_scan_interval(hass) -> None:
    """The form defaults scan_interval to 300 seconds."""
    result = await _start_flow(hass)
    schema = result["data_schema"].schema
    interval_key = next(
        k for k in schema if getattr(k, "schema", k) == CONF_SCAN_INTERVAL
    )
    assert interval_key.default() == DEFAULT_SCAN_INTERVAL


@pytest.mark.parametrize("status", [401, 403])
async def test_user_flow_invalid_key(hass, aioclient_mock, status: int) -> None:
    """401/403 shows an explicit invalid_auth error and creates no entry."""
    aioclient_mock.get(CREDITS_URL, status=status, text="denied")
    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_API_KEY: "invalid_auth"}
    assert not hass.config_entries.async_entries(DOMAIN)


@pytest.mark.parametrize("status", [500, 502, 503])
async def test_user_flow_server_error(hass, aioclient_mock, status: int) -> None:
    """5xx shows cannot_connect and creates no entry."""
    aioclient_mock.get(CREDITS_URL, status=status, text="oops")
    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    assert not hass.config_entries.async_entries(DOMAIN)


async def test_user_flow_timeout(hass, aioclient_mock) -> None:
    """A timeout shows cannot_connect and creates no entry."""
    aioclient_mock.get(CREDITS_URL, exc=TimeoutError())
    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    assert not hass.config_entries.async_entries(DOMAIN)


async def test_user_flow_invalid_json(hass, aioclient_mock) -> None:
    """A non-JSON 200 response shows cannot_connect."""
    aioclient_mock.get(CREDITS_URL, status=200, text="<html>oops</html>")
    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


@pytest.mark.parametrize(
    "payload",
    [
        {"balance": "1.0"},
        {"balance": "not-a-number", "total_used": "1.0"},
        {"balance": None, "total_used": "1.0"},
    ],
)
async def test_user_flow_invalid_response_schema(hass, aioclient_mock, payload: dict) -> None:
    """A 200 response without usable known fields shows invalid_response."""
    aioclient_mock.get(CREDITS_URL, json=payload)
    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_response"}
    assert not hass.config_entries.async_entries(DOMAIN)


async def test_user_flow_rejects_short_interval_without_request(
    hass, aioclient_mock
) -> None:
    """scan_interval below 60 is rejected before any network call."""
    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={**USER_INPUT, CONF_SCAN_INTERVAL: 59},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_SCAN_INTERVAL: "scan_interval_too_low"}
    assert not aioclient_mock.mock_calls
    assert not hass.config_entries.async_entries(DOMAIN)


async def test_user_flow_rejects_blank_fields(hass, aioclient_mock) -> None:
    """Blank name or API key is rejected before any network call."""
    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={CONF_NAME: "  ", CONF_API_KEY: "", CONF_SCAN_INTERVAL: 300},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_NAME: "required", CONF_API_KEY: "required"}
    assert not aioclient_mock.mock_calls


async def test_user_flow_strips_whitespace(hass, aioclient_mock) -> None:
    """Surrounding whitespace on name and key is trimmed."""
    aioclient_mock.get(CREDITS_URL, json=CREDITS_JSON)
    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_NAME: "  Padded  ",
            CONF_API_KEY: "  key-with-spaces  ",
            CONF_SCAN_INTERVAL: 120,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.data[CONF_NAME] == "Padded"
    assert entry.data[CONF_API_KEY] == "key-with-spaces"
    assert entry.data[CONF_SCAN_INTERVAL] == 120


async def test_same_key_can_be_added_twice_and_keys_are_separate(hass, aioclient_mock) -> None:
    """No single_config_entry restriction: multiple entries coexist."""
    aioclient_mock.get(CREDITS_URL, json=CREDITS_JSON)
    for name in ("Gateway A", "Gateway B"):
        result = await _start_flow(hass)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input={**USER_INPUT, CONF_NAME: name}
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    entries = hass.config_entries.async_entries(DOMAIN)
    assert len(entries) == 2
    for slug in ("gateway_a", "gateway_b"):
        assert hass.states.get(f"sensor.{slug}_balance") is not None
        assert hass.states.get(f"sensor.{slug}_total_used") is not None
