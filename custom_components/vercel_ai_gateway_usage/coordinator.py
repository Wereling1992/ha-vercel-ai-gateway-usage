"""DataUpdateCoordinator for Vercel AI Gateway Usage."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    CreditsDataError,
    VercelAuthError,
    VercelConnectionError,
    async_fetch_credits,
    parse_credits,
)
from .const import (
    CONF_API_KEY,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def scan_interval_for_entry(entry: ConfigEntry) -> int:
    """Return the effective scan interval in seconds (options override data)."""
    raw = entry.options.get(
        CONF_SCAN_INTERVAL,
        entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
    )
    return int(raw)


class VercelAIGatewayUsageCoordinator(DataUpdateCoordinator[dict[str, float]]):
    """Fetch credits for one API key on a fixed interval."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        session: aiohttp.ClientSession,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval_for_entry(entry)),
        )
        self.entry = entry
        self.session = session
        self.api_key = str(entry.data[CONF_API_KEY])

    async def _async_update_data(self) -> dict[str, float]:
        payload: dict[str, Any] | None = None
        try:
            payload = await async_fetch_credits(self.session, self.api_key)
            return parse_credits(payload)
        except VercelAuthError as err:
            raise UpdateFailed(f"Authentication failed: {err}") from err
        except VercelConnectionError as err:
            raise UpdateFailed(f"Cannot connect to Vercel AI Gateway: {err}") from err
        except CreditsDataError as err:
            received_keys = sorted(payload) if payload is not None else []
            _LOGGER.warning("%s (received keys: %s)", err, received_keys)
            raise UpdateFailed(f"{err} (received keys: {received_keys})") from err
