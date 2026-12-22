"""Vercel AI Gateway Usage Home Assistant integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN, PLATFORMS
from .coordinator import VercelAIGatewayUsageCoordinator

type VercelAIGatewayUsageConfigEntry = ConfigEntry[VercelAIGatewayUsageCoordinator]


async def async_setup_entry(
    hass: HomeAssistant, entry: VercelAIGatewayUsageConfigEntry
) -> bool:
    """Set up one Vercel AI Gateway API key from a config entry."""
    session = async_get_clientsession(hass)
    coordinator = VercelAIGatewayUsageCoordinator(hass, entry, session)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: VercelAIGatewayUsageConfigEntry
) -> None:
    """Reload the entry so a changed scan_interval takes effect immediately."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(
    hass: HomeAssistant, entry: VercelAIGatewayUsageConfigEntry
) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unload_ok
