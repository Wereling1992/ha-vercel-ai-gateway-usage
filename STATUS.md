# STATUS

- **Project:** `ha-vercel-ai-gateway-usage`
- **Version:** `1.0.0` (manifest `custom_components/vercel_ai_gateway_usage/manifest.json`)
- **Phase:** Phase 1–4 complete (MVP + polish); local commit only, no push / remote / tag / Release.
- **Real-key verification:** Phase 0 endpoint response recorded in `tests/fixtures/credits_response.json`; live config flow, sensors, options flow and invalid-key path verified (details in `TESTING.md`).
- **Tests:** 60 passed (`pytest -q`), `ruff check custom_components tests` all checks passed, compileall ok.
- **Resolved spec correction (Eric 2026-12-22):** `total_used` `state_class` changed from `total_increasing` to `total` because HA 2026.2.3 disallows `total_increasing` with `device_class: monetary`; PLAN D7/F1, sensor, tests and README updated. Version stays `1.0.0` (not released yet).
