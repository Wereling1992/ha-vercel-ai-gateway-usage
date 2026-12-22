"""Unit tests for API error mapping and credits parsing."""

from __future__ import annotations

import json
import logging
import pathlib

import aiohttp
import pytest
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.vercel_ai_gateway_usage.api import (
    CreditsDataError,
    VercelAuthError,
    VercelConnectionError,
    async_fetch_credits,
    parse_credits,
)
from custom_components.vercel_ai_gateway_usage.const import CREDITS_URL, REQUEST_TIMEOUT

FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "credits_response.json"


@pytest.fixture
def session(hass) -> aiohttp.ClientSession:
    """Return the mocked HA client session."""
    return async_get_clientsession(hass)


def test_request_timeout_is_30_seconds() -> None:
    """The API client timeout matches the plan (30 seconds)."""
    assert REQUEST_TIMEOUT == 30


def test_phase0_fixture_parses() -> None:
    """The recorded live response shape parses to floats."""
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert parse_credits(payload) == pytest.approx(
        {"balance": 3.224678569, "total_used": 15.0622703138}
    )


@pytest.mark.parametrize(
    "payload",
    [
        {"balance": "12.50", "total_used": "100.25"},
        {"balance": 12.5, "total_used": 100.25},
        {"balance": "0", "total_used": 0},
    ],
)
def test_parse_strings_and_numbers(payload: dict) -> None:
    """Numeric strings and JSON numbers both convert to floats."""
    parsed = parse_credits(payload)
    assert isinstance(parsed["balance"], float)
    assert isinstance(parsed["total_used"], float)


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"balance": "1.0"},
        {"total_used": "1.0"},
        {"balance": None, "total_used": "1.0"},
        {"balance": "not-a-number", "total_used": "1.0"},
        {"balance": "nan", "total_used": "1.0"},
        {"balance": "inf", "total_used": "1.0"},
        {"balance": True, "total_used": "1.0"},
        {"balance": [], "total_used": "1.0"},
    ],
)
def test_parse_missing_or_bad_fields_raise(payload: dict) -> None:
    """Missing, non-numeric or non-finite fields are rejected."""
    with pytest.raises(CreditsDataError):
        parse_credits(payload)


def test_unknown_fields_ignored_with_debug_log(caplog: pytest.LogCaptureFixture) -> None:
    """Unknown fields such as token_pass are ignored and logged at debug level."""
    with caplog.at_level(logging.DEBUG):
        parsed = parse_credits(
            {
                "balance": "1.5",
                "total_used": "2.5",
                "token_pass": {"unused": 1},
                "future_field": "x",
            }
        )
    assert parsed == {"balance": 1.5, "total_used": 2.5}
    assert "token_pass" in caplog.text
    assert "future_field" in caplog.text


async def test_fetch_sends_bearer_header(aioclient_mock, session) -> None:
    """The API key is sent as a bearer token to the credits endpoint."""
    aioclient_mock.get(CREDITS_URL, json={"balance": "1", "total_used": "2"})
    payload = await async_fetch_credits(session, "test-key-123")
    assert payload == {"balance": "1", "total_used": "2"}
    assert aioclient_mock.mock_calls[0][3]["Authorization"] == "Bearer test-key-123"


@pytest.mark.parametrize("status", [401, 403])
async def test_fetch_auth_errors(aioclient_mock, session, status: int) -> None:
    """401 and 403 map to VercelAuthError without exposing the key."""
    aioclient_mock.get(CREDITS_URL, status=status, text="denied")
    with pytest.raises(VercelAuthError) as err:
        await async_fetch_credits(session, "super-secret-key")
    assert "super-secret-key" not in str(err.value)


@pytest.mark.parametrize("status", [500, 502, 503])
async def test_fetch_server_errors(aioclient_mock, session, status: int) -> None:
    """5xx responses map to VercelConnectionError."""
    aioclient_mock.get(CREDITS_URL, status=status, text="oops")
    with pytest.raises(VercelConnectionError):
        await async_fetch_credits(session, "key")


async def test_fetch_timeout(aioclient_mock, session) -> None:
    """Timeouts map to VercelConnectionError."""
    aioclient_mock.get(CREDITS_URL, exc=TimeoutError())
    with pytest.raises(VercelConnectionError):
        await async_fetch_credits(session, "key")


async def test_fetch_invalid_json(aioclient_mock, session) -> None:
    """Non-JSON 200 responses map to VercelConnectionError."""
    aioclient_mock.get(CREDITS_URL, status=200, text="<html>nope</html>")
    with pytest.raises(VercelConnectionError):
        await async_fetch_credits(session, "key")


@pytest.mark.parametrize("body", ['"a string"', "[1, 2, 3]", "null"])
async def test_fetch_non_object_json(aioclient_mock, session, body: str) -> None:
    """JSON that is not an object is a bad response."""
    aioclient_mock.get(CREDITS_URL, status=200, text=body)
    with pytest.raises(VercelConnectionError):
        await async_fetch_credits(session, "key")
