# PLAN：ha-vercel-ai-gateway-usage — Home Assistant custom integration（Vercel AI Gateway credits）

> **狀態：待 Eric 拍板（未批准唔開工）**
> 撰寫：Planner 策劃師（2026-12-22）｜底稿：Eric 親寫草稿 `/Users/ericpoondsi/OpenBot/Shared/Transfers/7d50a394-d150-4383-ae1b-8b87f336fbd1/plan.md`（結構決定原封承接，唔推翻）
> 版本：`1.0.0` 起（Eric 持久規則：任何改動同步 bump version + tag）

---

## 一、目標一句話

建一個 Home Assistant custom integration：經 UI（config flow，零 YAML）加入 Vercel AI Gateway API key，每條 key 一個 Config Entry，輪詢 `GET https://ai-gateway.vercel.sh/v1/credits`，出 **Balance** 同 **Total Used** 兩個 USD sensor；支援多 key 多 entry。命名對齊現有同類 integration（`ha-claude-usage`、`ha-codex-usage`）。

## 二、Eric 已拍板（總管轉達，2026-12-22）

| # | 決定 |
|---|---|
| A1 | 專案路徑 `/Volumes/Data/Projects/ha-vercel-ai-gateway-usage`，新建 git repo（remote 之後交 GitHub 發佈員開，本次零 push） |
| A2 | 首輪範圍＝**MVP＋基本 Polish**：草稿 Phase 1 全部 ＋ scan_interval 可調、options flow、strings.json、README＋hacs.json。**唔做** token_pass sensor、診斷 sensor（留 Phase 3） |
| A3 | 驗證用真 key：Eric 實作期間提供真 Vercel AI Gateway API key 做 config flow 實測；**實作第一步先用真 key 打一次 endpoint 影低真 JSON 先動工**（草稿 sample 欄位 `balance`/`total_used` 係未證實假設，總管已核實 endpoint 真：無 key 回 401 `authentication_error`） |

## 三、草稿承接 ＋ 4 個補位（總管過目指出，PLAN 已寫入對應位置）

| # | 補位 | 落點 |
|---|---|---|
| F1 | state_class 統一：`balance` 同 `total_used` 都用 `total`（HA 2026.2.3 驗證 `monetary` 唔准 `total_increasing`，Eric 2026-12-22 拍板改 `total`；兩個都 `device_class: monetary`、`unit: USD`） | Phase 2、D7 |
| F2 | 真 JSON 欄位未實證：實作第一步真 key 實證（A3） | Phase 0、D2 |
| F3 | manifest 占位符換真：`codeowners: ["@Wereling1992"]`、documentation／issue_tracker 指 `https://github.com/Wereling1992/ha-vercel-ai-gateway-usage`；多 entry 架構，**冇** `single_config_entry: true` | Phase 1、D5 |
| F4 | Deliverable 對齊首輪：README＋hacs.json 屬首輪交付（唔係草稿 Phase 3）；Release／tag 由 `1.0.0` 起 | Phase 3、D8 |

## 四、目錄結構（草稿第 4 節原封）

```
ha-vercel-ai-gateway-usage/
├── PLAN.md
├── README.md                        # 首輪交付（F4）：手動安裝 + HACS custom repo 用法
├── hacs.json                        # 首輪交付（F4）：name + render_readme
├── LICENSE
├── .github/                         # （後期）release workflow，另議
└── custom_components/vercel_ai_gateway_usage/
    ├── __init__.py                  # entry setup/unload、Coordinator 建立同存放
    ├── manifest.json                # 見 D5（真占位符）
    ├── const.py                     # DOMAIN、URL、DEFAULT_SCAN_INTERVAL=300、CONF_API_KEY、CONF_NAME
    ├── config_flow.py               # name + api_key(password) + scan_interval；真 request 驗證
    ├── options_flow.py（或併入 config_flow.py）  # 改 scan_interval 唔使重加
    ├── sensor.py                    # CoordinatorEntity ×2：Balance、Total Used
    ├── strings.json                 # 首輪交付（A2）
    └── translations/en.json         # 可選，strings.json 起步
```

## 五、已定／default 決定

| # | 決定 | 理由 |
|---|---|---|
| D1 | Domain `vercel_ai_gateway_usage`；UI 名 `Vercel AI Gateway Usage`；兩 sensor：`sensor.<name>_balance`、`sensor.<name>_total_used` | 草稿拍板 |
| D2 | **Phase 0 實證先行**：真 key 打 `GET https://ai-gateway.vercel.sh/v1/credits`（`Authorization: Bearer <key>`、`Content-Type: application/json`），影低真回應 JSON（key 打碼）確認欄位名／型別（草稿 sample 係字串 `"95.50"`）／`token_pass` 有無，先動工寫 sensor | Eric 拍板 A3＋總管補位 F2 |
| D3 | 一條 key 一個 Config Entry，可加多個；`unique_id` 用 `entry.entry_id` 為底（`<entry_id>_balance`／`<entry_id>_total_used`），改名實體唔斷歷史 | 草稿拍板＋HA 慣例 |
| D4 | DataUpdateCoordinator＋CoordinatorEntity 模式：每 entry 一個 coordinator，兩 sensor 讀同一份 data | 草稿拍板（HA 官方建議 pattern） |
| D5 | `manifest.json`：`domain`、`name`、`codeowners: ["@Wereling1992"]`、`config_flow: true`、`documentation`／`issue_tracker` 指 `Wereling1992/ha-vercel-ai-gateway-usage`、`iot_class: cloud_polling`、`requirements: []`（用 HA 內建 aiohttp）、`version: "1.0.0"`；**冇** `single_config_entry` | 草稿＋總管補位 F3 |
| D6 | `scan_interval`：預設 300 秒、最小 60（低過 60 config flow 拒絕）；config flow 可填，options flow 後改 | 草稿＋Eric 拍板 A2 |
| D7 | Sensor 屬性：Balance `state_class: total`；Total Used `state_class: total`（HA 2026.2.3 驗證 `monetary` 唔准 `total_increasing`，Eric 2026-12-22 拍板改 `total`）；兩者 `device_class: monetary`、`unit: USD`、`suggested_display_precision: 2` | 總管補位 F1＋Eric 2026-12-22 拍板 |
| D8 | 首輪交付：integration 目錄＋README（手動／HACS custom repo 安裝法）＋hacs.json＋strings.json＋測試筆記；版本 `1.0.0` | Eric 拍板 A2＋F4 |
| D9 | 授權：MIT（對齊小隊慣例）； credits／參考 integration 喺 README 致謝段 | 小隊慣例 |
| D10 | git repo 本地建立；push／remote／Release 全部後期交 GitHub 發佈員，**未獲批准零執行** | Eric 拍板 A1＋持久規則 |

## 六、錯誤處理（草稿 4.4 展開成可驗收清單）

| 情況 | 行為 |
|---|---|
| 401／403（key 無效） | config flow 顯示明確錯誤（唔建立 entry）；運行中出現 → coordinator 更新失敗，sensors 變 `unavailable`＋warning log，唔 crash |
| 網絡 timeout／5xx | coordinator `UpdateFailed`，sensors `unavailable`，下次 scan 自動恢復；timeout 設 30 秒 |
| JSON 欄位缺失（真回應同假設唔符） | sensor `unavailable`＋warning log 列出實際收到嘅 keys，唔 crash唔靜靜雞 |
| 字串轉 float（草稿 sample 係 string） | 轉換失敗 → 當欄位缺失處理；成功則 float，`suggested_display_precision: 2` |
| schema 意外（`token_pass` 等新欄位） | 照讀已知欄位，未知欄位忽略＋debug log |

## 七、Phase 分解（逐步 + 驗收條件）

### Phase 0：真 key 實證（動工前，半天內）
| Step | 動作 | 驗收 |
|---|---|---|
| 0.1 | Eric 提供真 API key（config flow 實測用，唔入 git、唔入 PLAN） | key 由 Eric 私下交 Coder |
| 0.2 | Coder 用真 key 打一次 `GET /v1/credits`，**影低真回應 JSON**（key 打碼存入 `tests/fixtures/` 或貼 PLAN 附錄），確認：欄位名係咪 `balance`／`total_used`、型別（string 定 number）、`token_pass` 有無、HTTP 狀態 | 真回應有記錄；同草稿假設唔符時先更新 const／sensor 映射再動工 |
| 0.3 | 建 git repo（本地，零 remote）＋專案骨架目錄 | `git log` 乾淨；目錄齊 |

### Phase 1：骨架 + config flow
| Step | 動作 | 驗收 |
|---|---|---|
| 1.1 | `manifest.json` 照 D5（真占位符）；`const.py` 照草稿 4.2 | manifest 欄位齊、無 placeholder |
| 1.2 | `config_flow.py`：欄位 `name`（必填）、`api_key`（必填，password）、`scan_interval`（選填，預設 300，<60 拒絕）；**提交時真 request 驗證**（D2 實證嘅 endpoint），401/403 → 顯示「key 無效」、timeout/5xx → 顯示「連線失敗」、成功 → 建 entry | UI 走完一次成功流程；假 key 見到明確錯誤訊息 |
| 1.3 | `__init__.py`：async setup／unload、forward to sensor platform、per-entry coordinator 建立同存放 | entry 重載／卸載無 error log |

### Phase 2：coordinator + sensors
| Step | 動作 | 驗收 |
|---|---|---|
| 2.1 | `DataUpdateCoordinator`：per-entry、`scan_interval` 來自 entry data/options、aiohttp timeout 30s、`UpdateFailed` 處理（第六節） | log 見正常輪詢；斷網時 sensors `unavailable` 唔 crash |
| 2.2 | 兩個 `CoordinatorEntity` sensor（D7 屬性）；`unique_id` 照 D3；device_info（名＝entry name、manufacturer `Vercel`、model `AI Gateway`） | 兩 sensor 出現、屬性正確；HA 開發者工具見 state_class 生效 |
| 2.3 | 字串→float 轉換＋欄位缺失處理（第六節） | mock 回應測試：字串、數字、缺欄位三種都唔 crash |

### Phase 3：Polish + 首輪交付
| Step | 動作 | 驗收 |
|---|---|---|
| 3.1 | options flow：改 `scan_interval` 唔使刪 entry 重加（改完 coordinator 即刻套用新 interval） | UI 改 60→300，log 見輪詢間距變化 |
| 3.2 | `strings.json`（＋`translations/en.json`）：config flow／options flow／錯誤訊息全部有字串 | UI 無 raw key 顯示 |
| 3.3 | `README.md`：功能簡介、手動安裝（copy 到 `custom_components/`）＋ HACS custom repo 安裝法、config flow 截圖步驟（Settings → Devices & Services → Add Integration）、致謝（參考 integration＋Vercel） | 照 README 走一次裝得成 |
| 3.4 | `hacs.json`：`{"name": "Vercel AI Gateway Usage", "render_readme": true}` | HACS custom repo 認得 |
| 3.5 | 版本 `1.0.0` 定稿（manifest version＋準備 tag，tag 後期交 GitHub 發佈員） | 版本一致 |

### Phase 4：測試 + 交貨（驗收）
| Step | 動作 | 驗收 |
|---|---|---|
| 4.1 | 執行草稿第 7 節測試清單（見第八節），真 key 實測，影 log／截圖 | 清單全打勾；筆記記低驗證咗乜 |
| 4.2 | 交貨三樣：Reviewer PASS → Eric 批嘅 push（另行批准）→ commit／測試證據報告 | 三樣齊先算交貨 |

### Phase 5（後期，**未獲批准零執行**）
- push GitHub、開 remote、tag `v1.0.0`＋Release：交 **GitHub 發佈員**；HACS default branch 設定；Phase 3 草稿遺留項（token_pass sensor、診斷 sensor：last update／error message、translations 其他語言）另開單。

## 八、測試清單（草稿第 7 節原封，Phase 4 執行）

- [ ] 加一條 key → sensors 出現並更新
- [ ] 加第二條 key → 第二組 sensors 出現（多 entry）
- [ ] 無效 key → config flow 明確錯誤
- [ ] 斷網 timeout／5xx → sensors `unavailable`，唔 crash
- [ ] Reload／重啟 HA → entities 保留並繼續更新
- [ ] UI 改名 → `unique_id` 仍生效（歷史不斷）

## 九、非目標（今次唔做）

- 唔做 token_pass sensor、診斷 sensor（草稿 Phase 3 遺留，另開單）
- 唔做 YAML configuration、唔做寫入／POST API、唔做 token_pass 窗口邏輯
- 唔做其他 currency／單位換算；唔掂其他 repo／integration
- 唔 push GitHub／開 remote／tag／Release（後期交 GitHub 發佈員）；唔硬編碼任何 API key 或 secret

## 十、風險與留意位

1. **真 JSON 假設未證實係最大雷**：草稿 sample（`balance`／`total_used` 係 string）可能同實際唔符——所以 Phase 0 實證先行，係本 PLAN 嘅硬性第一步，唔係 nice-to-have。
2. **API key 係 secret**：只存在 HA Config Entry（HA 會加密儲存）；唔入 git／log／PLAN／測試截圖（截圖要打碼）。
3. **`state_class: total_increasing` 語義**：若 Vercel 端 total_used 有機會回跌（例如退款重算），`total_increasing` 會令 HA statistics 出負 delta——Phase 0 實證時順便觀察，有疑問改用 `total` 並記錄決定。
4. **`suggested_display_precision`**：字串兩位小數轉 float 後建議固定 2 位顯示，避免 `95.5` vs `95.50` 顯示唔一致。
