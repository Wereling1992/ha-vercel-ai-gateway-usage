"""Small API client and response parser for Vercel AI Gateway credits."""

from __future__ import annotations

import logging
import math
from typing import Any

import aiohttp

from .const import (
    CREDITS_URL,
    KNOWN_CREDITS_FIELDS,
    REQUEST_TIMEOUT,
)

_LOGGER = logging.getLogger(__name__)


class VercelApiError(Exception):
    """Base class for Vercel AI Gateway API errors."""


class VercelAuthError(VercelApiError):
    """The API key was rejected (HTTP 401 or 403)."""


class VercelConnectionError(VercelApiError):
    """Network error, timeout, non-200 response or unusable JSON."""


class CreditsDataError(VercelApiError):
    """The JSON response is missing a known field or it is not numeric."""


def _as_float(value: Any) -> float | None:
    """Convert a JSON string or number to a finite float, else return None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value.strip())
        except ValueError:
            return None
    else:
        return None
    return number if math.isfinite(number) else None


def parse_credits(payload: dict[str, Any]) -> dict[str, float]:
    """Extract balance and total_used as floats; reject missing or bad fields."""
    parsed: dict[str, float] = {}
    problems: list[str] = []
    for field in KNOWN_CREDITS_FIELDS:
        if field not in payload:
            problems.append(f"missing field {field!r}")
            continue
        value = _as_float(payload[field])
        if value is None:
            problems.append(f"field {field!r} is not a number: {payload[field]!r}")
        else:
            parsed[field] = value

    unknown = sorted(set(payload) - set(KNOWN_CREDITS_FIELDS))
    if unknown:
        _LOGGER.debug("Ignoring unknown Vercel AI Gateway credits fields: %s", unknown)

    if problems:
        raise CreditsDataError("Unexpected credits response: " + "; ".join(problems))
    return parsed


async def async_fetch_credits(
    session: aiohttp.ClientSession, api_key: str
) -> dict[str, Any]:
    """Fetch the raw credits JSON object from Vercel AI Gateway."""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    try:
        async with session.get(
            CREDITS_URL,
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
        ) as response:
            if response.status in (401, 403):
                raise VercelAuthError(f"HTTP {response.status}")
            if response.status != 200:
                raise VercelConnectionError(f"HTTP {response.status}")
            try:
                payload = await response.json(content_type=None)
            except (aiohttp.ContentTypeError, ValueError) as exc:
                raise VercelConnectionError("invalid JSON response") from exc
    except VercelApiError:
        raise
    except (TimeoutError, aiohttp.ClientError) as exc:
        raise VercelConnectionError(str(exc) or exc.__class__.__name__) from exc

    if not isinstance(payload, dict):
        raise VercelConnectionError(
            f"unexpected response type: {type(payload).__name__}"
        )
    return payload
