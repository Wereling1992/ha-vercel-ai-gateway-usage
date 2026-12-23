# Vercel AI Gateway Usage

![Vercel AI Gateway Usage](custom_components/vercel_ai_gateway_usage/icon.png)

![Vercel AI Gateway Usage](custom_components/vercel_ai_gateway_usage/brand.png)

Vercel AI Gateway 使用量自動整合。此 Home Assistant 自動整合會輪詢每個 API 金鑰的 Vercel AI 金額信用額，並顯示兩個 USD 感應器：

| 感應器 | 描述 | `state_class` |
|---|---|---|
| `sensor.<name>_balance` | 剩餘信用額 | `total` |
| `sensor.<name>_total_used` | 已用總信用額 | `total` |