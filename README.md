# Vercel AI Gateway Usage

Home Assistant custom integration that polls **Vercel AI Gateway** credits for each API key and exposes two USD sensors:

| Sensor | Description | `state_class` |
|---|---|---|
| `sensor.<name>_balance` | Remaining credit balance | `total` |
| `sensor.<name>_total_used` | Total credits used | `total` |

Both sensors use `device_class: monetary`, `unit_of_measurement: USD` and a suggested display precision of 2 decimals.

- UI-only setup (config flow, no YAML)
- One Config Entry per API key; add as many keys as you need
- API key is verified against `GET https://ai-gateway.vercel.sh/v1/credits` before the entry is created
- Adjustable polling interval (default 300 seconds, minimum 60 seconds)
- Reloads automatically when options change

## Installation

### HACS (custom repository)

1. In Home Assistant, open **HACS → Integrations**.
2. Click the three-dot menu → **Custom repositories**.
3. Add repository URL `https://github.com/Wereling1992/ha-vercel-ai-gateway-usage` with category **Integration**.
4. Search for **Vercel AI Gateway Usage** and install it.
5. Restart Home Assistant.

### Manual

1. Copy the `custom_components/vercel_ai_gateway_usage` folder into your Home Assistant configuration directory:

   ```bash
   cp -r custom_components/vercel_ai_gateway_usage /config/custom_components/
   ```

2. Restart Home Assistant.

## Configuration

1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **Vercel AI Gateway Usage**.
3. Fill in the form:
   - **Name** (required): device name, e.g. `Vercel AI Gateway`. The default entity IDs become `sensor.<name>_balance` and `sensor.<name>_total_used`.
   - **API key** (required, masked): your Vercel AI Gateway API key. It is stored only in the Home Assistant config entry.
   - **Scan interval (seconds)** (optional, default `300`, minimum `60`).
4. Click **Submit**. The key is checked with a real request to Vercel AI Gateway:
   - HTTP 401/403 → **Invalid API key**
   - Timeout / network error / 5xx → **Could not connect**
   - Success → the entry and both sensors are created.

To add another key, repeat the steps above. Each entry creates its own device and pair of sensors.

### Changing the polling interval

Go to **Settings → Devices & Services → Vercel AI Gateway Usage → Configure** on the entry, change **Scan interval (seconds)** and save. The entry reloads immediately and the coordinator uses the new interval. Values below 60 seconds are rejected.

## Options reference

| Option | Default | Minimum | Notes |
|---|---|---|---|
| `name` | `Vercel AI Gateway` | — | Config flow only; shown as the device name |
| `api_key` | — | — | Config flow only; never written to logs or files |
| `scan_interval` | `300` | `60` | Seconds; editable in config flow and options flow |

## Error handling and behaviour

- **401/403 (invalid key)**: config flow shows an explicit error and creates no entry. If it happens while running, the coordinator update fails, both sensors become `unavailable` and a warning is logged; Home Assistant keeps running and polling continues.
- **Network timeout / 5xx**: request timeout is 30 seconds. The coordinator raises `UpdateFailed`, sensors become `unavailable`, and the next successful scan restores values automatically.
- **Missing or non-numeric JSON fields**: treated as a bad response (including numeric strings that cannot be converted to a finite float). Sensors become `unavailable` and a warning log lists the keys actually received.
- **Unexpected response schema** (for example `token_pass` or new fields): known fields `balance` and `total_used` are still read; unknown fields are ignored and logged at debug level.
- **String to float**: real API values are JSON strings such as `"3.224678569"`; they are converted to floats and displayed with 2 decimals.
- **Reload / restart**: entities are restored by their stable `unique_id` (`<entry_id>_balance`, `<entry_id>_total_used`), so history continues. Renaming the entry or entity does not change the `unique_id`.

The API key is never logged, written to files, or included in error messages. Request failures log only the HTTP status or error type.

## Development and tests

Tests use `pytest-homeassistant-custom-component` and `pytest-asyncio` (`asyncio_mode = auto`):

```bash
pytest -q
```

The recorded Phase 0 response from the live endpoint (no credentials in it) is stored at `tests/fixtures/credits_response.json`:

```json
{"balance":"3.224678569","token_pass":null,"total_used":"15.0622703138"}
```

Observed on 2026-12-22 with HTTP 200 and `Content-Type: application/json`: `balance` and `total_used` are JSON strings, and `token_pass` is present with value `null`. The integration reads only the two known fields and ignores `token_pass` (the `token_pass` sensor is intentionally out of scope for 1.0.0).

## Credits

- [Vercel AI Gateway](https://vercel.com/ai-gateway) for the credits API.
- Naming and structure follow the team's existing usage integrations `ha-claude-usage` and `ha-codex-usage`.
- Built on Home Assistant's `DataUpdateCoordinator`, `CoordinatorEntity` and config/options flow patterns.

## License

MIT — see [LICENSE](LICENSE).
