"""Constants for the Vercel AI Gateway Usage integration."""

from __future__ import annotations

DOMAIN = "vercel_ai_gateway_usage"
NAME = "Vercel AI Gateway Usage"

CREDITS_URL = "https://ai-gateway.vercel.sh/v1/credits"

DEFAULT_SCAN_INTERVAL = 300
MIN_SCAN_INTERVAL = 60
REQUEST_TIMEOUT = 30

CONF_API_KEY = "api_key"
CONF_NAME = "name"
CONF_SCAN_INTERVAL = "scan_interval"

PLATFORMS = ["sensor"]

KEY_BALANCE = "balance"
KEY_TOTAL_USED = "total_used"
KNOWN_CREDITS_FIELDS = (KEY_BALANCE, KEY_TOTAL_USED)
