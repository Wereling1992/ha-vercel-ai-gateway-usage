# Vercel AI Gateway Usage

![Vercel AI Gateway Usage](custom_components/vercel_ai_gateway_usage/icon.png)

![Vercel AI Gateway Usage](custom_components/vercel_ai_gateway_usage/brand.png)

A Home Assistant custom integration that shows how much credit each **Vercel AI Gateway** API key has left and how much it has spent, as two USD sensors.

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/Wereling1992/ha-vercel-ai-gateway-usage)](https://github.com/Wereling1992/ha-vercel-ai-gateway-usage/releases)
[![License](https://img.shields.io/github/license/Wereling1992/ha-vercel-ai-gateway-usage.svg)](LICENSE)

- **Data source:** <https://ai-gateway.vercel.sh/v1/credits>
- **Runs with:** Home Assistant, set up from the UI (no YAML)

Documentation is also available in [繁體中文](README.zh-HK.md).

## Features

- **One device per API key**: every key you add gets its own device and its own pair of sensors, so you can watch several projects side by side.
- **Two USD sensors**: *Balance* (credit left) and *Total Used* (credit spent), both with `device_class: monetary`, unit `USD` and two decimals.
- **Key checked before it is saved**: the integration calls Vercel AI Gateway with the key during setup, so a wrong key is rejected straight away instead of failing later.
- **Adjustable polling**: every 300 seconds by default, minimum 60 seconds.
- **Changes apply immediately**: saving a new interval reloads the entry, so polling switches over without a restart.
- **UI-only setup**: no YAML, one config entry per key.

## Installation

### HACS (Recommended)

1. Open **HACS** → **Integrations**
2. Click the three dots (⋮) → **Custom repositories**
3. Add the following repository and select category **Integration**:
   ```
   https://github.com/Wereling1992/ha-vercel-ai-gateway-usage
   ```
4. Search for **Vercel AI Gateway Usage** and download it
5. Restart Home Assistant
6. Go to **Settings → Devices & Services → Add Integration** and search for **Vercel AI Gateway Usage**

### Manual Installation

1. Download the latest [Release](https://github.com/Wereling1992/ha-vercel-ai-gateway-usage/releases)
2. Copy the `custom_components/vercel_ai_gateway_usage` folder into your Home Assistant `config/custom_components/` directory
3. Restart Home Assistant
4. Add the integration from the UI

## Configuration

Go to **Settings → Devices & Services → Add Integration**, search for **Vercel AI Gateway Usage**, then fill in:

- **Name**: shown as the device name, default *Vercel AI Gateway*. It decides the entity IDs, e.g. `sensor.vercel_ai_gateway_balance`.
- **API key**: your Vercel AI Gateway key. It is stored only in the Home Assistant config entry, never in the logs or in files.
- **Scan interval (seconds)**: how often to poll, default `300`, minimum `60`.

The key is checked with a real request before the entry is created:

| Result | What you see |
|---|---|
| Key rejected (HTTP 401/403) | *Invalid API key* |
| Timeout, network error or any other HTTP status | *Could not connect to Vercel AI Gateway* |
| Response missing `balance` or `total_used` | *Vercel AI Gateway returned an unexpected response* |
| Interval below 60 | *Scan interval must be at least 60 seconds* |

To watch another key, repeat the steps above: each entry creates its own device and sensors.

To change the interval afterwards, open **Settings → Devices & Services → Vercel AI Gateway Usage → Configure**, set a new value and save. The entry reloads immediately.

## Sensors

| Entity | Meaning |
|---|---|
| `sensor.<name>_balance` | Credit left on this key |
| `sensor.<name>_total_used` | Credit spent with this key |

Both sensors use `device_class: monetary`, unit `USD`, a suggested display precision of two decimals and `state_class: total`. With the default name they are `sensor.vercel_ai_gateway_balance` and `sensor.vercel_ai_gateway_total_used`.

Vercel returns these values as strings (for example `"3.224678569"`); the integration converts them to numbers, so automations and the history graph work normally.

## Automation Example

Notify when the balance drops below 5 USD:

```yaml
automation:
  - alias: "Vercel AI Gateway low balance"
    trigger:
      - platform: numeric_state
        entity_id: sensor.vercel_ai_gateway_balance
        below: 5
    action:
      - service: notify.notify
        data:
          message: "Vercel AI Gateway balance is below 5 USD"
```

## Troubleshooting

- **Sensors show `unavailable`**: the last poll failed. Check that Home Assistant can reach `ai-gateway.vercel.sh` and that the key is still valid; the next successful poll restores the values on its own.
- **`Invalid API key` while adding**: the key was rejected by Vercel AI Gateway. Copy it again from the Vercel dashboard, without spaces.
- **Values do not change**: the poll interval is longer than you expect, or the key really is unused. Check the interval under **Configure**.
- **A new field appears in the response**: unknown fields are ignored, so the sensors keep working and the field name is only written to the debug log.

Enable debug logging for the integration:

```yaml
logger:
  default: info
  logs:
    custom_components.vercel_ai_gateway_usage: debug
```

## License

MIT. See [LICENSE](LICENSE).
