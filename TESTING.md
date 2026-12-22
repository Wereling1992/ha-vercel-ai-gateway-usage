# Testing notes — v1.0.0

Date: 2026-12-22. All checks below were run from the repository root.

## Phase 0 live response (evidence)

Request before implementation (one call, key supplied only via transient shell variable, never written to disk or logs):

```
GET https://ai-gateway.vercel.sh/v1/credits
HTTP 200, Content-Type: application/json
{"balance":"3.224678569","token_pass":null,"total_used":"15.0622703138"}
```

Confirmed against the PLAN assumptions:

| Field | Observed JSON type | Parsed as |
|---|---|---|
| `balance` | string (`"3.224678569"`) | float, sensor `sensor.<name>_balance`, `state_class: total` |
| `total_used` | string (`"15.0622703138"`) | float, sensor `sensor.<name>_total_used`, `state_class: total` |
| `token_pass` | present, `null` | ignored (unknown-field debug log); no `token_pass` sensor in 1.0.0 |

The redacted recording (no credentials in it) is stored at `tests/fixtures/credits_response.json` and asserted in `tests/test_api.py::test_phase0_fixture_parses`.

## Automated test suite

Environment: Python 3.13 virtualenv with `homeassistant 2026.2.3`, `pytest 9.0.0`, `pytest-asyncio 1.3.0`, `pytest-homeassistant-custom-component 0.13.316`.

```
python -m pytest -q
60 passed
```

Commands also run:

```
python -m compileall -q custom_components tests   # ok
json validation for manifest.json / strings.json / translations/en.json / hacs.json / fixture  # ok
ruff check custom_components tests                # All checks passed!
```

### Coverage of PLAN section 6 (error handling)

| Case | Automated coverage |
|---|---|
| 401/403 invalid key | `test_user_flow_invalid_key` (form error `invalid_auth`, no entry created); `test_fetch_auth_errors`; `test_invalid_key_at_runtime_marks_unavailable` (sensors `unavailable`, no crash, warning, key absent from logs, recovers on next success) |
| Timeout / 5xx | `test_user_flow_timeout`, `test_user_flow_server_error`, `test_user_flow_invalid_json`; `test_fetch_timeout`, `test_fetch_server_errors`; `test_timeout_at_runtime_marks_unavailable`, `test_5xx_at_runtime_marks_unavailable`; 30-second timeout constant asserted (`test_request_timeout_is_30_seconds`) |
| Missing JSON fields | `test_parse_missing_or_bad_fields_raise`; `test_user_flow_invalid_response_schema`; `test_missing_or_bad_fields_make_unavailable_and_warn_with_keys` (sensors `unavailable`, warning lists actually received keys) |
| String to float | `test_phase0_fixture_parses`, `test_parse_strings_and_numbers`; non-numeric / NaN / inf / bool / list rejected as bad field |
| Unexpected schema (`token_pass`, new fields) | `test_unknown_fields_ignored_with_debug_log`; `test_unknown_fields_ignored_and_debug_logged` (known sensors still update) |

### Coverage of PLAN section 8 checklist (Phase 4)

- [x] Add one key → sensors appear and update — `test_user_flow_creates_entry_and_sensors`, `test_setup_creates_two_sensors_with_correct_attributes`, plus live run below.
- [x] Add a second key → second pair of sensors (multi-entry) — `test_two_entries_have_separate_coordinators_and_keys`, `test_same_key_can_be_added_twice_and_keys_are_separate`.
- [x] Invalid key → explicit config flow error — `test_user_flow_invalid_key[401]`, `[403]`, plus live invalid-key run (`invalid_auth`, no entry).
- [x] Network timeout / 5xx → sensors `unavailable`, no crash — runtime tests listed above.
- [x] Reload / HA restart → entities retained and still update — `test_reload_keeps_entities_and_continues_updating`, `test_restart_restores_entities` (unload + setup keeps entity registry IDs and unique IDs).
- [x] UI rename → `unique_id` still valid (history continuous) — `test_rename_entry_keeps_unique_id_and_entity_id`, `test_rename_entity_id_keeps_unique_id`.
- [x] Options flow changes scan_interval immediately and rejects values below 60 — `test_options_flow_changes_interval_and_reloads_coordinator` (300 → 60 → 300, coordinator replaced, interval updated), `test_options_flow_rejects_interval_below_60`.
- [x] Manifest / version / HACS metadata — `manifest.json` version `1.0.0`, no `single_config_entry`, no placeholders; `hacs.json` has `name` + `render_readme`.

## Real-key end-to-end verification (Phase 4)

Beyond the Phase 0 single request, the integration was exercised end-to-end through Home Assistant's config flow, coordinator and sensor platform using the real key (passed via an environment variable to a throwaway test under `/tmp`, never committed, never printed):

- Config flow `user` step with the real key → `CREATE_ENTRY`; entry set up; both sensors registered (`sensor.live_gateway_balance`, `sensor.live_gateway_total_used`) with non-unknown, non-unavailable numeric values; attributes confirmed (`device_class: monetary`, `unit_of_measurement: USD`, state classes as above).
- Options flow on the live entry: `scan_interval` 300 → 60 applied after reload (`coordinator.update_interval == 60s`).
- Config flow with a deliberately invalid key → real 401 mapped to form error `invalid_auth`; no entry created.
- Live run log checked: the API key does not appear anywhere in it (occurrences: 0).

Not performed: a manual click-through in a browser Home Assistant UI with screenshots. Verification used HA's config flow engine directly; UI strings and password masking are covered by `strings.json` / `translations/en.json` and the `TextSelector(PASSWORD)` schema.

## Spec correction applied (Eric decision, 2026-12-22)

Home Assistant 2026.2.3 rejected `state_class: total_increasing` together with `device_class: monetary` for the `Total Used` sensor (validation warning: expected `None` or `total`). Eric decided option A: both `Balance` and `Total Used` now use `state_class: total`. PLAN D7/F1, `sensor.py`, tests, README and these notes were updated accordingly. Version remains `1.0.0` (not yet released).
