"""Config flow and options flow for Vercel AI Gateway Usage."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    CreditsDataError,
    VercelAuthError,
    VercelConnectionError,
    async_fetch_credits,
    parse_credits,
)
from .const import (
    CONF_API_KEY,
    CONF_NAME,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MIN_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


class VercelAIGatewayUsageConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle adding one Vercel AI Gateway API key."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a name, API key and scan interval, then verify the key."""
        errors: dict[str, str] = {}
        if user_input is not None:
            name = str(user_input[CONF_NAME]).strip()
            api_key = str(user_input[CONF_API_KEY]).strip()
            scan_interval = int(user_input[CONF_SCAN_INTERVAL])

            if not name:
                errors[CONF_NAME] = "required"
            if not api_key:
                errors[CONF_API_KEY] = "required"
            if scan_interval < MIN_SCAN_INTERVAL:
                errors[CONF_SCAN_INTERVAL] = "scan_interval_too_low"

            if not errors:
                try:
                    payload = await async_fetch_credits(
                        async_get_clientsession(self.hass), api_key
                    )
                    parse_credits(payload)
                except VercelAuthError:
                    errors[CONF_API_KEY] = "invalid_auth"
                except VercelConnectionError:
                    errors["base"] = "cannot_connect"
                except CreditsDataError:
                    errors["base"] = "invalid_response"
                except Exception:
                    _LOGGER.exception("Unexpected error validating Vercel AI Gateway API key")
                    errors["base"] = "unknown"
                else:
                    return self.async_create_entry(
                        title=name,
                        data={
                            CONF_NAME: name,
                            CONF_API_KEY: api_key,
                            CONF_SCAN_INTERVAL: scan_interval,
                        },
                    )

        defaults = user_input or {}
        data_schema = vol.Schema(
            {
                vol.Required(
                    CONF_NAME, default=defaults.get(CONF_NAME, "Vercel AI Gateway")
                ): str,
                vol.Required(CONF_API_KEY): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
                vol.Optional(
                    CONF_SCAN_INTERVAL,
                    default=defaults.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): vol.Coerce(int),
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=data_schema,
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow for changing scan_interval."""
        return VercelAIGatewayUsageOptionsFlow()


class VercelAIGatewayUsageOptionsFlow(OptionsFlow):
    """Change the scan interval without removing and re-adding the key."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show and save the current scan interval."""
        errors: dict[str, str] = {}
        if user_input is not None:
            scan_interval = int(user_input[CONF_SCAN_INTERVAL])
            if scan_interval < MIN_SCAN_INTERVAL:
                errors[CONF_SCAN_INTERVAL] = "scan_interval_too_low"
            else:
                return self.async_create_entry(
                    title="", data={CONF_SCAN_INTERVAL: scan_interval}
                )

        current = int(
            self.config_entry.options.get(
                CONF_SCAN_INTERVAL,
                self.config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
            )
        )
        default = (
            user_input.get(CONF_SCAN_INTERVAL, current) if user_input is not None else current
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SCAN_INTERVAL, default=default): vol.Coerce(int),
                }
            ),
            errors=errors,
        )
