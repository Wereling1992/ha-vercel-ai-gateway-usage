<img src="custom_components/vercel_ai_gateway_usage/brand/icon@2x.png" width="128" alt="Vercel AI Gateway Usage icon">

# Vercel AI Gateway Usage

Home Assistant 自定義整合，將每個 **Vercel AI Gateway** API key 嘅剩餘額度同已用金額，顯示成兩個 USD sensor。

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/Wereling1992/ha-vercel-ai-gateway-usage)](https://github.com/Wereling1992/ha-vercel-ai-gateway-usage/releases)
[![License](https://img.shields.io/github/license/Wereling1992/ha-vercel-ai-gateway-usage.svg)](LICENSE)

- **數據源**：<https://ai-gateway.vercel.sh/v1/credits>
- **配合**：Home Assistant，全部喺 UI 設定（唔需要 YAML）

English documentation: [README.md](README.md).

## 功能

- **每個 API key 一個 device**：加幾多個 key 就有幾多個 device，各自一對 sensor，可以並排睇幾個 project。
- **兩個 USD sensor**：*Balance*（剩餘額度）同 *Total Used*（已用金額），兩者都係 `device_class: monetary`、單位 `USD`、顯示兩位小數。
- **儲存前先驗證 key**：設定時會即場用個 key 打 Vercel AI Gateway，錯 key 即刻拒絕，唔會之後先出事。
- **可調輪詢**：預設每 300 秒查一次，最少 60 秒。
- **改完即時生效**：儲存新間隔會 reload 個 entry，唔需要重啟就轉到新頻率。
- **純 UI 設定**：冇 YAML，每個 key 一個 config entry。

## 安裝

### HACS（推薦）

1. 開 **HACS** → **Integrations**
2. 撳右上面三點（⋮）→ **Custom repositories**
3. 加入以下 repo，類別揀 **Integration**：
   ```
   https://github.com/Wereling1992/ha-vercel-ai-gateway-usage
   ```
4. 搜尋 **Vercel AI Gateway Usage** 下載
5. 重啟 Home Assistant
6. 去 **設定 → 裝置與服務 → 新增整合** 搜尋 **Vercel AI Gateway Usage**

### 手動安裝

1. 下載最新 [Release](https://github.com/Wereling1992/ha-vercel-ai-gateway-usage/releases)
2. 將 `custom_components/vercel_ai_gateway_usage` 資料夾複製到 Home Assistant 嘅 `config/custom_components/` 目錄
3. 重啟 Home Assistant
4. 喺 UI 加入整合

## 設定

去 **設定 → 裝置與服務 → 新增整合**，搜尋 **Vercel AI Gateway Usage**，然後填：

- **名稱**：顯示成 device 名，預設 *Vercel AI Gateway*，亦決定 entity ID，例如 `sensor.vercel_ai_gateway_balance`。
- **API key**：你嘅 Vercel AI Gateway key，只會存喺 Home Assistant config entry，唔會寫入 log 或檔案。
- **輪詢間隔（秒）**：幾耐查一次，預設 `300`，最少 `60`。

個 key 會喺建立 entry 之前先用真實請求驗證：

| 結果 | 你會見到 |
|---|---|
| key 被拒（HTTP 401/403） | *Invalid API key* |
| timeout、網絡錯誤或其他 HTTP 狀態 | *Could not connect to Vercel AI Gateway* |
| 回應缺 `balance` 或 `total_used` | *Vercel AI Gateway returned an unexpected response* |
| 間隔少於 60 秒 | *Scan interval must be at least 60 seconds* |

想睇多個 key，重複上面步驟，每個 entry 會建立自己嘅 device 同 sensor。

之後想改間隔，去 **設定 → 裝置與服務 → Vercel AI Gateway Usage → 設定**，改新數值再儲存，entry 會即時 reload。

## 感測器

| Entity | 意思 |
|---|---|
| `sensor.<name>_balance` | 呢個 key 仲剩幾多額度 |
| `sensor.<name>_total_used` | 呢個 key 已用幾多額度 |

兩個 sensor 都用 `device_class: monetary`、單位 `USD`、建議顯示兩位小數，`state_class` 係 `total`。用預設名嘅話，entity ID 就係 `sensor.vercel_ai_gateway_balance` 同 `sensor.vercel_ai_gateway_total_used`。

Vercel 回傳嘅數值係字串（例如 `"3.224678569"`），整合會轉做數字，所以自動化同歷史圖表都正常運作。

## 自動化範例

餘額跌低過 5 USD 就通知：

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

## 故障排除

- **sensor 顯示 `unavailable`**：上一次輪詢失敗。檢查 Home Assistant 去唔去到 `ai-gateway.vercel.sh`，同個 key 仲有冇效；下一次成功輪詢會自己回復數值。
- **新增時顯示 `Invalid API key`**：Vercel AI Gateway 拒絕咗個 key。去 Vercel dashboard 再複製一次，留意唔好有空格。
- **數值唔變**：可能係輪詢間隔長過你想像，或者個 key 真係冇用量。喺 **設定** 度睇返間隔。
- **回應多咗個新欄位**：未知欄位會忽略，sensor 照樣運作，只會喺 debug log 記錄欄位名。

開啟整合嘅 debug log：

```yaml
logger:
  default: info
  logs:
    custom_components.vercel_ai_gateway_usage: debug
```

## 授權

MIT. See [LICENSE](LICENSE).
